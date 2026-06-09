from pypinyin import pinyin, Style
from typing import List, Set


def get_pinyin_initial(text: str) -> str:
    try:
        py_list = pinyin(text, style=Style.FIRST_LETTER)
        return ''.join([item[0] for item in py_list]).lower()
    except Exception:
        return text.lower()


def get_pinyin_full(text: str) -> str:
    try:
        py_list = pinyin(text, style=Style.NORMAL)
        return ''.join([item[0] for item in py_list]).lower()
    except Exception:
        return text.lower()


def is_homophone_match(query: str, target: str) -> bool:
    query = query.strip().lower()
    target = target.strip().lower()

    if query == target:
        return True

    if query in target or target in query:
        return True

    q_initial = get_pinyin_initial(query)
    t_initial = get_pinyin_initial(target)
    if q_initial and t_initial:
        if q_initial == t_initial:
            return True
        if len(q_initial) >= 2 and q_initial in t_initial:
            return True
        if len(t_initial) >= 2 and t_initial in q_initial:
            return True

    q_full = get_pinyin_full(query)
    t_full = get_pinyin_full(target)
    if q_full and t_full:
        if q_full == t_full:
            return True
        if len(q_full) >= 3 and q_full in t_full:
            return True
        if len(t_full) >= 3 and t_full in q_full:
            return True

    return False


def fuzzy_match_score(query: str, target: str) -> float:
    query = query.strip().lower()
    target = target.strip().lower()

    if not query or not target:
        return 0.0

    score = 0.0

    if query == target:
        return 100.0

    if target.startswith(query):
        score += 60.0
    elif query in target:
        score += 40.0

    q_initial = get_pinyin_initial(query)
    t_initial = get_pinyin_initial(target)
    if q_initial and t_initial:
        if q_initial == t_initial:
            score += 30.0
        elif t_initial.startswith(q_initial) and len(q_initial) >= 2:
            score += 20.0
        elif q_initial in t_initial and len(q_initial) >= 2:
            score += 15.0

    q_full = get_pinyin_full(query)
    t_full = get_pinyin_full(target)
    if q_full and t_full:
        if q_full == t_full:
            score += 25.0
        elif t_full.startswith(q_full) and len(q_full) >= 3:
            score += 15.0
        elif q_full in t_full and len(q_full) >= 3:
            score += 10.0

    return min(score, 95.0)
