# 场景化英语口语陪练 Skill

标准 Agent Skill：把文件夹装进支持 `SKILL.md` 的客户端，AI 按场景开场、在对话内纠错、给地道表达替换、听不懂时降级救援，并把笔记里的固定表达与 Word Atlas 话题搭配在对话中逼出来用；需要练雅思 Part 3 时另有抽题 + 观点角度的一条路径。与「雅思遗忘体检」相互独立，仅以一份 CSV 数据格式对接。

## 做什么

通用 AI 能陪聊，但开场无锚点、说错不纠或只纠文字、给不出更地道的说法；付费口语 App 体系完整，年费数百至上千元（二手参考，未做一手比价，依据见 `references/research.md`）。本 Skill 覆盖中间这一段：

- **场景开局**：开场发布场景名与领域、双方角色、一句 Can-Do 目标、3 个关键语块，不以"今天想聊什么"开场。
- **固定表达主动激活**（核心机制）：卡库 6694 张，其中 5566 张带场景标签（83.1%），对话走到卡的触发时机时主动铺情境，用户先提取、说不出再逐级提示，同一表达跨两个话题都用对才算激活。
- **Part 3 观点陪练**：从 1351 题的题库抽抽象讨论题，用原创角度框架给论证方向，再用命中话题的搭配落到英文表达。
- **对话内纠错**：给正确说法 + 一句理由 + 引导重说，只纠影响理解的错误。
- **表达升级**：给地道语块替换 + 语域标注（正式 / 中性 / 随意）+ 例句。
- **听不懂救援**：降速、换说法、给中文提示，并教 `Could you rephrase that?` 一类自救话术。
- **复习闭环**：错误清单与激活进度导出为「雅思遗忘体检」可导入的 CSV，由 FSRS-5 排期复习。导入/导出需用户手动触发，两个作品之间没有自动同步。

首发五场景：雅思 Part 1 快问快答、Part 2 人物卡、Part 2 抽象物品卡、Part 3 思辨、生活应急（旅行 / 职场 / 服务）。

## 卡库构成

两份卡库合并检索，`scripts/retrieve_cards.py` 会同时装载：

| 来源 | 张数 | 场景标签 | 说明 |
|---|---|---|---|
| 作品一三本笔记（`activation_deck.json`） | 1220 | 92（7.5%） | 英语重点短语 149 / 六级真题核心词组 798 / 雅思真题拓展词组 273，其余 1128 张无场景标签，落 general 桶 |
| Word Atlas 搭配（`activation_deck_atlas.json`） | 5474 | 5474（100%） | CC BY 4.0，CEFR B1–C2 且带搭配的词条，按 19 个话题归入四个场景 |
| 合计 | 6694 | 5566（83.1%） | 按 en 去重，两份卡库零重复 |

合并后按场景的卡量：travel 295 / interview 366 / daily 1885 / cambridge_part3 3006 / describe 14。`describe`（人物与物品描述）在 Word Atlas 的话题体系里没有对应分类，保持原有 14 张，不扩容。

## 主动激活怎么落地

作品一三本笔记只有英文 + 中文释义，没有语境，认得但开不了口；把被动词汇变主动需要提取练习 + 语境化（`references/research.md`）。实现路径：

1. `scripts/build_activation_deck.py` 把作品一 v9 源文件里的三本笔记编译成带触发时机的卡库；
2. `scripts/merge_atlas.py` 把 Word Atlas 的话题分类与搭配编译成带场景标签的卡库；
3. `scripts/retrieve_cards.py` 按当前场景 / 话题 / 来源取卡，每张卡带 `hint`（何时该用）；
4. 对话中按 `hint` 铺情境，用户先说，说不出再按"中文锚点 → 首字母 → 半成品 → 完整答案"逐级提示，每级留一次补说机会；
5. 记录成功提取次数，跨话题用对才降频；靠提示才说出的下次优先复现。

规则细节见 `references/activation.md`。

## Part 3 观点陪练

1. `scripts/draw_part3.py --random --n 1` 抽题。题库 1351 题 / 233 话题，按提问形式分三层：part3 272 题（抽象讨论）、part1 845 题（个人化事实提问）、unsure 234 题。默认只抽 part3，避免抽到 `Do you have a lot of furniture in your home?` 这类个人题。
2. 按返回的 `direction` 查 `references/part3-angle-framework.md`，给 2–3 个中文角度 + 一个论证套路。
3. `scripts/retrieve_cards.py --scene cambridge_part3 --topic <topic>` 取该话题搭配，埋进对话让用户用出来。
4. 收尾按 CSV 格式导出复习日志。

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

## 元宝

元宝不支持直接导入本地 `SKILL.md` 文件夹，两条路径：

1. **指令版（未实测）**：把 `assets/yuanbao-agent-prompt.md` 粘进元宝"专属智能体"的设定描述。本仓库只提供文本，未在元宝客户端做过验证，脚本与卡库用不上。
2. **Skill 包上架**：走元宝开放平台，需企业资质认证。仓库结构可直接作为上传包，入口为 `SKILL.md`。

## 与作品一的关系

两个独立作品，不共享代码、不互相引用界面，仅以 CSV 单向对接，且导入导出需人工触发：

```
对话内纠错 → 复盘错误清单 → export_reviewlog.py → reviewlog.csv
                                                        ↓
                                  雅思遗忘体检 手动导入 → FSRS-5 排期复习
```

- 作品一「雅思遗忘体检」：<https://github.com/Miluoso/ielts-forgetting-kt>，负责错句间隔复习、挖空 / 出题、笔记管理。
- 本 Skill 负责场景对话、纠错、表达升级、救援、导出。

