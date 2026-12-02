"""Run Eco experiments. Each experiment writes/extends a JSONL file in results/.

Usage:
    python scripts/run_experiments.py pilot
    python scripts/run_experiments.py voices --n 60
    python scripts/run_experiments.py noise --n 40
    ...
All experiments are resumable: re-running skips records already in the JSONL.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eco import audio as A  # noqa: E402
from eco.bench import load_flores, run  # noqa: E402
from eco.engine import ALL_LANGS, Eco  # noqa: E402

RES = ROOT / "results"


def jobs_for(eco: Eco, langs, n, voices="all", start=0, split="devtest"):
    for lang in langs:
        vs = eco.voices[lang] if voices == "all" else eco.voices[lang][:1]
        sents = load_flores(lang, split, n=n, start=start)
        for v in vs:
            for i, s in enumerate(sents):
                yield (lang, v, start + i, s)


def exp_pilot(eco, a):
    run(eco, list(jobs_for(eco, ALL_LANGS, 10, voices="first")), RES / "pilot.jsonl")


def exp_voices(eco, a):
    """E1: every voice of every language on the same N parallel sentences."""
    run(eco, list(jobs_for(eco, ALL_LANGS, a.n, voices="all")), RES / "e1_voices.jsonl")


def exp_noise(eco, a):
    """E2: robustness to white noise / babble / telephone channel (first voice per lang)."""
    jobs = list(jobs_for(eco, ALL_LANGS, a.n, voices="first"))
    out = RES / "e2_noise.jsonl"
    run(eco, jobs, out, condition="clean")
    for snr in (20, 10, 5, 0):
        run(eco, jobs, out, condition=f"white{snr}",
            degrade=lambda x, sr, s=snr: A.add_white_noise(x, s, seed=len(x)))
    # babble: three other FLORES sentences spoken by other voices of the same language
    babble_bank = {}
    for lang in ALL_LANGS:
        vs = eco.voices[lang]
        others = load_flores(lang, "dev", n=3)
        babble_bank[lang] = [eco.speak(t, voice=vs[(k + 1) % len(vs)], lang=lang) for k, t in enumerate(others)]
    for snr in (10, 5, 0):
        for lang in ALL_LANGS:
            run(eco, [j for j in jobs if j[0] == lang], out, condition=f"babble{snr}",
                degrade=lambda x, sr, s=snr, l=lang: A.babble(x, babble_bank[l], s))
    run(eco, jobs, out, condition="telephone", degrade=A.telephone)


def exp_speed(eco, a):
    """E3: speaking rate (TTS speed param) vs intelligibility."""
    jobs = list(jobs_for(eco, ALL_LANGS, a.n, voices="first"))
    for sp in (0.7, 0.85, 1.0, 1.25, 1.5, 2.0):
        run(eco, jobs, RES / "e3_speed.jsonl", condition=f"speed{sp}", speed=sp)


def exp_autolang(eco, a):
    """E4: forced language vs ASR auto language detection."""
    jobs = list(jobs_for(eco, ALL_LANGS, a.n, voices="first"))
    out = RES / "e4_autolang.jsonl"
    run(eco, jobs, out, condition="forced", force_lang=True)
    run(eco, jobs, out, condition="auto", force_lang=False)


def exp_int4(eco, a):
    """E5: int8 (default) vs int4 TTS weights."""
    jobs = list(jobs_for(eco, ALL_LANGS, a.n, voices="first"))
    out = RES / "e5_weights.jsonl"
    run(eco, jobs, out, condition="int8")
    eco4 = Eco(tts_weights="int4")
    eco4.__dict__["asr"] = eco.asr  # share the loaded ASR
    run(eco4, jobs, out, condition="int4")


def exp_stress(eco, a):
    """E6: text-normalization stress test, every voice of en/pt/es."""
    from eco.stress import load_stress, stress_langs

    jobs = [(lang, v, i, it.written) for lang in stress_langs()
            for v in eco.voices[lang] for i, it in enumerate(load_stress(lang))]
    run(eco, jobs, RES / "e6_stress.jsonl", condition="stress")


def exp_stressgold(eco, a):
    """E10: same items as E6, but the TTS reads the gold spoken form (isolates the text front-end)."""
    from eco.stress import load_stress, stress_langs

    jobs = [(lang, v, i, it.spoken[0]) for lang in stress_langs()
            for v in eco.voices[lang] for i, it in enumerate(load_stress(lang))]
    run(eco, jobs, RES / "e10_stressgold.jsonl", condition="spoken")


def exp_lint(eco, a):
    """E11: does `eco lint` help? The linter picks a rewrite with its own criterion; we then
    judge original vs. chosen output against the gold spoken forms of the stress set."""
    import json
    from eco.lint import lint_sentence
    from eco.stress import best_match, gold_match, load_stress, stress_langs

    out = RES / "e11_lint.jsonl"
    done = {(d["lang"], d["idx"]) for d in map(json.loads, out.open())} if out.exists() else set()
    with out.open("a", encoding="utf-8") as f:
        for lang in stress_langs():
            voices = eco.voices[lang][:3]
            for i, it in enumerate(load_stress(lang)):
                if (lang, i) in done:
                    continue
                r = lint_sentence(eco, it.written, lang, voices)
                # gold: closest acceptable reading; "25 reais" for "vinte e cinco reais" is correct
                gold = {k: sum(gold_match(it, h, lang)["wer"] for h in hs) / len(hs) for k, hs in r.hyps.items()}
                # strict (v1 of this experiment): numbers in the hypothesis are not expanded
                strict = {k: sum(best_match(it, h, lang)["wer"] for h in hs) / len(hs) for k, hs in r.hyps.items()}
                f.write(json.dumps({"lang": lang, "idx": i, "category": it.category, "written": it.written,
                                    "chosen": r.best, "chosen_text": r.rewrites[r.best], "lint_scores": r.scores,
                                    "gold_wer": gold, "gold_wer_strict": strict, "risky": r.risky,
                                    "rewrites": r.rewrites, "hyps": r.hyps}, ensure_ascii=False) + "\n")
                f.flush()
            print(f"[lint] {lang} done", flush=True)


def exp_context(eco, a):
    """E7: ASR context biasing with the proper nouns of each sentence."""
    from eco.names import context_names, proper_nouns

    jobs = list(jobs_for(eco, ALL_LANGS, a.n, voices="first"))
    out = RES / "e7_context.jsonl"
    run(eco, jobs, out, condition="nocontext")
    run(eco, jobs, out, condition="names",
        context=lambda lang, text: ", ".join(proper_nouns(text)))
    # D19: what `--auto-names` uses: + sentence-initial names, capped at 5, German-safe
    run(eco, jobs, out, condition="names_auto",
        context=lambda lang, text: ", ".join(context_names(text, lang)))


def exp_respell(eco, a):
    """E12: foreign names. Does a phonetic respelling for the TTS help, alone or with
    the names given to the ASR as context? Always scored against the ORIGINAL spelling."""
    import json

    from eco.bench import score
    from eco.names import load_names, name_hits

    out = RES / "e12_respell.jsonl"
    done = {(d["lang"], d["voice"], d["idx"], d["condition"]) for d in map(json.loads, out.open())} if out.exists() else set()
    conds = {"written": ("written", False), "respelled": ("respelled", False),
             "written+ctx": ("written", True), "respelled+ctx": ("respelled", True)}
    with out.open("a", encoding="utf-8") as f:
        for lang in ("en", "pt", "es"):
            rows = load_names(lang)
            for voice in eco.voices[lang][:4]:
                for cond, (field, ctx) in conds.items():
                    todo = [(i, r) for i, r in enumerate(rows) if (lang, voice, i, cond) not in done]
                    if not todo:
                        continue
                    audios = [eco.speak(r[field], voice=voice, lang=lang) for _, r in todo]
                    context = [", ".join(r["names"]) if ctx else "" for _, r in todo]
                    hyps = eco.hear(audios, lang=lang, context=context)
                    for (i, r), h in zip(todo, hyps, strict=True):
                        f.write(json.dumps({"lang": lang, "voice": voice, "idx": i, "condition": cond,
                                            "ref": r["written"], "tts_text": r[field], "hyp": h,
                                            "names": r["names"], "hits": name_hits(r["names"], h),
                                            **score(r["written"], h, lang)}, ensure_ascii=False) + "\n")
                    f.flush()
            print(f"[respell] {lang} done", flush=True)


def _with_tts(eco: Eco, repo: str) -> Eco:
    e = Eco(tts_repo=repo)
    e.__dict__["asr"] = eco.asr  # share the loaded ASR
    return e


def exp_sizes(eco, a):
    """E8: Pico (7M) vs Nano (17M) vs Mini (82M), first 2 voices of each of the 8 languages."""
    from eco.engine import TTS_MODELS

    out = RES / "e8_sizes.jsonl"
    for name, (repo, _) in TTS_MODELS.items():
        e = _with_tts(eco, repo)
        jobs = [(lang, v, i, s) for lang in ALL_LANGS for v in e.voices[lang][:2]
                for i, s in enumerate(load_flores(lang, n=a.n))]
        run(e, jobs, out, condition=name)


def exp_repro(eco, a):
    """E13: is a round trip reproducible? Same text and voice; we vary only how the audio
    reaches the ASR: alone, in a batch of 8 (as in the benchmark), the same batch again,
    the batch in reverse order, and a second synthesis of the same text."""
    import json

    import numpy as np

    from eco.bench import score

    out = RES / "e13_repro.jsonl"
    if out.exists():
        print("[repro] already done"); return
    with out.open("w", encoding="utf-8") as f:
        for lang in ALL_LANGS:
            v = eco.voices[lang][0]
            sents = load_flores(lang, "devtest", n=a.n)
            audios = [eco.speak(s, voice=v, lang=lang) for s in sents]
            again = [eco.speak(s, voice=v, lang=lang) for s in sents]
            tts_same = [bool(np.array_equal(x, y)) for x, y in zip(audios, again, strict=True)]
            hyps = {"alone": [eco.hear(x, lang=lang) for x in audios], "batch": [], "batch2": [], "reversed": []}
            for i in range(0, len(audios), 8):
                chunk = audios[i:i + 8]
                hyps["batch"] += eco.hear(chunk, lang=lang)
                hyps["batch2"] += eco.hear(chunk, lang=lang)
                hyps["reversed"] += eco.hear(chunk[::-1], lang=lang)[::-1]
            hyps["resynth_batch"] = [h for i in range(0, len(again), 8) for h in eco.hear(again[i:i + 8], lang=lang)]
            for i, s in enumerate(sents):
                for cond, hs in hyps.items():
                    f.write(json.dumps({"lang": lang, "idx": i, "voice": v, "condition": cond, "ref": s,
                                        "hyp": hs[i], "tts_identical": tts_same[i], **score(s, hs[i], lang)},
                                       ensure_ascii=False) + "\n")
            f.flush()
            print(f"[repro] {lang} done", flush=True)


def exp_minilangs(eco, a):
    """E9: the 7 extra languages of Kitten-TTS 2 Mini that the ASR also supports."""
    from eco.engine import MINI_EXTRA_LANGS, TTS_MODELS

    e = _with_tts(eco, TTS_MODELS["mini"][0])
    for lang in MINI_EXTRA_LANGS:
        try:  # some front-ends need optional packages (ja: pyopenjtalk); skip, don't abort
            e.speak("1", voice=e.voices[lang][0], lang=lang)
        except Exception as err:  # noqa: BLE001
            print(f"[skip] {lang}: {type(err).__name__}: {err}", flush=True)
            continue
        jobs = [(lang, v, i, s) for v in e.voices[lang][:2] for i, s in enumerate(load_flores(lang, n=a.n))]
        run(e, jobs, RES / "e9_minilangs.jsonl", condition="mini")


EXPS = {k[4:]: v for k, v in globals().items() if k.startswith("exp_")}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("exp", choices=sorted(EXPS))
    p.add_argument("--n", type=int, default=40)
    args = p.parse_args()
    EXPS[args.exp](Eco(), args)
