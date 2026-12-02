"""End-to-end test of scripts/summarize.py on synthetic results (no models)."""
import importlib.util
import json
from pathlib import Path

import pytest

from eco.bench import score
from eco.stress import load_stress

ROOT = Path(__file__).resolve().parent.parent


def _load_summarize():
    spec = importlib.util.spec_from_file_location("summarize", ROOT / "scripts" / "summarize.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rec(lang, voice, idx, cond, ref, hyp):
    return {"lang": lang, "voice": voice, "idx": idx, "condition": cond, "ref": ref, "hyp": hyp,
            "audio_sec": 2.0, "tts_sec": 0.1, "asr_sec": 0.2, **score(ref, hyp, lang)}


def write(path, recs):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))


@pytest.fixture
def fake_results(tmp_path):
    langs = {"en": ("The cat met Sara Danius.", "the cat met sarah danius"),
             "pt": ("O gato viu Sara Danius.", "o gato viu sara danius"),
             "hi": ("राम घर गया", "ram ghar gaya")}
    e1 = [rec(l, v, i, "clean", r, h) for l, (r, h) in langs.items() for v in ("A", "B") for i in range(3)]
    e1.append(rec("en", "A", 40, "clean", "ignored beyond thirty", "x"))  # idx >= 30 is filtered
    write(tmp_path / "e1_voices.jsonl", e1)
    conds = ["clean", "white10", "white0", "babble5", "telephone"]
    write(tmp_path / "e2_noise.jsonl", [rec(l, "A", i, c, r, h) for l, (r, h) in langs.items() for c in conds for i in range(2)])
    write(tmp_path / "e3_speed.jsonl", [rec(l, "A", 0, f"speed{s}", r, h) for l, (r, h) in langs.items() for s in (0.7, 1.0, 1.5)])
    write(tmp_path / "e4_autolang.jsonl", [rec(l, "A", 0, c, r, h) for l, (r, h) in langs.items() for c in ("forced", "auto")])
    write(tmp_path / "e5_weights.jsonl", [rec(l, "A", 0, c, r, h) for l, (r, h) in langs.items() for c in ("int8", "int4")])
    items = load_stress("en")
    write(tmp_path / "e6_stress.jsonl", [rec("en", "A", i, "stress", it.written, it.spoken[0]) for i, it in enumerate(items)])
    write(tmp_path / "e10_stressgold.jsonl", [rec("en", "A", i, "spoken", it.spoken[0], "wrong") for i, it in enumerate(items)])
    write(tmp_path / "e7_context.jsonl", [rec(l, "A", 0, c, r, h) for l, (r, h) in langs.items() if l != "hi" for c in ("nocontext", "names")])
    write(tmp_path / "e8_sizes.jsonl", [rec(l, "A", 0, m, r, h) for l, (r, h) in langs.items() for m in ("pico", "nano", "mini")])
    write(tmp_path / "e9_minilangs.jsonl", [rec("ja", "Yuki", 0, "mini", "猫が好き", "猫が好き"), rec("nl", "Sanne", 0, "mini", "Hallo daar", "hallo")])
    write(tmp_path / "e11_lint.jsonl", [
        {"lang": "pt", "idx": 0, "category": "currency", "written": "R$ 25", "chosen": "moeda", "chosen_text": "vinte e cinco reais",
         "lint_scores": {"original": 0.5, "moeda": 0.0}, "gold_wer": {"original": 0.5, "moeda": 0.0}, "risky": []},
        {"lang": "pt", "idx": 1, "category": "plain", "written": "Olá", "chosen": "original", "chosen_text": "Olá",
         "lint_scores": {"original": 0.0}, "gold_wer": {"original": 0.0}, "risky": []}])
    e12 = []
    for v in ("A", "B"):
        for c, hyp in (("written", "x"), ("respelled", "x"), ("written+ctx", "Siobhan met Joaquín."),
                       ("respelled+ctx", "x")):
            e12.append({"lang": "en", "voice": v, "idx": 0, "condition": c, "names": ["Siobhan", "Joaquín"],
                        "hits": 2 if "Siobhan" in hyp else 0, **score("Siobhan met Joaquín.", hyp, "en")})
    write(tmp_path / "e12_respell.jsonl", e12)
    e13 = []
    for i, ref in enumerate(["the cat sat", "a dog ran"]):
        for c in ("batch", "batch2", "reversed", "alone", "resynth_batch"):
            hyp = "the cat sad" if (i == 0 and c == "alone") else ref
            e13.append({**rec("en", "A", i, c, ref, hyp), "tts_identical": True})
    write(tmp_path / "e13_repro.jsonl", e13)
    return tmp_path


