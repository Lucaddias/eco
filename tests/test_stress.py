"""Tests for the stress-test data files and best-of scoring."""
import pytest

from eco.stress import Item, best_match, load_stress, stress_langs

CATEGORIES = {"plain", "cardinal", "year", "date", "currency", "percent", "time", "abbrev",
              "acronym", "ordinal", "decimal", "phone", "web", "names"}


@pytest.mark.parametrize("lang", stress_langs())
def test_stress_file_is_well_formed(lang):
    items = load_stress(lang)
    assert len(items) == 42
    assert {i.category for i in items} == CATEGORIES
    for i in items:
        assert i.written.strip() and all(s.strip() for s in i.spoken)


@pytest.mark.parametrize("lang", stress_langs())
def test_spoken_forms_have_no_digits(lang):
    for i in load_stress(lang):
        assert not any(ch.isdigit() for s in i.spoken for ch in s), i


def test_best_match_accepts_written_digits():
    it = Item("year", "Born in 1998.", ["born in nineteen ninety eight"])
    assert best_match(it, "Born in 1998", "en")["errors"] == 0
    assert best_match(it, "born in nineteen ninety-eight", "en")["errors"] == 0


def test_best_match_picks_alternative():
    it = Item("time", "At 9:30.", ["at nine thirty", "at half past nine"])
    r = best_match(it, "at half past nine", "en")
    assert r["errors"] == 0 and r["matched"] == "at half past nine"


def test_best_match_counts_errors():
    it = Item("acronym", "The FBI came.", ["the f b i came"])
    assert best_match(it, "the effbee eye came", "en")["errors"] > 0


def test_gold_match_accepts_digits_for_spoken_money():
    from eco.stress import best_match, gold_match, load_stress
    it = next(i for i in load_stress("pt") if i.written == "O ingresso custa R$ 25.")
    hyp = "O ingresso custa 25 reais."
    assert best_match(it, hyp, "pt")["wer"] > 0
    assert gold_match(it, hyp, "pt")["wer"] == 0
    assert gold_match(it, it.spoken[0], "pt")["wer"] == 0
