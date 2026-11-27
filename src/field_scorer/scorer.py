"""结构化输出评分器（ClawHunt #1992，S5-EVAL-005）。

入口：score_fields(expected, actual, field_schema, summary_scorer=None)
    -> FieldScore

字段类型（8 种）：string、date、money_fen、rate_bp、uscc、enum、
list、summary。

计分口径（写死在代码里，测试用手算表逐项核对）：
- 每个字段产出状态 correct / wrong / missing / extra 之一；
- list 字段按 seq 或主键对齐后逐项比对：多出记 extra、缺失记 missing；
- summary 转交 EVAL-004 的要点评分：默认用程序化要点包含检查
  （expected 的要点清单逐条在 actual 文本里找，全部程序比对，
  不用模型判断金额，也不调模型）；生产接线时把 EVAL-004 的
  评分器以 summary_scorer 注入，签名见 SummaryScorer 协议；
- 计数：TP = correct 的计分单元数；wrong 的单元同时计 FP 1 与
  FN 1；missing 计 FN 1；extra 计 FP 1；
- precision = TP / (TP + FP)，recall = TP / (TP + FN)，
  F1 = 2PR / (P + R)；分母为 0 时：分子侧也为 0 则取 1.0，
  否则取 0.0；P + R 为 0 时 F1 取 0.0；
- 整体指标在全部字段的计分单元上汇总；同时输出分字段指标；
- critical 字段：suite.yaml 里标记为 critical 的字段一旦状态
  不是 correct，该用例就不通过（passed = False）。非 critical
  字段出错只拉低 F1，不直接判用例不通过。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Callable, Protocol

from .normalize import (
    normalize_date,
    normalize_enum,
    normalize_money_fen,
    normalize_rate_bp,
    normalize_string,
    normalize_uscc,
)

__all__ = [
    "FieldResult",
    "Metrics",
    "FieldScore",
    "SummaryScorer",
    "score_fields",
    "metrics_from_counts",
]

SCALAR_TYPES = ("string", "date", "money_fen", "rate_bp", "uscc", "enum")
ALL_TYPES = SCALAR_TYPES + ("list", "summary")


class SummaryScorer(Protocol):
    """EVAL-004 要点评分器的注入协议。

    输入：expected_points（要点清单）与 actual（摘要文本）。
    输出：(命中要点数, 要点总数)，均为 int。生产接线时用 EVAL-004
    的实现替换默认实现；默认实现是程序化包含检查，不调模型。
    """

    def __call__(self, expected_points: list[str], actual: str) -> tuple[int, int]:
        ...


@dataclass
class Metrics:
    precision: float
    recall: float
    f1: float
    tp: int = 0
    fp: int = 0
    fn: int = 0


@dataclass
class FieldResult:
    name: str
    type: str
    status: str  # correct / wrong / missing / extra
    critical: bool = False
    metrics: Metrics | None = None
    detail: str = ""


@dataclass
class FieldScore:
    fields: dict[str, FieldResult] = field(default_factory=dict)
    overall: Metrics | None = None
    passed: bool = True
    critical_failures: list[str] = field(default_factory=list)


def metrics_from_counts(tp: int, fp: int, fn: int) -> Metrics:
    """由 TP/FP/FN 算 precision、recall、F1（分数精确算，再转 float）。"""
    if tp + fp == 0:
        precision = Fraction(1, 1) if tp + fn == 0 else Fraction(0, 1)
    else:
        precision = Fraction(tp, tp + fp)
    if tp + fn == 0:
        recall = Fraction(1, 1) if tp + fp == 0 else Fraction(0, 1)
    else:
        recall = Fraction(tp, tp + fn)
    if precision + recall == 0:
        f1 = Fraction(0, 1)
    else:
        f1 = 2 * precision * recall / (precision + recall)
    return Metrics(
        precision=float(precision),
        recall=float(recall),
        f1=float(f1),
        tp=tp,
        fp=fp,
        fn=fn,
    )


def _default_summary_scorer(
    expected_points: list[str], actual: str
) -> tuple[int, int]:
    """默认 summary 评分：程序化要点包含检查（不调模型）。

    每条要点按 string 口径归一化后，在归一化后的 actual 文本里
    做子串查找；命中数即 TP，未命中数即 FN。
    """
    norm_actual = normalize_string(actual)
    if norm_actual is None:
        return 0, len(expected_points)
    hit = 0
    for point in expected_points:
        norm_point = normalize_string(point)
        if norm_point and norm_point in norm_actual:
            hit += 1
    return hit, len(expected_points)


def _normalize_scalar(field_type: str, value, spec: dict):
    if field_type == "string":
        return normalize_string(value)
    if field_type == "date":
        return normalize_date(value)
    if field_type == "money_fen":
        return normalize_money_fen(value)
    if field_type == "rate_bp":
        return normalize_rate_bp(value)
    if field_type == "uscc":
        return normalize_uscc(value)
    if field_type == "enum":
        return normalize_enum(value, spec.get("mapping"))
    raise ValueError("unknown scalar type: %s" % field_type)


def _score_scalar(name: str, spec: dict, expected, actual) -> FieldResult:
    field_type = spec["type"]
    critical = bool(spec.get("critical", False))
    if expected is None and actual is None:
        return FieldResult(name, field_type, "correct", critical,
                           metrics_from_counts(1, 0, 0), "双方均为空")
    if expected is None:
        return FieldResult(name, field_type, "extra", critical,
                           metrics_from_counts(0, 1, 0), "期望为空，实际有值")
    if actual is None:
        return FieldResult(name, field_type, "missing", critical,
                           metrics_from_counts(0, 0, 1), "期望有值，实际缺失")
    norm_e = _normalize_scalar(field_type, expected, spec)
    norm_a = _normalize_scalar(field_type, actual, spec)
    if norm_e is not None and norm_e == norm_a:
        return FieldResult(name, field_type, "correct", critical,
                           metrics_from_counts(1, 0, 0), "归一化后相等")
    return FieldResult(name, field_type, "wrong", critical,
                       metrics_from_counts(0, 1, 1), "归一化后不等")


def _item_key(item: dict, key_field: str):
    if key_field == "seq":
        return ("seq", item.get("seq"))
    return (key_field, item.get(key_field))


def _score_list(name: str, spec: dict, expected, actual) -> FieldResult:
    critical = bool(spec.get("critical", False))
    if expected is None and actual is None:
        return FieldResult(name, "list", "correct", critical,
                           metrics_from_counts(1, 0, 0), "双方均为空列表")
    if expected is None:
        count = len(actual) if isinstance(actual, list) else 1
        return FieldResult(name, "list", "extra", critical,
                           metrics_from_counts(0, count, 0), "期望为空，实际多出 %d 项" % count)
    if actual is None:
        count = len(expected) if isinstance(expected, list) else 1
        return FieldResult(name, "list", "missing", critical,
                           metrics_from_counts(0, 0, count), "期望 %d 项，实际缺失" % count)
    if not isinstance(expected, list) or not isinstance(actual, list):
        return FieldResult(name, "list", "wrong", critical,
                           metrics_from_counts(0, 1, 1), "列表类型不符")
    key_field = spec.get("key", "seq")
    item_fields = spec.get("item_fields", {})
    exp_map = {}
    for item in expected:
        if isinstance(item, dict):
            exp_map[_item_key(item, key_field)] = item
    act_map = {}
    for item in actual:
        if isinstance(item, dict):
            act_map[_item_key(item, key_field)] = item
    tp = fp = fn = 0
    wrong_keys: list[str] = []
    for key in sorted(exp_map, key=repr):
        if key not in act_map:
            fn += 1
            continue
        exp_item = exp_map[key]
        act_item = act_map[key]
        item_ok = True
        for sub_name, sub_type in item_fields.items():
            sub_spec = {"type": sub_type}
            norm_e = _normalize_scalar(sub_type, exp_item.get(sub_name), sub_spec)
            norm_a = _normalize_scalar(sub_type, act_item.get(sub_name), sub_spec)
            if norm_e != norm_a:
                item_ok = False
                break
        if item_ok:
            tp += 1
        else:
            fp += 1
            fn += 1
            wrong_keys.append(repr(key))
    extra_keys = [k for k in act_map if k not in exp_map]
    fp += len(extra_keys)
    missing_count = fn - len(wrong_keys)
    if tp == len(expected) == len(actual) and not wrong_keys and not extra_keys:
        status = "correct"
    elif extra_keys and missing_count == 0 and not wrong_keys:
        status = "extra"
    elif missing_count > 0 and not extra_keys and not wrong_keys:
        status = "missing"
    else:
        status = "wrong"
    detail = "对齐 %d 项：正确 %d，错项 %d，缺失 %d，多出 %d" % (
        len(exp_map), tp, len(wrong_keys), fn - len(wrong_keys), len(extra_keys))
    return FieldResult(name, "list", status, critical,
                       metrics_from_counts(tp, fp, fn), detail)


def _score_summary(
    name: str,
    spec: dict,
    expected,
    actual,
    summary_scorer: Callable | None,
) -> FieldResult:
    critical = bool(spec.get("critical", False))
    points = spec.get("points", [])
    if isinstance(expected, dict):
        points = expected.get("points", points)
        expected_text = expected.get("text", "")
    else:
        expected_text = expected
    if expected_text is None and actual is None:
        return FieldResult(name, "summary", "correct", critical,
                           metrics_from_counts(1, 0, 0), "双方均为空")
    if actual is None:
        return FieldResult(name, "summary", "missing", critical,
                           metrics_from_counts(0, 0, max(len(points), 1)),
                           "期望有摘要，实际缺失")
    scorer = summary_scorer or _default_summary_scorer
    hit, total = scorer(list(points), actual if isinstance(actual, str) else str(actual))
    if total == 0:
        return FieldResult(name, "summary", "correct", critical,
                           metrics_from_counts(1, 0, 0), "无要点清单，按空摘要计正确")
    if hit == total:
        return FieldResult(name, "summary", "correct", critical,
                           metrics_from_counts(hit, 0, 0), "要点 %d/%d 全命中" % (hit, total))
    return FieldResult(name, "summary", "wrong", critical,
                       metrics_from_counts(hit, 0, total - hit),
                       "要点 %d/%d 命中" % (hit, total))


def score_fields(
    expected: dict,
    actual: dict,
    field_schema: list[dict],
    summary_scorer: Callable | None = None,
) -> FieldScore:
    """按字段类型归一化后比对，输出每字段状态与整体/分字段 P/R/F1。"""
    expected = expected or {}
    actual = actual or {}
    result = FieldScore()
    total_tp = total_fp = total_fn = 0
    for spec in field_schema:
        name = spec["name"]
        field_type = spec["type"]
        if field_type not in ALL_TYPES:
            raise ValueError("unknown field type: %s" % field_type)
        if field_type == "list":
            fr = _score_list(name, spec, expected.get(name), actual.get(name))
        elif field_type == "summary":
            fr = _score_summary(name, spec, expected.get(name), actual.get(name),
                                summary_scorer)
        else:
            fr = _score_scalar(name, spec, expected.get(name), actual.get(name))
        result.fields[name] = fr
        if fr.metrics is not None:
            total_tp += fr.metrics.tp
            total_fp += fr.metrics.fp
            total_fn += fr.metrics.fn
        if fr.critical and fr.status != "correct":
            result.critical_failures.append(name)
    # schema 之外的实际字段：不参与本单比对（不编 extra 口径），见 README。
    result.overall = metrics_from_counts(total_tp, total_fp, total_fn)
    result.passed = not result.critical_failures
    return result
