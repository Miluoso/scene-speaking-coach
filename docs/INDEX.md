# 文档导航

> 三态标记：**【当前有效】** 结论现在成立 ｜ **【历史快照·结论已撤回】** 结论已撤回，仅作追溯 ｜ **【方法记录】** 只描述方法或规范，不主张结论

## 统一背景（各篇共同前提，正文不再重复）

**项目**：场景化英语口语陪练 Agent Skill，入口 `SKILL.md`；主机是支持 `SKILL.md` 的客户端，宿主模型负责对话本身，本仓库提供场景、卡库、协议、脚本与评测。

**卡库口径**：检索与纯文本宿主都读全量卡库 `references/activation_deck_full.json`（卡库 6694 张，其中 5565 张带场景标签（83.1%））。两份源卡库：作品一三本笔记 1220 张（场景标签 91 张，7.5%）、Word Atlas 搭配 5474 张（CC BY 4.0，场景标签 100%），按 `en` 去重零重复。场景桶 id 固定为 `cambridge_part3` / `daily` / `interview` / `travel` / `describe` / `general`；`general` 为无场景标签的通用表达，各场景兜底。

**评测口径**：纠错判定（该不该纠 + 6 类错误标签 `ArtOrDet` / `Nn_SVA` / `Prep` / `Wci` / `Wform` / `R`）在 `gold/` 的 100 条冻结样本上测（该纠 60 / 不纠 40，6 类各 10，种子 20261221）。被测对象是 `scripts/correction_gate.py`，即规则参考基线，不调用任何模型；宿主模型的输出需在同一金标上替换 `judge` 复测。标注者为 A（样本构建者）与 B（独立上下文），均为 AI，无真人标注者。

**合规**：第三方素材的来源、许可与改动见 `THIRD_PARTY_NOTICES.md`；数据流向与落盘边界见 `PRIVACY.md`。

**术语**：`卡库` 未加限定时指全量卡库；`场景标签` 指卡上的 `scene` 字段且不等于 `general`；`主动激活` 指累计 3 次成功提取且跨 2 个场景；`规则参考基线` 指 `correction_gate.py` 的词表规则，不是模型；`冻结样本`/`金标` 指 `gold/sample_ids.json` 锁定的 100 条；`一键导入桥` 指 `scripts/push_reviewlog.py`；`作品一` 指 <https://github.com/Miluoso/ielts-forgetting-kt>。

## 状态总表

| 文档 | 一句话 | 状态 |
|---|---|---|
| [README](../README.md) | **主结论入口**：定位、当前有效结果表、方法与数据、评估与证伪、复现 | **【当前有效】** |
| [results/report.md](../results/report.md) | **主结论（评测）**：100 条冻结金标上的 P / R / F0.5 与 κ、分类别召回、漏报清单、局限 | **【当前有效】** 限定于本集，样本偏易 |
| [gold/README.md](../gold/README.md) | 评测金标规范：抽样与冻结、6 类标签定义、不纠的情形、标注者与日期、仲裁规则 | **【方法记录】** |
| [references/correction.md](../references/correction.md) | 纠错协议：三层错误、四步纠错、错误清单格式；量化基准引用 `results/report.md` | **【方法记录】** |
| [references/activation.md](../references/activation.md) | 主动激活协议：埋点、分级提示、跨场景激活判定与状态文件 | **【方法记录】** |
| [references/note-activation.md](../references/note-activation.md) | 复习日志导出：CSV 五列、标签树、Event 契约映射（一键导入桥） | **【方法记录】** |
| [references/scenes.md](../references/scenes.md) | 场景库：首发五场景、难度分级、自建场景、场景与卡库 scene id 对照 | **【方法记录】** |
| [references/upgrade.md](../references/upgrade.md) | 表达升级：语块库与语域标注（正式 / 中性 / 随意） | **【方法记录】** |
| [references/rescue.md](../references/rescue.md) | 听不懂救援：四步降级与应急话术库 | **【方法记录】** |
| [references/part3-angle-framework.md](../references/part3-angle-framework.md) | Part 3 原创观点角度与论证套路 | **【方法记录】** |
| [references/speaking-elements.md](../references/speaking-elements.md) | 78 条市面口语元素中属本 Skill 范畴部分的落地状态 | **【方法记录】** |
| [references/research.md](../references/research.md) | 设计依据：痛点、理论、考情与价格锚点；数字均为二手引用，未一手核验 | **【方法记录】** 引用，非自跑 |
| [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) | **版权分级**：Word Atlas（CC BY 4.0）、Part 3 题库（无许可声明）、自有语料 | **【当前有效】** |
| [PRIVACY.md](../PRIVACY.md) | **数据合规**：数据流向、落盘文件、分享前处理、完整性校验 | **【当前有效】** |
| [HISTORY.md](HISTORY.md) | 版本变更全文与撤回记录（v1.5.0 的 9 类评测数字 2026-12-21 撤回） | **【历史快照·结论已撤回】** 替代：`results/report.md` |
| [docs/INDEX.md](INDEX.md) | 本文件：导航、统一背景、状态总表 | **【当前有效】** |

## 建议阅读顺序

| 目的 | 读什么 | 时间 |
|---|---|---|
| 只看结论与数字 | [README](../README.md) §1–§2 | 3 分钟 |
| 看评测怎么做、有什么漏洞 | [results/report.md](../results/report.md) + [gold/README.md](../gold/README.md) | 10 分钟 |
| 看 Skill 怎么在对话里执行 | `SKILL.md` + [references/activation.md](../references/activation.md) + [references/correction.md](../references/correction.md) | 20 分钟 |
| 看数据与版权 | [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) + [PRIVACY.md](../PRIVACY.md) | 5 分钟 |
| 复现评测 | [README](../README.md) §5 + `scripts/evaluate_corrector.py` | 10 分钟 |
| 查历史与撤回 | [HISTORY.md](HISTORY.md) | 按需 |

## 关键标注

- **主结论**：`README.md` §2、`results/report.md`
- **证伪与撤回记录**：`README.md` §4.2、`docs/HISTORY.md` 撤回记录表
- **数据合规与版权**：`PRIVACY.md`、`THIRD_PARTY_NOTICES.md`
- **研究依据（引用，非自跑）**：`references/research.md`
