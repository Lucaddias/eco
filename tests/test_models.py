"""Integration tests with the real models (slow; run with `pytest -m models`)."""
import numpy as np
import pytest

pytestmark = pytest.mark.models


@pytest.fixture(scope="module")
def eco():
    from eco.engine import Eco

    return Eco()


def test_tts_produces_audio(eco):
    a = eco.speak("Hello there.", voice="Eleanor", lang="en")
    assert a.dtype == np.float32 and 0.5 < len(a) / 24000 < 5
    assert np.abs(a).max() > 0.01


def test_all_languages_have_voices(eco):
    from eco.engine import ALL_LANGS

    assert all(eco.voices[lang] for lang in ALL_LANGS)


@pytest.mark.parametrize("lang,text", [
    ("en", "The weather is nice today."),
    ("pt", "Hoje o tempo está bonito."),
    ("es", "Hoy hace buen tiempo."),
])
def test_roundtrip_is_intelligible(eco, lang, text):
    from eco.metrics import wer

    hyp = eco.hear(eco.speak(text, lang=lang), lang=lang)
    assert wer(text, hyp, lang) <= 0.25, hyp


def test_batch_matches_single(eco):
    a = eco.speak("One two three.", lang="en")
    b = eco.speak("Four five six.", lang="en")
    assert eco.hear([a, b], lang="en") == [eco.hear(a, lang="en"), eco.hear(b, lang="en")]


def test_hindi_comes_back_romanized(eco):
    """Documents the finding in docs/DECISOES.md (D5)."""
    hyp = eco.hear(eco.speak("नमस्ते, आप कैसे हैं?", lang="hi"), lang="hi")
    latin = sum(c.isascii() and c.isalpha() for c in hyp)
    assert latin > len(hyp) * 0.5, hyp


def test_lint_fixes_money_and_keeps_meaning(eco):
    """Core E11 claim on real models: verbalizing money round-trips better, and
    rewrites that would change the meaning are never proposed."""
    from eco.lint import lint_sentence

    r = lint_sentence(eco, "O ingresso custa R$ 25.", "pt", eco.voices["pt"][:2])
    assert r.best == "moeda" and r.improves
    r = lint_sentence(eco, "He finished 3rd in the race.", "en", eco.voices["en"][:2])
    assert "three rd" not in " ".join(r.rewrites.values())
