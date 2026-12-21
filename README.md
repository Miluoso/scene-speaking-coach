# 场景化英语口语陪练 Skill

标准 Agent Skill：把文件夹装进支持 `SKILL.md` 的客户端，AI 按场景开场、在对话内纠错、给地道表达替换、听不懂时降级救援，并把笔记里的固定表达与 Word Atlas 话题搭配在对话中逼出来用；需要练雅思 Part 3 时另有抽题 + 观点角度的一条路径。与「雅思遗忘体检」相互独立，仅以一份 CSV 数据格式对接。

## 做什么

通用 AI 能陪聊，但开场无锚点、说错不纠或只纠文字、给不出更地道的说法；付费口语 App 体系完整，年费数百至上千元（二手参考，未做一手比价，依据见 `references/research.md`）。本 Skill 覆盖中间这一段：

- **场景开局**：开场发布场景名与领域、双方角色、一句 Can-Do 目标、3 个关键语块，不以"今天想聊什么"开场。
- **固定表达主动激活**（核心机制）：卡库 6694 张，其中 5565 张带场景标签（83.1%），对话走到卡的触发时机时主动铺情境，用户先提取、说不出再逐级提示，同一表达跨两个话题都用对才算激活。
- **Part 3 观点陪练**：从 1351 题的题库抽抽象讨论题，用原创角度框架给论证方向，再用命中话题的搭配落到英文表达。
- **对话内纠错**：给正确说法 + 一句理由 + 引导重说，只纠影响理解的错误。
- **表达升级**：给地道语块替换 + 语域标注（正式 / 中性 / 随意）+ 例句。
- **听不懂救援**：降速、换说法、给中文提示，并教 `Could you rephrase that?` 一类自救话术。
- **复习闭环**：错误清单与激活进度导出为「雅思遗忘体检」可导入的 CSV，由 FSRS-5 排期复习；作品一后端在线时可用 `scripts/push_reviewlog.py` 一键把 CSV 转成 Event 写入证据总线（`POST /api/emit`）。导出与导入都由用户手动触发，两个作品之间没有自动同步。

首发五场景：雅思 Part 1 快问快答、Part 2 人物卡、Part 2 抽象物品卡、Part 3 思辨、生活应急（旅行 / 职场 / 服务）。

## 卡库构成

两份源卡库合并成一份全量卡库（`activation_deck_full.json`），检索脚本与纯文本宿主都读同一份：

| 来源 | 张数 | 场景标签 | 说明 |
|---|---|---|---|
| 作品一三本笔记（`activation_deck.json`） | 1220 | 91（7.5%） | 英语重点短语 149 / 六级真题核心词组 798 / 雅思真题拓展词组 273，其余落 general 桶 |
| Word Atlas 搭配（`activation_deck_atlas.json`） | 5474 | 5474（100%） | CC BY 4.0，CEFR B1–C2 且带搭配的词条；按 19 个话题归入 4 个场景（travel / interview / daily / cambridge_part3），另按外观、材质、气味、性格关键词挑出 136 张归入 describe |
| 合计（`activation_deck_full.json`） | 6694 | 5565（83.1%） | 按 en 去重，两份卡库零重复 |

合并后按场景的卡量与来源：

| 场景 | 卡数 | 主要来源 | 可用性 |
|---|---|---|---|
| cambridge_part3 | 2970 | Word Atlas 2927 + 笔记 43 | 充足 |
| daily | 1796 | Word Atlas 1781 + 笔记 15 | 充足 |
| interview | 364 | Word Atlas 353 + 笔记 11 | 够用 |
| travel | 292 | Word Atlas 277 + 笔记 15 | 够用 |
| describe | 143 | Word Atlas 136 + 笔记 7 | 偏薄：Word Atlas 没有"人物/物品描述"分类，按外观、材质、气味、性格关键词挑出 136 张搭配补入；请求张数超过本桶卡量时由 general 兜底 |
| general | 1129 | 全部来自笔记 | 无场景标签的通用表达，各场景兜底 |

