"""Text-normalization stress test (E6).

Hand-written sentences (data/stress/<lang>.tsv, CC0) covering phenomena that
TTS front-ends must verbalize: numbers, years, dates, currency, percentages,
times, abbreviations, acronyms, ordinals, decimals, phone numbers, web
addresses and foreign names. Each row has the written form fed to the TTS and
one or more acceptable spoken forms separated by "|".

Scoring takes the *best* match among the written form and every spoken
alternative, so the ASR is not penalized for writing "1998" instead of
"nineteen ninety eight" (or vice versa).
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from .metrics import align, normalize

STRESS = Path(__file__).resolve().parent.parent / "data" / "stress"


@dataclass
class Item:
    category: str
    written: str
    spoken: list[str]


def load_stress(lang: str) -> list[Item]:
    with (STRESS / f"{lang}.tsv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return [Item(r["category"], r["written"], r["spoken"].split("|")) for r in rows]


def stress_langs() -> list[str]:
    return sorted(p.stem for p in STRESS.glob("*.tsv"))


def best_match(item: Item, hyp: str, lang: str) -> dict:
    """Return errors/ref_words for the closest acceptable reference.

    Numbers are NOT auto-expanded here: the spoken alternatives already spell
    them out, and auto-expansion would hide exactly the cases we want to test.
    """
    h = normalize(hyp, lang, expand_numbers=False).split()
    best = None
    for ref in [item.written, *item.spoken]:
        r = normalize(ref, lang, expand_numbers=False).split()
        e = align(r, h).errors
        cand = {"errors": e, "ref_words": len(r), "matched": ref, "wer": e / max(len(r), 1)}
        if best is None or cand["wer"] < best["wer"]:
            best = cand
    return best


_DE_NUM = re.compile(
    r"(?:ein|eins|zwei|drei|vier|fünf|sechs|sech|sieben|sieb|acht|neun|zehn|elf|zwölf|zwanzig|"
    r"dreissig|zig|hundert|tausend|und|ten|sten|ter)+")


def _join_numbers(words: list[str], lang: str) -> list[str]:
    """German writes numbers as one word; the ASR often splits them ("sieben und vierzig").
    Join runs of number pieces so "siebenundvierzig" is one word on both sides."""
    if lang != "de":
        return words
    out: list[str] = []
    run: list[str] = []

    def flush() -> None:
        tail = 0
        while tail < len(run) and run[len(run) - 1 - tail] == "und":
            tail += 1  # "drei und Katze": a trailing "und" belongs to the sentence
        core = run[:len(run) - tail]
        if core and core != ["und"] * len(core):
            out.append("".join(core))
        else:
            tail = len(run)
        out.extend(["und"] * tail)
        run.clear()

    for w in words:
        if _DE_NUM.fullmatch(w) and (w != "und" or run):
            run.append(w)
        else:
            flush()
            out.append(w)
    flush()
    return out


def gold_match(item: Item, hyp: str, lang: str) -> dict:
    """Like `best_match`, but a hypothesis also counts as correct if it matches an
    acceptable reading once numbers and money are written the same way on both sides.

    Why: the ASR often *writes* digits ("O ingresso custa 25 reais.") for a perfectly
    spoken "vinte e cinco reais". Strict matching charged that to the TTS (E10 pt
    currency 44% strict vs 5% here). Expanding alone is not enough either ("3:30 PM"
    expands badly), so we take the better of the two views.
    """
    from .lint import canonical_money  # local import: lint depends on metrics only

    best = best_match(item, hyp, lang)
    h = _join_numbers(normalize(canonical_money(hyp, lang), lang).split(), lang)
    for ref in [item.written, *item.spoken]:
        r = _join_numbers(normalize(canonical_money(ref, lang), lang).split(), lang)
        e = align(r, h).errors
        if e / max(len(r), 1) < best["wer"]:
            best = {"errors": e, "ref_words": len(r), "matched": ref, "wer": e / max(len(r), 1)}
    return best
