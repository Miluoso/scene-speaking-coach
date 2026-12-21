# 纠错决策评测报告（100 条人工标注集）

数据：`eval/correction_gold.json`，100 条（应纠 60 / 不纠 40；场景 casual 96 / formal 4）。
被测对象：`scripts/correction_gate.py`（correction.md「只纠影响理解或学习目标的错误」的规则参考实现）。
正类 = 应纠。报告由 `scripts/eval_correction.py` 生成，`--check` 校验与当前规则/数据一致。

## 指标

| 指标 | 数值 | 95% CI（Wilson） |
|---|---|---|
| precision | 100.0% | 93.6% – 100.0% |
| recall | 93.3% | 84.1% – 97.4% |
| F1 | 0.966 | — |
| accuracy | 96.0% | — |

混淆矩阵：TP 56 / FP 0 / FN 4 / TN 40。

## 平凡基线对照

| 策略 | precision | recall | F1 |
|---|---|---|---|
| 全部纠 | 60.0% | 100.0% | 0.750 |
| 全部不纠 | — | 0.0% | 0.000 |
| 规则决策层 | 100.0% | 93.3% | 0.966 |

## 分类别召回

| 类别 | 金标条数 | 规则命中 | 类别召回 | 类别判对（TP 中） |
|---|---|---|---|---|
| determiner | 8 | 7 | 87.5% | 7/7 |
| noun | 7 | 7 | 100.0% | 7/7 |
| preposition | 8 | 7 | 87.5% | 7/7 |
| word_order | 6 | 6 | 100.0% | 6/6 |
| verb_agreement | 7 | 7 | 100.0% | 7/7 |
| tense | 8 | 7 | 87.5% | 7/7 |
| collocation | 7 | 6 | 85.7% | 6/6 |
| register | 4 | 4 | 100.0% | 4/4 |
| transfer | 5 | 5 | 100.0% | 5/5 |

## 漏报（FN）

| ID | 句子 | 金标类别 |
|---|---|---|
| D08 | I always sit near window in the classroom. | determiner |
| P07 | I prefer tea than coffee. | preposition |
| T08 | When I arrive home, my mother was cooking. | tense |
| C07 | I am very boring in this class. | collocation |

## 误报（FP）

无。

## 类别不符（TP 中预测类别与金标不同）

无。

## 口径与局限

- 标注：单标注者（AI 按 `references/correction.md` 的三层错误与「不纠的情况」逐条标注），无第二标注者一致性数据（Cohen's kappa 待补）；金标与句子均为构造样本，不是真实用户转写。
- 被测：规则决策层是 correction.md 判断口径的可执行基线，不调用模型；规则词表决定其召回上限，FN 集中在未入词表的隐含错误（冠词特指、prefer A to B、过去时背景混用、-ed/-ing 形容词）。
- 用途：换用 LLM 判错时可直接在同一份金标上跑同一套评测脚本，得到可比的 precision / recall；本基线作为回归对照。
