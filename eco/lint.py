"""TTS lint: find words a tiny TTS will garble, and try rewrites that round-trip better.

The idea comes from experiments E6/E10: much of the round-trip error on numbers,
symbols and acronyms comes from the TTS *text front-end*, not from the voice.
Feeding the TTS an already-verbalized form often fixes it. Since the round-trip
is an automatic judge, we can simply *try* candidate rewrites and keep the one
the ASR understands best.

Pure functions (candidate generation, scoring) are unit-tested; `lint_sentence`
needs an `Eco` instance.
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field

from .metrics import _expand_numbers, align, normalize

SYMBOLS = {
    "en": {"%": " percent", "&": " and ", "@": " at ", "+": " plus "},
    "pt": {"%": " por cento", "&": " e ", "@": " arroba ", "+": " mais "},
    "es": {"%": " por ciento", "&": " y ", "@": " arroba ", "+": " más "},
    "fr": {"%": " pour cent", "&": " et ", "@": " arobase ", "+": " plus "},
    "de": {"%": " Prozent", "&": " und ", "@": " at ", "+": " plus "},
    "it": {"%": " per cento", "&": " e ", "@": " chiocciola ", "+": " più "},
    "ru": {"%": " процентов", "&": " и ", "@": " собака ", "+": " плюс "},
}
_ACRONYM = re.compile(r"\b([A-Z]{2,5})\b")


# currency symbol -> (singular, plural, cent singular, cent plural) per language
CURRENCY = {
    "en": {"$": ("dollar", "dollars", "cent", "cents"), "€": ("euro", "euros", "cent", "cents"),
           "£": ("pound", "pounds", "penny", "pence"), "R$": ("real", "reais", "centavo", "centavos")},
    "pt": {"R$": ("real", "reais", "centavo", "centavos"), "$": ("dólar", "dólares", "centavo", "centavos"),
           "US$": ("dólar", "dólares", "centavo", "centavos"), "€": ("euro", "euros", "centavo", "centavos"),
           "£": ("libra", "libras", "centavo", "centavos")},
    "es": {"€": ("euro", "euros", "céntimo", "céntimos"), "$": ("dólar", "dólares", "centavo", "centavos"),
           "US$": ("dólar", "dólares", "centavo", "centavos"), "£": ("libra", "libras", "penique", "peniques")},
    "fr": {"€": ("euro", "euros", "centime", "centimes"), "$": ("dollar", "dollars", "cent", "cents"),
           "£": ("livre", "livres", "penny", "pence")},
    "de": {"€": ("Euro", "Euro", "Cent", "Cent"), "$": ("Dollar", "Dollar", "Cent", "Cent"),
           "£": ("Pfund", "Pfund", "Penny", "Pence")},
    "it": {"€": ("euro", "euro", "centesimo", "centesimi"), "$": ("dollaro", "dollari", "centesimo", "centesimi"),
           "£": ("sterlina", "sterline", "penny", "pence")},
}
_AND = {"en": " and ", "pt": " e ", "es": " con ", "fr": " et ", "de": " und ", "it": " e "}
_SCALES = {"en": r"million|billion|thousand", "pt": r"milhão|milhões|bilhão|bilhões|mil",
           "es": r"millón|millones|mil millones|mil", "fr": r"millions?|milliards?",
           "de": r"Millionen|Million|Milliarden|Milliarde", "it": r"milioni|milione|miliardi|miliardo"}
_OF = {"en": "", "pt": " de", "es": " de", "fr": " de", "de": "", "it": " di"}
_N2W = {"en": "en", "pt": "pt_BR", "es": "es", "fr": "fr", "de": "de", "it": "it"}
# "1" before a currency noun: "ein Euro", "un euro" (num2words gives the counting form)
_ONE = {"de": "ein", "it": "un"}


def _of(lang: str, noun: str) -> str:
    """" de euros" -> " d'euros" in French; plain " de"/" di"/"" elsewhere."""
    of = _OF[lang]
    if lang == "fr" and noun[:1].lower() in "aeiouyéèêh":
        return " d'" + noun
    return f"{of} {noun}"


def _parse_amount(num: str, lang: str) -> tuple[int, int, str] | None:
    """Return (integer part, cents, fraction digits as written) for "1,250.50" / "1.250,50".

    The language's convention wins, but a lone "other" separator is understood too:
    "2.5" in Portuguese is 2,5 and "1.250" in English is 1250 (three digits after it).
    Returns None when the amount is ambiguous, so the caller leaves it as written.
    """
    dec, thou = (".", ",") if lang == "en" else (",", ".")
    if dec not in num and thou in num and not re.fullmatch(rf"\d{{1,3}}(\{thou}\d{{3}})+", num):
        dec, thou = thou, dec  # "2.5" written the English way in pt, "2,5" in en
    if re.fullmatch(rf"\d{{1,3}}(\{dec}\d{{3}})+", num) and thou not in num:
        num = num.replace(dec, "")  # "1.250" in en: European thousands, not cents
    if re.search(rf"\{thou}\d{{3}}(?!\d)", num):
        num = num.replace(thou, "")
    whole, _, frac = num.partition(dec)
    if not whole.isdigit() or (frac and not frac.isdigit()):
        return None
    cents = int((frac + "00")[:2]) if frac else 0
    return int(whole), cents, frac


def _words(n: int | float, lang: str) -> str:
    from num2words import num2words

    return num2words(n, lang=_N2W[lang])


def _money_words(n: int, lang: str) -> str:
    return _ONE[lang] if n == 1 and lang in _ONE else _words(n, lang)


def rewrite_currency(text: str, lang: str) -> str:
    """Verbalize money: "R$ 8,50" -> "oito reais e cinquenta centavos"."""
    table = CURRENCY.get(lang)
    if not table:
        return text
    syms = "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True))
    num = r"\d[\d.,]*\d|\d"
    scale = _SCALES[lang]
    pat = re.compile(rf"(?P<s1>{syms})\s?(?P<n1>{num})(?:\s(?P<sc1>{scale}))?"
                     rf"|(?P<n2>{num})(?:\s(?P<sc2>{scale}))?\s?(?P<s2>{syms})(?!\w)")

    def repl(m: re.Match) -> str:
        sym = m.group("s1") or m.group("s2")
        n = m.group("n1") or m.group("n2")
        sc = m.group("sc1") or m.group("sc2")
        sing, plur, csing, cplur = table[sym]
        parsed = _parse_amount(n, lang)
        if parsed is None:
            return m.group(0)
        whole, cents, frac = parsed
        if sc:  # "1,5 milhão de euros": read the number as a decimal, then the scale
            value = float(f"{whole}.{frac}") if frac else whole
            return f"{_words(value, lang)} {sc}{_of(lang, plur)}"
        cent_words = f"{_money_words(cents, lang)} {csing if cents == 1 else cplur}"
        if whole == 0 and cents:  # "$0.99" -> "ninety-nine cents", not "zero dollars and ..."
            return cent_words
        out = f"{_money_words(whole, lang)} {sing if whole == 1 else plur}"
        if cents:
            out += f"{_AND[lang]}{cent_words}"
        return out

    return re.sub(r"\s+", " ", pat.sub(repl, text)).strip()


def canonical_money(text: str, lang: str) -> str:
    """Rewrite "8,50 reais" / "R$ 8,50" alike, so compact ASR output compares fairly."""
    table = CURRENCY.get(lang)
    if not table:
        return text
    names = {}
    for sym, (sing, plur, _, _) in table.items():
        names.setdefault(sing, sym)
        names.setdefault(plur, sym)
    alt = "|".join(sorted(map(re.escape, names), key=len, reverse=True))
    text = re.sub(rf"(\d[\d.,]*\d|\d)\s+({alt})\b", lambda m: f"{names[m.group(2)]} {m.group(1)}", text)
    return rewrite_currency(text, lang)


def _tidy(text: str) -> str:
    text = re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s+", " ", text))
    return re.sub(r"(?<!\.)\.\.(?!\.)", ".", text).strip()  # "O. K.." -> "O. K." (keeps "...")


# Numbers whose cardinal reading would change the meaning; never spelled out as cardinals.
# Found by E11: "3rd" -> "three rd", "14:45" -> "catorce: cuarenta y cinco",
# "3456-0142" -> "três mil ... - cento e quarenta e dois", "90210" -> "noventa mil ...".
_NOT_CARDINAL = [  # order matters: at the same position the first pattern wins
    r"\d{1,2}[:h]\d{2}\b",         # times: 14:45, 6h30 (before the glued-unit rule, or "9h30" -> "9h trinta")
    r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b",  # dotted dates: 12.05.2001
    r"\d+(?:[ \u00a0]\d+){2,}",       # digit groups split by spaces: 01 45 67 89 12, 347 123 4567
    r"\d+(?:[.,]\d+)*[^\W\d_]+",  # ordinals and units glued to the number: 3rd, 2º, 6h, 2.4GHz, 1,5km
    r"\d+(?:[-–/]\d+)+",          # phones, postcodes, dates: 3456-0142, 20271-110, 25/12
    r"(?<![\d.,])\d{5,}(?!\d|[.,]\d)",  # long digit runs are codes, not quantities: 90210
    r"(?<![\d.,])0\d+",               # a leading zero means a code: 030, 00184
    # a number right after "dial/call/ligue/llame..." is read digit by digit: "Dial 911"
    r"(?i:(?<=\bdial )|(?<=\bcall )|(?<=\bligue )|(?<=\bligue para o )|(?<=\bdisque )|(?<=\bmarque )"
    r"|(?<=\bllame al )|(?<=\bllama al )|(?<=\bmarca el )|(?<=\bappelez le )|(?<=\bcomposez le )"
    r"|(?<=\bwählen sie )|(?<=\bchiama il )|(?<=\bchiamate il )|(?<=\bchiamami al ))\d+",
]
# German ordinals are a number plus a period before the next word: "am 3. März", "die 2. Straße"
_DE_ORDINAL = r"\d+\.(?=\s+\w)"
# German reads 1100-1999 as years ("neunzehnhundert..."), not "eintausendneunhundert..."
_DE_YEAR = re.compile(r"(?<![\d.,])1[1-9]\d\d(?![\d.,]\d)")


def _spell(text: str, lang: str) -> str:
    if lang == "de":
        from num2words import num2words

        text = _DE_YEAR.sub(lambda m: num2words(int(m.group(0)), lang="de", to="year"), text)
    return _expand_numbers(text, lang)


def rewrite_numbers(text: str, lang: str) -> str:
    """Spell out plain quantities. Money (left to `rewrite_currency`), ordinals,
    times, phone numbers and codes are kept as written."""
    keep = list(_NOT_CARDINAL)
    if lang == "de":
        keep.append(_DE_ORDINAL)
    table = CURRENCY.get(lang, {})
    if table:
        syms = "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True))
        keep.append(rf"(?:{syms})\s?\d[\d.,]*\d?|\d[\d.,]*\s?(?:{syms})(?!\w)")
    protect = re.compile("|".join(f"(?:{k})" for k in keep))
    parts, last = [], 0
    for m in protect.finditer(text):
        parts.append(_spell(text[last:m.start()], lang))
        parts.append(m.group(0))
        last = m.end()
    parts.append(_spell(text[last:], lang))
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def rewrite_symbols(text: str, lang: str) -> str:
    for sym, word in SYMBOLS.get(lang, {}).items():
        text = text.replace(sym, word)
    return re.sub(r"\s+", " ", text).strip()


def _says_as_word(w: str) -> bool:
    """Consonants and vowels alternate (NASA, ONU, ADAC): people say it as a word.
    A consonant cluster or no vowel at all (FBI, SNCF, IBGE, TV) is spelled out. Found by E11
    in Italian: "O. N. U." round-tripped well against itself but worse against the gold."""
    shape = "".join("v" if c in "AEIOU" else "c" for c in w)
    return "v" in shape and "cc" not in shape


def rewrite_acronyms(text: str, lang: str) -> str:
    """Spell short all-caps tokens letter by letter: "FBI" -> "F. B. I."."""
    def spell(m: re.Match) -> str:
        w = m.group(1)
        if re.fullmatch(r"[IVXLCDM]+", w):  # roman numeral (século XXI), not an acronym
            return w
        if _says_as_word(w):  # NASA, ONU, UNO, CAP are read as words; spelling them changes them
            return w
        return " ".join(c + "." for c in w)

    return _ACRONYM.sub(spell, text)


REWRITES = {"moeda": rewrite_currency, "números": rewrite_numbers,
            "símbolos": rewrite_symbols, "siglas": rewrite_acronyms}


def candidates(text: str, lang: str) -> dict[str, str]:
    """Original plus every combination of rewrites that actually changes the text."""
    out = {"original": text}
    names = list(REWRITES)
    for k in range(1, len(names) + 1):
        for combo in itertools.combinations(names, k):
            t = text
            for n in combo:
                t = REWRITES[n](t, lang)
            t = _tidy(t)
            if t not in out.values():
                out[" + ".join(combo)] = t
    return out


def best_wer(refs: list[str], hyp: str, lang: str) -> float:
    """WER of `hyp` against the closest of several equivalent references."""
    h = normalize(canonical_money(hyp, lang), lang).split()
    best = float("inf")
    for r in refs:
        rw = normalize(canonical_money(r, lang), lang).split()
        best = min(best, align(rw, h).errors / max(len(rw), 1))
    return best


def risky_words(text: str, hyps: list[str], lang: str, threshold: float = 0.5) -> list[str]:
    """Reference words substituted/deleted in at least `threshold` of the hypotheses."""
    ref = normalize(text, lang).split()
    fails = [0] * len(ref)
    for h in hyps:
        i = 0
        for op, _, _ in align(ref, normalize(h, lang).split()).ops:
            if op == "I":
                continue
            if op in ("S", "D"):
                fails[i] += 1
            i += 1
    return [w for w, f in zip(ref, fails, strict=True) if hyps and f / len(hyps) >= threshold]


@dataclass
class LintResult:
    text: str
    lang: str
    scores: dict[str, float] = field(default_factory=dict)  # candidate name -> mean WER over voices
    rewrites: dict[str, str] = field(default_factory=dict)
    risky: list[str] = field(default_factory=list)
    hyps: dict[str, list[str]] = field(default_factory=dict)

    @property
    def best(self) -> str:
        # prefer the original on ties: don't rewrite unless it helps
        return min(self.scores, key=lambda k: (round(self.scores[k], 6), k != "original"))

    @property
    def improves(self) -> bool:
        return self.scores[self.best] < self.scores["original"] - 1e-9


def single_candidates(text: str, lang: str) -> dict[str, str]:
    """Original plus each rewrite applied alone (only those that change the text)."""
    out = {"original": text}
    for name, fn in REWRITES.items():
        t = _tidy(fn(text, lang))
        if t not in out.values():
            out[name] = t
    return out


def lint_sentence(eco, text: str, lang: str, voices: list[str] | None = None,
                  exhaustive: bool = False) -> LintResult:
    """Pick the rewrite that round-trips best.

    Greedy by default: score the original and each single rewrite, then (if two or
    more helped) their combination. At most len(REWRITES) + 2 candidates instead of
    2^len(REWRITES); `exhaustive=True` tries every combination.
    """
    voices = voices or eco.voices[lang][:3]
    res = LintResult(text=text, lang=lang)

    def evaluate(cands: dict[str, str]):
        res.rewrites.update(cands)
        refs = list(res.rewrites.values())
        # one ASR batch for every candidate x voice: far fewer GPU round trips than one per candidate
        names = list(cands)
        audios = [eco.speak(cands[n], voice=v, lang=lang) for n in names for v in voices]
        heard = eco.hear(audios, lang=lang) if audios else []
        for k, name in enumerate(names):
            res.hyps[name] = heard[k * len(voices):(k + 1) * len(voices)]
        # rescore everything against the (possibly grown) set of equivalent references
        for name, hyps in res.hyps.items():
            res.scores[name] = sum(best_wer(refs, h, lang) for h in hyps) / len(hyps)

    if exhaustive:
        evaluate(candidates(text, lang))
    else:
        evaluate(single_candidates(text, lang))
        helped = [n for n in REWRITES if n in res.scores and res.scores[n] < res.scores["original"] - 1e-9]
        if len(helped) >= 2:
            t = text
            for n in helped:
                t = REWRITES[n](t, lang)
            t = _tidy(t)
            if t not in res.rewrites.values():
                evaluate({" + ".join(helped): t})
    res.risky = risky_words(text, res.hyps["original"], lang)
    return res
