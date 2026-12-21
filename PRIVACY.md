# 隐私与数据处理

本仓库默认纯本地：脚本只读写本地文件，**不发起任何网络请求，不写 localStorage / 浏览器存储，不含任何 telemetry / 埋点**。唯一例外是可选的导入桥 `scripts/push_reviewlog.py`：只有显式调用时才把 `reviewlog.csv` 的五列元数据 POST 到本机 `127.0.0.1:8765` 的 `/api/emit`；它默认只接受回环地址（`127.0.0.1` / `localhost` / `::1`），传外网地址会被拒绝，并显式绕开系统代理。测试 `tests/test_privacy.py` 对 `scripts/` 下所有 Python 文件做 AST 检查，除 `push_reviewlog.py` 外出现 socket / urllib / requests / http 等网络模块即失败，并断言该脚本的回环限制与默认地址。

## 数据流向

```
对话内容（留在宿主客户端内，本仓库不接触）
    │
    ├─ 教练复盘 → review.json（含你的口语原文 origin / correct，本地文件，由你保管）
    │                 │
    │                 └─ export_reviewlog.py → reviewlog.csv（只有 5 个元数据字段）
    │                                              │
    │                                              ├─ 手动导入「雅思遗忘体检」（离线可用）
    │                                              └─ push_reviewlog.py → POST 127.0.0.1:8765/api/emit
    │                                                                    （payload 仅 category(G/V/S) + score，后端在线时）
    │
    └─ record_activation.py → activate_state.json（只有表达文本 + 命中次数 + 场景名）
```

## 落盘的文件与内容

| 文件 | 谁生成 | 内容 | 是否含口语原文 |
|---|---|---|---|
| `review.json` | 教练/用户手写 | 错句原文、正确说法、错误类别 | **是** |
| `reviewlog.csv` | `export_reviewlog.py` | `user_id,item_id,gap_days,outcome,category` 五列 | 否 |
| `activate_state.json` | `record_activation.py` | 表达文本（`en`）、`hits`、出现过场景（`scenes`）、最后日期（`last`）、`activated` | 否（只有目标表达，不含你说错的句子） |
| 作品一事件库 | `push_reviewlog.py` → `/api/emit` | 本机 127.0.0.1 上作品一的 `evidence.sqlite3`，写入由 CSV 派生的 Event | 否（payload 只有 `category`（G/V/S）与 `score`；`event_key` 为 CSV 哈希前缀 + 行号） |

导出的 CSV 字段由 `export_reviewlog.py` 的 `FIELDS` 白名单强制限定，`normalize()` 会丢弃输入里的 `origin` / `correct` 等原文字段。`tests/test_privacy.py::ExportMinimalismTest` 断言：表头恒等于这五列、样例原文不会出现在导出文件里、多传的原文字段会被丢弃。要新增字段必须同时改代码、测试与本文件。

`user_id` 默认是数字 `0`，不采集姓名、邮箱、手机号、IP、设备标识。

## 分享或上传之前

`review.json` 含你本人说错的句子，属于个人内容。分享、提交 issue、上传到任何地方之前：

1. 优先只用 `export_reviewlog.py` 导出的 `reviewlog.csv`（已去掉原文）；
2. 如果必须分享 `review.json`，先删掉 `origin` / `correct` 字段，只留 `item_id` / `outcome` / `category`；
3. `activate_state.json` 只含目标表达与计数，一般不敏感，但若表达本身来自你的私人笔记，按同样规则处理。

代码管不到你手动传出去的文件，这一节只能靠你自己确认。

## 数据主权

- 不建账号、不上传、不做云端同步；换机器时数据不会跟着走，需要你自己拷。
- 卸载或删除仓库目录即删除全部运行数据（脚本不会往仓库外写文件，除非你用 `--out` / `--state` 指向别处；`push_reviewlog.py` 只向本机作品一后端写事件，不落本地文件）。
- 与「雅思遗忘体检」之间只有 CSV / Event 一种对接方式，方向单向，由你手动触发；一键导入只把五列元数据发给本机 127.0.0.1，不经过外网。

## 完整性校验

`SHA256SUMS` 列出发布文件的哈希，核对方式：

```bash
sha256sum -c SHA256SUMS          # macOS / Linux
Get-FileHash <文件> -Algorithm SHA256   # Windows PowerShell 逐项比对
```

`dist/scene-speaking-coach.zip` 的哈希由 `scripts/make_checksums.py` 生成，CI 会校验它与仓库内容同步。
