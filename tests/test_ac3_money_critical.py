"""AC3：金额相差 1 分即判 wrong；critical 字段错误时用例不通过。"""

from field_scorer import score_fields

MONEY_CRITICAL = {"name": "contract_amount_fen", "type": "money_fen",
                  "critical": True}
USCC_CRITICAL = {"name": "uscc", "type": "uscc", "critical": True}
MONEY_PLAIN = {"name": "contract_amount_fen", "type": "money_fen"}


def test_money_off_by_one_fen_is_wrong():
    r = score_fields({"contract_amount_fen": 10000},
                     {"contract_amount_fen": 10001}, [MONEY_PLAIN])
    assert r.fields["contract_amount_fen"].status == "wrong"


def test_money_off_by_one_fen_critical_fails_case():
    r = score_fields({"contract_amount_fen": 10000},
                     {"contract_amount_fen": 9999}, [MONEY_CRITICAL])
    assert r.fields["contract_amount_fen"].status == "wrong"
    assert r.passed is False
    assert r.critical_failures == ["contract_amount_fen"]


def test_critical_uscc_error_fails_case():
    r = score_fields({"uscc": "91350100M000100Y43"},
                     {"uscc": "91350100M000100Y44"}, [USCC_CRITICAL])
    assert r.passed is False
    assert r.critical_failures == ["uscc"]


def test_non_critical_error_does_not_fail_case():
    r = score_fields({"contract_amount_fen": 10000},
                     {"contract_amount_fen": 10001}, [MONEY_PLAIN])
    assert r.passed is True


def test_critical_correct_passes_case():
    r = score_fields({"contract_amount_fen": 10000, "uscc": "91350100M000100Y43"},
                     {"contract_amount_fen": 10000, "uscc": "91350100m000100y43"},
                     [MONEY_CRITICAL, USCC_CRITICAL])
    assert r.passed is True
    assert r.critical_failures == []
