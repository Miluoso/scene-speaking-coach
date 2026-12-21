# 场景化英语口语陪练 Skill

## 1. 定位

标准 Agent Skill（入口 `SKILL.md`）：主机是支持 `SKILL.md` 的客户端，本仓库提供场景、固定表达卡库、对话协议与评测，让每一轮口语练习都有场景锚点、对话内纠错、地道表达替换、听不懂救援，并把笔记里认得却说不出的固定表达在对话中主动埋点逼出来用；复习环节以一份 CSV 单向对接「雅思遗忘体检」。

已构建：卡库 6694 张，其中 5565 张带场景标签（83.1%）；Part 3 题库 1351 题 / 233 话题；五场景对话协议；100 条冻结纠错评测金标与 CI 守护。

最强结果：在 100 条冻结金标上，纠错判定规则参考基线的 precision 100.0% [100.0%, 100.0%]、recall 86.7% [76.8%, 94.5%]、F0.5 0.970 [0.943, 0.989]（1000 次 bootstrap 95% CI）；A/B 双标注二分类 Cohen's κ = 1.000 [1.000, 1.000]，该一致性受样本偏易限制，见 §4.2。

## 2. 当前有效结果

| 指标 | 数值 | 条件 / 数据集 | 95% CI | 来源 |
|---|---|---|---|---|
| 全量卡库 | 6694 张，其中 5565 张带场景标签（83.1%） | 自有笔记 1220 + Word Atlas 5474，按 `en` 去重 | —（总体计数） | 自跑：`scripts/build_full_deck.py --check` |
| 场景分布 | cambridge_part3 2970 / daily 1796 / interview 364 / travel 292 / describe 143 / general 1129 | 同上，按 `scene` 字段统计 | —（总体计数） | 自跑：`tests/test_docs.py` 从卡库校验 |
| Part 3 题库 | 题库 1351 题 / 233 话题；part3 272 题（抽象讨论）、part1 845 题（个人化事实提问）、unsure 234 题 | 第三方题库，按提问形式分层 | —（总体计数） | 自跑：`scripts/prepare_part3.py` |
| 纠错 precision | 100.0% | `gold/` 100 条冻结样本（该纠 60 / 不纠 40，6 类各 10）；被测 = `scripts/correction_gate.py` 规则参考基线，非模型输出 | [100.0%, 100.0%] | 自跑：`scripts/evaluate_corrector.py` |
| 纠错 recall | 86.7% | 同上 | [76.8%, 94.5%] | 自跑 |
| F0.5（precision 权重 2×） | 0.970 | 同上 | [0.943, 0.989] | 自跑 |
| accuracy | 92.0% | 同上，TP 52 / FP 0 / FN 8 / TN 40 | [86.0%, 97.0%] | 自跑 |
| 分类别召回 | ArtOrDet / Nn_SVA / Prep / Wci / Wform 各 100%，R 20.0%（2/10） | 同上，每类 n=10 | 未计算（n=10 时区间过宽） | 自跑 |
| 标注一致性 Cohen's κ | 1.000 | A/B 二分类，100 条，两位标注者均为 AI | [1.000, 1.000]（退化区间） | 自跑：`scripts/score_agreement.py` |
| 平凡基线（全部纠） | precision 60.0% / recall 100.0% / F0.5 0.652 | 同上 | 未计算 | 自跑 |
| 主动激活判定阈值 | 3 次成功提取且跨 2 个场景 | `scripts/record_activation.py` 状态文件 | 不适用（规则定义） | 自跑：`tests/test_state.py` |

**引用对照（非自跑，未在本仓库复现）**

| 数字 | 条件 | 95% CI | 来源 |
|---|---|---|---|
| 纠正性反馈总体效应 g=0.92 | 口腔纠正性反馈三层元分析，55 项研究，N=3352 | 0.69–1.15（原文报告） | 引用：`references/research.md` |
| 语块占母语口语产出 30%–60% | Foster 2001；Erman & Warren 2000 | — | 引用：`references/research.md` |
| Word Atlas 词条 5474 条 | CEFR B1–C2 且带搭配，词库内容 CC BY 4.0 | — | 第三方数据：`THIRD_PARTY_NOTICES.md` §1 |
| 主流 AI 口语产品年费 430–1200 元 | 二手价格锚点，未做一手比价 | — | 引用：`references/research.md` |