场景标签覆盖率 83.1% 是"打标率"，不等于每个场景都均衡：`describe` 与 `travel` 的实际可用卡量明显少于 `cambridge_part3`，上表按场景列出真实数字。

## 主动激活怎么落地

作品一三本笔记只有英文 + 中文释义，没有语境，认得但开不了口；把被动词汇变主动需要提取练习 + 语境化（`references/research.md`）。实现路径：

1. `scripts/build_activation_deck.py` 把作品一 v9 源文件里的三本笔记编译成带触发时机的卡库；
2. `scripts/merge_atlas.py` 把 Word Atlas 的话题分类与搭配编译成带场景标签的卡库，并按语义关键词补 `describe` 桶；
3. `scripts/build_full_deck.py` 合并两份卡库，供不能执行脚本的宿主直接读（卡量与脚本路径一致，不再出现"回退路径只有十几张"的断层）；
4. `scripts/retrieve_cards.py` 按场景 / 来源 / atlas 话题取卡，每张卡带 `hint`；给 `--state` 时把待复现的卡排到最前；
5. 对话中按 `hint` 铺情境，用户先说，说不出再按"中文锚点 → 首字母 → 半成品 → 完整答案"逐级提示；
6. 用户自己说出后，`scripts/record_activation.py --state activate_state.json --en "<表达>" --scene <场景>` 记一次；累计 3 次且跨 2 个场景才算激活，已激活的卡默认不再抽。

状态文件是可选的：不给它，激活判定只在本次会话内有效，SKILL.md 不允许凭记忆断言跨会话进度。

规则细节见 `references/activation.md`。

## Part 3 观点陪练

1. `scripts/draw_part3.py --random --n 1` 抽题。题库 1351 题 / 233 话题，按提问形式分三层：part3 272 题（抽象讨论）、part1 845 题（个人化事实提问）、unsure 234 题。默认只抽 part3 这 272 题，其余两层保留在库里供 `--tier any` 使用。
2. 按返回的 `direction` 查 `references/part3-angle-framework.md`，给 2–3 个中文角度 + 一个论证套路。
3. 按返回的 `atlas_topic`（Part 3 话题 → Word Atlas 19 个大类的显式映射）取搭配：`scripts/retrieve_cards.py --scene cambridge_part3 --atlas-topic <atlas_topic>`。不用 `--topic`，那是文本子串匹配，233 个话题里只有 39.9% 能在搭配文本里命中。
4. 收尾按 CSV 格式导出复习日志。

## 纠错评测（100 条冻结样本）

`references/correction.md` 的「只纠影响理解或学习目标的错误」落成可评估的二分类任务：给定一条学习者口语输出，判断「该不该纠」，并给出 6 类错误标签（`ArtOrDet` / `Nn_SVA` / `Prep` / `Wci` / `Wform` / `R`）。标注单位是一条 utterance，只判「该不该纠 + 属于哪类」，不要求唯一改法。

- 样本：`gold/`，100 条冻结样本（该纠 60 / 不纠 40；6 类各 10 条；种子 20261221；`build_sample.py --check` 防止漂移）。候选池 125 条，以自有卡库（1220 张固定表达卡）与 `upgrade.md` / `rescue.md` 语料为锚点；负例是卡句正确用法与口语可接受变体，正例是注入单一典型错误的对照句。
- 标注：A（构建者）与 B（独立上下文标注员，只见盲测句与规范）各自标注 100 条；仲裁记录在 `gold/adjudicated.jsonl`，完整规范见 [`gold/README.md`](gold/README.md)。
- 被测对象：`scripts/correction_gate.py`（规则参考基线，不调用模型）；`scripts/evaluate_corrector.py` 算指标，`scripts/make_report.py` 出报告与图，CI 用 `--check` 校验全部产物与当前金标一致。

| 指标 | 点估计 | 95% CI（1000 次 bootstrap） |
|---|---|---|
| precision | 100.0% | [100.0%, 100.0%] |
| recall | 86.7% | [76.8%, 94.5%] |
| F0.5（precision 权重 2×） | 0.970 | [0.943, 0.989] |
| Cohen's κ（A/B 二分类） | 1.000 | [1.000, 1.000] |

