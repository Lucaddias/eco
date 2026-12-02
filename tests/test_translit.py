"""Tests for the loose Devanagari transliteration used for Hindi scoring."""
import pytest

from eco.metrics import normalize, wer
from eco.translit import devanagari_to_latin, loose_key


@pytest.mark.parametrize("dev,lat", [
    ("कमल", "kamal"),          # word-final schwa deletion
    ("नमस्ते", "namaste"),       # virama cluster
    ("हिंदी", "hindee"),         # anusvara + long ii
    ("चूहे", "choohe"),
    ("ज़रूर", "zaroor"),          # nukta
    ("१२३", "123"),             # devanagari digits
    ("राम।", "raam."),          # danda
])
def test_devanagari_to_latin(dev, lat):
    assert devanagari_to_latin(dev) == lat


def test_latin_passthrough():
    assert devanagari_to_latin("Wi-Fi 2013") == "Wi-Fi 2013"


@pytest.mark.parametrize("a,b", [
    ("choohe", "chuhe"),
    ("madhumeh", "madume"),
    ("sachiv", "sachiva"),
    ("hamaare", "hamare"),
    ("vishvavidyaalay", "vishwavidyalay"),
])
def test_loose_key_folds_spelling_variants(a, b):
    assert loose_key(a) == loose_key(b)


def test_loose_key_keeps_distinct_words_distinct():
    assert loose_key("kal") != loose_key("mal")


def test_hindi_romanized_normalization_gives_low_wer():
    ref = "उन्होंने कहा कि अब हमारे पास चूहे हैं"
    hyp = "Unho ne kaha, ki ab hamare pas chuhe hai"
    # native script: everything wrong
    assert wer(ref, hyp, "hi") >= 1.0
    # romanized loose comparison: only the word split "unho ne" differs
    r = normalize(ref, "hi", romanize=True)
    h = normalize(hyp, "hi", romanize=True)
    assert wer(r, h, "hi", normalized=True) <= 0.3


def test_hangul_to_latin():
    from eco.translit import hangul_to_latin
    assert hangul_to_latin("한국어") == "hangukeo"  # syllable by syllable, no liaison
    assert hangul_to_latin("서울 ok") == "seoul ok"


def test_korean_key_matches_asr_style_romanization():
    from eco.metrics import align
    from eco.translit import rom_key
    ref, hyp = rom_key("당뇨병", "ko"), rom_key("tangyubang", "ko")
    assert align(list(ref), list(hyp)).errors < len(ref) / 2  # approximate by design


def test_japanese_romanization_optional():
    import pytest
    pytest.importorskip("pyopenjtalk")
    from eco.translit import rom_key
    assert rom_key("我々", "ja") == rom_key("Wareware", "ja")
