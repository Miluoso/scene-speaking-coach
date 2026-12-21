# 笔记激活与复习日志导出

> 状态：**【方法记录】** 复习日志导出格式与 Event 契约映射。

口语里说错的句子、想不起来的短语，聊完就忘是本 Skill 要解决的最后一环。做法是把它们导出成「雅思遗忘体检」可导入的复习日志，交给作品一的 FSRS-5 算法安排间隔复习。两个作品独立，只靠这个 CSV 格式对接。

## 导出流程

1. 每轮结束，复盘三件事（错误清单 / 地道升级 / 待激活短语），格式见 `correction.md` 和 `upgrade.md`。
2. 询问用户是否要导出复习日志，得到同意后再生成文件。不要擅自写文件。
3. 用 `scripts/export_reviewlog.py` 生成 CSV，保存到用户指定的路径。
4. 告诉用户：在「雅思遗忘体检」里用拍照导入或数据导入入口加载此 CSV，错误就会进入复习队列。
5. 作品一后端在线（`127.0.0.1:8765`）时，也可用 `scripts/push_reviewlog.py --csv <路径>` 一键导入：逐行转成 Event `POST /api/emit`，只发五列元数据，默认只接受回环地址；`--dry-run` 可先看将要发送的 Event。

## CSV 格式

作品一的导入接口是五列，无表头也可（有表头更稳）：

```
user_id,item_id,gap_days,outcome,category
```

| 字段 | 含义 | 本 Skill 怎么填 |
|---|---|---|
| `user_id` | 用户编号 | 用 0（单用户），或用户自定 |
| `item_id` | 条目编号 | 每个错误句 / 待激活短语一个唯一编号，同一句复用同一编号 |
| `gap_days` | 距上次复习天数 | 首次导出填 0 |
| `outcome` | 结果 | 1 = 本轮用户对了一次（如重说正确），0 = 答错（如重说仍错或未重说） |
| `category` | 错误类别 | 用 `correction.md` 里的英文标签：determiner / noun / preposition / word_order / verb_agreement / tense / collocation / register / transfer |

`outcome` 的判定：复盘清单里"重说 = 已改正"填 1，"仍错 / 未重说"填 0。待激活短语按"本轮是否主动用上"填，用上 1，没用上 0。

作品一收到 CSV 后按 `gap_days` 和 `outcome` 计算记忆状态并排期；本 Skill 不计算，不写 FSRS 状态。

## 一键导入桥（Event 契约 v0.2.0）

作品一后端在线时，`scripts/push_reviewlog.py --csv <路径>` 把 CSV 逐行转成 Event 写入证据总线（`POST /api/emit`）；`--dry-run` 只打印将要发送的 Event，`--user-id` 覆盖 CSV 的 `user_id`。

| CSV 列 | Event 字段 | 映射 |
|---|---|---|
| `item_id` | `item_id` | 整数，0..1,000,000 |
| `outcome` | `severity` / `payload.score` | 0 → `major`（grade 0，Again），score 0.0；1 → `style`（grade 2，Good），score 1.0 |
| `category` | `event_type` / `payload.category` | `transfer` → `chinglish`，其余 → `speak`；9 类映射到 G/V/S：determiner / noun / preposition / word_order / verb_agreement / tense → `G`，collocation / transfer → `V`，register → `S`（`P` 发音本 Skill 不产出） |
| `user_id` | 查询参数 `user_id` | 命令行 `--user-id` 优先，否则用 CSV 的 `user_id`；需匹配 `^[A-Za-z0-9_.:-]{1,64}$` |
| — | `source_agent` | 固定 `scene-speaking-coach` |
| — | `event_key` | `ssc:<CSV sha256 前 16 位>:<行号>`；同一份 CSV 重复导入返回原事件 id，不重复记账 |
| `gap_days` | 不发送 | 事件库按 `ts` 重放，无落点；CSV 仍保留该列 |

限制：作品一 Event 契约只接受白名单 payload（拒绝原文与任意元数据），因此只发 `payload.category`（G/V/S）与 `payload.score`；目标默认只接受回环地址（`127.0.0.1` / `localhost` / `::1`），传外网地址会被拒绝，且本机回环请求显式绕开系统代理。

## 待激活短语的来源

三类，覆盖面由 `references/activation.md` 的主动激活机制保证：

1. 本轮对话里用户用了平淡版本、被升级成地道版的表达（地道版记为待激活）；
2. 用户明确说"这个短语我记了但想不起来怎么用"的表达；
3. **教练主动埋点逼用的卡**（来自全量卡库 `activation_deck_full.json`：作品一三本笔记 1220 张，其中英语重点短语 149 / 六级真题 798 / 雅思真题 273；Word Atlas 搭配 5474 张）：话题走到某张卡的 `hint` 时主动引出，记录是否成功提取、hits 数与跨场景数。雅思真题本（`to be fair`、`be detrimental to`、`catch a glimpse` 等）是正式激活来源，用 `--book 雅思真题拓展词组` 可定向抽取。这是主要来源，不再依赖用户自己想起。

用户没提某个短语，不等于不该激活。埋点是教练职责；只有"用户没说过的具体句子内容"才不臆测，不到此就不激活。

## 笔记归类的标签树（大模型分类用）

本 Skill 的归类用大模型按下面的标签树完成，不接额外小模型。每条短语映射到 领域 / 场景 / 语域 三级：

```
领域：生活 / 职场 / 学业 / 旅行 / 医疗 / 服务 / 考试 / 跨文化
场景：（各领域下的具体场景，见 scenes.md）
语域：正式 / 中性 / 随意
```

低置信度（拿不准归哪类）进"待归类"，标出来让用户确认，形成纠错闭环。标签树与作品一的错误归因体系不混用：这里归的是"内容属于哪个场景"，作品一归的是"错在哪个语言点"，两者正交。

## 不做的反向同步

作品一导入的笔记不会自动回到本 Skill 的场景库。用户想把作品一里的某本笔记拿来练，就把笔记内容读给本 Skill，它临时作为该场景的待激活词库，练完不写回作品一。方向是单向的：本 Skill 产出 CSV，作品一消费。
