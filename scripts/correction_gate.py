#!/usr/bin/env python3
"""纠错决策层（规则参考实现）：把 correction.md 的「只纠影响理解或学习目标的错误」落成可执行二分类。

输出：should_correct（该不该纠）与 error_type（6 类错误标签，口径见 gold/README.md）：
  ArtOrDet  冠词／限定词
  Nn_SVA    名词数／主谓一致
  Prep      介词
  Wci       搭配／习语（含中式直译搭配）
  Wform     词形／用词／语序／时态（动词形式与句式）
  R         语义／逻辑不通（影响理解，必须纠）

用途：`scripts/evaluate_corrector.py` 用它跑 gold/adjudicated.jsonl 的 100 条金标，
产出 precision / recall / F0.5（bootstrap 95% CI）。它是 Skill 纠错判断的规则参考基线，
LLM 输出可与之逐条对照，回归时可复现。

判定口径（对应 correction.md）：
- 只报「影响理解或学习目标」的语言层错误与语义/逻辑错误；
- 口语填充、重复、停顿、自我修正不报；
- 美式/英式用词、可接受的口语省略与俚语不报。

注意：这是保守的词典/正则规则基线，覆盖率受词表限制，不是语法检查器；
分类别召回（尤其 R 类）由 results/report.md 如实给出。
"""
from __future__ import annotations

import re

CATEGORIES = ("ArtOrDet", "Nn_SVA", "Prep", "Wci", "Wform", "R")

_I = re.IGNORECASE

