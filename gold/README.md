# 纠错评测金标（100 条）

> 状态：**【方法记录】** 金标规范、抽样与标注者信息；指标见 `results/report.md`。

本目录是 `references/correction.md` 纠错判断的评测金标：把「只纠影响理解或学习目标的错误」落成二分类任务（该纠 / 不该纠）与 6 类错误标签，用于计算 precision / recall / F0.5 与标注一致性。

## 目录

| 文件 | 作用 |
|---|---|
| `candidates.json` | 候选池（125 条）：73 条正例候选（6 类）+ 52 条负例候选，附来源卡与注入说明 |
| `items.jsonl` | 冻结后的 100 条样本：`{"id","utterance"}`，编号 S001–S100 已打乱 |
| `items_for_annotation.jsonl` | 发给标注者的盲测文件（只含 `id` 与 `utterance`） |
| `sample_ids.json` | 冻结记录：种子、分层配额、`items_sha256` 与 100 个 ID（`build_sample.py --check` 校验） |
| `provenance.json` | 每条 ID 的构造来源（候选 ID、正负、错误类型、对应卡、注记），仅用于复核 |
| `annotations_A.jsonl` | 标注者 A：`{"id","should_correct","error_type"}` |
| `annotations_B.jsonl` | 标注者 B（独立上下文，只见 `items_for_annotation.jsonl` 与本节规范） |
| `adjudicated.jsonl` | 仲裁后的最终金标，含分歧标记与仲裁理由 |

## 样本来源与冻结

- 语料锚点：`references/activation_deck.json`（1220 张固定表达卡）与 `references/upgrade.md` / `rescue.md` 的自有语料。
- 抽样：`scripts/build_sample.py` 用固定种子 20261221 分层抽 10 条/类（6 类共 60）+ 负例 40，打乱后编号 S001–S100 并冻结；`--check` 防止漂移。
- 局限：本 Skill 不落盘用户对话日志，句子按 IELTS 口语语体构造，`card` 字段记录对应固定表达卡；负例是卡句正确用法与口语可接受变体，正例是在对照句上注入单一典型错误。该集只代表本集，不外推为真实用户分布。

## 标注规范

- **标注单位**：一条用户 utterance，不按词拆；一条里有多个错误时按「是否该纠」判一次，错误类型取主要错误。
- **判定轴**：是否影响理解 / 是否中式表达（搭配、语序、介词等母语迁移）/ 是否影响学习目标。不是「是否合乎教科书语法」。
- **允许多答案**：只判「该不该纠 + 属于哪类」，不要求唯一改法。

| 标签 | 含义 | 例子 | 是否纠 |
|---|---|---|---|
| `ArtOrDet` | 冠词 / 限定词 | `In long run...` | 缺冠词且影响准确度 → 纠 |
| `Nn_SVA` | 名词数 / 主谓一致 | `He make progress...` | 明显语法错误 → 纠 |
| `Prep` | 介词 | `It depends of the weather.` | 中式高频 → 纠 |
| `Wci` | 搭配 / 习语 | `learn knowledge` | 中式表达 → 纠 |
| `Wform` | 词形 / 用词 / 语序 / 时态 | `I very like it.` | 中式表达或语法错误 → 纠 |
| `R` | 语义 / 逻辑不通 | `I borrowed him my bike.` | 影响理解 → 必须纠 |

**不纠的情况**：口语填充与停顿、重复与自我修正、可接受的口语省略、美式/英式用词差异、俚语与网络新用法、口语中可接受的 `less + 复数` 或尾置介词。

## 标注者与日期

| 标注者 | 身份 | 可见信息 | 日期 |
|---|---|---|---|
| A | 主会话 AI（样本构建者） | 全部构造信息（正负与注入类型） | 2026-12-21 |
| B | 独立上下文 AI 标注员 | 仅 `items_for_annotation.jsonl` 与本节规范 | 2026-12-21 |

限制：两位标注者均为 AI，没有真人标注者参与；一致性数字反映「独立读者能否按规范复现 A 的标签」，不等同于人工标注者间信度。

## 仲裁

对 A、B 不一致的条目逐条复核：按本节判定轴（是否影响理解 / 是否中式表达）给出最终标签，理由写入 `adjudicated.jsonl` 的 `adjudication_reason` 字段（一致条目为 `null`）。
