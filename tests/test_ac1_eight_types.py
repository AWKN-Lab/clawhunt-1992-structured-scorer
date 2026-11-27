"""8 种字段类型的正例与反例（AC1：各有正例与反例测试且全部通过）。"""

from field_scorer import score_fields

STRING = {"name": "company_name", "type": "string"}
DATE = {"name": "contact_date", "type": "date"}
MONEY = {"name": "contract_amount_fen", "type": "money_fen"}
RATE = {"name": "discount_rate_bp", "type": "rate_bp"}
USCC = {"name": "uscc", "type": "uscc"}
ENUM = {"name": "status", "type": "enum",
        "mapping": {"待审核": "pending", "已通过": "approved"}}
LIST = {"name": "payment_nodes", "type": "list", "key": "seq",
        "item_fields": {"amount_fen": "money_fen", "due_date": "date"}}
SUMMARY = {"name": "summary", "type": "summary",
           "points": ["签约主体确认", "付款节点两期"]}


def test_string_positive():
    r = score_fields({"company_name": "Example Tech"},
                     {"company_name": "  ＥＸＡＭＰＬＥ　ｔｅｃｈ "}, [STRING])
    assert r.fields["company_name"].status == "correct"


def test_string_negative():
    r = score_fields({"company_name": "示例科技有限公司"},
                     {"company_name": "示例商贸有限公司"}, [STRING])
    assert r.fields["company_name"].status == "wrong"


def test_date_positive():
    r = score_fields({"contact_date": "2026-01-05"},
                     {"contact_date": "2026年1月5日"}, [DATE])
    assert r.fields["contact_date"].status == "correct"


def test_date_negative():
    r = score_fields({"contact_date": "2026-01-05"},
                     {"contact_date": "2026-13-01"}, [DATE])
    assert r.fields["contact_date"].status == "wrong"


def test_money_positive():
    r = score_fields({"contract_amount_fen": 10000},
                     {"contract_amount_fen": 10000}, [MONEY])
    assert r.fields["contract_amount_fen"].status == "correct"


def test_money_negative_one_fen():
    r = score_fields({"contract_amount_fen": 10000},
                     {"contract_amount_fen": 10001}, [MONEY])
    assert r.fields["contract_amount_fen"].status == "wrong"


def test_rate_positive():
    r = score_fields({"discount_rate_bp": 250},
                     {"discount_rate_bp": 250}, [RATE])
    assert r.fields["discount_rate_bp"].status == "correct"


def test_rate_negative_one_bp():
    r = score_fields({"discount_rate_bp": 250},
                     {"discount_rate_bp": 251}, [RATE])
    assert r.fields["discount_rate_bp"].status == "wrong"


def test_uscc_positive():
    r = score_fields({"uscc": "91350100M000100Y43"},
                     {"uscc": "91350100m000100y43"}, [USCC])
    assert r.fields["uscc"].status == "correct"


def test_uscc_negative():
    r = score_fields({"uscc": "91350100M000100Y43"},
                     {"uscc": "91350100M000100Y44"}, [USCC])
    assert r.fields["uscc"].status == "wrong"


def test_enum_positive():
    r = score_fields({"status": "待审核"}, {"status": "pending"}, [ENUM])
    assert r.fields["status"].status == "correct"


def test_enum_negative():
    r = score_fields({"status": "待审核"}, {"status": "approved"}, [ENUM])
    assert r.fields["status"].status == "wrong"


def test_list_positive():
    exp = {"payment_nodes": [{"seq": 1, "amount_fen": 10000, "due_date": "2026-02-01"}]}
    act = {"payment_nodes": [{"seq": 1, "amount_fen": 10000, "due_date": "2026/2/1"}]}
    r = score_fields(exp, act, [LIST])
    assert r.fields["payment_nodes"].status == "correct"


def test_list_negative():
    exp = {"payment_nodes": [{"seq": 1, "amount_fen": 10000, "due_date": "2026-02-01"}]}
    act = {"payment_nodes": [{"seq": 1, "amount_fen": 10001, "due_date": "2026-02-01"}]}
    r = score_fields(exp, act, [LIST])
    assert r.fields["payment_nodes"].status == "wrong"


def test_summary_positive():
    r = score_fields(
        {"summary": {"points": ["签约主体确认", "付款节点两期"]}},
        {"summary": "签约主体确认完成，付款节点两期已排定。"}, [SUMMARY])
    assert r.fields["summary"].status == "correct"


def test_summary_negative():
    r = score_fields(
        {"summary": {"points": ["签约主体确认", "付款节点两期"]}},
        {"summary": "今天天气晴朗。"}, [SUMMARY])
    assert r.fields["summary"].status == "wrong"
