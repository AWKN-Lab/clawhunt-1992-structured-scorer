"""AC4：precision、recall、F1 计算结果与手算表一致。

手算表见 tests/fixtures/handcalc.md；分数比较用 Fraction 精确值。
"""

from fractions import Fraction

from field_scorer import metrics_from_counts, score_fields


def _frac(value: float) -> Fraction:
    return Fraction(value).limit_denominator(1000000)


def test_handcalc_table1_overall():
    """表 1：TP=8，FP=2，FN=2 → P=0.8，R=0.8，F1=0.8。"""
    m = metrics_from_counts(8, 2, 2)
    assert _frac(m.precision) == Fraction(4, 5)
    assert _frac(m.recall) == Fraction(4, 5)
    assert _frac(m.f1) == Fraction(4, 5)


def test_handcalc_table2_asymmetric():
    """表 2：TP=3，FP=1，FN=2 → P=0.75，R=0.6，F1=2/3。"""
    m = metrics_from_counts(3, 1, 2)
    assert _frac(m.precision) == Fraction(3, 4)
    assert _frac(m.recall) == Fraction(3, 5)
    assert _frac(m.f1) == Fraction(2, 3)


def test_handcalc_table3_all_correct():
    """表 3：TP=5，FP=0，FN=0 → P=R=F1=1.0。"""
    m = metrics_from_counts(5, 0, 0)
    assert (m.precision, m.recall, m.f1) == (1.0, 1.0, 1.0)


def test_handcalc_table4_all_missing():
    """表 4：TP=0，FP=0，FN=4 → P=0.0，R=0.0，F1=0.0。"""
    m = metrics_from_counts(0, 0, 4)
    assert (m.precision, m.recall, m.f1) == (0.0, 0.0, 0.0)


def test_handcalc_table5_both_empty():
    """表 5：TP=0，FP=0，FN=0 → P=R=F1=1.0（空口径一致）。"""
    m = metrics_from_counts(0, 0, 0)
    assert (m.precision, m.recall, m.f1) == (1.0, 1.0, 1.0)


def test_handcalc_table6_list_field_metrics():
    """表 6：付款节点 2 项期望，1 项正确、1 项金额错 → P=R=F1=0.5。"""
    spec = {"name": "payment_nodes", "type": "list", "key": "seq",
            "item_fields": {"amount_fen": "money_fen", "due_date": "date"}}
    exp = {"payment_nodes": [
        {"seq": 1, "amount_fen": 10000, "due_date": "2026-02-01"},
        {"seq": 2, "amount_fen": 20000, "due_date": "2026-03-01"}]}
    act = {"payment_nodes": [
        {"seq": 1, "amount_fen": 10000, "due_date": "2026-02-01"},
        {"seq": 2, "amount_fen": 20001, "due_date": "2026-03-01"}]}
    r = score_fields(exp, act, [spec])
    fr = r.fields["payment_nodes"]
    assert (fr.metrics.tp, fr.metrics.fp, fr.metrics.fn) == (1, 1, 1)
    assert _frac(fr.metrics.precision) == Fraction(1, 2)
    assert _frac(fr.metrics.recall) == Fraction(1, 2)
    assert _frac(fr.metrics.f1) == Fraction(1, 2)
    assert _frac(r.overall.precision) == Fraction(1, 2)
    assert _frac(r.overall.f1) == Fraction(1, 2)


def test_overall_matches_table1_via_score_fields():
    """表 1 经 score_fields 全流程复算：8 对、1 错、1 缺、1 多。"""
    schema = [
        {"name": "f%d" % i, "type": "string"} for i in range(1, 11)
    ]
    # f11 建模“期望为空、实际多出”的字段（期望 dict 里无 f11）。
    schema.append({"name": "f11", "type": "string"})
    expected = {"f%d" % i: "值%d" % i for i in range(1, 11)}
    actual = {"f%d" % i: "值%d" % i for i in range(1, 9)}
    actual["f9"] = "错值"
    actual["f11"] = "多出值"
    r = score_fields(expected, actual, schema)
    assert (r.overall.tp, r.overall.fp, r.overall.fn) == (8, 2, 2)
    assert _frac(r.overall.precision) == Fraction(4, 5)
    assert _frac(r.overall.recall) == Fraction(4, 5)
    assert _frac(r.overall.f1) == Fraction(4, 5)
