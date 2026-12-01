"""Tests for the command-line interface helpers (no models)."""
import pytest

from eco.__main__ import color_diff, main


def test_color_diff_plain():
    d = [{"op": "=", "ref": "o", "hyp": "o"}, {"op": "S", "ref": "gato", "hyp": "rato"},
         {"op": "D", "ref": "preto", "hyp": None}, {"op": "I", "ref": None, "hyp": "aqui"}]
    assert color_diff(d, use_color=False) == "o gato→rato [-preto] [+aqui]"


def test_color_diff_has_ansi():
    assert "\033[" in color_diff([{"op": "=", "ref": "a", "hyp": "a"}], use_color=True)


def test_requires_subcommand():
    with pytest.raises(SystemExit):
        main([])