CSV 五列：`user_id,item_id,gap_days,outcome,category`。生成示例：

```bash
python3 scripts/export_reviewlog.py --demo --out /tmp/reviewlog.csv
```

## 文件结构

```
scene-speaking-coach/
├── SKILL.md                          主入口：触发条件、工作流、part3-drill、能力边界
├── README.md                         本文件
├── LICENSE                           MIT
├── THIRD_PARTY_NOTICES.md            第三方素材来源、许可与改动记录
├── references/
│   ├── scenes.md                     场景库（五场景 + 难度分级 + 自建场景）
│   ├── correction.md                 纠错协议（三层错误 + 四步 + 错误清单）
│   ├── upgrade.md                    表达升级（语块库 + 语域标注）
│   ├── rescue.md                     听不懂救援（四步 + 应急话术库）
│   ├── activation.md                 主动激活协议（埋点 → 先提取 → 分级提示 → 跨场景判定）
│   ├── activation_deck.json          作品一三本笔记卡库（1220 张）
│   ├── activation_deck_atlas.json    Word Atlas 搭配卡库（5474 张，CC BY 4.0）
│   ├── note-activation.md            CSV 导出格式 + 标签树
│   ├── part3-questions.json          Part 3 题库（1351 题，带 tier 分层）
│   ├── part3-topics-index.json       话题 → 场景 + 题量
│   ├── part3-angle-framework.md      原创观点角度与论证套路
│   ├── speaking-elements.md          口语专属元素（78 条元素中属口语陪练部分的落地状态）
│   └── research.md                   研究依据与数据口径
├── scripts/
│   ├── build_activation_deck.py      作品一笔记 → 卡库
│   ├── merge_atlas.py                Word Atlas → 场景卡库
│   ├── retrieve_cards.py             按场景 / 书目 / 话题取卡
│   ├── prepare_part3.py              第三方题库 → 带 tier 的题面数据
│   ├── draw_part3.py                 按话题抽 Part 3 题
│   ├── export_reviewlog.py           导出作品一可导入 CSV
│   └── package_skill.py              打包 dist 并做一致性校验
├── tests/                            unittest：卡库、抽卡、CSV、题库、dist 一致性
├── .github/workflows/tests.yml       CI：Python 3.9 / 3.11 / 3.12
└── assets/
    └── yuanbao-agent-prompt.md       元宝专属智能体设定文本

dist/scene-speaking-coach.zip         与仓库文件逐字节一致的打包
```

## 校验

```bash
python3 -m unittest discover -s tests -t tests -v    # 44 个断言组
python3 scripts/package_skill.py --check             # dist 与仓库一致性
```

CI 在三个 Python 版本上跑同一套测试，并冒烟全部脚本命令。

## 能力边界

- 不做音素级发音打分（无 ASR / GOP 管线），只做语言层、语用层纠错。
- 不承诺实时延迟指标，取决于宿主语音通道。
- 笔记归类用规则 + 标签树，不额外接小模型。
- 不自建记忆库与账号体系，复习交给作品一；两端导入导出为手动触发。
- 不做零基础启蒙，不替代真人，不做考试分数认证。
- 1 / 3 / 7 天延时复现依赖宿主定时任务，Skill 自身不能主动推送。
- `describe` 场景只有 14 张卡，词库不覆盖该话题，激活靠话题而非数量。
- 元宝指令版未在客户端实测，仅提供文本。

## 版本记录

- **v1.3.0**：卡库扩容与 Part 3 观点层。新增 Word Atlas 场景卡库（5474 张，CC BY 4.0，场景标签覆盖率 7.5% → 83.1%）；新增 Part 3 题库与话题索引（1351 题 / 233 话题，按提问形式分 part3 / part1 / unsure 三层，默认只抽 part3）、原创观点角度框架、`draw_part3.py`；`build_activation_deck.py` 默认源路径由写死的 v8 绝对路径改为 v9 相对定位并给出缺失提示；`retrieve_cards.py` 增加场景校验、`--n` 上限、`--no-atlas`、`--list-scenes`；`export_reviewlog.py` 对未知类别告警并自动创建输出目录；新增 40 项 unittest 与 CI。
- **v1.2.1**：新增 `references/speaking-elements.md`，把 78 条市面元素中属口语陪练范畴的部分逐条落到现状与处置。`SKILL.md` 必读表、本文件结构树各增加一行指向该文件，工作流逻辑不变。
- **v1.2.0**：雅思真题表达纳入正式激活来源。每个场景桶按三本笔记轮转排列，扩充雅思 Part 2 / Part 3 场景关键词；`retrieve_cards.py` 增加 `--book 雅思真题拓展词组` 定向抽取；元宝埋点词表改为雅思优先。当前雅思书目中已打场景标签 32 张（旅行 7 / 面试 3 / 日常 4 / Part 3 13 / Part 2 5）。
- **v1.1.0**：加入固定表达主动激活闭环（`activation.md` + 卡库 + 建库与抽卡脚本）。
- **v1.0.0**：场景开局、对话内纠错、表达升级、听不懂救援、复习日志导出五项主干。

## 第三方素材

Word Atlas 词库与 Part 3 题库的来源、许可、署名与实际改动见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。词库内容为 CC BY 4.0，署名 `Word Atlas contributors`。

## 设计依据

基于《AI 英语口语场景化陪练 Skill 立项调研与产品规划书》v1.0 的功能方案。研究数据与口径见 `references/research.md`；其中市场规模与部分痛点为二手引用，只取方向性结论。

## License

MIT（第三方数据另按各自许可，见 `THIRD_PARTY_NOTICES.md`）
