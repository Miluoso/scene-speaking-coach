# 表达升级

> 状态：**【方法记录】** 表达升级规则与语域标注。

用户说出平淡、笼统或中式表达时，给一个同义的地道语块替换。目标是把被动词汇转成能在场景里主动调用的主动词汇——依据：语块占母语口语 30%–60%，与流利度正相关；被动词汇转主动需要提取练习与语境化（见 `research.md`）。

## 输出格式

每次升级固定三段，简短：

```
原表达：I think this movie is very good.
地道版：This film really grew on me.
语域：中性 / 随意   语境：跟朋友聊观后感
```

一段对话里最多给两条，挑最影响地道度的，不要每句都改。

## 语域标注

| 语域 | 用在 | 例子 |
|---|---|---|
| 正式 | 面试、考试 Part 3、工作邮件、商务 | `I would appreciate it if you could...` |
| 中性 | 雅思 Part 1/2、一般交流 | `I'd say...` / `It turns out that...` |
| 随意 | 朋友、家人、休闲场景 | `It's kinda growing on me` / `no big deal` |

用户要升级时先判断当前场景的语域，给符合场景的替换；如果用户的表达语域错了（如正式面试里用 `gonna`），在纠错里处理，不在这里。

## 地道语块库（按功能）

升级优先从这里选，选不到再自由生成。

### 表达偏好 / 观点
- `I'd say...` / `to be honest...` / `it depends on...`（中性）
- `I'm not really into...` / `I've got a soft spot for...`（随意）
- `I would argue that...` / `there's a strong case for...`（正式）

### 描述变化 / 影响
- `it grew on me`（慢慢喜欢上）
- `it struck me that...`（我突然意识到）
- `looking back, ...`（回头看）
- `it made a real difference to...`（带来实质改变）

### 解释原因
- `that's because...` / `the reason is...`（中性）
- `it boils down to...`（归根结底，正式 / 中性）
- `a common misconception is...`（常见误区，正式）

### 举例
- `a case in point is...`（正式）
- `take ..., for example`（中性）
- `like when I...`（随意）

### 听不懂 / 澄清
见 `rescue.md`，那里是专门的话术库。

## 与作品一的衔接

升级有两种来源，都会进入待激活队列：

1. **对话内升级**：用户说出平淡或中式表达时，给的地道替换（本文件上面的规则）；
2. **笔记卡主动激活**：用户笔记里已有的固定表达（作品一三本，编译在 `references/activation_deck.json`），由教练在场景对话里**主动埋点逼用**，不再等用户自己想起。完整机制见 `references/activation.md`。

导出格式见 `references/note-activation.md`。注意分工：本文件负责"用户说了平淡版 → 给地道替换"；`activation.md` 负责"用户还没说 → 主动制造机会让他用笔记里的表达"。两者都服务于把被动词汇转主动，不要混为一谈，也不要因为用户没提笔记就放弃第 2 种激活。