混淆矩阵 TP 52 / FP 0 / FN 8 / TN 40（[confusion_matrix.svg](results/confusion_matrix.svg)）；逐类一致率见 [agreement_by_type.svg](results/agreement_by_type.svg)。平凡基线：全部纠 P 60.0% / R 100.0% / F0.5 0.652；全部不纠 R 0.0%。分类别召回：ArtOrDet / Nn_SVA / Prep / Wci / Wform 均为 100%，R（语义／逻辑不通）20.0%——逻辑矛盾与语义指向错误靠词表规则覆盖不了，是规则基线与模型之间最需要补的差距。

局限：这是 100 条小样本，结论仅限此集；本 Skill 不落盘用户对话日志，样本为构造样本；两位标注者均为 AI（无真人标注者），κ=1.000 属「几乎完全一致」，按 Landis & Koch 阈值需警惕样本偏易；被测对象是规则参考基线而非宿主模型输出，模型需在同一冻结金标上替换 `correction_gate.judge` 复测才有可比数字。

能力陈述：把口语纠错建成可评估的二分类系统，报 P/R/F0.5 与标注一致性，样本 100 条，CI 见 `results/report.md`。

## 安装

仓库根目录就是技能目录，克隆到客户端的 skills 目录即可：

```bash
# Claude Code
git clone https://github.com/Miluoso/scene-speaking-coach.git ~/.claude/skills/scene-speaking-coach

# CodeBuddy
git clone https://github.com/Miluoso/scene-speaking-coach.git ~/.codebuddy/skills/scene-speaking-coach
```

或用 skills CLI：

```bash
npx skills add Miluoso/scene-speaking-coach --skill scene-speaking-coach
```

`dist/scene-speaking-coach.zip` 与仓库当前文件内容逐字节一致（`python3 scripts/package_skill.py --check` 可校验），解压到 skills 目录效果相同。

装好后说"练雅思口语""我要练机场值机场景""练 Part 3""纠正我这句"即触发。

## 与作品一的关系

两个独立作品，不共享代码、不互相引用界面，仅以 CSV 单向对接，导入导出由用户手动触发：

```
对话内纠错 → 复盘错误清单 → export_reviewlog.py → reviewlog.csv
                                                        │
                                    ① 手动导入（拍照 / 数据导入，离线可用）
                                    ② 一键导入：push_reviewlog.py → POST /api/emit（需后端在线）
                                                        ↓
                                  作品一证据总线 → FSRS-5 排期复习
```

- 作品一「雅思遗忘体检」：<https://github.com/Miluoso/ielts-forgetting-kt>，负责错句间隔复习、挖空 / 出题、笔记管理。
- 本 Skill 负责场景对话、纠错、表达升级、救援、导出。

CSV 五列：`user_id,item_id,gap_days,outcome,category`。生成示例：

```bash
python3 scripts/export_reviewlog.py --demo --out /tmp/reviewlog.csv
```

### 一键导入（路线 A：CSV → Event → `POST /api/emit`）

作品一后端在线时，用 `scripts/push_reviewlog.py` 把 CSV 逐行转成 Event 写入证据总线：

```bash
# 作品一后端：cd ielts-forgetting-kt && python3 -m uvicorn server.app:app --host 127.0.0.1 --port 8765
python3 scripts/push_reviewlog.py --csv reviewlog.csv                  # 写入默认后端 127.0.0.1:8765
python3 scripts/push_reviewlog.py --csv reviewlog.csv --dry-run        # 只打印将要发送的 Event
python3 scripts/push_reviewlog.py --csv reviewlog.csv --user-id u_xxx  # 指定账本 user_id
```

字段映射（对齐作品一 `server/contracts.py` 的 Event 契约 v0.2.0：payload 白名单 + `event_key` 幂等）：

