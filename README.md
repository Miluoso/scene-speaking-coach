# 场景化英语口语陪练 Skill

一个标准 Agent Skill：装进支持 SKILL.md 的客户端，就能把任意 AI 变成一个带场景、会纠错、会给地道表达、听不懂能求助的口语教练。独立于「雅思遗忘体检」，两者只靠一份 CSV 数据格式对接。

## 它做什么

免费 AI 口语能陪聊但不会教：开场只会问"今天想聊什么"，说完不知道错在哪，想要更地道的表达没人给，听不懂时干着急。付费 App 补了体系但一年几百上千元。

这个 Skill 补中间那一段：

- **场景引擎**：开场发布场景 + 角色 + Can-Do 目标 + 关键语块，不给"想聊什么"这种开放题，治话题漂流；
- **笔记固定表达主动激活（核心）**：把作品一三本短语笔记里认得却说不出的固定表达（`in advance`、`to be fair`、`be detrimental to` 等共 1220 条去重表达：英语重点短语 149 / 六级真题核心词组 798 / 雅思真题拓展词组 273）编成激活卡，在场景对话的恰当时机主动铺情境让用户用出来，先提取后给答案、分级提示，同一表达跨两个话题都用对才算激活。雅思真题表达是正式激活来源，不是附录。这是把被动词汇变主动词汇的关键，详见下文；
- **对话内纠错**：显性给正确说法 + 一句理由 + 引导重说，只纠影响理解的错误，不把对话变批改课；
- **表达升级**：给地道语块替换 + 语域标注（正式 / 中性 / 随意），把平淡表达换成能用的主动表达；
- **听不懂救援**：降速、换说法、给中文提示，再教用户用 `Could you rephrase that?` 这类话术自救；
- **复习闭环**：把错误和激活进度导出成「雅思遗忘体检」可导入的 CSV，交给作品一的 FSRS-5 安排间隔复习。

### 为什么笔记里的固定表达"用不出来"，怎么解决

作品一三本短语笔记只有英文 + 中文释义，没有语境，用户认得但开不了口。仅靠重复接触不会把被动词汇变主动，必须做提取练习 + 语境化（立项书模块⑤，依据见 `research.md`）。本 Skill 的做法：

1. `scripts/build_activation_deck.py` 把三本笔记编译成带触发时机的激活卡库 `references/activation_deck.json`（1220 条去重表达：英语重点短语 149 / 六级真题 798 / 雅思真题 273）；
2. 对话中 `scripts/retrieve_cards.py` 按当前场景/话题取卡，教练主动铺一句贴合话题的情境，请用户用出来；
3. 用户先说，说不出再逐级给提示（中文 → 首字母 → 半成品 → 完整答案），每级留补说机会；
4. 记录成功提取次数，同一表达要在两个不同话题里都用对才算激活，降频；给答案才说出的下次优先复现。

规则细节见 `references/activation.md`。用户更新作品一笔记后重跑编译脚本即可刷新卡库。

首发五场景：雅思 Part 1 快问快答、Part 2 人物卡、Part 2 抽象物品卡、Part 3 思辨、生活应急（旅行 / 职场 / 服务）。

## 装哪里

这是标准 Agent Skill（一个含 `SKILL.md` 的文件夹），能装进任何支持这套格式的客户端。常见装法：

Claude Code / CodeBuddy / Cursor / Codex 等，把仓库克隆到 skills 目录即可：

```bash
# Claude Code（个人全局）
git clone https://github.com/Miluoso/scene-speaking-coach.git ~/.claude/skills/scene-speaking-coach

# CodeBuddy
git clone https://github.com/Miluoso/scene-speaking-coach.git ~/.codebuddy/skills/scene-speaking-coach
```

或用 skills CLI：

```bash
npx skills add Miluoso/scene-speaking-coach --skill scene-speaking-coach
```

装好后，对话里说"练雅思口语""我要练机场值机场景""纠正我这句"就会触发。

不想克隆的话，`dist/scene-speaking-coach.zip` 是同一份内容打包，解压到 skills 目录即可。

