# 第三方素材声明

本仓库分三层使用外部数据，逐层记录来源、许可与实际改动。核对日期：2026-12-14。

## 1. Word Atlas 词库（`references/activation_deck_atlas.json`）

- 来源：<https://github.com/designfuchen/word-atlas>，文件 `data/word-atlas.json`
- 许可：词库内容 **CC BY 4.0**（代码 MIT），见该仓库 `CONTENT_LICENSE.md`
- 署名：`Word Atlas contributors — CC BY 4.0`，授权全文 <https://creativecommons.org/licenses/by/4.0/>
- 本仓库的修改：只保留 CEFR B1–C2 且带 `col` 搭配的词条（5474 条），按 `topic` 字段归入四个场景（travel / interview / daily / cambridge_part3），另按外观、材质、气味、性格等关键词从搭配中挑出 136 条归入 describe；每个词条取 1 个搭配拆为 `en` / `cn` 两字段，并与作品一卡库按 `en` 去重，生成 5474 张卡。
- 未使用：该仓库的插画、录音、例句与释义原文均未打包进本仓库。

重新生成：

```bash
python3 scripts/merge_atlas.py --atlas /path/to/word-atlas.json
```

## 2. 雅思 Part 3 题目（`references/part3-questions.json`、`references/part3-topics-index.json`）

- 来源：`moo-gh/IELTS-Speaking-Preparation`（来源仓库标称 235 个话题；去空后实际入库 233 个，1351 题）及其上游 `ghorbani-mohammad/ielts-speaking-preparation`
- 许可状态：**无 LICENSE 文件，README 无版权声明**，按默认规则属"保留所有权利"
- 本仓库只保留：题目文本、由提问形式判定的 `tier`、中文论证方向标签、论证套路标签
- 本仓库不收录：该来源的英文回答段落、加粗地道表达、任何英文句子的翻译，也未做改写。`draw_part3.py` 不读取、不落地任何回答文本。
- 题目文本的作用域：作为练习提问使用。题目为事实性考试提问，与其他题库高度同质；若来源方提出异议，删除对应话题即可，不影响其他数据。
- 录入修正：按 `scripts/prepare_part3.py` 的 `TYPO_FIX` 与去尾规则修正 2 处（1 处拼写 `a lof of` → `a lot of`；1 处问句后多余的答者评论被去掉），规则可逐条核对。

重新生成：

```bash
python3 scripts/prepare_part3.py --raw /path/to/raw-bank.json
```

## 3. 观点角度框架（`references/part3-angle-framework.md`）

原创撰写，只含论证角度类别与思考提示（思想层），不含任何来源库的原文或译文的复制。可自由使用。

## 4. 作品一数据快照（`references/activation_deck.json`）

由作品一 <https://github.com/Miluoso/ielts-forgetting-kt> 的 `assets/app_v9_source.html` 编译而来，同作者作品，MIT。重新生成：

```bash
python3 scripts/build_activation_deck.py --source /path/to/app_v9_source.html
```

## 5. 纠错评测集（`gold/`）

本仓库原创构造的候选句与标注（`gold/candidates.json` 125 条 → 冻结 100 条；A/B 双标注与仲裁），锚定自有卡库 `references/activation_deck.json` 与 `references/upgrade.md` / `rescue.md`，不含任何第三方语料，可随本仓库自由使用。
