"""score_fields 全流程：分字段指标、summary 注入、未知类型报错。"""

import pytest

from field_scorer import score_fields


def test_per_field_metrics_present():
    schema = [
        {"name": "company_name", "type": "string"},
        {"name": "contract_amount_fen", "type": "money_fen"},
    ]
    r = score_fields(
        {"company_name": "示例科技", "contract_amount_fen": 10000},
        {"company_name": "示例科技", "contract_amount_fen": 10001},
        schema)
    assert r.fields["company_name"].metrics.tp == 1
    assert r.fields["contract_amount_fen"].metrics.fp == 1
    assert r.fields["contract_amount_fen"].metrics.fn == 1
    assert (r.overall.tp, r.overall.fp, r.overall.fn) == (1, 1, 1)


def test_both_empty_scalar_is_correct():
    r = score_fields({}, {}, [{"name": "company_name", "type": "string"}])
    assert r.fields["company_name"].status == "correct"


def test_extra_scalar_field():
    r = score_fields({}, {"company_name": "示例科技"},
                     [{"name": "company_name", "type": "string"}])
    assert r.fields["company_name"].status == "extra"


def test_summary_injected_eval004_scorer_wins():
    """注入的 EVAL-004 评分器替换默认实现：返回 (2, 3) 即判 wrong。"""
    def fake_eval004(points, actual):
        return 2, 3

    spec = {"name": "summary", "type": "summary",
            "points": ["甲", "乙", "丙"]}
    r = score_fields({"summary": {"points": ["甲", "乙", "丙"]}},
                     {"summary": "甲乙丙全在文本里。"}, [spec],
                     summary_scorer=fake_eval004)
    fr = r.fields["summary"]
    assert fr.status == "wrong"
    assert (fr.metrics.tp, fr.metrics.fp, fr.metrics.fn) == (2, 0, 1)


def test_unknown_field_type_raises():
    with pytest.raises(ValueError):
        score_fields({"x": 1}, {"x": 1}, [{"name": "x", "type": "nope"}])
