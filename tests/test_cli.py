"""Tests for the command-line interface helpers (no models)."""
import pytest

from eco.__main__ import asr_context, color_diff, main


def test_color_diff_plain():
    d = [{"op": "=", "ref": "o", "hyp": "o"}, {"op": "S", "ref": "gato", "hyp": "rato"},
         {"op": "D", "ref": "preto", "hyp": None}, {"op": "I", "ref": None, "hyp": "aqui"}]
    assert color_diff(d, use_color=False) == "o gato→rato [-preto] [+aqui]"


def test_color_diff_has_ansi():
    assert "\033[" in color_diff([{"op": "=", "ref": "a", "hyp": "a"}], use_color=True)


def test_requires_subcommand():
    with pytest.raises(SystemExit):
        main([])


def test_asr_context():
    t = "Ontem Wojciech foi de Gdańsk a Worcester com Wojciech."
    assert asr_context(t, None, False) == ""
    assert asr_context(t, None, True) == "Wojciech, Gdańsk, Worcester"
    assert asr_context(t, " Ana , ,Bia", True) == "Ana, Bia"  # explicit names win
    assert asr_context("Wojciech moved to Gdańsk.", None, True, "en") == "Wojciech, Gdańsk"


def test_asr_context_caps_explicit_names(capsys):
    assert asr_context("x", "a, b, c, d, e, f", False) == "a, b, c, d, e"
    assert "5 primeiros" in capsys.readouterr().err
