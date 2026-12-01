"""Heuristic proper-noun detection, used to split errors into names vs. other words.

A token counts as a name when it starts with an uppercase letter and is not at
the start of a sentence (or right after an opening quote). This is crude but
transparent; it works for the cased scripts we evaluate (Latin and Cyrillic) and
returns nothing for Devanagari, which has no case.
"""
from __future__ import annotations

import re

from .metrics import align, normalize

_SENT_END = re.compile(r"[.!?…:;]['\"»”’)]*$")
_STRIP = "\"'«»“”„‘’()[]¡¿,.;:!?…"


def tag_tokens(text: str) -> list[tuple[str, bool]]:
    """Split text into raw tokens and flag each as proper noun or not."""
    out, start = [], True
    for raw in text.split():
        core = raw.strip(_STRIP)
        is_name = bool(core) and core[0].isupper() and not start and not core.isupper() or \
            (bool(core) and len(core) > 1 and core.isupper() and core.isalpha() and not start)
        out.append((raw, bool(is_name)))
        start = bool(_SENT_END.search(raw))
    return out


def proper_nouns(text: str) -> list[str]:
    seen, names = set(), []
    for raw, is_name in tag_tokens(text):
        core = raw.strip(_STRIP)
        if is_name and core not in seen:
            seen.add(core)
            names.append(core)
    return names


def class_errors(ref: str, hyp: str, lang: str) -> dict:
    """Errors attributed to name vs. other reference words.

    Each raw token is normalized separately, so labels survive normalization.
    Substitutions and deletions are charged to the reference word's class;
    insertions are not attributed (reported separately).
    """
    words, labels = [], []
    for raw, is_name in tag_tokens(ref):
        for w in normalize(raw, lang).split():
            words.append(w)
            labels.append(is_name)
    a = align(words, normalize(hyp, lang).split())
    res = {"name_words": sum(labels), "other_words": len(labels) - sum(labels),
           "name_errors": 0, "other_errors": 0, "insertions": 0}
    i = 0
    for op, _, _ in a.ops:
        if op == "I":
            res["insertions"] += 1
            continue
        if op in ("S", "D"):
            res["name_errors" if labels[i] else "other_errors"] += 1
        i += 1
    return res
