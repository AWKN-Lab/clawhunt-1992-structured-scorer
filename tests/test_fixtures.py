"""36 个虚构单元测试夹具（tests/fixtures/fixtures.json）逐条跑通。

夹具只含虚构测试数据，不含真实个人信息或企业信息。
每个夹具断言：每字段状态、整体 TP/FP/FN、用例是否通过。
"""

import json
from pathlib import Path

import pytest

from field_scorer import score_fields

FIXTURES = json.loads(
    (Path(__file__).resolve().parent / "fixtures" / "fixtures.json")
    .read_text(encoding="utf-8")
)


@pytest.mark.parametrize("case", FIXTURES, ids=[c["id"] for c in FIXTURES])
def test_fixture(case):
    result = score_fields(case["expected"], case["actual"], case["schema"])
    want = case["want"]
    for name, status in want["status"].items():
        assert result.fields[name].status == status, case["id"]
    assert (result.overall.tp, result.overall.fp, result.overall.fn) == (
        want["tp"], want["fp"], want["fn"]), case["id"]
    assert result.passed is want["passed"], case["id"]


def test_fixture_count_at_least_30():
    assert len(FIXTURES) >= 30