| CSV 列 | Event 字段 | 映射 |
|---|---|---|
| `item_id` | `item_id` | 整数，0..1,000,000 |
| `outcome` | `severity` / `payload.score` | 0 → `major`（grade 0，Again），score 0.0；1 → `style`（grade 2，Good），score 1.0 |
| `category` | `event_type` / `payload.category` | `transfer` → `chinglish`，其余 → `speak`；9 类映射到 G/V/S：determiner / noun / preposition / word_order / verb_agreement / tense → `G`，collocation / transfer → `V`，register → `S`（`P` 发音本 Skill 不产出） |
| `user_id` | 查询参数 `user_id` | 命令行 `--user-id` 优先，否则用 CSV 的 `user_id`；需匹配 `^[A-Za-z0-9_.:-]{1,64}$` |
| — | `source_agent` | 固定 `scene-speaking-coach` |
| — | `event_key` | `ssc:<CSV sha256 前 16 位>:<行号>`；同一份 CSV 重复导入返回原事件 id，不重复记账 |
| `gap_days` | 不发送 | 事件库按 `ts` 重放，无落点；CSV 仍保留该列 |

限制：作品一 Event 契约只接受白名单 payload（拒绝原文与任意元数据），所以只发 `payload.category`（G/V/S）与 `payload.score`，其余信息不发送；目标默认只接受回环地址（`127.0.0.1` / `localhost` / `::1`），传外网地址会被拒绝，且本机回环请求显式绕开系统代理。

## 文件结构

```
scene-speaking-coach/
├── SKILL.md                          主入口：触发条件、工作流、part3-drill、能力边界
├── README.md                         本文件
├── LICENSE                           MIT
├── PRIVACY.md                        数据流向、落盘文件、分享前处理、完整性校验
├── SHA256SUMS                        发布文件哈希清单（make_checksums.py 生成）
├── THIRD_PARTY_NOTICES.md            第三方素材来源、许可与改动记录
├── references/
│   ├── scenes.md                     场景库（五场景 + 难度分级 + 自建场景）
│   ├── correction.md                 纠错协议（三层错误 + 四步 + 错误清单）
│   ├── upgrade.md                    表达升级（语块库 + 语域标注）
│   ├── rescue.md                     听不懂救援（四步 + 应急话术库）
│   ├── activation.md                 主动激活协议（埋点 → 先提取 → 分级提示 → 跨场景判定）
│   ├── activation_deck.json          作品一三本笔记卡库（1220 张）
│   ├── activation_deck_atlas.json    Word Atlas 搭配卡库（5474 张，CC BY 4.0）
│   ├── activation_deck_full.json     合并后的全量卡库（6694 张，检索与纯文本宿主共用）
│   ├── note-activation.md            CSV 导出格式 + 标签树
│   ├── part3-questions.json          Part 3 题库（1351 题，带 tier 分层）
│   ├── part3-topics-index.json       话题 → 场景 + 题量
│   ├── part3-angle-framework.md      原创观点角度与论证套路
│   ├── speaking-elements.md          口语专属元素（78 条元素中属口语陪练部分的落地状态）
│   └── research.md                   研究依据与数据口径
├── scripts/
│   ├── build_activation_deck.py      作品一笔记 → 卡库
│   ├── merge_atlas.py                Word Atlas → 场景卡库（含 describe 桶）
│   ├── build_full_deck.py            两份卡库 → 全量卡库
│   ├── retrieve_cards.py             按场景 / 书目 / atlas 话题取卡，可接状态文件
│   ├── record_activation.py          记录一次成功提取，维护激活状态文件
│   ├── prepare_part3.py              第三方题库 → 带 tier 与 atlas_topic 的题面数据
│   ├── draw_part3.py                 按话题抽 Part 3 题
│   ├── export_reviewlog.py           导出作品一可导入 CSV
│   ├── push_reviewlog.py             一键导入：reviewlog.csv → Event → POST /api/emit
│   ├── correction_gate.py            纠错决策层（规则参考基线，6 类错误标签）
│   ├── build_sample.py               分层抽样并冻结 100 条样本
│   ├── score_agreement.py            Cohen's κ、逐类一致率、分歧清单
│   ├── evaluate_corrector.py         P / R / F0.5 + bootstrap 95% CI
│   ├── make_report.py                生成 results/report.md 与两张 SVG
│   ├── package_skill.py              打包 dist 并做一致性校验
│   └── make_checksums.py             生成并校验 SHA256SUMS
├── gold/                             纠错评测金标（说明见 gold/README.md）
│   ├── candidates.json               125 条候选（6 类正例 73 + 负例 52）
│   ├── sample_ids.json               冻结记录：种子、分层配额、items_sha256、100 个 ID
│   ├── items.jsonl                   冻结的 100 条样本（S001–S100，已打乱）
│   ├── items_for_annotation.jsonl    盲测文件（仅 id 与句子）
│   ├── provenance.json               每条 ID 的构造来源与对应卡
│   ├── annotations_A.jsonl           标注者 A
│   ├── annotations_B.jsonl           标注者 B（独立上下文）
│   └── adjudicated.jsonl             仲裁后最终金标（含分歧标记与理由）
├── results/
│   ├── report.md                     评测报告（指标 + κ + 分类别召回 + 局限）
│   ├── metrics.json                  指标与 bootstrap CI（机器可读）
│   ├── agreement.json                Cohen's κ 与逐类一致率
│   ├── confusion_matrix.svg          混淆矩阵
│   └── agreement_by_type.svg         逐类一致率条形图
├── tests/                            unittest：卡库、抽卡、状态机、CSV、题库、dist、隐私、哈希清单、文档口径、纠错评测、导入桥
├── .github/workflows/tests.yml       CI：Python 3.9 / 3.11 / 3.12
└── dist/scene-speaking-coach.zip     与仓库文件内容逐字节一致的打包
```

