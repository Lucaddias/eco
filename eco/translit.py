"""Loose Devanagari -> Latin transliteration for script-agnostic Hindi scoring.

Why: Kitten-ASR Tiny writes Hindi speech in romanized "Hinglish" (e.g.
"unho ne kaha") even when `language="Hindi"` is forced, while FLORES
references are in Devanagari. Comparing scripts directly gives WER ~100%,
which measures orthography, not intelligibility.

We therefore map both sides into a *loose* Latin key:
  1. Devanagari is transliterated with inherent-vowel handling and a simple
     word-final schwa deletion (कमल -> kamal, not kamala).
  2. Both strings then go through `loose_key`, which folds spelling variants
     common in informal romanization (aa/a, ee/i, oo/u, w/v, z/j, doubled
     letters, aspirate h after stops, final -a).
The resulting "romanized WER/CER" is an approximation; it is reported
separately and never mixed with the native-script metrics.
"""
from __future__ import annotations

import re
import unicodedata

_CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh",
    "स": "s", "ह": "h", "ळ": "l",
    # nukta forms (precomposed)
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f", "य़": "y",
}
_NUKTA_MAP = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f"}
_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e",
}
_MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e",
}
_VIRAMA, _NUKTA = "्", "़"
_NASAL = {"ं": "n", "ँ": "n", "ः": "h"}
_DIGITS = {chr(0x0966 + i): str(i) for i in range(10)}


def _is_dev(ch: str) -> bool:
    return "ऀ" <= ch <= "ॿ"


def devanagari_to_latin(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in _CONS:
            base = _CONS[ch]
            j = i + 1
            if j < n and text[j] == _NUKTA:
                base = _NUKTA_MAP.get(ch, base)
                j += 1
            if j < n and text[j] in _MATRAS:
                out.append(base + _MATRAS[text[j]])
                j += 1
            elif j < n and text[j] == _VIRAMA:
                out.append(base)
                j += 1
            else:
                # inherent schwa; drop it at word end (schwa deletion)
                end = j >= n or not _is_dev(text[j]) or text[j] in "।॥"
                nasal_end = j < n and text[j] in _NASAL and (j + 1 >= n or not _is_dev(text[j + 1]))
                out.append(base if end and not nasal_end else base + "a")
            i = j
        elif ch in _VOWELS:
            out.append(_VOWELS[ch])
            i += 1
        elif ch in _NASAL:
            # word-final anusvara/chandrabindu is vowel nasalisation (हैं "hai(n)",
            # में "me(n)"), which informal romanization usually omits
            final = i + 1 >= n or not _is_dev(text[i + 1])
            out.append("" if final and ch != "ः" else _NASAL[ch])
            i += 1
        elif ch in _DIGITS:
            out.append(_DIGITS[ch])
            i += 1
        elif ch in "।॥":
            out.append(".")
            i += 1
        elif ch in _MATRAS or ch in (_VIRAMA, _NUKTA):
            i += 1  # stray combining sign
        else:
            out.append(ch)
            i += 1
    return "".join(out)


_LOOSE_RULES = [
    (r"([kgcjtdpb])h", r"\1"),  # aspirates: kh->k, bh->b, chh->ch->c
    (r"sh", "s"),
    (r"ch", "c"),
    (r"ph", "f"),
    (r"w", "v"),
    (r"z", "j"),
    (r"q", "k"),
    (r"ee|ii|ey", "i"),
    (r"oo|uu|ou", "u"),
    (r"aa", "a"),
    (r"ai|ay", "e"),
    (r"au|aw", "o"),
    (r"y", "i"),
    (r"(.)\1+", r"\1"),  # doubled letters
    (r"(?<=\w)a\b", ""),  # final -a (sachiva / sachiv)
    (r"(?<=\w)h\b", ""),  # final -h (hai / haih)
]


def loose_key(text: str) -> str:
    """Fold a romanized string to a coarse spelling-insensitive key."""
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    for pat, rep in _LOOSE_RULES:
        t = re.sub(pat, rep, t)
    return t


def romanize_hindi(text: str) -> str:
    return devanagari_to_latin(text)