## 关于元宝

元宝用户**不能**直接导入本地 `SKILL.md` 文件夹。要让元宝用上，两条路：

1. **现在就能用（免费）**：把 `assets/yuanbao-agent-prompt.md` 的内容粘进元宝"专属智能体"的设定描述，建一个智能体，用元宝自带的语音通话练。这是把 Skill 的指令灌进元宝，能用但脚本 / 资源用不上，属于指令版。
2. **正式上架（有门槛）**：走元宝开放平台上传 Skill 包，需要企业资质认证，个人过不去。本仓库的结构可直接作为上传用的包（入口就是 `SKILL.md`），将来有主体了能提测。

## 和作品一的关系

两个独立作品，不共享代码、不互相引用界面，只靠 CSV 格式单向对接：

```
本 Skill 对话内纠错  →  复盘错误清单  →  export_reviewlog.py  →  reviewlog.csv
                                                                    ↓
                                              雅思遗忘体检 导入  →  FSRS-5 排期复习
```

- 作品一「雅思遗忘体检」：<https://github.com/Miluoso/ielts-forgetting-kt>，负责错句间隔复习、挖空 / 出题、笔记管理。
- 本 Skill 负责场景对话、纠错、表达升级、救援、导出。

`scripts/export_reviewlog.py` 生成作品一可导入的五列 CSV（`user_id,item_id,gap_days,outcome,category`）。测试：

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
│   ├── activation.md                主动激活协议（埋点→先提取→分级提示→跨场景判定）
│   ├── activation_deck.json         激活卡库（1220 条去重：重点短语 149 / 六级 798 / 雅思真题 273，场景桶三本轮转）
│   ├── note-activation.md           CSV 导出格式 + 标签树
│   ├── speaking-elements.md         口语专属元素（从创新点清单 78 条抽取的元素级落地状态与能力边界）
│   └── research.md                  研究依据与数据口径
├── scripts/
│   ├── build_activation_deck.py     作品一笔记 → 激活卡库
│   ├── retrieve_cards.py            按场景/话题取卡供埋点
│   └── export_reviewlog.py          导出作品一可导入 CSV
└── assets/
    └── yuanbao-agent-prompt.md      元宝专属智能体设定文本（含主动激活规则）

dist/scene-speaking-coach.zip        同内容打包，解压即用
```

## 能力边界（不夸大）

- 不做音素级发音打分（无 ASR / GOP 管线），语言层语用层可纠。
- 不承诺实时延迟指标，取决于宿主语音通道。
- 笔记归类用大模型按标签树做，不额外接小模型。
- 不自建记忆库，复习交给作品一。
- 不做零基础启蒙，不替代真人，不做考试分数认证。

## 版本记录

- v1.2.1：新增 `references/speaking-elements.md`，把《创新点清单》78 条市面元素中属于口语陪练的部分逐条落到"现状 + 处置"（✅ 已实现 / 🔧 部分实现 / ⏸ 能力边界 / ❌ 不搬），发音打分与评分类元素的能力边界有了元素级出处。SKILL.md 必读表与本文件结构树各加一行指向该文件，逻辑无变动。
- v1.2.0：把雅思真题表达纳入正式激活来源。此前雅思卡虽在卡库里，但全被压在 `general` 桶尾部、场景标签只有 7 张，检索取前 N 张时永远抽不到，实际只激活了常见短语。本版重排每个场景桶为三本轮转、扩充雅思 Part 2/Part 3 场景关键词，`retrieve_cards.py` 增加 `--book 雅思真题拓展词组` 定向抽取，元宝埋点词表改为雅思优先。现在每个场景的候选卡都含雅思真题表达。
- v1.1.0：加入固定表达主动激活闭环。
- v1.0.0：场景、纠错、表达升级、救援、复习日志导出五项主干。

## 设计依据

基于《AI 英语口语场景化陪练 Skill 立项调研与产品规划书》v1.0 的调研与功能方案。研究数据与口径见 `references/research.md`，其中市场规模与部分痛点为二手引用，只取方向性结论，不作承诺。

## License

MIT