**未验证**：真实用户对话上的纠错表现（本 Skill 不落盘对话日志，金标为构造样本）；宿主模型输出在同一金标上的表现；发音打分；学习效果提升（无对照实验）。

## 3. 方法与数据

### 3.1 卡库

检索脚本与纯文本宿主读同一份全量卡库 `references/activation_deck_full.json`，由三份脚本依次生成（`build_activation_deck.py` → `merge_atlas.py` → `build_full_deck.py`）：

| 来源 | 张数 | 场景标签 | 说明 |
|---|---|---|---|
| 作品一三本笔记（`activation_deck.json`） | 1220 | 91（7.5%） | 英语重点短语 149 / 六级真题核心词组 798 / 雅思真题拓展词组 273，其余落 general 桶 |
| Word Atlas 搭配（`activation_deck_atlas.json`） | 5474 | 5474（100%） | CC BY 4.0，CEFR B1–C2 且带搭配的词条；按 19 个话题归入 4 个场景（travel / interview / daily / cambridge_part3），另按外观、材质、气味、性格关键词挑出 136 张归入 describe |
| 合计（`activation_deck_full.json`） | 6694 | 5565（83.1%） | 按 en 去重，两份卡库零重复 |

| 场景 | 卡数 | 主要来源 | 可用性 |
|---|---|---|---|
| cambridge_part3 | 2970 | Word Atlas 2927 + 笔记 43 | 充足 |
| daily | 1796 | Word Atlas 1781 + 笔记 15 | 充足 |
| interview | 364 | Word Atlas 353 + 笔记 11 | 够用 |
| travel | 292 | Word Atlas 277 + 笔记 15 | 够用 |
| describe | 143 | Word Atlas 136 + 笔记 7 | 偏薄：Word Atlas 无"人物/物品描述"分类，按外观、材质、气味、性格关键词挑出 136 张补入；请求张数超过本桶卡量时由 general 兜底 |
| general | 1129 | 全部来自笔记 | 无场景标签的通用表达，各场景兜底 |

场景标签覆盖率 83.1% 是打标率，不代表场景间均衡：`describe` 与 `travel` 的可用卡量明显少于 `cambridge_part3`，上表按场景列出真实数字。

**主动激活**：对话走到卡的触发时机（`hint`）时教练主动铺情境，用户先自己说，说不出再按「中文锚点 → 首字母 → 半成品 → 完整答案」逐级提示；用户自己说出后 `scripts/record_activation.py --state <文件> --en <表达> --scene <场景>` 记一次，累计 3 次且跨 2 个场景才算激活。不给状态文件时判定只在本次会话有效，`SKILL.md` 不允许凭记忆断言跨会话进度。协议见 `references/activation.md`。

### 3.2 Part 3 题库

`scripts/prepare_part3.py` 把第三方题库整理为 `references/part3-questions.json`，题库 1351 题 / 233 话题，按提问形式分三层：part3 272 题（抽象讨论）、part1 845 题（个人化事实提问）、unsure 234 题。`scripts/draw_part3.py` 默认只抽 part3 层，返回 `direction`（查 `references/part3-angle-framework.md` 得角度与论证套路）、`atlas_topic`（Word Atlas 19 个大类的显式映射）与 `atlas_scene`（该话题所在的场景桶）。取搭配用 `retrieve_cards.py --scene <atlas_scene> --atlas-topic <atlas_topic>`，两个字段都取抽题返回值；233 个话题的（场景, 话题）组合全部能取到卡（最少 52 张、中位 342 张，`tests/test_part3.py` 断言）。固定写 `--scene cambridge_part3` 会让 233 个话题中的 78 个取不到卡。

### 3.3 评测数据

