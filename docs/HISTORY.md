# 版本变更与撤回记录

> 状态：**【历史快照·结论已撤回】** v1.5.0 的 9 类金标评测数字已于 2026-12-21 撤回（原因见下表），替代文档为 `results/report.md` 与 `gold/README.md`。v1.6.0 及以前的版本条目保留原样，仅作追溯；当前有效数字见根 `README.md` §2。

## 撤回记录

| 日期 | 撤回的结论 | 原数值 | 撤回原因 | 替代文档 |
|---|---|---|---|---|
| 2026-12-21 | v1.5.0 纠错评测（`eval/correction_gold.json` + `scripts/eval_correction.py`） | precision 100.0%、recall 93.3%、F1 0.966（100 条，应纠 60 / 不纠 40，9 类） | 9 类标签互相重叠（collocation 与 transfer、word_order 与 tense 边界不清）；标注单位与仲裁规则未定义；单标注者标注且无一致性检验；样本无种子与哈希冻结 | `results/report.md`（6 类、100 条冻结样本、A/B 双标注与仲裁、κ 与 bootstrap CI）；旧目录 `eval/` 与 `scripts/eval_correction.py` 已删除 |
| 2026-12-21 | v1.5.0 的 4 条「未入词表错误」（near window、prefer tea than、When I arrive home、I am very boring）作为漏报样本 | 4 条 FN | 随 9 类金标一并撤回，未进入 6 类冻结样本 | `results/report.md` 的 8 条 FN 清单（全部为 R 类） |

## 版本记录

