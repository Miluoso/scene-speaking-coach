#!/usr/bin/env python3
"""纠错决策层（规则参考实现）：把 correction.md 的「只纠影响理解或学习目标的错误」落成可执行判定。

用途：让纠错从只有规则描述变成可量化的对象——`scripts/eval_correction.py` 用它跑
100 条人工标注集（eval/correction_gold.json），产出 precision / recall / F1。
它也是 Skill 纠错判断的参考基线：LLM 输出可与之逐条对照，回归时可复现。

判定口径（对应 correction.md）：
- 只报「影响理解或学习目标」的语言层错误与正式场合的语域错误；
- 口语填充、重复、停顿、自我修正不报；
- 美式/英式用词、可接受的口语省略与俚语不报；
- 正式 / 非正式由 context 决定（context="formal" 时才检查语域）。

注意：这是保守的词典/正则规则基线，覆盖率受词表限制，不是语法检查器；
召回上限由 eval/correction_report.md 如实给出。
"""
from __future__ import annotations

import re

CATEGORIES = (
    "determiner",
    "noun",
    "preposition",
    "word_order",
    "verb_agreement",
    "tense",
    "collocation",
    "register",
    "transfer",
)

_I = re.IGNORECASE

# (rule_id, category, pattern, note)
# 顺序即优先级：语义/搭配类更具体的放前面。
_RULES = [
    # ---- transfer（中式直译）----
    ("transfer.open_light", "transfer",
     r"\bopen (the|a) (light|lights|fan|tv|air conditioner|air-conditioner)\b", "open 不搭配电器/灯，用 turn on"),
    ("transfer.am_agree", "transfer", r"\b(am|is|are|was|were) agree\b", "agree 是动词，不加 be"),
    ("transfer.borrow_me", "transfer", r"\bborrow me\b", "borrow 是借入，借出用 lend"),
    ("transfer.price_adj", "transfer", r"\bprice\b[^.!?]*\b(expensive|cheap)\b", "price 用 high/low，不用 expensive/cheap"),
    ("transfer.go_to_home", "transfer", r"\bgo to home\b", "go home 不加 to"),

    # ---- collocation（固定搭配）----
    ("collocation.learn_knowledge", "collocation", r"\blearn (the )?knowledge\b", "用 gain/acquire knowledge"),
    ("collocation.do_mistake", "collocation",
     r"\b(do|did|does|done|doing) (a |the |one |some )?mistakes?\b", "用 make a mistake"),
    ("collocation.make_photo", "collocation",
     r"\b(make|made|makes|making) (a |the )?photos?\b", "用 take a photo"),
    ("collocation.say_truth", "collocation", r"\b(said|say|says|saying) the truth\b", "用 tell the truth"),
    ("collocation.write_exam", "collocation", r"\b(write|wrote|writes|writing) (an?|the) exam\b", "用 take/sit an exam"),
    ("collocation.do_progress", "collocation",
     r"\b(do|did|does|done|doing) (some |any |much )?progress\b", "用 make progress"),
    ("collocation.do_decision", "collocation",
     r"\b(do|did|does|done|doing) (a |the )?decisions?\b", "用 make a decision"),

    # ---- tense（时态）----
    ("tense.past_adv_present", "tense",
     r"\b(yesterday|last (night|week|month|year|summer|winter|term)|this morning|two days ago)\b[^.!?]*\b(i|we|they|he|she)\s+"
     r"(go|come|see|eat|do|take|visit|meet|buy|watch|have|play|write|get|arrive)\b", "过去时间状语配了动词原形"),
    ("tense.when_young_present", "tense",
     r"\bwhen i was (young|a child|a kid|a student|small)\b[^.!?]*\b(i|we|they|he|she)\s+"
     r"(go|come|see|eat|do|take|visit|meet|buy|watch|play)\b", "过去时间背景配了动词原形"),
    ("tense.have_past_form", "tense",
     r"\b(have|has)\s+(went|saw|came|did|ate|took|wrote|gave|drank|began|spoke|broke|chose|drove|knew|ran|sang|swam|threw|forgot|wore)\b",
     "have/has 后接过去分词，不是过去式"),
    ("tense.have_base", "tense",
     r"\b(have|has)\s+(live|work|study|stay)\s+(here|there|in|at|for|since)\b", "现在完成用过去分词"),
    ("tense.didnt_past", "tense",
     r"\bdidn'?t\s+(went|saw|came|ate|took|wrote|gave|did|made|got|ran|spoke)\b", "didn't 后接动词原形"),
    ("tense.ing_since", "tense",
     r"\b(am|is|are|was|were)\s+(living|working|studying|staying)\b[^.!?]*\bsince\b", "since 用现在完成时"),

    # ---- verb_agreement（主谓一致 / 第三人称 -s）----
    ("agreement.third_person_base", "verb_agreement",
     r"(?<!does )(?<!did )(?<!do )(?<!can )(?<!could )(?<!will )(?<!would )(?<!should )(?<!may )(?<!might )(?<!let )(?<!lets )(?<!let's )"
     r"\b(he|she|it)\s+(go|like|have|do|want|need|make|take|live|work|study|play|eat|speak|come|see|know|think|feel|look|seem|give|get|watch|write)\b",
     "第三人称单数用 -s"),
    ("agreement.she_dont", "verb_agreement", r"\b(she|he|it)\s+don'?t\b", "第三人称单数用 doesn't"),
    ("agreement.plural_is", "verb_agreement", r"\b(people|children|parents|they|we)\s+is\b", "复数主语配 are"),
    ("agreement.everyone_are", "verb_agreement", r"\b(everyone|everybody|someone|anybody|nobody)\s+are\b", "everyone 作单数"),
    ("agreement.number_of_are", "verb_agreement", r"\bthe number of\b[^.!?]*\bare\b", "the number of 作单数"),

    # ---- preposition（介词）----
    ("preposition.depend_of", "preposition", r"\bdepends? of\b", "depend on"),
    ("preposition.in_weekday", "preposition",
     r"\bin (sunday|monday|tuesday|wednesday|thursday|friday|saturday)\b", "星期前用 on"),
    ("preposition.listen", "preposition",
     r"\blisten (music|the radio|me|him|her|them|it|this song|songs)\b", "listen to"),
    ("preposition.married_with", "preposition", r"\bmarried with\b", "married to"),
    ("preposition.arrive_to", "preposition", r"\barrive[ds]? to\b", "arrive at/in"),
    ("preposition.good_in", "preposition",
     r"\bgood in (playing|english|maths?|sports?|cooking|swimming|singing|dancing|drawing)\b", "good at"),
    ("preposition.interested_on", "preposition", r"\binterested on\b", "interested in"),
    ("preposition.born_in_date", "preposition",
     r"\bborn in \d{1,2} (january|february|march|april|may|june|july|august|september|october|november|december)\b", "具体日期前用 on"),

    # ---- word_order（语序）----
    ("word_order.very_verb", "word_order", r"\bvery (like|love|enjoy)\b", "very 不能修饰动词"),
    ("word_order.wh_no_inversion", "word_order", r"^(where|what|when|why|how)\s+(you|he|she|they|we|it)\b", "特殊疑问句需倒装"),
    ("word_order.indirect_question", "word_order",
     r"\b(tell me|know|wonder)\s+(where|what|when|why|how)( \w+)?\s+(is|are|was|were|do|does|did|can|will|would)\b", "间接疑问句不倒装"),
    ("word_order.very_much_pos", "word_order",
     r"\b(like|love|enjoy|want)\s+very much\s+(this|that|it|the|my|your|these|those)\b", "very much 放在宾语后"),
    ("word_order.very_well_pos", "word_order",
     r"\bvery well (english|chinese|japanese|french|spanish|german|maths?)\b", "方式状语放在宾语后"),

    # ---- noun（名词单复数 / 不可数）----
    ("noun.uncountable_plural", "noun",
     r"\b(homework|advice|information|furniture|equipment|knowledge|progress|news|money|traffic)s\b", "不可数名词不加 s"),
    ("noun.many_singular", "noun",
     r"\b(many|several|few|two|three|four|five|six)\s+(book|child|student|apple|car|house|friend|question|city|country)\b(?!s)", "复数限定词后接复数名词"),
    ("noun.childs", "noun", r"\b(two|three|four|five|many|some|several)\s+childs\b", "复数 children"),
    ("noun.peoples", "noun", r"\b(many|some|several|two|three)\s+peoples\b", "people 复数不加 s"),
    ("noun.quantifier_uncountable", "noun",
     r"\b(two|three|four|five|many|several|some|a lot of)\s+(information|advice|furniture|equipment|homework|knowledge|progress)\b",
     "不可数名词不用数词直接修饰"),

    # ---- determiner（冠词 / 限定词）----
    ("determiner.a_vowel", "determiner",
     r"\ba\s+(apple|orange|egg|hour|island|umbrella|engineer|idea|uncle|aunt|interesting|important|old|easy|expensive|honest|answer|activity|event|example)\b",
     "元音音素前用 an"),
    ("determiner.an_consonant", "determiner",
     r"\ban\s+(university|uniform|useful|usual|unique|european|one|union|user|uk)\b", "辅音音素前用 a"),
    ("determiner.missing_after_be", "determiner",
     r"\b(i am|he is|she is|he's|she's)\s+(student|engineer|teacher|doctor|nurse|lawyer|driver|worker|farmer|singer|manager|actor|artist|writer|accountant)\b",
     "单数可数名词前缺不定冠词"),
    ("determiner.have_no_article", "determiner",
     r"\b(i|we|they|you)\s+(have|had)\s+(dog|cat|car|bike|pet)\b(?=\s+(and|,|\.|$))", "单数可数名词前缺不定冠词"),
    ("determiner.this_is_no_article", "determiner",
     r"\bthis is\s+(useful|good|nice|big|small|new|old|interesting|beautiful|great)\s+(book|movie|song|place|idea|job|house|park|city|school)\b",
     "单数可数名词前缺不定冠词"),
    ("determiner.had_great_time", "determiner", r"\bhad great time\b", "have a great time"),
    ("determiner.superlative_no_the", "determiner",
     r"\bis\s+(tallest|biggest|smallest|oldest|youngest)\s+(boy|girl|student|person|man|woman|child|one|thing|city|country)\b"
     r"|\bis\s+(best|worst)\s+(boy|girl|student|person|man|woman|child|one|thing)\b", "形容词最高级前加 the"),

    # ---- register（语域，仅 context=formal）----
    ("register.informal_formal", "register", r"\b(wanna|gonna|gotta|kinda|sorta|btw|idk|tbh|lol|omg)\b", "正式场合适配 want to / going to / by the way"),
]

_COMPILED = [
    {"id": rid, "category": cat, "regex": re.compile(pat, _I), "note": note}
    for rid, cat, pat, note in _RULES
]


def judge(text: str, context: str = "casual") -> dict:
    """对一句学习者输出做「该不该纠」的决策。

    返回 {should_correct, category, rule, match, note, hits}；
    context="formal" 时才启用 register 规则；其余上下文不检查语域。
    """
    hits = []
    for r in _COMPILED:
        if r["category"] == "register" and context != "formal":
            continue
        m = r["regex"].search(text)
        if m:
            hits.append({"rule": r["id"], "category": r["category"],
                         "match": m.group(0), "note": r["note"]})
    if not hits:
        return {"should_correct": False, "category": "", "rule": "", "match": "", "note": "", "hits": []}
    top = hits[0]
    return {"should_correct": True, "category": top["category"], "rule": top["rule"],
            "match": top["match"], "note": top["note"], "hits": hits}


def rules():
    """规则清单（供测试与报告列出）。"""
    return [(r["id"], r["category"]) for r in _COMPILED]
