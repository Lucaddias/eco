"""Unit tests for benchmark helpers and audio degradations (no models needed)."""
import numpy as np
import pytest

from eco.audio import add_white_noise, babble, snr_db, telephone
from eco.bench import aggregate, bootstrap_ci, load_flores, score
from eco.engine import COMMON_LANGS


def _tone(sec=1.0, sr=24000, f=220.0):
    t = np.arange(int(sec * sr)) / sr
    return (0.3 * np.sin(2 * np.pi * f * t)).astype(np.float32)


@pytest.mark.parametrize("snr", [0, 10, 20])
def test_white_noise_hits_target_snr(snr):
    x = _tone()
    y = add_white_noise(x, snr)
    assert snr_db(x, y) == pytest.approx(snr, abs=0.05)
    assert y.dtype == np.float32 and len(y) == len(x)


def test_white_noise_is_seeded():
    x = _tone()
    assert np.array_equal(add_white_noise(x, 5, seed=1), add_white_noise(x, 5, seed=1))


def test_babble_snr():
    x = _tone()
    y = babble(x, [_tone(0.3, f=500), _tone(0.7, f=700)], 5)
    assert snr_db(x, y) == pytest.approx(5, abs=0.05)


def test_telephone_keeps_length_and_removes_highs():
    sr = 24000
    hi = _tone(f=6000)
    y = telephone(hi, sr)
    assert len(y) == len(hi)
    assert np.abs(y).mean() < 0.1 * np.abs(hi).mean()


def test_flores_parallel():
    sents = {l: load_flores(l, n=5) for l in COMMON_LANGS + ["hi"]}
    assert all(len(v) == 5 for v in sents.values())
    assert len(load_flores("en")) == 1012


def test_score_counts():
    s = score("The cat sat.", "the bat sat down", "en")
    assert s["ref_words"] == 3 and s["errors"] == 2 and s["subs"] == 1 and s["ins"] == 1


def _rec(lang, errors, words, voice="v"):
    return dict(lang=lang, voice=voice, errors=errors, ref_words=words, char_errors=errors,
                ref_chars=words * 5, subs=errors, dels=0, ins=0, tts_sec=0.1, asr_sec=0.2,
                audio_sec=1.0)


def test_aggregate_is_corpus_level():
    rows = aggregate([_rec("en", 1, 10), _rec("en", 0, 30)], by=("lang",))
    assert rows[0]["wer"] == pytest.approx(1 / 40)
    assert rows[0]["perfect"] == pytest.approx(0.5)
    assert rows[0]["tts_rtf"] == pytest.approx(0.1)


def test_bootstrap_ci_contains_point():
    recs = [_rec("en", i % 3, 10) for i in range(50)]
    lo, hi = bootstrap_ci(recs)
    point = aggregate(recs, by=("lang",))[0]["wer"]
    assert lo <= point <= hi
