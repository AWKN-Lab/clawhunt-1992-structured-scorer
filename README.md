# clawhunt-1992-structured-scorer

ClawHunt #1992（S5-EVAL-005）最小可验证样品：会员空间平台 · 结构化输出评分器——字段级归一化比对与 F1。

实现 `score_fields(expected, actual, field_schema) -> FieldScore`，按字段类型归一化后比对：string（去空白、全半角统一、英文大小写）；date（多种写法统一为 ISO）；money_fen 与 rate_bp（整数严格相等，不设容差）；uscc（转大写后严格相等）；enum（按映射表）；list（按 seq 或主键对齐后逐项比对，多出记 extra、缺失记 missing）；summary（转交 EVAL-004 的要点评分）。输出每个字段的 correct / wrong / missing / extra，以及整体与分字段的 precision、recall、F1。支持在 suite.yaml 中把字段标记为 critical，critical 字段出错则用例不通过。比对全部由程序完成，不用模型判断金额。

## 一键复跑

```bash
bash setup.sh
```

通过时打印 `SELFTEST: PASS`（pytest + 变异自证 + MANIFEST 校验）。

## 运行环境

Python 3.11+，只用标准库；测试用 pytest（setup.sh 在 `.venv` 里安装）。

## 用法

```python
from field_scorer import load_suite, score_fields

schema = load_suite("suite.yaml")
result = score_fields(expected, actual, schema)
print(result.overall.precision, result.overall.recall, result.overall.f1)
print(result.passed, result.critical_failures)
for name, fr in result.fields.items():
    print(name, fr.type, fr.status, fr.metrics)
```

`field_schema` 是字段规格列表，每项含 `name`、`type`，可选 `critical`、
`mapping`（enum）、`key` 与 `item_fields`（list）、`points`（summary）。
完整示例见 `suite.yaml`。

## 计分口径

- TP = correct 的计分单元数；wrong 的单元同时计 FP 1 与 FN 1；
  missing 计 FN 1；extra 计 FP 1。
- precision = TP / (TP + FP)，recall = TP / (TP + FN)，
  F1 = 2PR / (P + R)。分母为 0 时：分子侧也为 0 则取 1.0，否则取 0.0；
  P + R 为 0 时 F1 取 0.0。分数用 `Fraction` 精确算，再转 float。
- 整体指标在全部字段的计分单元上汇总；同时输出分字段指标。
- list 字段按 `key`（默认 `seq`）对齐：对齐项逐子字段比对，全对判
  该项 correct，否则该项计 FP 1 + FN 1；多出项计 FP，缺失项计 FN。
- summary 默认用程序化要点包含检查（要点清单逐条在摘要文本里找，
  不调模型）；生产接线时把 EVAL-004 的评分器以 `summary_scorer`
  注入 `score_fields`，签名 `(expected_points, actual) -> (命中数, 总数)`。
- schema 之外的实际字段不参与本单比对（不编 extra 口径）。

## 归一化口径

- string：去首尾空白、全角转半角、英文小写、内部空白折叠为单个空格。
- date：接受 YYYY-MM-DD、YYYY/M/D、YYYY.M.D、YYYYMMDD、YYYY年M月D日
  及带时分秒的写法，统一输出 YYYY-MM-DD；无法解析判 wrong。
- money_fen / rate_bp：只接受 int（bool 除外）；float、字符串一律判 wrong。
- uscc：去全部空白、转大写后严格相等。
- enum：先按 string 口径归一化，再查映射表；查不到用归一化原值本身。

## 文件结构

- `src/field_scorer/normalize.py`：字段类型归一化函数
- `src/field_scorer/scorer.py`：`score_fields` 与计分口径
- `src/field_scorer/suite.py`：suite.yaml 读取（只解析本样品用到的 YAML 子集）
- `suite.yaml`：8 字段示例，contract_amount_fen 与 uscc 标记 critical
- `tests/`：AC1–AC4 专项测试 + 36 个虚构夹具 + 手算表
- `tests/fixtures/fixtures.json`：36 个单元测试夹具（全部虚构数据）
- `tests/fixtures/handcalc.md`：precision、recall、F1 手算表（6 表）
- `scripts/mutation_check.py`：三相变异自证
- `scripts/make_manifest.py`：生成 MANIFEST.sha256
- `setup.sh`：一键复跑

## 测试结果（实测）

- pytest：77 passed（见 evidence/pytest-20261127.log）
- 变异自证：MUTATION CHECK: PASS（见 evidence/mutation-20261127.log）
- MANIFEST：全部文件 sha256sum -c 全 OK（见 README 末尾说明）
- 一键复跑：SELFTEST: PASS（见 evidence/selftest-setup-sh-20261127.log）
- 全新克隆验证：HEAD 2da072bc03a09699b8a6bfd72b4193d6c7236003 上 bash setup.sh 实测 SELFTEST: PASS

## 验收标准逐条对照

1. 8 种字段类型各有正例与反例测试且全部通过——`tests/test_ac1_eight_types.py`，8 种 × 正例 + 反例 = 16 项，全过；另有 36 个夹具覆盖全部 8 种类型。
2. 付款节点列表多 1 项、少 1 项时分别计入 extra 与 missing（测试断言）——`tests/test_ac2_list_extra_missing.py`，多 1 项判 extra（TP=2，FP=1，FN=0），少 1 项判 missing（TP=1，FP=0，FN=1）。
3. 金额相差 1 分即判 wrong；critical 字段错误时用例不通过——`tests/test_ac3_money_critical.py`，1 分差判 wrong；critical 金额 / 信用代码出错时 `passed` 为 False。
4. precision、recall、F1 计算结果与手算表一致（测试通过）——`tests/test_ac4_metrics_handcalc.py`，6 张手算表逐项用 Fraction 精确断言。

## 范围限制

- 样品只覆盖本单范围（评分器代码、字段类型归一化函数、30 个以上单元测试夹具、pytest 测试、README），不含 EVAL-004 要点评分器的真实实现（summary 默认程序化包含检查，生产接线须注入 EVAL-004 评分器）、不含真实业务数据接入、不含平台集成。
- suite.yaml 解析器只支持本样品用到的 YAML 子集（见 `src/field_scorer/suite.py`），不在子集内的写法直接报错，不静默猜。
- 只用虚构测试数据，交付物不出现客户名称与任何真实个人信息。

## MANIFEST 说明

`MANIFEST.sha256` 含全部入仓文件（不含 MANIFEST 自身与自测输出日志
`evidence/selftest-setup-sh-20261127.log`，后者是自测的输出文件，
写入即改变自身哈希，无法列入清单自证；日志仍在仓内）。