# (rule_id, error_type, pattern, note)
# 顺序即优先级：语义/逻辑类与具体搭配放前面。
_RULES = [
    # ---- R：语义 / 逻辑（影响理解，必须纠）----
    ("R.borrow_me", "R", r"\bborrow\s+(me|him|her|us|them|you)\b", "borrow/lend 方向说反"),
    ("R.learn_sb", "R", r"\b(learn|learns|learned|learnt|learning)\s+(me|him|her|us|them|you)\b", "learn/teach 角色说反"),
    ("R.double_negative", "R",
     r"\b(didn'?t|don'?t|doesn'?t|can'?t|couldn'?t|won'?t|wouldn'?t|never)\b[^.!?]*\bnothing\b", "双重否定导致语义相反"),

    # ---- Wform：词形 / 用词 / 语序 / 时态 ----
    ("Wform.very_verb", "Wform", r"\bvery (like|love|enjoy)\b", "very 不能修饰动词"),
    ("Wform.boring_in", "Wform",
     r"\b(am|is|are|was|were)\s+(very\s+|so\s+|really\s+)?boring\s+(in|at|with|about)\b", "-ed/-ing 形容词混淆（bored）"),
    ("Wform.speak_very_good", "Wform",
     r"\b(speaks?|spoke|speaking|talk|talks|talked|talking)\b[^.!?]*\b(very|so|really)\s+good\b", "副词用 very well"),
    ("Wform.interesting_in", "Wform",
     r"\b(am|is|are|was|were)\s+(very\s+|really\s+|so\s+)?interesting\s+(in|about)\b", "interested in"),
    ("Wform.suggest_sb_to", "Wform",
     r"\b(suggest|suggests|suggested|suggesting)\s+(me|him|her|us|them|you)\s+to\b", "suggest 不接 sb to do"),
    ("Wform.look_forward_base", "Wform",
     r"\b(look|looks|looking|looked)\s+forward to\s+(see|meet|hear|get|go|do|visit|receive|come)\b", "look forward to doing"),
    ("Wform.encourage_base", "Wform",
     r"\b(encourage|encourages|encouraged|encouraging)\s+(me|him|her|us|them|you)\s+(study|work|go|try|do|learn|practice|practise)\b",
     "encourage sb to do"),
    ("Wform.double_modal", "Wform",
     r"\b(will|would|shall|should|can|could|may|might|must)\s+(can|could|will|would|should|must|may|might)\b", "情态动词不能叠加"),
    ("Wform.indirect_question", "Wform",
     r"\b(tell me|know|wonder|ask)\s+(where|what|when|why|how)( \w+)?\s+(should|can|will|would|is|are|do|does|did)\s+(i|you|he|she|we|they|it)\b",
     "间接疑问句不倒装"),
    ("Wform.very_much_pos", "Wform",
     r"\b(like|love|enjoy|want)\s+very much\s+(this|that|it|the|my|your|these|those)\b", "very much 放在宾语后"),
    ("Wform.very_well_pos", "Wform",
     r"\bvery well (english|chinese|japanese|french|spanish|german|maths?)\b", "方式状语放在宾语后"),
    ("Wform.wh_no_inversion", "Wform", r"^(where|what|when|why|how)\s+(you|he|she|they|we|it)\b", "特殊疑问句需倒装"),
    ("Wform.past_adv_present", "Wform",
     r"\b(yesterday|last (night|week|month|year|summer|winter|term)|this morning|two days ago)\b[^.!?]*\b(i|we|they|he|she)\s+"
     r"(go|come|see|eat|do|take|visit|meet|buy|watch|have|play|write|get|arrive)\b", "过去时间状语配了动词原形"),
    ("Wform.have_past_form", "Wform",
     r"\b(have|has)\s+(went|saw|came|did|ate|took|wrote|gave|drank|began|spoke|broke|chose|drove|knew|ran|sang|swam|threw|forgot|wore)\b",
     "have/has 后接过去分词，不是过去式"),
    ("Wform.have_base", "Wform",
     r"\b(have|has)\s+(live|work|study|stay)\s+(here|there|in|at|for|since)\b", "现在完成用过去分词"),
    ("Wform.ing_since", "Wform",
     r"\b(am|is|are|was|were)\s+(living|working|studying|staying)\b[^.!?]*\bsince\b", "since 用现在完成时"),

    # ---- Prep：介词 ----
    ("Prep.depend_of", "Prep", r"\bdepends? of\b", "depend on"),
    ("Prep.in_weekday", "Prep", r"\bin (sunday|monday|tuesday|wednesday|thursday|friday|saturday)\b", "星期前用 on"),
    ("Prep.listen", "Prep", r"\blisten (music|the radio|me|him|her|them|it|this song|songs)\b", "listen to"),
    ("Prep.married_with", "Prep", r"\bmarried with\b", "married to"),
    ("Prep.arrive_to", "Prep", r"\barrive[ds]? to\b", "arrive at/in"),
    ("Prep.capable_to", "Prep", r"\bcapable to\b", "capable of doing"),
    ("Prep.focus_in", "Prep", r"\bfocus (in|at)\b", "focus on"),
    ("Prep.satisfied_to", "Prep", r"\bsatisfied (to|about)\b", "satisfied with"),
    ("Prep.responsible_of", "Prep", r"\bresponsible (of|to)\b", "responsible for"),
    ("Prep.object_no_to", "Prep",
     r"\bobject\s+(the|a|an|this|that|my|his|her|our|their|your|its)\b", "object to"),
    ("Prep.accuse_for", "Prep", r"\baccuse[ds]?\s+\w+\s+(for|with)\b", "accuse sb of"),
    ("Prep.attach_importance_on", "Prep", r"\battach\w*\s+importance\s+(on|in)\b", "attach importance to"),
    ("Prep.in_accordance_to", "Prep", r"\bin accordance (to|of)\b", "in accordance with"),
    ("Prep.aware_about", "Prep", r"\baware\s+(about|to|for)\b", "aware of"),
    ("Prep.apply_no_for", "Prep",
     r"\bappl(y|ied|ies)\s+(the|a|an|this|that)\s+(position|job|post|role|program|programme|course|visa|scholarship)\b",
     "apply for"),
    ("Prep.born_in_date", "Prep",
     r"\bborn in \d{1,2} (january|february|march|april|may|june|july|august|september|october|november|december)\b", "具体日期前用 on"),

    # ---- Nn_SVA：名词数 / 主谓一致 ----
    ("NnSVA.people_is", "Nn_SVA", r"\b(people|children)\s+is\b", "people/children 作复数"),
    ("NnSVA.plural_subject_is", "Nn_SVA", r"\b(parents|students|friends|workers|candidates)\s+(is|cares|likes|goes|wants|needs|makes|takes|has|does)\b", "复数主语配复数动词"),
    ("NnSVA.singular_member_are", "Nn_SVA",
     r"\b(my|his|her|our|their|your)\s+(sister|brother|mother|father|friend|teacher|aunt|uncle|son|daughter|wife|husband|cousin)\s+are\b",
     "单数主语配 are"),
    ("NnSVA.third_person_base", "Nn_SVA",
     r"(?<!does )(?<!did )(?<!do )(?<!can )(?<!could )(?<!will )(?<!would )(?<!should )(?<!may )(?<!might )(?<!let )(?<!lets )(?<!let's )"
     r"\b(he|she|it)\s+(go|like|have|do|want|need|make|take|live|work|study|play|eat|speak|come|see|know|think|feel|look|seem|give|get|watch|write)\b",
     "第三人称单数用 -s"),
    ("NnSVA.she_dont", "Nn_SVA", r"\b(she|he|it)\s+don'?t\b", "第三人称单数用 doesn't"),
    ("NnSVA.everyone_are", "Nn_SVA", r"\b(everyone|everybody|someone|anybody|nobody)\s+are\b", "everyone 作单数"),
    ("NnSVA.number_of_are", "Nn_SVA", r"\bthe number of\b[^.!?]*\bare\b", "the number of 作单数"),
    ("NnSVA.range_of_are", "Nn_SVA", r"\bthe range of\b[^.!?]*\bare\b", "the range of 作单数"),
    ("NnSVA.of_phrase_singular_base", "Nn_SVA",
     r"\bthe (result|number|quality|price|amount|cost|success|growth|development) of\s+(?:\w+\s+){0,3}"
     r"(depend|make|have|need|want|go|come|like|take|seem|cost|matter|help|work|play)\b", "主语中心词为单数，动词用 -s"),
    ("NnSVA.uncountable_plural", "Nn_SVA",
     r"\b(homework|advice|information|furniture|equipment|knowledge|progress|news|money|traffic)s\b", "不可数名词不加 s"),
    ("NnSVA.many_singular", "Nn_SVA",
     r"\b(many|several|few|two|three|four|five|six)\s+(book|child|student|apple|car|house|friend|question|city|country)\b(?!s)",
     "复数限定词后接复数名词"),
    ("NnSVA.quantifier_noun", "Nn_SVA",
     r"\b(two|three|four|five|many|several|few|some)\s+(job offer|candidate|set of)\b", "复数限定词后接复数名词"),
    ("NnSVA.different_singular", "Nn_SVA",
     r"\bdifferent\s+(people|students|countries|cities|families)\s+have\s+different\s+(preference|opinion|idea|habit|need|goal|way)\b",
     "different 后接复数名词"),
    ("NnSVA.are_singular", "Nn_SVA", r"\b(are|were)\s+(civil servant|brain worker|student|teacher|candidate)\b", "are 后接复数名词"),
    ("NnSVA.one_of_the_singular", "Nn_SVA",
     r"\bone of the\s+(?:\w+\s+)?(worker|student|teacher|friend|candidate|player|member|book|city|country)\b(?!s)", "one of the + 复数名词"),
    ("NnSVA.childs", "Nn_SVA", r"\b(two|three|four|five|many|some|several)\s+childs\b", "复数 children"),
    ("NnSVA.peoples", "Nn_SVA", r"\b(many|some|several|two|three)\s+peoples\b", "people 复数不加 s"),
    ("NnSVA.quantifier_uncountable", "Nn_SVA",
     r"\b(two|three|four|five|many|several|some|a lot of)\s+(information|advice|furniture|equipment|homework|knowledge|progress)\b",
     "不可数名词不用数词直接修饰"),

    # ---- Wci：搭配 / 习语 ----
    ("Wci.learn_knowledge", "Wci", r"\blearn (the )?knowledge\b", "用 gain/acquire knowledge"),
    ("Wci.do_mistake", "Wci", r"\b(do|did|does|done|doing) (a |the |one |some )?mistakes?\b", "用 make a mistake"),
    ("Wci.make_photo", "Wci", r"\b(make|made|makes|making) (a |the )?photos?\b", "用 take a photo"),
    ("Wci.say_truth", "Wci", r"\b(said|say|says|saying) the truth\b", "用 tell the truth"),
    ("Wci.write_exam", "Wci", r"\b(write|wrote|writes|writing) (an?|the) exam\b", "用 take/sit an exam"),
    ("Wci.do_progress", "Wci", r"\b(do|did|does|done|doing) (some |any |much )?progress\b", "用 make progress"),
    ("Wci.do_decision", "Wci", r"\b(do|did|does|done|doing) (a |the )?decisions?\b", "用 make a decision"),
    ("Wci.open_light", "Wci", r"\bopen(s|ed|ing)?\s+(the|a)\s+(light|lights|fan|tv|air conditioner|air-conditioner)\b", "用 turn on"),
    ("Wci.make_party", "Wci", r"\b(make|made|makes|making) (a |the )?party\b", "用 have a party"),
    ("Wci.price_adj", "Wci", r"\bprice\b[^.!?]*\b(expensive|cheap)\b", "price 用 high/low"),
    ("Wci.english_level", "Wci",
     r"\bimprove\s+(my |your |his |her |our |their )?(english|chinese|japanese|french|spanish|maths?)\s+level\b", "用 improve my English"),
    ("Wci.eat_medicine", "Wci", r"\beat (the )?medicine\b", "用 take medicine"),
    ("Wci.traffic_crowded", "Wci", r"\btraffic\b[^.!?]*\b(crowded|busy)\b", "traffic 用 heavy/busy"),
    ("Wci.go_to_home", "Wci", r"\bgo to home\b", "go home 不加 to"),

    # ---- ArtOrDet：冠词 / 限定词 ----
    ("ArtOrDet.a_vowel", "ArtOrDet",
     r"\ba\s+(apple|orange|egg|hour|island|umbrella|engineer|idea|uncle|aunt|interesting|important|old|easy|expensive|honest|answer|activity|event|example)\b",
     "元音音素前用 an"),
    ("ArtOrDet.an_consonant", "ArtOrDet",
     r"\ban\s+(university|uniform|useful|usual|unique|european|one|union|user|uk)\b", "辅音音素前用 a"),
    ("ArtOrDet.missing_after_be", "ArtOrDet",
     r"\b(i am|he is|she is|he's|she's)\s+(student|engineer|teacher|doctor|nurse|lawyer|driver|worker|farmer|singer|manager|actor|artist|writer|accountant)\b",
     "单数可数名词前缺不定冠词"),
    ("ArtOrDet.have_no_article", "ArtOrDet",
     r"\b(i|we|they|you)\s+(have|had)\s+(dog|cat|car|bike|pet)\b(?=\s+(and|,|\.|$))", "单数可数名词前缺不定冠词"),
    ("ArtOrDet.this_is_no_article", "ArtOrDet",
     r"\bthis is\s+(useful|good|nice|big|small|new|old|interesting|beautiful|great)\s+(book|movie|song|place|idea|job|house|park|city|school)\b",
     "单数可数名词前缺不定冠词"),
    ("ArtOrDet.had_great_time", "ArtOrDet", r"\bhad great time\b", "have a great time"),
    ("ArtOrDet.superlative_no_the", "ArtOrDet",
     r"\bis\s+(tallest|biggest|smallest|oldest|youngest)\s+(boy|girl|student|person|man|woman|child|one|thing|city|country)\b"
     r"|\bis\s+(best|worst)\s+(boy|girl|student|person|man|woman|child|one|thing)\b", "形容词最高级前加 the"),
    ("ArtOrDet.in_indef_place", "ArtOrDet",
     r"\bin\s+(big|small|large|modern|old|new|different|quiet|busy)\s+(city|town|country|village|school|company|family|house|room|car|hotel|restaurant)\b",
     "in a + 形容词 + 单数名词"),
    ("ArtOrDet.in_long_run", "ArtOrDet", r"\bin long run\b", "in the long run"),
    ("ArtOrDet.at_moment", "ArtOrDet", r"\bat moment\b", "at the moment"),
    ("ArtOrDet.on_road", "ArtOrDet", r"\bon road\b", "on the road"),
    ("ArtOrDet.for_better", "ArtOrDet", r"\bfor better\b(?!\s+or\b)", "for the better"),
    ("ArtOrDet.couple_of", "ArtOrDet", r"(?<!a )\bcouple of\b", "a couple of"),
    ("ArtOrDet.wide_range_of", "ArtOrDet", r"(?<!a )\bwide range of\b", "a wide range of"),
    ("ArtOrDet.wealth_of", "ArtOrDet", r"(?<!a )\bwealth of\b", "a wealth of"),
    ("ArtOrDet.strong_candidate", "ArtOrDet", r"\bis\s+(strong|good|great|perfect|ideal|suitable)\s+candidate\b", "a strong candidate"),
    ("ArtOrDet.job_offer", "ArtOrDet",
     r"\b(received|receive|receives|got|get|gets|accepted|accept|declined|decline)\s+job offer\b", "a job offer"),
    ("ArtOrDet.strong_preference", "ArtOrDet", r"\bhave\s+(strong|clear|slight|particular)\s+preference\b", "a strong preference"),
    ("ArtOrDet.in_hurry", "ArtOrDet", r"\bin hurry\b", "in a hurry"),
]

_COMPILED = [
    {"id": rid, "category": cat, "regex": re.compile(pat, _I), "note": note}
    for rid, cat, pat, note in _RULES
]


def judge(text: str) -> dict:
    """对一句学习者输出做「该不该纠」的决策。

    返回 {should_correct, category, rule, match, note, hits}；
    category ∈ CATEGORIES，未命中时为空串。
    """
    hits = []
    for r in _COMPILED:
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