`gold/`：候选池 125 条（6 类正例 73 + 负例 52），`scripts/build_sample.py` 用固定种子 20261221 分层抽 10 条/类 + 负例 40，打乱为 S001–S100 并冻结（`sample_ids.json` 含 `items_sha256`，`--check` 防漂移）。正例是在对照句上注入单一典型错误，负例是自有卡句的正确用法与口语可接受变体；锚点为 `references/activation_deck.json` 与 `references/upgrade.md` / `rescue.md`。标注者 A（样本构建者）与 B（独立上下文，仅见盲测句与规范）各标 100 条，类别分歧 2 条（S004、S038）逐条仲裁并留理由，规范与标签定义见 `gold/README.md`。

### 3.4 数据来源、合规与版权

| 内容 | 版权 / 条款 | 是否入库 |
|---|---|---|
| Word Atlas 词库（`activation_deck_atlas.json`，5474 张） | 内容 CC BY 4.0，署名 `Word Atlas contributors`；只用 `col` 搭配，未打包插画、录音与例句 | 入库，注明改动 |
| Part 3 题目（`part3-questions.json`，1351 题） | 来源仓库无 LICENSE 与版权声明，按默认规则属保留所有权利；只留题目文本、`tier` 与中文论证标签，不收录英文回答与译文 | 入库，来源方异议时可按话题删除 |
| 作品一笔记卡库（`activation_deck.json`，1220 张） | 同作者作品，MIT | 入库 |
| 观点角度框架、纠错评测集 `gold/` | 原创 | 入库 |
| 学习者对话原文、`review.json`、状态文件 | 用户本地产生 | 不入库，落在用户指定路径 |

来源、许可与逐条改动见 `THIRD_PARTY_NOTICES.md`；数据流向、落盘文件与分享前处理见 `PRIVACY.md`。默认纯本地：脚本不发网络请求、不写浏览器存储、无 telemetry；`tests/test_privacy.py` 对 `scripts/` 做 AST 检查，唯一放行的是 `scripts/push_reviewlog.py`（见 §3.5）。

### 3.5 与「雅思遗忘体检」的闭环

两个独立作品，不共享代码与界面，只以 CSV 单向对接，导入导出由用户手动触发：对话内纠错 → `scripts/export_reviewlog.py` 导出 `reviewlog.csv`（五列 `user_id,item_id,gap_days,outcome,category`，`normalize()` 丢弃原句等字段，`user_id` 默认 0）→ ① 用户在作品一手动导入，或 ② 作品一后端在线时 `scripts/push_reviewlog.py --csv <路径>` 逐行转成 Event `POST /api/emit`（仅回环地址、绕开系统代理、只发 `payload.category` G/V/S 与 `payload.score`、`event_key` 幂等）。字段与契约映射见 `references/note-activation.md`。

## 4. 评估与证伪

### 4.1 指标与口径

- 主指标用 F0.5（precision 权重 2×）：口语里多纠一条会打断表达欲、把练习变成批改课，代价高于漏纠一条，目标偏 precision；recall 与分类别召回同时报告，避免掩盖漏报。
- 区间用 1000 次有放回 bootstrap（种子 20261221，取 2.5% / 97.5% 分位，标准库 `random`）；每类 n=10，分类别数字只看方向，不作精确估计。
- 一致性用 Cohen's κ 并按 Landis & Koch 阈值解读，只作追查分歧的线索，不作通过/不通过闸门；同时报二分类一致率与逐类一致率。
- 平凡基线一并报告：全部纠 precision 60.0% / recall 100.0% / F0.5 0.652，全部不纠 recall 0.0%。指标只在同一份冻结金标上比较。

### 4.2 失败与撤回

