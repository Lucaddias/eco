"""Fast unit tests for eco.metrics (no models needed)."""
import pytest

from eco.metrics import align, cer, normalize, wer, word_diff


class TestNormalize:
    def test_case_and_punctuation(self):
        assert normalize("Hello, World!") == "hello world"

    def test_apostrophes_join(self):
        assert normalize("L'homme", "fr") == normalize("lhomme", "fr")

    def test_hyphen_splits(self):
        assert normalize("well-known") == "well known"

    def test_numbers_expanded_en(self):
        assert normalize("I have 4 cats") == "i have four cats"

    def test_numbers_expanded_pt(self):
        assert normalize("Tenho 4 gatos", "pt") == "tenho quatro gatos"

    def test_thousands_separator(self):
        assert normalize("1,000", "en") == normalize("one thousand", "en")

    def test_decimal(self):
        assert "point" in normalize("3.5", "en")

    def test_russian_yo(self):
        assert normalize("ёлка", "ru") == normalize("елка", "ru")

    def test_unicode_nfkc(self):
        # composed vs decomposed accent
        assert normalize("café", "fr") == normalize("café", "fr")

    def test_hindi_has_no_number_expansion(self):
        assert normalize("4", "hi") == "4"

    def test_dotted_abbreviation(self):
        assert normalize("U.S. China") == normalize("US China") == "us china"

    def test_dotted_identifier_not_decimal(self):
        assert normalize("802.11n") == normalize("802-11N")

    def test_version_number(self):
        assert normalize("v1.2.3") == normalize("v1 2 3")

    def test_no_expand(self):
        assert normalize("4 cats", expand_numbers=False) == "4 cats"


class TestAlign:
    def test_identical(self):
        a = align(list("abc"), list("abc"))
        assert a.errors == 0 and a.hits == 3

    def test_counts(self):
        a = align("the cat sat".split(), "the bat sat down".split())
        assert (a.substitutions, a.deletions, a.insertions) == (1, 0, 1)
        assert a.ref_len == 3

    def test_empty(self):
        assert align([], []).errors == 0
        assert align(["a"], []).deletions == 1
        assert align([], ["a"]).insertions == 1


class TestRates:
    def test_wer_perfect(self):
        assert wer("Hello there.", "hello there") == 0.0

    def test_wer_one_sub(self):
        assert wer("the cat sat", "the bat sat") == pytest.approx(1 / 3)

    def test_wer_can_exceed_one(self):
        assert wer("a", "b c d") == pytest.approx(3.0)

    def test_wer_empty_ref(self):
        assert wer("", "") == 0.0
        assert wer("", "x") == 1.0

    def test_digits_vs_words_equal(self):
        assert wer("I was born in 1990", "I was born in nineteen ninety", "en") > 0  # year vs cardinal
        assert wer("There are 12 apples", "there are twelve apples", "en") == 0.0

    def test_cer(self):
        assert cer("abcd", "abed") == pytest.approx(0.25)


def test_word_diff_ops():
    d = word_diff("O gato subiu", "o rato subiu", "pt")
    assert [x["op"] for x in d] == ["=", "S", "="]
    assert d[1] == {"op": "S", "ref": "gato", "hyp": "rato"}


def test_units_after_decimal_keep_decimal_reading():
    assert normalize("2.4Ghz") == normalize("2.4 GHz") == "two point four ghz"


def test_is_runaway():
    from eco.metrics import is_runaway
    loop = "uma cidade que não tem " * 20
    assert is_runaway(10, loop)
    assert not is_runaway(10, "uma cidade que não tem nada")  # short
    assert not is_runaway(3, " ".join(f"w{i}" for i in range(40)))  # long but no repetition
