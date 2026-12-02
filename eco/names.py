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


def common_words(lang: str) -> frozenset[str]:
    """Words seen in lowercase in the FLORES-101 text of `lang` (dev + devtest).

    A capitalized word whose lowercase form never shows up there is very likely a
    name, even at the start of a sentence ("Wojciech moved..." vs "The cat...")."""
    return _common_words(lang)


@__import__("functools").lru_cache(maxsize=None)
def _common_words(lang: str) -> frozenset[str]:
    from .bench import load_flores

    try:
        lines = load_flores(lang, "dev") + load_flores(lang, "devtest")
    except (KeyError, FileNotFoundError):
        return frozenset()
    return frozenset(c for line in lines for c in (w.strip(_STRIP) for w in line.split()) if c and c[0].islower())


def proper_nouns(text: str, lang: str | None = None) -> list[str]:
    """Capitalized non-initial words. With `lang`, a sentence-initial word also counts
    when it never appears in lowercase in that language's FLORES text."""
    seen, names, start = set(), [], True
    common = common_words(lang) if lang else frozenset()
    for raw, is_name in tag_tokens(text):
        core = raw.strip(_STRIP)
        if start and common and core and core[0].isupper() and core.lower() not in common:
            is_name = True
        if is_name and core not in seen:
            seen.add(core)
            names.append(core)
        start = bool(_SENT_END.search(raw))
    return names


CONTEXT_LIMIT = 5  # with 6+ names the ASR sometimes copies the list as its transcript (D19)


def context_names(text: str, lang: str | None = None, limit: int = CONTEXT_LIMIT) -> list[str]:
    """Names to give the ASR as context. German capitalizes every noun, so there the
    sentence-initial rule is off; and the list is capped, because a long context that
    starts like the audio gets copied verbatim (E7 rerun: 3/20 German sentences)."""
    return proper_nouns(text, None if lang == "de" else lang)[:limit]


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


# ------------------------------------------------------------ names set (E12)
NAMES = __import__("pathlib").Path(__file__).resolve().parent.parent / "data" / "names"


def load_names(lang: str) -> list[dict]:
    """Rows of data/names/<lang>.tsv: names (list), written, respelled."""
    import csv

    with (NAMES / f"{lang}.tsv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return [{"names": r["names"].split("|"), "written": r["written"], "respelled": r["respelled"]} for r in rows]


def _fold(text: str) -> list[str]:
    import unicodedata

    t = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L").replace("ø", "o").replace("Ø", "O"))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return normalize(t, "en", expand_numbers=False).split()


def name_hits(names: list[str], hyp: str) -> int:
    """How many of `names` appear in `hyp` (accent-insensitive: "Dvorak" counts for "Dvořák")."""
    toks = set(_fold(hyp))
    return sum(all(w in toks for w in _fold(n)) for n in names)
