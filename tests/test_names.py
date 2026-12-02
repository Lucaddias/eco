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


def test_name_hits_accent_insensitive():
    from eco.names import name_hits
    assert name_hits(["Dvořák", "Łódź", "Søren"], "Soren read Dvorak in Lodz.") == 3
    assert name_hits(["Siobhan", "Joaquín"], "Shivawn met Joaquin.") == 1


def test_names_set_is_consistent():
    from eco.names import load_names
    for lang in ("en", "pt", "es"):
        rows = load_names(lang)
        assert len(rows) == 10
        for r in rows:
            for n in r["names"]:
                assert n in r["written"], (lang, n)


def test_sentence_initial_names_with_vocabulary():
    from eco.names import proper_nouns
    assert proper_nouns("Wojciech moved from Gdańsk to Worcester.") == ["Gdańsk", "Worcester"]
    assert proper_nouns("Wojciech moved from Gdańsk to Worcester.", "en") == ["Wojciech", "Gdańsk", "Worcester"]
    assert proper_nouns("The cat met Sara. Then she left.", "en") == ["Sara"]
    assert proper_nouns("Ontem Siobhan viu o Joaquín.", "pt") == ["Siobhan", "Joaquín"]


def test_context_names_capped_and_german_safe():
    from eco.names import context_names
    t = "Ana viu Bia, Caio, Duda, Edu, Fábio e Gil."
    assert len(context_names(t, "pt")) == 5
    assert context_names("Wojciech moved to Gdańsk.", "en") == ["Wojciech", "Gdańsk"]
    assert "Hund" not in context_names("Hund und Katze sahen Anna.", "de")  # no initial-word rule in German
