"""Tests for the TTS linter (candidate rewrites and scoring) with a fake engine."""
import pytest

from eco.lint import (best_wer, candidates, lint_sentence, rewrite_acronyms, rewrite_currency,
                      rewrite_numbers, rewrite_symbols, risky_words)


def test_rewrite_numbers():
    assert rewrite_numbers("I have 4 cats", "en") == "I have four cats"
    assert rewrite_numbers("Tenho 4 gatos", "pt") == "Tenho quatro gatos"


def test_rewrite_symbols():
    assert rewrite_symbols("15% off", "en") == "15 percent off"
    assert rewrite_symbols("15% de desconto", "pt") == "15 por cento de desconto"


def test_rewrite_acronyms():
    assert rewrite_acronyms("The FBI and NASA", "en") == "The F. B. I. and NASA"  # NASA is said as a word
    assert rewrite_acronyms("A normal Sentence", "en") == "A normal Sentence"


def test_candidates_dedupe_and_include_original():
    c = candidates("Hello world", "en")
    assert c == {"original": "Hello world"}
    c = candidates("The FBI saw 15%", "en")
    assert c["original"] == "The FBI saw 15%"
    assert "números + símbolos + siglas" in c
    assert len(set(c.values())) == len(c)


def test_best_wer_takes_closest_reference():
    assert best_wer(["the F. B. I.", "the FBI"], "the FBI", "en") == 0


def test_risky_words():
    hyps = ["the cat sat", "the bat sat", "the rat sat"]
    assert risky_words("The cat sat", hyps, "en") == ["cat"]
    assert risky_words("The cat sat", hyps, "en", threshold=1.0) == []


class FakeEco:
    """Garbles digits but reads spelled-out numbers fine."""
    voices = {"en": ["A", "B"]}

    def speak(self, text, voice=None, lang=None):
        return text

    def hear(self, audios, lang=None):
        return [a.replace("4", "for") for a in audios]


def test_lint_prefers_rewrite_that_roundtrips():
    r = lint_sentence(FakeEco(), "I have 4 cats", "en")
    assert r.scores["original"] > 0
    assert r.best == "números" and r.improves
    assert r.risky == ["four"]


def test_lint_keeps_original_when_nothing_helps():
    r = lint_sentence(FakeEco(), "Plain words only", "en")
    assert r.best == "original" and not r.improves


@pytest.mark.parametrize("lang,text,expected", [
    ("pt", "O almoço custou R$ 8,50.", "O almoço custou oito reais e cinquenta centavos."),
    ("pt", "O ingresso custa R$ 25.", "O ingresso custa vinte e cinco reais."),
    ("pt", "Custa R$ 1,00.", "Custa um real."),
    ("pt", "Eles arrecadaram € 1,5 milhão.", "Eles arrecadaram um vírgula cinco milhão de euros."),
    ("en", "The ticket costs $25.", "The ticket costs twenty-five dollars."),
    ("en", "Lunch was £8.50.", "Lunch was eight pounds and fifty pence."),
    ("en", "They raised €1.5 million.", "They raised one point five million euros."),
    ("en", "It costs $1,250.", "It costs one thousand, two hundred and fifty dollars."),
    ("es", "La entrada cuesta 25 €.", "La entrada cuesta veinticinco euros."),
    ("es", "El almuerzo costó 8,50 €.", "El almuerzo costó ocho euros con cincuenta céntimos."),
    ("es", "Recaudaron 1,5 millones de dólares.", "Recaudaron 1,5 millones de dólares."),  # no symbol: untouched
    ("ru", "Стоит 5 €.", "Стоит 5 €."),  # unsupported language: untouched
])
def test_rewrite_currency(lang, text, expected):
    assert rewrite_currency(text, lang) == expected


def test_currency_combined_has_no_space_before_period():
    c = candidates("O almoço custou R$ 8,50.", "pt")
    assert c["moeda"] == "O almoço custou oito reais e cinquenta centavos."
    assert all(" ." not in v for v in c.values())


