# 场景化英语口语陪练 Skill

标准 Agent Skill：把文件夹装进支持 `SKILL.md` 的客户端，AI 按场景开场、在对话内纠错、给地道表达替换、听不懂时降级救援，并把笔记里的固定表达在场景对话中逼出来用。与「雅思遗忘体检」相互独立，仅以一份 CSV 数据格式对接。

## 做什么

通用 AI 能陪聊，但开场无锚点、说错不纠或只纠文字、给不出更地道的说法；付费口语 App 体系完整，年费数百至上千元（依据见 `references/research.md`）。本 Skill 覆盖中间这一段：

- **场景开局**：开场发布场景名与领域、双方角色、一句 Can-Do 目标、3 个关键语块，不以"今天想聊什么"开场。
- **固定表达主动激活**（核心机制）：把三本短语笔记编译成 1220 张激活卡（英语重点短语 149 / 六级真题核心词组 798 / 雅思真题拓展词组 273），对话走到卡的触发时机时主动铺情境，用户先提取、说不出再逐级提示，同一表达跨两个话题都用对才算激活。
- **对话内纠错**：给正确说法 + 一句理由 + 引导重说，只纠影响理解的错误。
- **表达升级**：给地道语块替换 + 语域标注（正式 / 中性 / 随意）+ 例句。
- **听不懂救援**：降速、换说法、给中文提示，并教 `Could you rephrase that?` 一类自救话术。
- **复习闭环**：错误清单与激活进度导出为「雅思遗忘体检」可导入的 CSV，由 FSRS-5 排期复习。

首发五场景：雅思 Part 1 快问快答、Part 2 人物卡、Part 2 抽象物品卡、Part 3 思辨、生活应急（旅行 / 职场 / 服务）。

## 主动激活怎么落地

三本短语笔记只有英文 + 中文释义，没有语境，认得但开不了口；把被动词汇变主动需要提取练习 + 语境化（`references/research.md`）。实现路径：

1. `scripts/build_activation_deck.py` 把三本笔记编译成带触发时机的卡库 `references/activation_deck.json`；
2. `scripts/retrieve_cards.py` 按当前场景 / 话题 / 书目取卡，每张卡带 `hint`（何时该用）；
3. 对话中按 `hint` 铺情境，用户先说，说不出再按"中文锚点 → 首字母 → 半成品 → 完整答案"逐级提示，每级留一次补说机会；
4. 记录成功提取次数，跨话题用对才降频；靠提示才说出的下次优先复现。

规则细节见 `references/activation.md`。笔记更新后重跑编译脚本即可刷新卡库。

卡库现状（`activation_deck.json` 的 `meta.stats`）：条目 1235，去重 1220，重复 15；按场景桶 travel 15 / interview 11 / daily 15 / cambridge_part3 37 / describe 14 / general 1128，已打场景标签 92 条。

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

`dist/scene-speaking-coach.zip` 是同一份内容打包，解压到 skills 目录效果相同。

装好后说"练雅思口语""我要练机场值机场景""纠正我这句"即触发。

## 元宝

元宝不支持直接导入本地 `SKILL.md` 文件夹，两条路径：

1. **指令版（免费）**：把 `assets/yuanbao-agent-prompt.md` 粘进元宝"专属智能体"的设定描述，用元宝自带语音通话练。脚本与卡库用不上。
2. **Skill 包上架**：走元宝开放平台，需企业资质认证。仓库结构可直接作为上传包，入口为 `SKILL.md`。

## 与作品一的关系

两个独立作品，不共享代码、不互相引用界面，仅以 CSV 单向对接：

```
对话内纠错 → 复盘错误清单 → export_reviewlog.py → reviewlog.csv
                                                        ↓
                                  雅思遗忘体检 导入 → FSRS-5 排期复习
```

- 作品一「雅思遗忘体检」：<https://github.com/Miluoso/ielts-forgetting-kt>，负责错句隔复习、挖空 / 出题、笔记管理。
- 本 Skill 负责场景对话、纠错、表达升级、救援、导出。

CSV 五列：`user_id,item_id,gap_days,outcome,category`。生成示例：

```bash
python3 scripts/export_reviewlog.py --demo --out /tmp/reviewlog.csv
```

## 文件结构

```
scene-speaking-coach/
├── SKILL.md                         主入口：触发条件、五步工作流、能力边界
├── README.md                        本文件
├── LICENSE                          MIT
├── references/
│   ├── scenes.md                    场景库（五场景 + 难度分级 + 自建场景）
│   ├── correction.md                纠错协议（三层错误 + 四步 + 错误清单）
│   ├── upgrade.md                   表达升级（语块库 + 语域标注）
│   ├── rescue.md                    听不懂救援（四步 + 应急话术库）
│   ├── activation.md                主动激活协议（埋点 → 先提取 → 分级提示 → 跨场景判定）
│   ├── activation_deck.json         激活卡库（1220 条去重，场景桶三本轮转）
│   ├── note-activation.md           CSV 导出格式 + 标签树
│   ├── speaking-elements.md         口语专属元素（78 条元素中属口语陪练部分的落地状态）
│   └── research.md                  研究依据与数据口径
├── scripts/
│   ├── build_activation_deck.py     三本笔记 → 激活卡库
│   ├── retrieve_cards.py            按场景 / 书目取卡
│   └── export_reviewlog.py          导出作品一可导入 CSV
└── assets/
    └── yuanbao-agent-prompt.md      元宝专属智能体设定文本

dist/scene-speaking-coach.zip        同内容打包，解压即用
```

## 能力边界

- 不做音素级发音打分（无 ASR / GOP 管线），只做语言层、语用层纠错。
- 不承诺实时延迟指标，取决于宿主语音通道。
- 笔记归类用大模型按标签树完成，不额外接小模型。
- 不自建记忆库与账号体系，复习交给作品一。
- 不做零基础启蒙，不替代真人，不做考试分数认证。
- 1 / 3 / 7 天延时复现依赖宿主定时任务，Skill 自身不能主动推送。

## 版本记录

- **v1.2.1**：新增 `references/speaking-elements.md`，将《创新点清单》78 条市面元素中属口语陪练范畴的部分逐条落到现状与处置（已实现 / 部分实现 / 能力边界 / 不搬），发音与评分类元素的能力边界有了元素级出处。`SKILL.md` 必读表、本文件结构树各增加一行指向该文件，工作流逻辑不变。
- **v1.2.0**：雅思真题表达纳入正式激活来源。每个场景桶按三本笔记轮转排列，扩充雅思 Part 2 / Part 3 场景关键词；`retrieve_cards.py` 增加 `--book 雅思真题拓展词组` 定向抽取；元宝埋点词表改为雅思优先。当前雅思书目中已打场景标签 32 张（旅行 7 / 面试 3 / 日常 4 / Part 3 13 / Part 2 5），各场景候选卡均含雅思真题表达。
- **v1.1.0**：加入固定表达主动激活闭环（`activation.md` + 卡库 + 建库与抽卡脚本）。
- **v1.0.0**：场景开局、对话内纠错、表达升级、听不懂救援、复习日志导出五项主干。

## 设计依据

基于《AI 英语口语场景化陪练 Skill 立项调研与产品规划书》v1.0 的功能方案。研究数据与口径见 `references/research.md`；其中市场规模与部分痛点为二手引用，只取方向性结论。

## License

MIT
