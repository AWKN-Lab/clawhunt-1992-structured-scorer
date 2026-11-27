"""suite.yaml 读取：critical 标记、enum 映射、list 子字段。"""

from pathlib import Path

import pytest

from field_scorer import load_suite, parse_suite_text, score_fields

ROOT = Path(__file__).resolve().parents[1]


def test_load_shipped_suite_yaml():
    schema = load_suite(ROOT / "suite.yaml")
    assert len(schema) == 8
    assert [s["type"] for s in schema] == [
        "string", "date", "money_fen", "rate_bp",
        "uscc", "enum", "list", "summary"]
    critical = {s["name"] for s in schema if s.get("critical")}
    assert critical == {"contract_amount_fen", "uscc"}
    status = next(s for s in schema if s["name"] == "status")
    assert status["mapping"] == {"待审核": "pending", "已通过": "approved",
                                 "已驳回": "rejected"}
    nodes = next(s for s in schema if s["name"] == "payment_nodes")
    assert nodes["key"] == "seq"
    assert nodes["item_fields"] == {"amount_fen": "money_fen",
                                    "due_date": "date"}


def test_suite_yaml_drives_scoring_end_to_end():
    schema = load_suite(ROOT / "suite.yaml")
    expected = {
        "company_name": "示例科技有限公司",
        "contact_date": "2026-01-05",
        "contract_amount_fen": 123456,
        "discount_rate_bp": 250,
        "uscc": "91350100M000100Y43",
        "status": "待审核",
        "payment_nodes": [
            {"seq": 1, "amount_fen": 10000, "due_date": "2026-02-01"},
            {"seq": 2, "amount_fen": 20000, "due_date": "2026-03-01"}],
        "summary": {"points": ["签约主体确认", "付款节点两期"]},
    }
    actual = {
        "company_name": "  示例科技有限公司 ",
        "contact_date": "2026/1/5",
        "contract_amount_fen": 123456,
        "discount_rate_bp": 250,
        "uscc": "91350100m000100y43",
        "status": "pending",
        "payment_nodes": [
            {"seq": 1, "amount_fen": 10000, "due_date": "2026-02-01"},
            {"seq": 2, "amount_fen": 20000, "due_date": "2026-03-01"}],
        "summary": "签约主体确认完成，付款节点两期已排定。",
    }
    r = score_fields(expected, actual, schema)
    assert r.passed is True
    assert all(fr.status == "correct" for fr in r.fields.values())
    assert r.overall.f1 == 1.0


def test_suite_yaml_unsupported_line_raises():
    with pytest.raises(ValueError):
        parse_suite_text("fields:\n  - name: a\n    type: string\n    extra:\n      - x\n")
