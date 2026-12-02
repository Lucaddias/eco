"""Command-line interface.

    python -m eco voices
    python -m eco say "Olá, mundo" --lang pt --out ola.wav
    python -m eco echo "Dr. Ehud Ur said the 4-month-old mice..." --lang en
    python -m eco echo "..." --lang en --all-voices
    python -m eco echo "Wojciech moved from Gdańsk to Worcester." --auto-names
    python -m eco hear gravacao.wav --lang pt [--ref "texto esperado"]
    python -m eco serve
"""
from __future__ import annotations

import argparse
import sys

COLORS = {"=": "\033[32m", "S": "\033[31m", "D": "\033[90m\033[9m", "I": "\033[34m"}
RESET = "\033[0m"


def asr_context(text: str, names: str | None, auto: bool, lang: str | None = None) -> str:
    """Names the ASR should expect: given explicitly, or the capitalized non-initial
    words of the text (the E7 heuristic). In E12 this tripled correctly written names."""
    if names:
        from .names import CONTEXT_LIMIT
        given = [n.strip() for n in names.split(",") if n.strip()]
        if len(given) > CONTEXT_LIMIT:  # long lists get copied as the transcript (D19)
            print(f"aviso: usando só os {CONTEXT_LIMIT} primeiros nomes", file=sys.stderr)
        return ", ".join(given[:CONTEXT_LIMIT])
    if auto:
        from .names import context_names
        return ", ".join(context_names(text, lang))
    return ""


def color_diff(diff: list[dict], use_color: bool) -> str:
    out = []
    for d in diff:
        if d["op"] == "=":
            t = d["ref"]
        elif d["op"] == "S":
            t = f"{d['ref']}→{d['hyp']}"
        elif d["op"] == "D":
            t = f"[-{d['ref']}]"
        else:
            t = f"[+{d['hyp']}]"
        out.append(f"{COLORS[d['op']]}{t}{RESET}" if use_color else t)
    return " ".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="eco", description="Speech round-trip with tiny on-device models.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("voices", help="list languages and voices")

    p = sub.add_parser("say", help="synthesize text to a WAV file (or play it)")
    p.add_argument("text"); p.add_argument("--lang", default="en"); p.add_argument("--voice")
    p.add_argument("--speed", type=float, default=1.0); p.add_argument("--out", help="WAV path (default: play)")

    p = sub.add_parser("echo", help="text -> TTS -> ASR -> text, with a word diff")
    p.add_argument("text"); p.add_argument("--lang", default="en"); p.add_argument("--voice")
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--all-voices", action="store_true", help="rank every voice of the language")
    p.add_argument("--names", help='names the ASR should expect, comma-separated ("Wojciech, Gdańsk")')
    p.add_argument("--auto-names", action="store_true", help="take the names from the text (capitalized words; a sentence-initial word counts if it is not a common word)")

    p = sub.add_parser("hear", help="transcribe an audio file")
    p.add_argument("path"); p.add_argument("--lang"); p.add_argument("--ref", help="expected text, to score")

    p = sub.add_parser("lint", help="find words the TTS garbles and suggest rewrites")
    p.add_argument("source", help="a text file (one sentence per line) or a sentence")
    p.add_argument("--lang", default="en"); p.add_argument("--voices", type=int, default=3)

    p = sub.add_parser("serve", help="start the Eco Coach web app")
    p.add_argument("--port", type=int, default=8790)

    a = ap.parse_args(argv)
    tty = sys.stdout.isatty()

    if a.cmd == "serve":
        from . import server
        sys.argv = ["eco.server", "--port", str(a.port)]
        server.main()
        return 0

    from .engine import SAMPLE_RATE, Eco
    from .metrics import cer, wer, word_diff

    eco = Eco()
    if a.cmd == "voices":
        for lang, vs in eco.voices.items():
            print(f"{lang}: {', '.join(vs)}")
        return 0

    if a.cmd == "say":
        import soundfile as sf
        audio = eco.speak(a.text, voice=a.voice, lang=a.lang, speed=a.speed)
        if a.out:
            sf.write(a.out, audio, SAMPLE_RATE)
            print(f"{a.out}: {len(audio) / SAMPLE_RATE:.2f} s")
        else:
            import subprocess
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".wav") as f:
                sf.write(f.name, audio, SAMPLE_RATE)
                subprocess.run(["afplay" if sys.platform == "darwin" else "aplay", f.name], check=False)
        return 0

    if a.cmd == "echo":
        voices = eco.voices[a.lang] if a.all_voices else [a.voice or eco.voices[a.lang][0]]
        audios = [eco.speak(a.text, voice=v, lang=a.lang, speed=a.speed) for v in voices]
        ctx = asr_context(a.text, a.names, a.auto_names, a.lang)
        if ctx:
            print(f"contexto do ASR: {ctx}")
        hyps = eco.hear(audios, lang=a.lang, context=ctx)
        rows = sorted(zip(voices, hyps, strict=True), key=lambda vh: wer(a.text, vh[1], a.lang))
        for v, h in rows:
            print(f"{v:<12} WER {100 * wer(a.text, h, a.lang):5.1f}%  CER {100 * cer(a.text, h, a.lang):5.1f}%")
            print("  " + color_diff(word_diff(a.text, h, a.lang), tty))
        return 0

    if a.cmd == "lint":
        from pathlib import Path
        from .lint import lint_sentence

        src = Path(a.source)
        lines = [l.strip() for l in src.read_text(encoding="utf-8").splitlines()] if src.is_file() else [a.source]
        voices = eco.voices[a.lang][: a.voices]
        n_fix = 0
        for line in filter(None, lines):
            r = lint_sentence(eco, line, a.lang, voices)
            mark = "✓" if r.scores["original"] == 0 else ("↻" if r.improves else "!")
            print(f"{mark} {line}")
            print(f"    WER original {100 * r.scores['original']:.0f}%", end="")
            if r.improves:
                n_fix += 1
                print(f"  →  {100 * r.scores[r.best]:.0f}% com [{r.best}]: {r.rewrites[r.best]}")
            else:
                print()
            if r.risky:
                print(f"    palavras de risco: {', '.join(r.risky)}")
        print(f"\n{n_fix} frase(s) melhoram com reescrita.")
        return 0

    if a.cmd == "hear":
        import soundfile as sf
        audio, sr = sf.read(a.path, dtype="float32", always_2d=True)
        hyp = eco.hear(audio.mean(axis=1), sr=sr, lang=a.lang)
        print(hyp)
        if a.ref:
            lang = a.lang or "en"
            print(f"WER {100 * wer(a.ref, hyp, lang):.1f}%  CER {100 * cer(a.ref, hyp, lang):.1f}%")
            print(color_diff(word_diff(a.ref, hyp, lang), tty))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