- **v1.7.0**：文档按「README 只放当前有效结果、过程与撤回记录进 docs」重构。新增 `docs/INDEX.md`（导航、三态状态总表、统一背景与术语）与 `docs/HISTORY.md`（本文件，版本记录与撤回记录）；README 改为六段结构（定位 / 当前有效结果 / 方法与数据 / 评估与证伪 / 复现与 Demo / 详细历史），卡库构成与场景分布表、题库口径保留在正文，一键导入的 Event 字段映射移入 `references/note-activation.md`；`references/*.md`、`gold/README.md`、`results/report.md` 开头加状态标注；`tests/test_docs.py` 的版本一致性校验改读 `docs/HISTORY.md`，并新增状态标注、导航覆盖、撤回标记、README 无版本记录四项校验（129 → 133 项测试）；README §3.2 的 Part 3 取卡示例改为 `--scene <atlas_scene> --atlas-topic <atlas_topic>`（实测固定 `cambridge_part3` 时有 78/233 个话题在该桶下为 0 张卡），子串匹配基线复算为 96/233（41.2%）。
- **v1.6.0**：纠错评测按可评估二分类系统重建。金标迁移到 `gold/`：125 条候选（6 类正例 73 + 负例 52）经 `build_sample.py` 固定种子 20261221 分层抽 10 条/类 + 负例 40、打乱编号 S001–S100 并冻结（`sample_ids.json` 含 `items_sha256`）；标注者 A（构建者）与 B（独立上下文，只见盲测句与规范）各标 100 条，Cohen's κ=1.000（Landis & Koch 几乎完全一致，样本偏易），A/B 类别分歧 2 条经仲裁归 R 并留理由（`adjudicated.jsonl`）；`correction_gate.py` 改为 6 类标签（ArtOrDet / Nn_SVA / Prep / Wci / Wform / R）；新增 `score_agreement.py`（κ + 1000 次 bootstrap CI + 逐类一致率）、`evaluate_corrector.py`（P 100.0% / R 86.7% / F0.5 0.970，95% CI 见 `results/metrics.json`）、`make_report.py`（`results/report.md`、`confusion_matrix.svg`、`agreement_by_type.svg`）；`gold/README.md` 写明标注规范、抽样与局限；测试替换为 `test_score_agreement.py`（κ 已知样例）、`test_evaluate.py`（构造 TP/FP/FN 验 P/R/F0.5）、`test_correction_eval.py`（冻结/标注/产物一致性）；CI 校验四份 `--check`。
- **v1.5.0**：纠错量化评测与一键导入。新增 100 条人工标注金标集 `eval/correction_gold.json`（应纠 60 / 不纠 40，9 类错误）、纠错决策层 `scripts/correction_gate.py` 与评测脚本 `scripts/eval_correction.py`（Wilson 95% CI、分类别召回、平凡基线对照），规则基线 precision 100.0%、recall 93.3%、F1 0.966，报告 `eval/correction_report.md` 由 CI `--check` 校验；新增 `scripts/push_reviewlog.py`，把 `reviewlog.csv` 逐行转成符合作品一 Event 契约（v0.2.0，payload 白名单 + `event_key` 幂等）的事件 `POST /api/emit`（payload 仅 `category` G/V/S 与 `score`；默认仅回环地址、绕开系统代理；支持 `--dry-run` / `--user-id`；实测真实后端 4 行入库、重复导入不重复记账）；`tests/test_privacy.py` 放行该脚本并断言其回环限制；README 增「纠错评测」「一键导入」两节，`references/correction.md` 与 `references/note-activation.md` 同步；dist 纳入 `eval/` 与新增脚本共 35 个文件；测试 87 → 113 项。**评测数字已于 2026-12-21 撤回，见上表。**
- **v1.4.2**：全仓口径核对。README 修正笔记侧场景标签数与全量场景标签数（91 张 / 7.5%、5565 张 / 83.1%）；`SKILL.md` 与 `part3-angle-framework.md` 的取卡示例由 `--topic` 改为 `--atlas-topic`（配抽题返回的 `atlas_scene`）；`merge_atlas.py` 文档与 `activation_deck_atlas.json` 的 `meta.note` 更新为 describe 由关键词挑出 136 张；`PRIVACY.md` 补状态文件字段，`THIRD_PARTY_NOTICES.md` 补 describe 来源；`references/scenes.md` 新增五场景与卡库 scene id 对照表，`references/activation.md` 补卡字段 `conf` 并标明 1235 条去重后为 1220 张卡；`package_skill.py` 将 `PRIVACY.md` 打入 dist（29 个文件）；新增 `tests/test_docs.py` 锁定文档数字与卡库/题库统计一致；测试 80 → 87 项。
- **v1.4.1**：隐私条款成文并加测试守护。新增 `PRIVACY.md`（数据流向、三类落盘文件、分享前处理、完整性校验）；`tests/test_privacy.py` 断言导出 CSV 表头恒为五列元数据、样例口语原文不出现在导出文件、多余原文字段被丢弃，并对 `scripts/` 做 AST 检查确保无网络模块；新增 `scripts/make_checksums.py` 与 `SHA256SUMS`（覆盖发布文件与 dist 包哈希，CI 校验同步）；测试 68 → 80 项。
- **v1.4.0**：修复标签与检索链路。`describe` 桶原来 14 张全是"影响/惊讶/特征"类抽象表达，现改为只按外貌、材质、气味、性格关键词打标（笔记侧 7 张），并由 Word Atlas 补 136 张搭配，`describe` 合计 143 张；`draw_part3.py` 改为输出 `atlas_topic` 并用 `--atlas-topic` 精确过滤（原 `--topic` 文本匹配在 233 个话题中仅 39.9% 命中）；新增 `build_full_deck.py` 固化全量卡库，纯文本宿主回退路径的卡量从十几张升到与脚本路径一致；新增可选激活状态文件（`record_activation.py` + `retrieve_cards.py --state`）；`retrieve_cards.py` 增 `--strict-topic` 告警与 `--atlas-topic`；README 补各场景卡数与来源明细、Part 3 题库口径、客户端模型依赖说明；测试 45 → 68 项。
- **v1.3.1**：删除不属于 Skill 形态的附属指令文本与相关渠道说明，`references/research.md` 同步去掉对应条目；dist 重打包，文件数 25 → 24。
- **v1.3.0**：卡库扩容与 Part 3 观点层。新增 Word Atlas 场景卡库（5474 张，CC BY 4.0，场景标签覆盖率 7.5% → 83.1%）；新增 Part 3 题库与话题索引（1351 题 / 233 话题，按提问形式分 part3 / part1 / unsure 三层，默认只抽 part3）、原创观点角度框架、`draw_part3.py`；`build_activation_deck.py` 默认源路径由写死的 v8 绝对路径改为 v9 相对定位并给出缺失提示；`retrieve_cards.py` 增加场景校验、`--n` 上限、`--no-atlas`、`--list-scenes`；`export_reviewlog.py` 对未知类别告警并自动创建输出目录；新增 40 项 unittest 与 CI。
- **v1.2.1**：新增 `references/speaking-elements.md`，把 78 条市面元素中属口语陪练范畴的部分逐条落到现状与处置。`SKILL.md` 必读表、本文件结构树各增加一行指向该文件，工作流逻辑不变。
- **v1.2.0**：雅思真题表达纳入正式激活来源。每个场景桶按三本笔记轮转排列，扩充雅思 Part 2 / Part 3 场景关键词；`retrieve_cards.py` 增加 `--book 雅思真题拓展词组` 定向抽取。当前雅思书目中已打场景标签 32 张（旅行 7 / 面试 3 / 日常 4 / Part 3 13 / Part 2 5）。
- **v1.1.0**：加入固定表达主动激活闭环（`activation.md` + 卡库 + 建库与抽卡脚本）。
- **v1.0.0**：场景开局、对话内纠错、表达升级、听不懂救援、复习日志导出五项主干。