def test_summarize_all_experiments(fake_results, monkeypatch):
    mod = _load_summarize()
    monkeypatch.setattr(mod, "RES", fake_results)
    mod.main(write_docs=False)
    S = json.loads((fake_results / "summary.json").read_text())
    md = (fake_results / "tables.md").read_text()

    assert {r["lang"] for r in S["by_lang"]} == {"en", "pt", "hi"}
    assert all(r["n"] == 6 for r in S["by_lang"])  # idx >= 30 filtered out
    assert S["hindi"]["cer_rom"] is not None
    assert S["noise"]["conditions"][0] == "clean"
    assert S["speed"]["speeds"] == [0.7, 1.0, 1.5]
    assert len(S["sizes"]["models"]) == 3
    titles = [t["title"] for t in S["tables"]]
    for key in ("Nomes próprios", "forçado", "int8", "Estresse", "E10", "contexto", "Tamanho", "extras"):
        assert any(key in t for t in titles), key
    # E6 table must hold E6 numbers (spoken forms -> 0% WER), not E10's
    e6 = next(t for t in S["tables"] if t["title"].startswith("Estresse"))
    assert all(cell == "0.0%" for row in e6["rows"] for cell in row[1:])
    lint = next(t for t in S["tables"] if "E11" in t["title"])
    assert lint["rows"][-1][:4] == ["Total", 2, "25.0%", "0.0%"]
    for h in ("E1 ·", "E2 ·", "E3 ·", "E4 ·", "E5 ·", "E6 ·", "E7 ·", "E8 ·", "E9 ·", "E10 ·", "E11 ·", "E12 ·"):
        assert h in md, h
    assert S["kpis"]["sentences"] > 0
    e13t = next(t for t in S["tables"] if "E13" in t["title"])
    assert e13t["rows"][0][1:] == ["0.0%", "100%", 0]   # batch vs itself
    assert e13t["rows"][3][1:] == ["16.7%", "50%", 1]   # "alone" changed one of two sentences
    e12t = next(t for t in S["tables"] if "E12" in t["title"])
    assert e12t["rows"][0][3].startswith("100%") and e12t["rows"][0][5].startswith("100%")  # pick = written+ctx


def test_summarize_with_no_results(tmp_path, monkeypatch):
    mod = _load_summarize()
    monkeypatch.setattr(mod, "RES", tmp_path)
    mod.main(write_docs=False)
    assert json.loads((tmp_path / "summary.json").read_text())["kpis"]["sentences"] == 0


def test_results_svg_is_wellformed():
    import xml.etree.ElementTree as ET
    mod = _load_summarize()
    rows = [{"lang": "en", "wer": 0.04, "wer_lo": 0.035, "wer_hi": 0.045},
            {"lang": "ru", "wer": 0.207, "wer_lo": 0.18, "wer_hi": 0.23},
            {"lang": "hi", "wer": 1.01}]  # Hindi is left out of the figure
    svg = mod.results_svg(rows)
    root = ET.fromstring(svg)
    texts = [t.text for t in root.iter("{http://www.w3.org/2000/svg}text")]
    assert "Inglês" in texts and "Russo" in texts and "Hindi" not in texts
    assert "20,7%" in texts and "4,0%" in texts
    assert mod.results_svg([]) == ""