def test_numbers_rewrite_leaves_money_alone():
    assert rewrite_numbers("Paguei R$ 8,50 por 2 cafés", "pt") == "Paguei R$ 8,50 por dois cafés"


def test_compact_money_in_hypothesis_scores_as_correct():
    refs = ["O almoço custou R$ 8,50.", "O almoço custou oito reais e cinquenta centavos."]
    assert best_wer(refs, "O almoço custou 8,50 reais.", "pt") == 0
    assert best_wer(["The ticket costs $25."], "the ticket costs 25 dollars", "en") == 0


class CountingEco(FakeEco):
    def __init__(self):
        self.calls = 0

    def hear(self, audios, lang=None):
        self.calls += len(audios)  # audios transcribed (candidates x voices)
        self.batches = getattr(self, "batches", 0) + 1
        return [a.replace("4", "for").replace("percent", "per cent") for a in audios]


def test_greedy_tries_fewer_candidates_than_exhaustive():
    text = "The FBI said 4 of 15% paid $25"
    g, e = CountingEco(), CountingEco()
    rg = lint_sentence(g, text, "en")
    lint_sentence(e, text, "en", exhaustive=True)
    assert g.calls <= 6 * 2 < e.calls  # FakeEco has 2 voices
    assert g.batches <= 2 and e.batches == 1  # one ASR batch per round
    assert rg.scores[rg.best] <= rg.scores["original"]


def test_greedy_combines_helpful_rewrites():
    r = lint_sentence(CountingEco(), "I have 4 cats and 4 dogs", "en")
    assert r.best == "números" and r.improves


@pytest.mark.parametrize("lang,text", [
    ("en", "He finished 3rd in the race."),
    ("pt", "A Sra. Costa chegou às 6h."),
    ("es", "El vuelo aterriza a las 14:45."),
    ("pt", "Me ligue no 3456-0142."),
    ("pt", "O CEP é 20271-110."),
    ("en", "The code is 90210."),
    ("en", "Dial 911 in an emergency."),
    ("pt", "Em caso de emergência, disque 190."),
    ("es", "En una emergencia, llame al 112."),
])
def test_numbers_rewrite_keeps_non_cardinals(lang, text):
    # found by E11: spelling these out as cardinals changes the meaning
    assert rewrite_numbers(text, lang) == text


def test_numbers_rewrite_still_spells_quantities():
    assert rewrite_numbers("Comprei 3 livros e 1250 folhas.", "pt") == "Comprei três livros e mil, duzentos e cinquenta folhas."


def test_roman_numerals_are_not_acronyms():
    assert rewrite_acronyms("Estamos no século XXI e o IBGE", "pt") == "Estamos no século XXI e o I. B. G. E."


@pytest.mark.parametrize("lang,text,expected", [
    ("en", "Wi-Fi at 2.4GHz and 1.5km away.", "Wi-Fi at 2.4GHz and 1.5km away."),  # numbers rule
    ("pt", "Fica a 1,5km daqui.", "Fica a 1,5km daqui."),
])
def test_numbers_rewrite_keeps_decimals_with_units(lang, text, expected):
    assert rewrite_numbers(text, lang) == expected


@pytest.mark.parametrize("lang,text,expected", [
    ("pt", "Custou US$ 2.5 bilhões.", "Custou dois vírgula cinco bilhões de dólares."),  # used to raise
    ("en", "It cost $2,5 million.", "It cost two point five million dollars."),
    ("en", "It cost $1.250.", "It cost one thousand, two hundred and fifty dollars."),  # not cents
    ("en", "It cost $0.99.", "It cost ninety-nine cents."),
    ("pt", "Custa R$ 0,50.", "Custa cinquenta centavos."),
    ("pt", "Custa R$ 1.250,50.", "Custa mil, duzentos e cinquenta reais e cinquenta centavos."),
])
def test_currency_edge_cases(lang, text, expected):
    assert rewrite_currency(text, lang) == expected


def test_compact_money_with_foreign_separator_does_not_crash():
    assert best_wer(["custou dois reais e cinquenta centavos"], "custou 2.5 reais", "pt") == 0


