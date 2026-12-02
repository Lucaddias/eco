"""Text normalization and error-rate metrics for speech round-trips.

Everything here is pure Python (no model dependencies) so it can be unit
tested quickly and reused by the coach app.

Design notes (see docs/DECISOES.md):
* We compare *spoken forms*: digits are expanded to words in both reference and
  hypothesis, because the TTS reads "4" as "four" and the ASR may write either.
* Punctuation is removed, case is folded, unicode is NFKC-normalized. Apostrophes
  are removed too, so "l'homme" and "lhomme" compare equal on both sides.
* Russian "ё" is folded to "е" (orthographic variation, not an error).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# num2words language codes for the languages we evaluate.
_NUM2WORDS_LANG = {
    "en": "en", "de": "de", "es": "es", "it": "it", "pt": "pt_BR",
    "ru": "ru", "fr": "fr", "hi": None, "nl": "nl", "pl": "pl",
    "da": "da", "fi": "fi", "sv": "sv", "tr": "tr", "ja": "ja", "ko": "ko",
}

_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
# "802.11n", "1.2.3": dotted identifiers are read digit-group by digit-group, not as decimals
_DOTTED_ID_RE = re.compile(r"(?<![\d.])\d{3,}(?:\.\d+)+(?=[A-Za-z])|(?<![\d.])\d+(?:\.\d+){2,}(?![\d.])")
# "U.S.", "e.g." -> "US", "eg" (dotted letter abbreviations)
_DOTTED_ABBR_RE = re.compile(r"\b(?:[^\W\d_]\.){2,}")


def _expand_numbers(text: str, lang: str) -> str:
    code = _NUM2WORDS_LANG.get(lang)
    if code is None:
        return text
    try:
        from num2words import num2words
    except ImportError:  # pragma: no cover - num2words ships with kittenml
        return text

    def repl(m: re.Match) -> str:
        tok = m.group(0)
        # Thousands separators ("1,000" / "1.000") are ambiguous; treat a group of
        # exactly three trailing digits as a thousands separator, else decimal.
        if re.fullmatch(r"\d{1,3}([.,]\d{3})+", tok):
            value: float | int = int(re.sub(r"[.,]", "", tok))
        elif "," in tok or "." in tok:
            value = float(tok.replace(",", "."))
        else:
            value = int(tok)
        try:
            return " " + num2words(value, lang=code) + " "
        except Exception:
            return tok

    return _NUM_RE.sub(repl, text)


def normalize(text: str, lang: str = "en", expand_numbers: bool = True,
              romanize: bool = False) -> str:
    """Return a canonical spoken-form string: lowercase words separated by spaces.

    romanize=True (Hindi only): transliterate Devanagari to Latin and fold each
    word with `translit.loose_key`, so a romanized ASR output can be compared
    with a Devanagari reference. See eco/translit.py for the rationale.
    """
    text = unicodedata.normalize("NFKC", text)
    if romanize and lang == "hi":
        from .translit import devanagari_to_latin, loose_key

        base = normalize(devanagari_to_latin(text), "en", expand_numbers=False)
        return " ".join(loose_key(w) for w in base.split())
    text = _DOTTED_ABBR_RE.sub(lambda m: m.group(0).replace(".", "") + " ", text)
    text = _DOTTED_ID_RE.sub(lambda m: m.group(0).replace(".", " "), text)
    if expand_numbers:
        text = _expand_numbers(text, lang)
    text = text.casefold()
    if lang == "ru":
        text = text.replace("ё", "е")
    out = []
    for ch in text:
        cat = unicodedata.category(ch)
        if cat.startswith("P") or cat.startswith("S"):
            # hyphens and dashes separate words; apostrophes join them
            out.append("" if ch in "'’`ʼ" else " ")
        else:
            out.append(ch)
    return " ".join("".join(out).split())


# --------------------------------------------------------------------------- #
# Edit-distance alignment
# --------------------------------------------------------------------------- #

@dataclass
class Alignment:
    """Result of aligning a reference sequence against a hypothesis sequence."""

    ops: list[tuple[str, str | None, str | None]] = field(default_factory=list)
    """List of (op, ref_token, hyp_token) with op in {"=", "S", "D", "I"}."""

    @property
    def substitutions(self) -> int:
        return sum(1 for o in self.ops if o[0] == "S")

    @property
    def deletions(self) -> int:
        return sum(1 for o in self.ops if o[0] == "D")

    @property
    def insertions(self) -> int:
        return sum(1 for o in self.ops if o[0] == "I")

    @property
    def hits(self) -> int:
        return sum(1 for o in self.ops if o[0] == "=")

    @property
    def errors(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def ref_len(self) -> int:
        return self.hits + self.substitutions + self.deletions


def align(ref: list[str], hyp: list[str]) -> Alignment:
    """Levenshtein alignment with backtrace (unit costs)."""
    n, m = len(ref), len(hyp)
    # dp[i][j] = distance between ref[:i] and hyp[:j]
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
    for j in range(1, m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        ri = ref[i - 1]
        row, prev = dp[i], dp[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ri == hyp[j - 1] else 1
            row[j] = min(prev[j - 1] + cost, prev[j] + 1, row[j - 1] + 1)
    ops: list[tuple[str, str | None, str | None]] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            ops.append(("=" if ref[i - 1] == hyp[j - 1] else "S", ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append(("D", ref[i - 1], None))
            i -= 1
        else:
            ops.append(("I", None, hyp[j - 1]))
            j -= 1
    ops.reverse()
    return Alignment(ops)


def wer(ref: str, hyp: str, lang: str = "en", normalized: bool = False) -> float:
    """Word error rate. Returns 0.0 for an empty reference with an empty hypothesis."""
    if not normalized:
        ref, hyp = normalize(ref, lang), normalize(hyp, lang)
    r, h = ref.split(), hyp.split()
    if not r:
        return 0.0 if not h else 1.0
    return align(r, h).errors / len(r)


def cer(ref: str, hyp: str, lang: str = "en", normalized: bool = False) -> float:
    """Character error rate over the normalized string (spaces included)."""
    if not normalized:
        ref, hyp = normalize(ref, lang), normalize(hyp, lang)
    if not ref:
        return 0.0 if not hyp else 1.0
    return align(list(ref), list(hyp)).errors / len(ref)


def word_diff(ref: str, hyp: str, lang: str = "en") -> list[dict]:
    """Word-level diff for display: [{"op": "=", "ref": "casa", "hyp": "casa"}, ...]."""
    a = align(normalize(ref, lang).split(), normalize(hyp, lang).split())
    return [{"op": op, "ref": r, "hyp": h} for op, r, h in a.ops]


def is_runaway(ref_words: int, hyp: str, n: int = 3, repeats: int = 3) -> bool:
    """True when the ASR decoder got stuck in a repetition loop.

    Heuristic: the hypothesis is much longer than the reference (> 2x + 5 words)
    *and* some n-gram repeats at least `repeats` times ("uma cidade que não tem
    uma cidade que não tem ..."). Seen under competing-speech noise (E2).
    """
    words = hyp.split()
    if len(words) <= 2 * ref_words + 5:
        return False
    grams: dict[tuple[str, ...], int] = {}
    for i in range(len(words) - n + 1):
        g = tuple(words[i:i + n])
        grams[g] = grams.get(g, 0) + 1
        if grams[g] >= repeats:
            return True
    return False
