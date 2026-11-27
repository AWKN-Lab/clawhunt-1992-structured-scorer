# 手算表：precision、recall、F1（ClawHunt #1992，S5-EVAL-005）

口径（与 scorer.py 一致）：TP = correct 的计分单元数；wrong 的单元
同时计 FP 1 与 FN 1；missing 计 FN 1；extra 计 FP 1。
precision = TP / (TP + FP)，recall = TP / (TP + FN)，
F1 = 2PR / (P + R)。分母为 0 时：分子侧也为 0 则取 1.0，否则取 0.0；
P + R 为 0 时 F1 取 0.0。分数用 Fraction 精确算。

## 表 1：整体指标（10 个期望单元）

期望 10 项，实际：8 项 correct，1 项 wrong，1 项 missing，另多出 1 项 extra。

- TP = 8
- FP = 1（wrong）+ 1（extra）= 2
- FN = 1（wrong）+ 1（missing）= 2
- precision = 8 / (8 + 2) = 0.8
- recall = 8 / (8 + 2) = 0.8
- F1 = 2 × 0.8 × 0.8 / (0.8 + 0.8) = 0.8

## 表 2：非对称情形（TP=3，FP=1，FN=2）

- precision = 3 / (3 + 1) = 0.75
- recall = 3 / (3 + 2) = 0.6
- F1 = 2 × 0.75 × 0.6 / (0.75 + 0.6) = 0.9 / 1.35 = 2/3 ≈ 0.6666667

## 表 3：全部正确（TP=5，FP=0，FN=0）

- precision = 1.0，recall = 1.0，F1 = 1.0

## 表 4：全部缺失（TP=0，FP=0，FN=4）

- precision = 0.0（TP + FP = 0 且 TP + FN ≠ 0）
- recall = 0 / (0 + 4) = 0.0
- F1 = 0.0（P + R = 0）

## 表 5：双方均为空（TP=0，FP=0，FN=0）

- precision = 1.0，recall = 1.0，F1 = 1.0（无物可比，空口径一致）

## 表 6：分字段指标（付款节点列表，2 项期望）

期望 2 项：seq 1 正确，seq 2 金额错；实际无多出、无缺失。

- TP = 1，FP = 1（wrong 项），FN = 1（wrong 项）
- precision = 1 / 2 = 0.5，recall = 1 / 2 = 0.5，F1 = 0.5

以上六表全部由 tests/test_metrics_handcalc.py 逐项断言，
分数比较用 Fraction 精确值，不用浮点近似。
