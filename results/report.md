# 纠错判断评测报告

> 状态：**【当前有效】** 主结论；限定于本集 100 条构造样本，见「口径与局限」。

## 设置

- 任务：二分类「这条口语表达该不该纠」+ 6 类错误标签（ArtOrDet, Nn_SVA, Prep, Wci, Wform, R）。
- 样本：100 条冻结样本（该纠 60 / 不该纠 40），种子 20261221，见 `gold/sample_ids.json`。
- 标注：A = 主会话 AI（样本构建者，2026-12-21）；B = 独立上下文 AI 标注员（2026-12-21，只见盲测句与规范）。无真人标注者。
- 被测：`scripts/correction_gate.py`（规则参考基线，不调用模型）。

## 标注一致性（Cohen's κ）

- 二分类一致率 100.0%：both=该纠 60 / both=不纠 40 / A 仅该纠 0 / B 仅该纠 0。
- **κ = 1.000**（95% CI 1.000–1.000），几乎完全一致（Landis & Koch）。
- 解读（按 Landis & Koch 阈值表）：κ 落在 0.81–1.00 的「几乎完全一致」区间，需警惕样本太简单——本集为构造样本、两位标注者均为 AI 标注员，未覆盖真实对话中的歧义与边界表达；bootstrap 在本集上退化为退化区间 [1.000, 1.000]。κ 只作追查分歧的线索，不作通过/不通过闸门。

| 类别 | A 判该纠条数 | B 也判该纠 | 判定一致率 | 类别吻合（B 同类别） |
|---|---|---|---|---|
| ArtOrDet | 10 | 10 | 100.0% | 10/10 |
| Nn_SVA | 10 | 10 | 100.0% | 10/10 |
| Prep | 10 | 10 | 100.0% | 10/10 |
| Wci | 10 | 10 | 100.0% | 10/10 |
| Wform | 10 | 10 | 100.0% | 10/10 |
| R | 10 | 10 | 100.0% | 8/10 |

A/B 二分类分歧 0 条；类别分歧 2 条：S004（A=R / B=Wform → 仲裁 R）；S038（A=R / B=Wform → 仲裁 R）。全部仲裁记录见 `gold/adjudicated.jsonl`。

## 主指标（仲裁金标 vs 规则决策层）

| 指标 | 点估计 | 95% CI（1000 次 bootstrap） |
|---|---|---|
| precision | 100.0% | [100.0%, 100.0%] |
| recall | 86.7% | [76.8%, 94.5%] |
| F0.5（precision 权重 2×） | 0.970 | [0.943, 0.989] |
| accuracy | 92.0% | [86.0%, 97.0%] |

混淆矩阵：TP 52 / FP 0 / FN 8 / TN 40（见 `results/confusion_matrix.svg`）。

平凡基线：全部纠 precision 60.0% / recall 100.0% / F0.5 0.652；全部不纠 recall 0.0% / F0.5 0.000。

## 分类别召回

| 类别 | 金标条数 | 规则命中 | 召回 | 类别判对（命中中） |
|---|---|---|---|---|
| ArtOrDet | 10 | 10 | 100.0% | 10/10 |
| Nn_SVA | 10 | 10 | 100.0% | 10/10 |
| Prep | 10 | 10 | 100.0% | 10/10 |
| Wci | 10 | 10 | 100.0% | 10/10 |
| Wform | 10 | 10 | 100.0% | 10/10 |
| R | 10 | 2 | 20.0% | 2/2 |

## 漏报（FN）

| ID | 句子 | 金标类别 |
|---|---|---|
| S038 | Please remember me to bring the book. | R |
| S039 | She is very generous, but she never shares anything with others. | R |
| S044 | I am the only child, but I have a sister. | R |
| S045 | I like winter because it is very hot. | R |
| S055 | I didn't eat breakfast, so I am very full now. | R |
| S056 | The bag is cheap, so I can't afford it. | R |
| S062 | My mother's sister is my uncle. | R |
| S072 | I ran out of money, so I bought a new car. | R |

## 误报（FP）

无。

## 口径与局限

- 小样本：100 条，结论仅限此集；95% CI 由 1000 次 bootstrap 得到，换样本会变。
- 构造样本：本 Skill 不落盘用户对话日志，样本以自有卡库（1220 张固定表达卡）为锚点按 IELTS 口语语体构造；负例为卡句正确用法与口语可接受变体，正例为注入单一典型错误。
- 双标注者均为 AI（A=构建者，B=独立上下文），一致性反映规范可复现性，不等同于真人标注者间信度；κ=1.000 与 precision=100.0% 说明本集偏易，不代表真实对话上的表现。
- 被测对象是规则参考基线，不是宿主模型输出；规则与样本出自同一作者，数字对规则集偏乐观；模型需在同一冻结金标上跑 `evaluate_corrector.py`（替换 `correction_gate.judge`）才有可比数字。
- 规则基线在 R（语义／逻辑不通）类召回 20.0%（2/10）：逻辑矛盾与语义指向错误靠词表规则覆盖不了，这是本集最有信息量的差距。
- 只评测「该不该纠 + 错误类型」，不评测改写句子的质量。

## 复现

```bash
python3 scripts/build_sample.py --check
python3 scripts/score_agreement.py --check
python3 scripts/evaluate_corrector.py --check
python3 scripts/make_report.py --check
```