| 事项 | 结果 | 教训与处置 |
|---|---|---|
| **已撤回（2026-12-21）**：v1.5.0 的 100 条 9 类金标评测 | precision 100.0% / recall 93.3% / F1 0.966 | 9 类标签互相重叠、判定单位与仲裁规则未定义、单标注者且无一致性检验、样本无冻结哈希 → 重建为 `gold/` 的 6 类 100 条冻结样本 + A/B 双标注 + κ；原数字与旧目录 `eval/` 已删除，撤回原文见 `docs/HISTORY.md` |
| 规则基线在 R（语义／逻辑不通）类召回 20.0%（2/10） | 8 条漏报全为 R 类（逻辑矛盾、语义指向说反） | 词表规则覆盖不了语义层，是规则参考基线的上限；模型需在同一金标上替换 `judge` 复测 |
| κ=1.000，bootstrap 退化到 [1.000, 1.000] | A/B 二分类 100% 一致，无分歧 | 构造样本 + 同规范双 AI 标注者，本集偏易；一致性只反映规范可复现性，不代表真人标注者间信度 |
| `describe` 桶首版 14 张全是"影响/惊讶/特征"类抽象表达 | 重打标后仍不彻底：笔记侧 7 张里只有 `out of character`、`give off sth` 属感知类，其余 5 张（`be designed to do`、`be characteristic of`、`be characterized by`、`take shape`、`in shape`）是功能/特征类抽象搭配 | Word Atlas 侧按外貌、材质、气味、性格关键词挑出 136 张，`describe` 合计 143 张；笔记侧 5 张未清，属已知残留 |
| Part 3 取搭配用 `--topic` 文本子串匹配 | 233 个话题仅 96 个（41.2%，多种子串口径 41.2%–42.9%）能在搭配文本里命中；旧记录 39.9% 用当前数据与四种口径均复算不出，待核实；若固定 `--scene cambridge_part3`，78 个话题在该桶下为 0 张卡 | 改用 `atlas_topic` 显式映射并按抽题返回的 `atlas_scene` 精确过滤，233 个话题全部能取到卡（`tests/test_part3.py::test_atlas_topic_hint_resolves_in_deck`） |
| Part 3 话题 → Word Atlas 19 大类为关键词打分，同分时按规则表顺序取第一个 | 233 个话题中 69 个（29.6%）存在同分多解（2–7 个候选并列），其中 31 个取到的是并列候选中卡量较小的桶；71 个话题（30.5%）落在通用大类 `society` | 映射是规则近似，不是语义最优；数字由 `tests/test_part3.py` 锁定，人工复核 69 个歧义话题列为待办 |
| 纯文本宿主回退路径只读 1220 张小卡库 | 场景桶极薄，与脚本路径取卡量不一致 | `build_full_deck.py` 固化 6694 张全量卡库，两条路径读同一份数据 |
| 文档数字与数据脱节 | README 与参考文档曾出现与实际卡库、题库不符的旧口径张数、标签数与已废弃的取卡参数示例 | `tests/test_docs.py` 从卡库与题库 JSON 校验文档数字，并把旧口径字符串列为禁止项；旧数字只保留在 `docs/HISTORY.md` |
| 一键导入桥首测回环请求返回 503 | 本机系统代理 127.0.0.1:10809 拦下 urllib 回环请求 | 导入桥显式 `build_opener(ProxyHandler({}))`；真实后端端到端验证 4 行入库、二次导入幂等（`event_key`） |
| 文档与评测口径分散在各版本记录里 | 有效数字、过程记录与过期数字混在同一处 | 本版拆为 README（当前有效）、`docs/INDEX.md`（导航与术语）、`docs/HISTORY.md`（历史与撤回） |

### 4.3 能力边界

- 不做发音打分（无 ASR / GOP 管线），只做语言层与语用层纠错；触发词为"纠正语法用词"。
- 不承诺实时延迟，取决于宿主语音通道；1 / 3 / 7 天延时复现依赖宿主定时任务，Skill 不能主动推送。
- 不自建记忆库与账号体系，复习交给作品一；两端导入导出手动触发，一键导入需作品一后端在线且只接受回环地址。
- 激活进度跨会话需要用户提供状态文件；笔记归类用规则 + 标签树，不接小模型。
- Part 3 的英文表达由客户端模型临场组织，本 Skill 提供角度与搭配，不保证逐句地道。
- 不做零基础启蒙、不替代真人、不做考试分数认证。
- 纠错评测衡量「该不该纠 + 错误类别」，不衡量改写句子的质量；规则参考基线不是模型。