def test_acronym_at_sentence_end_has_single_period():
    c = candidates("I said OK. FBI.", "en")
    assert ".." not in c["siglas"]


# ---- fr / de / it (E11 extended) ----
@pytest.mark.parametrize("lang,text,expected", [
    ("fr", "Le billet coûte 25 €.", "Le billet coûte vingt-cinq euros."),
    ("fr", "Ils ont récolté 1,5 million €.", "Ils ont récolté un virgule cinq million d'euros."),
    ("fr", "Le déjeuner a coûté 8,50 €.", "Le déjeuner a coûté huit euros et cinquante centimes."),
    ("de", "Die Karte kostet 1 €.", "Die Karte kostet ein Euro."),
    ("de", "Das Mittagessen hat 8,50 € gekostet.", "Das Mittagessen hat acht Euro und fünfzig Cent gekostet."),
    ("de", "Sie haben 1,5 Millionen € gesammelt.", "Sie haben eins Komma fünf Millionen Euro gesammelt."),
    ("it", "Costa 1 €.", "Costa un euro."),
    ("it", "Hanno raccolto € 1,5 milioni.", "Hanno raccolto uno virgola cinque milioni di euro."),
])
def test_currency_fr_de_it(lang, text, expected):
    assert rewrite_currency(text, lang) == expected


def test_german_years_and_ordinals():
    assert rewrite_numbers("Die Brücke wurde 1998 fertiggestellt.", "de") == \
        "Die Brücke wurde neunzehnhundertachtundneunzig fertiggestellt."
    assert rewrite_numbers("Sie wurde 2004 geboren.", "de") == "Sie wurde zweitausendvier geboren."
    # "3." before a word is an ordinal (dritten), never "drei."
    assert rewrite_numbers("Die Besprechung ist am 3. März.", "de") == "Die Besprechung ist am 3. März."
    assert rewrite_numbers("Im Saal stehen 47 Stühle.", "de") == "Im Saal stehen siebenundvierzig Stühle."


@pytest.mark.parametrize("lang,text", [
    ("fr", "Le magasin ouvre à 9h30."),
    ("pt", "A loja abre às 9h30."),
    ("fr", "Appelez le 01 45 67 89 12."),
    ("it", "Chiamami al 347 123 4567."),
    ("de", "Rufen Sie 030 4567 0142 an."),
    ("de", "Ihr Geburtstag ist am 12.05.2001."),
    ("it", "Il CAP è 00184."),
    ("de", "Wählen Sie 112 im Notfall."),
    ("fr", "Composez le 112 en cas d'urgence."),
    ("it", "Chiama il 112 in caso di emergenza."),
])
def test_numbers_rewrite_keeps_codes_fr_de_it(lang, text):
    assert rewrite_numbers(text, lang) == text


def test_stress_rewrites_never_reach_digit_soup():
    """No fr/de/it candidate may contain a digit next to a spelled-out number word."""
    from eco.stress import load_stress
    for lang in ("fr", "de", "it"):
        for it in load_stress(lang):
            for name, t in candidates(it.written, lang).items():
                assert "9h trente" not in t and "347 cento" not in t, (lang, name, t)


@pytest.mark.parametrize("word,spelled", [("NASA", False), ("ONU", False), ("UNO", False), ("ADAC", False),
                                          ("FBI", True), ("SNCF", True), ("IBGE", True), ("TV", True)])
def test_only_unpronounceable_acronyms_are_spelled(word, spelled):
    assert (rewrite_acronyms(word, "it") != word) == spelled


def test_german_number_words_are_joined_for_scoring():
    from eco.stress import Item, _join_numbers, gold_match
    assert _join_numbers("im saal stehen sieben und vierzig stühle".split(), "de") == \
        ["im", "saal", "stehen", "siebenundvierzig", "stühle"]
    assert _join_numbers("hund und katze".split(), "de") == ["hund", "und", "katze"]
    it = Item("cardinal", "Im Saal stehen 47 Stühle.", ["im saal stehen siebenundvierzig stühle"])
    assert gold_match(it, "Im Saal stehen sieben und vierzig Stühle.", "de")["wer"] == 0
