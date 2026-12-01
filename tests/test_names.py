"""Tests for the proper-noun heuristic and per-class error attribution."""
from eco.names import class_errors, proper_nouns, tag_tokens


def test_sentence_initial_word_is_not_a_name():
    assert proper_nouns("The cat met Sara Danius in Stockholm.") == ["Sara", "Danius", "Stockholm"]


def test_after_period_resets():
    assert proper_nouns("He left. Then Maria came.") == ["Maria"]


def test_acronyms_count():
    assert "NASA" in proper_nouns("Yesterday NASA said so.")


def test_quotes_handled():
    assert proper_nouns('"We now have mice," said Ehud Ur.') == ["Ehud", "Ur"]


def test_devanagari_has_no_names():
    assert proper_nouns("सोमवार को सारा डेनियस ने कहा") == []


def test_class_errors():
    r = class_errors("The doctor Ehud Ur said hello.", "the doctor eudur said hello", "en")
    assert r["name_words"] == 2 and r["other_words"] == 4
    assert r["name_errors"] == 2 and r["other_errors"] == 0


def test_tag_tokens_length():
    assert len(tag_tokens("a b  c")) == 3