## 5. 复现与 Demo

本 Skill 无托管界面，没有可点在线 Demo；验证入口是可跑命令与 CI。

### 5.1 安装

```bash
# Claude Code
git clone https://github.com/Miluoso/scene-speaking-coach.git ~/.claude/skills/scene-speaking-coach

# CodeBuddy
git clone https://github.com/Miluoso/scene-speaking-coach.git ~/.codebuddy/skills/scene-speaking-coach

# 或 skills CLI
npx skills add Miluoso/scene-speaking-coach --skill scene-speaking-coach
```

`dist/scene-speaking-coach.zip` 与仓库当前文件逐字节一致（`python3 scripts/package_skill.py --check`）。装好后说"练雅思口语""练机场值机""练 Part 3""纠正我这句"即触发。

### 5.2 三条冒烟命令

```bash
python3 scripts/retrieve_cards.py --scene travel --n 3        # 按场景取 3 张激活卡（带 hint）
python3 scripts/draw_part3.py --random --n 1                  # 抽 1 题，返回 direction 与 atlas_topic
python3 scripts/export_reviewlog.py --demo --out reviewlog.csv # 生成五列示例复习日志
```

### 5.3 校验

```bash
python3 -m unittest discover -s tests -t tests -v    # 134 个测试
python3 scripts/build_full_deck.py --check           # 全量卡库与源卡库一致
python3 scripts/package_skill.py --check             # dist 与仓库一致
python3 scripts/make_checksums.py --check            # SHA256SUMS 与发布文件一致
python3 scripts/build_sample.py --check              # 冻结样本与候选池/种子一致
python3 scripts/score_agreement.py --check           # results/agreement.json 与 A/B 标注一致
python3 scripts/evaluate_corrector.py --check        # results/metrics.json 与金标/规则一致
python3 scripts/make_report.py --check               # report.md 与两张 SVG 与结果一致
```

CI（`.github/workflows/tests.yml`）在 Python 3.9 / 3.11 / 3.12 上跑同一套测试，并冒烟全部脚本命令与上列 `--check`。

### 5.4 目录结构

```
scene-speaking-coach/
├── SKILL.md                 主入口：触发条件、工作流、part3-drill、能力边界
├── README.md                本文件：当前有效结果、方法、证伪、复现
├── docs/                    INDEX.md（导航与术语）、HISTORY.md（版本与撤回记录）
├── references/              协议与数据：scenes / correction / upgrade / rescue / activation /
│                            note-activation / part3-angle-framework / speaking-elements / research
│                            + activation_deck*.json（1220 / 5474 / 6694）+ part3-questions.json（1351 题）
├── scripts/                 建库、取卡、状态机、抽题、导出、一键导入桥、纠错基线、评测与报告、打包校验
├── gold/                    纠错评测金标：候选池 125 条 → 冻结 100 条、A/B 标注、仲裁、规范
├── results/                 report.md、metrics.json、agreement.json、confusion_matrix.svg、agreement_by_type.svg
├── tests/                   unittest：卡库、取卡、状态机、CSV、题库、打包、隐私、哈希、文档口径、评测、导入桥
├── PRIVACY.md               数据流向、落盘文件、分享前处理
├── THIRD_PARTY_NOTICES.md   第三方素材来源、许可与改动
├── SHA256SUMS               发布文件哈希清单
├── dist/scene-speaking-coach.zip
└── .github/workflows/tests.yml
```

逐文件说明见 `docs/INDEX.md`。

## 6. 详细历史

版本变更全文与撤回记录在 [docs/HISTORY.md](docs/HISTORY.md)；文档导航、三态状态总表与术语统一在 [docs/INDEX.md](docs/INDEX.md)。研究依据为二手引用，见 [references/research.md](references/research.md)。

License：MIT（第三方数据另按各自许可，见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)）。
