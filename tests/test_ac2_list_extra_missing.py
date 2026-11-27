"""AC2：付款节点列表多 1 项、少 1 项时分别计入 extra 与 missing。"""

from field_scorer import score_fields

LIST = {"name": "payment_nodes", "type": "list", "key": "seq",
        "item_fields": {"amount_fen": "money_fen", "due_date": "date"}}

TWO_NODES = [
    {"seq": 1, "amount_fen": 10000, "due_date": "2026-02-01"},
    {"seq": 2, "amount_fen": 20000, "due_date": "2026-03-01"},
]


def test_list_one_extra_item():
    act = TWO_NODES + [{"seq": 3, "amount_fen": 30000, "due_date": "2026-04-01"}]
    r = score_fields({"payment_nodes": TWO_NODES}, {"payment_nodes": act}, [LIST])
    fr = r.fields["payment_nodes"]
    assert fr.status == "extra"
    assert (fr.metrics.tp, fr.metrics.fp, fr.metrics.fn) == (2, 1, 0)


def test_list_one_missing_item():
    act = TWO_NODES[:1]
    r = score_fields({"payment_nodes": TWO_NODES}, {"payment_nodes": act}, [LIST])
    fr = r.fields["payment_nodes"]
    assert fr.status == "missing"
    assert (fr.metrics.tp, fr.metrics.fp, fr.metrics.fn) == (1, 0, 1)


def test_list_extra_and_missing_together():
    act = [TWO_NODES[0],
           {"seq": 3, "amount_fen": 30000, "due_date": "2026-04-01"}]
    r = score_fields({"payment_nodes": TWO_NODES}, {"payment_nodes": act}, [LIST])
    fr = r.fields["payment_nodes"]
    assert fr.status == "wrong"
    assert (fr.metrics.tp, fr.metrics.fp, fr.metrics.fn) == (1, 1, 1)


def test_list_align_by_primary_key_not_position():
    """按 seq 对齐：实际调换顺序仍判 correct，不按位置错配。"""
    act = [TWO_NODES[1], TWO_NODES[0]]
    r = score_fields({"payment_nodes": TWO_NODES}, {"payment_nodes": act}, [LIST])
    assert r.fields["payment_nodes"].status == "correct"
