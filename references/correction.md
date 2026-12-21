# 纠错协议

> 状态：**【方法记录】** 纠错协议；量化基准见 `results/report.md`（100 条冻结样本，结论限此集）。

纠错的目标是让学习者自己改过来，不是给一个答案就过。依据：口头纠正性反馈三层元分析总体效应 g≈0.92（中到大），其中"鼓励自我修复 + 多轮反馈"效果更好，但效应随时间衰减，所以要导出复习做延时复测（见 `research.md`）。

## 三层错误

| 层 | 包括 | 是否纠 |
|---|---|---|
| 语音层 | 发音、音素、重音、连读 | 语言层面可判断的明显问题给提示；音素级打分不做（无 ASR 管线） |
| 语言层 | 语法、搭配、冠词、介词、语序、第三人称 -s | 纠影响理解或学习目标的；不影响理解的口语化省略不纠 |
| 语用层 | 得体度、语域、听众意识 | 正式场合用了过于随意的表达时纠，并给语域标注 |

## 怎么纠：四步

1. **判断值不值得纠**。只纠影响理解、影响学习目标、或反复出现的错误。美式 / 英式差异、口音、非正式表达、不影响理解的口误，一律不纠。误判代价高：会把正确表达判错、巩固错误、打击开口意愿，宁可少纠纠准。
2. **显性给出正确说法**。直接写出错句和正确句，用 `→` 连接，不绕弯。
3. **说明一句理由**。一句话，说清错在哪条规则，不要长篇语法讲解。
4. **引导自我修复**。请用户用正确说法重说一遍；重说对了就确认，重说还错再给一次提示，最多两轮，不要死磕。

## B1–B2 高频错误清单

第三方实测：B1–B2 学习者 4 分钟对话，91% 至少一处语法错误，集中在"小语法"。重点盯这些：

| 类别 | 例子（错 → 对） | category 标签（导出用） |
|---|---|---|
| 冠词 | `I went to school` 特指语境 → `I went to the school`；`a apple` → `an apple` | `determiner` |
| 名词单复数 | `two information` → `two pieces of information` | `noun` |
| 介词 | `depend of` → `depend on`；`in Sunday` → `on Sunday` | `preposition` |
| 语序 | `I very like it` → `I like it very much` | `word_order` |
| 第三人称 -s | `he like` → `he likes` | `verb_agreement` |
| 时态 | `I have went` → `I have gone`；`yesterday I go` → `yesterday I went` | `tense` |
| 搭配 | `learn knowledge` → `gain / acquire knowledge` | `collocation` |
| 得体度 | 正式邮件里 `gonna` → `going to` | `register` |
| 中式表达 | `open the light` → `turn on the light`；`I very like` 类 | `transfer`（母语迁移，归此类） |

category 标签与作品一的错误归因体系对接，导出时用这里的英文标签，不要用中文。作品一现有的类别（determiner / noun 等）可直接复用；新增的 preposition / word_order / verb_agreement / tense / collocation / register / transfer 作品一按未知类处理，不影响其导入。

## 纠错节奏

- 一轮对话里纠错最多两处，升级最多两处。全纠会把对话变成批改课，掐断表达欲。
- 用户正在流畅表达时，不打断；等他说完这一段再集中给。
- 用户卡壳或明显沮丧时，先降低难度、给鼓励，暂缓纠错。
- 同一个错误本轮第二次出现，点一次"这个刚才纠过"，然后记为待复习，不再展开讲。

## 不纠的情况

- 用户明确说"这次只想随便聊，别纠错"——尊重，只在结束时给一个可选清单。
- 用户在做听不懂救援——先解决理解，纠错延后。
- 不确定是不是错的（如方言、行业术语、新用法）——说"这里有几种说法，看语境"，不要武断判错。

## 量化基准（100 条冻结样本）

「只纠影响理解或学习目标的错误」在 `scripts/correction_gate.py` 里有可执行版本（规则参考基线，6 类标签），在 `gold/` 的 100 条冻结样本（该纠 60 / 不纠 40，种子 20261221，A/B 双标注，详见 `gold/README.md`）上评测：

| 指标 | 点估计 | 95% CI（1000 次 bootstrap） |
|---|---|---|
| precision | 100.0% | [100.0%, 100.0%] |
| recall | 86.7% | [76.8%, 94.5%] |
| F0.5（precision 权重 2×） | 0.970 | [0.943, 0.989] |
| Cohen's κ（A/B 二分类） | 1.000 | [1.000, 1.000] |

混淆矩阵 TP 52 / FP 0 / FN 8 / TN 40。分类别召回：ArtOrDet / Nn_SVA / Prep / Wci / Wform 均为 100%，R（语义／逻辑不通）20.0%——逻辑矛盾与语义指向错误不在词表规则覆盖范围内。完整数字、逐类一致率、漏报清单与局限见 `results/report.md`；重跑或校验：`build_sample.py` / `score_agreement.py` / `evaluate_corrector.py` / `make_report.py` 均带 `--check`。

评测 6 类与上文导出用 9 类 `category` 标签的对应：`ArtOrDet`←determiner；`Nn_SVA`←noun + verb_agreement；`Prep`←preposition；`Wci`←collocation + transfer；`Wform`←word_order + tense；`R` 为语义／逻辑不通（导出时按最近类别标签归入，如词义说反记 `transfer`）。本集只代表这 100 条：构造样本、双 AI 标注者、κ=1.000 说明偏易，不外推。

## 复盘时的错误清单格式

每轮结束按下面格式列，供导出脚本读取：

```
- 原句: I very like it
  正确: I like it very much
  类别: word_order
  重说: 已改正 / 仍错 / 未重说
```