## 校验

```bash
python3 -m unittest discover -s tests -t tests -v    # 129 个测试
python3 scripts/build_full_deck.py --check           # 全量卡库与源卡库一致
python3 scripts/package_skill.py --check             # dist 与仓库一致
python3 scripts/make_checksums.py --check            # SHA256SUMS 与发布文件一致
python3 scripts/build_sample.py --check              # 冻结样本与候选池/种子一致
python3 scripts/score_agreement.py --check           # results/agreement.json 与 A/B 标注一致
python3 scripts/evaluate_corrector.py --check        # results/metrics.json 与金标/规则一致
python3 scripts/make_report.py --check               # 报告与两张 SVG 与结果一致
```

CI 在三个 Python 版本上跑同一套测试，并冒烟全部脚本命令。

## 隐私

默认纯本地：脚本不发网络请求、不写浏览器存储、不含 telemetry。唯一例外是可选的一键导入桥 `scripts/push_reviewlog.py`——显式调用时只把 CSV 的五列元数据 POST 到本机 `127.0.0.1:8765` 的 `/api/emit`，不接受非回环地址，且绕开系统代理；`tests/test_privacy.py` 对 `scripts/` 做 AST 检查，除该脚本外出现 socket / urllib / requests / http 等模块即失败，并断言它默认只接受回环地址。导出的 `reviewlog.csv` 只有 `user_id,item_id,gap_days,outcome,category` 五列，`export_reviewlog.py` 的 `normalize()` 会丢掉 `origin` / `correct` 等你说的原句；`user_id` 默认数字 0，不采集身份信息。

`review.json` 本身含口语原文，分享或上传前请按 [`PRIVACY.md`](PRIVACY.md) 处理。发布文件的哈希见 `SHA256SUMS`，可用 `sha256sum -c SHA256SUMS` 核对。

## 能力边界

- 不做音素级发音打分，也不做发音打分（无 ASR / GOP 管线），只做语言层、语用层纠错；description 里的触发词为"纠正语法用词"，不含发音。
- 不承诺实时延迟指标，取决于宿主语音通道。
- 笔记归类用规则 + 标签树，不额外接小模型。
- 不自建记忆库与账号体系，复习交给作品一；两端导入导出为手动触发。
- 激活进度跨会话需要用户提供状态文件；不给状态文件时只在本次会话内判定。
- Part 3 的英文表达由客户端模型临场组织，本 Skill 提供角度与搭配，不保证逐句地道。
- 不做零基础启蒙，不替代真人，不做考试分数认证。
- 1 / 3 / 7 天延时复现依赖宿主定时任务，Skill 自身不能主动推送。
- `describe` 只有 143 张卡（其中 Word Atlas 供给 136 张），`travel` 292 张，明显少于 `cambridge_part3` 的 2970 张，场景间不均衡。
- 纠错评测的 100 条金标为构造样本、双 AI 标注者（无真人），κ=1.000 说明样本偏易；`correction_gate.py` 是规则参考基线而非模型，模型输出需在同一金标上复测。评测衡量「该不该纠」的判定与错误类别，不是改写句子的质量；规则基线在 R（语义／逻辑不通）类召回 20.0%，是当前最明显的短板。
- 一键导入依赖作品一后端在线（`/api/emit`）；离线时仍走 CSV 手动导入；同一份 CSV 重复导入幂等。

## 版本记录

- **v1.6.0**：纠错评测按可评估二分类系统重建。金标迁移到 `gold/`：125 条候选（6 类正例 73 + 负例 52）经 `build_sample.py` 固定种子 20261221 分层抽 10 条/类 + 负例 40、打乱编号 S001–S100 并冻结（`sample_ids.json` 含 `items_sha256`）；标注者 A（构建者）与 B（独立上下文，只见盲测句与规范）各标 100 条，Cohen's κ=1.000（Landis & Koch 几乎完全一致，样本偏易），A/B 类别分歧 2 条经仲裁归 R 并留理由（`adjudicated.jsonl`）；`correction_gate.py` 改为 6 类标签（ArtOrDet / Nn_SVA / Prep / Wci / Wform / R）；新增 `score_agreement.py`（κ + 1000 次 bootstrap CI + 逐类一致率）、`evaluate_corrector.py`（P 100.0% / R 86.7% / F0.5 0.970，95% CI 见 `results/metrics.json`）、`make_report.py`（`results/report.md`、`confusion_matrix.svg`、`agreement_by_type.svg`）；`gold/README.md` 写明标注规范、抽样与局限；测试替换为 `test_score_agreement.py`（κ 已知样例）、`test_evaluate.py`（构造 TP/FP/FN 验 P/R/F0.5）、`test_correction_eval.py`（冻结/标注/产物一致性）；CI 校验四份 `--check`。
- **v1.5.0**：纠错量化评测与一键导入。新增 100 条人工标注金标集 `eval/correction_gold.json`（应纠 60 / 不纠 40，9 类错误）、纠错决策层 `scripts/correction_gate.py` 与评测脚本 `scripts/eval_correction.py`（Wilson 95% CI、分类别召回、平凡基线对照），规则基线 precision 100.0%、recall 93.3%、F1 0.966，报告 `eval/correction_report.md` 由 CI `--check` 校验；新增 `scripts/push_reviewlog.py`，把 `reviewlog.csv` 逐行转成符合作品一 Event 契约（v0.2.0，payload 白名单 + `event_key` 幂等）的事件 `POST /api/emit`（payload 仅 `category` G/V/S 与 `score`；默认仅回环地址、绕开系统代理；支持 `--dry-run` / `--user-id`；实测真实后端 4 行入库、重复导入不重复记账）；`tests/test_privacy.py` 放行该脚本并断言其回环限制；README 增「纠错评测」「一键导入」两节，`references/correction.md` 与 `references/note-activation.md` 同步；dist 纳入 `eval/` 与新增脚本共 35 个文件；测试 87 → 113 项。
- **v1.4.2**：全仓口径核对。README 修正笔记侧场景标签数与全量场景标签数（91 张 / 7.5%、5565 张 / 83.1%）；`SKILL.md` 与 `part3-angle-framework.md` 的取卡示例由 `--topic` 改为 `--atlas-topic`（配抽题返回的 `atlas_scene`）；`merge_atlas.py` 文档与 `activation_deck_atlas.json` 的 `meta.note` 更新为 describe 由关键词挑出 136 张；`PRIVACY.md` 补状态文件字段，`THIRD_PARTY_NOTICES.md` 补 describe 来源；`references/scenes.md` 新增五场景与卡库 scene id 对照表，`references/activation.md` 补卡字段 `conf` 并标明 1235 条去重后为 1220 张卡；`package_skill.py` 将 `PRIVACY.md` 打入 dist（29 个文件）；新增 `tests/test_docs.py` 锁定文档数字与卡库/题库统计一致；测试 80 → 87 项。
- **v1.4.1**：隐私条款成文并加测试守护。新增 `PRIVACY.md`（数据流向、三类落盘文件、分享前处理、完整性校验）；`tests/test_privacy.py` 断言导出 CSV 表头恒为五列元数据、样例口语原文不出现在导出文件、多余原文字段被丢弃，并对 `scripts/` 做 AST 检查确保无网络模块；新增 `scripts/make_checksums.py` 与 `SHA256SUMS`（覆盖发布文件与 dist 包哈希，CI 校验同步）；测试 68 → 80 项。
- **v1.4.0**：修复标签与检索链路。`describe` 桶原来 14 张全是"影响/惊讶/特征"类抽象表达，现改为只按外貌、材质、气味、性格关键词打标（笔记侧 7 张），并由 Word Atlas 补 136 张搭配，`describe` 合计 143 张；`draw_part3.py` 改为输出 `atlas_topic` 并用 `--atlas-topic` 精确过滤（原 `--topic` 文本匹配在 233 个话题中仅 39.9% 命中）；新增 `build_full_deck.py` 固化全量卡库，纯文本宿主回退路径的卡量从十几张升到与脚本路径一致；新增可选激活状态文件（`record_activation.py` + `retrieve_cards.py --state`）；`retrieve_cards.py` 增 `--strict-topic` 告警与 `--atlas-topic`；README 补各场景卡数与来源明细、Part 3 题库口径、客户端模型依赖说明；测试 45 → 68 项。
- **v1.3.1**：删除不属于 Skill 形态的附属指令文本与相关渠道说明，`references/research.md` 同步去掉对应条目；dist 重打包，文件数 25 → 24。
- **v1.3.0**：卡库扩容与 Part 3 观点层。新增 Word Atlas 场景卡库（5474 张，CC BY 4.0，场景标签覆盖率 7.5% → 83.1%）；新增 Part 3 题库与话题索引（1351 题 / 233 话题，按提问形式分 part3 / part1 / unsure 三层，默认只抽 part3）、原创观点角度框架、`draw_part3.py`；`build_activation_deck.py` 默认源路径由写死的 v8 绝对路径改为 v9 相对定位并给出缺失提示；`retrieve_cards.py` 增加场景校验、`--n` 上限、`--no-atlas`、`--list-scenes`；`export_reviewlog.py` 对未知类别告警并自动创建输出目录；新增 40 项 unittest 与 CI。
- **v1.2.1**：新增 `references/speaking-elements.md`，把 78 条市面元素中属口语陪练范畴的部分逐条落到现状与处置。`SKILL.md` 必读表、本文件结构树各增加一行指向该文件，工作流逻辑不变。
- **v1.2.0**：雅思真题表达纳入正式激活来源。每个场景桶按三本笔记轮转排列，扩充雅思 Part 2 / Part 3 场景关键词；`retrieve_cards.py` 增加 `--book 雅思真题拓展词组` 定向抽取。当前雅思书目中已打场景标签 32 张（旅行 7 / 面试 3 / 日常 4 / Part 3 13 / Part 2 5）。
- **v1.1.0**：加入固定表达主动激活闭环（`activation.md` + 卡库 + 建库与抽卡脚本）。
- **v1.0.0**：场景开局、对话内纠错、表达升级、听不懂救援、复习日志导出五项主干。

## 第三方素材

Word Atlas 词库与 Part 3 题库的来源、许可、署名与实际改动见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。词库内容为 CC BY 4.0，署名 `Word Atlas contributors`。

## 设计依据

基于《AI 英语口语场景化陪练 Skill 立项调研与产品规划书》v1.0 的功能方案。研究数据与口径见 `references/research.md`；其中市场规模与部分痛点为二手引用，只取方向性结论。

## License

MIT（第三方数据另按各自许可，见 `THIRD_PARTY_NOTICES.md`）

