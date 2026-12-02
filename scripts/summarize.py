"""Aggregate results/*.jsonl into results/summary.json and results/tables.md.

    python scripts/summarize.py            # works with partial results too

summary.json feeds the "Resultados" tab of the app; tables.md is pasted into
docs/RESULTADOS.md (between AUTO markers) by --write-docs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eco.bench import aggregate, bootstrap_ci, rescored  # noqa: E402
from eco.bench import load_records as _load  # noqa: E402
from eco.engine import COMMON_LANGS  # noqa: E402
from eco.metrics import is_runaway, normalize  # noqa: E402
from eco.names import class_errors  # noqa: E402

RES = ROOT / "results"


def load_records(*paths):
    """Load JSONL and recompute metrics with the current normalization."""
    return rescored(_load(*paths))
LANG = {"en": "Inglês", "de": "Alemão", "es": "Espanhol", "it": "Italiano", "pt": "Português",
        "ru": "Russo", "fr": "Francês", "hi": "Hindi"}


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def md_table(cols: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def cond_order(c: str) -> tuple:
    m = re.match(r"([a-z]+)([\d.]*)", c)
    base, num = m.group(1), m.group(2)
    order = {"clean": 0, "white": 1, "babble": 2, "telephone": 3}.get(base, 9)
    return (order, -float(num) if num else 0)


def results_svg(by_lang: list[dict]) -> str:
    """Static figure for the README: E1 round-trip WER per language with 95% CI.
    Light/dark aware like docs/eco-pipeline.svg; no external fonts or scripts."""
    rows = sorted((r for r in by_lang if r["lang"] in COMMON_LANGS), key=lambda r: r["wer"])
    if not rows:
        return ""
    W, left, right, top, rowh = 760, 120, 70, 56, 34
    H = top + rowh * len(rows) + 46
    xmax = max(r.get("wer_hi", r["wer"]) for r in rows) * 1.12
    x = lambda v: left + v / xmax * (W - left - right)  # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           'font-family="-apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif" role="img" '
           'aria-label="WER de ida e volta por idioma">',
           "<style>.t{fill:#1d1b18;font-size:14px}.s{fill:#6f685e;font-size:12px}"
           ".bar{fill:#c47a12}.ci{stroke:#1d1b18;stroke-width:1.6}.g{stroke:#e4ddd2}"
           "@media (prefers-color-scheme: dark){.t{fill:#efe9df}.s{fill:#a59d90}"
           ".ci{stroke:#efe9df}.g{stroke:#332e26}}</style>",
           f'<text class="t" x="{left}" y="26" font-weight="600">WER de ida e volta (Kitten‑TTS 2 Nano → Kitten‑ASR Tiny)</text>',
           f'<text class="s" x="{left}" y="44">FLORES‑101, mesmas 30 frases em cada idioma, todas as vozes · barra = IC 95%</text>']
    step = 0.05 if xmax <= 0.3 else 0.1
    t = 0.0
    while t <= xmax:
        out.append(f'<line class="g" x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{top - 4}" y2="{H - 34}"/>'
                   f'<text class="s" x="{x(t):.1f}" y="{H - 16}" text-anchor="middle">{t:.0%}</text>')
        t = round(t + step, 6)
    for i, r in enumerate(rows):
        y = top + i * rowh
        name = LANG[r["lang"]]
        out.append(f'<text class="t" x="{left - 12}" y="{y + rowh / 2 + 5:.1f}" text-anchor="end">{name}</text>'
                   f'<rect class="bar" x="{left}" y="{y + 7}" width="{x(r["wer"]) - left:.1f}" height="{rowh - 14}" rx="4"/>')
        if "wer_lo" in r:
            out.append(f'<line class="ci" x1="{x(r["wer_lo"]):.1f}" x2="{x(r["wer_hi"]):.1f}" '
                       f'y1="{y + rowh / 2:.1f}" y2="{y + rowh / 2:.1f}"/>')
        end = x(r.get("wer_hi", r["wer"]))
        label = f"{r['wer'] * 100:.1f}%".replace(".", ",")
        out.append(f'<text class="t" x="{end + 8:.1f}" y="{y + rowh / 2 + 5:.1f}">{label}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main(write_docs: bool):
    S: dict = {"generated": date.today().isoformat(), "tables": []}
    md: list[str] = []
    every = []

    # ------------------------------------------------------------ E1 voices
    # E1 ran 50 sentences/voice for English before the scope cut (DIARIO 21:05); keep the
    # parallel comparison fair by using the same first 30 sentences in every language.
    e1 = [x for x in load_records(RES / "e1_voices.jsonl") if x["idx"] < 30]
    every += e1
    if e1:
        rows = []
        for r in aggregate(e1, ("lang",)):
            lo, hi = bootstrap_ci([x for x in e1 if x["lang"] == r["lang"]])
            rows.append({**r, "wer_lo": lo, "wer_hi": hi})
        rows.sort(key=lambda r: r["wer"])
        S["by_lang"] = rows
        hindi = next((r for r in rows if r["lang"] == "hi"), None)
        if hindi:
            S["hindi"] = {k: hindi.get(k) for k in ("wer", "cer", "wer_rom", "cer_rom")}
        md.append("### E1 · Inteligibilidade de ida e volta por idioma (todas as vozes)\n")
        md.append(md_table(
            ["Idioma", "Frases", "WER", "IC 95%", "CER", "Sub/Del/Ins", "Frases perfeitas", "TTS RTF", "ASR RTF"],
            [[LANG[r["lang"]], r["n"], pct(r["wer"]), f"{pct(r['wer_lo'])}–{pct(r['wer_hi'])}", pct(r["cer"]),
              f"{pct(r['sub'])} / {pct(r['del'])} / {pct(r['ins'])}", pct(r["perfect"], 0),
              f"{r['tts_rtf']:.3f}", f"{r['asr_rtf']:.3f}"] for r in rows]))
        if hindi and hindi.get("cer_rom") is not None:
            md.append(f"\nHindi, comparação romanizada aproximada: WER {pct(hindi['wer_rom'])}, CER {pct(hindi['cer_rom'])} "
                      "(o ASR escreve Hindi em alfabeto latino; ver DECISOES.md).")

        voices = aggregate(e1, ("lang", "voice"))
        voices.sort(key=lambda r: (COMMON_LANGS.index(r["lang"]) if r["lang"] in COMMON_LANGS else 99, r["wer"]))
        S["by_voice"] = voices
        md.append("\n### E1 · Ranking de vozes (mesmas frases dentro de cada idioma)\n")
        md.append(md_table(["Idioma", "Voz", "Frases", "WER", "CER", "Frases perfeitas"],
                           [[LANG[r["lang"]], r["voice"], r["n"],
                             pct(r["wer"] if r["lang"] != "hi" else r.get("wer_rom", r["wer"])),
                             pct(r["cer"] if r["lang"] != "hi" else r.get("cer_rom", r["cer"])),
                             pct(r["perfect"], 0)] for r in voices]))
        md.append("\n(Hindi: métricas romanizadas.)")

        # spread between best and worst voice per language
        spread = []
        for lang in sorted({r["lang"] for r in voices}):
            vs = [r for r in voices if r["lang"] == lang]
            key = "wer_rom" if lang == "hi" else "wer"
            b, w = min(vs, key=lambda r: r[key]), max(vs, key=lambda r: r[key])
            spread.append([LANG[lang], f"{b['voice']} ({pct(b[key])})", f"{w['voice']} ({pct(w[key])})",
                           f"{w[key] / b[key]:.1f}×" if b[key] else "–"])
        md.append("\n### E1 · Melhor vs. pior voz\n")
        md.append(md_table(["Idioma", "Melhor voz", "Pior voz", "Razão"], spread))

        # names vs other words
        cls = defaultdict(Counter)
        for x in e1:
            # Hindi has no letter case; German capitalizes every noun, so the heuristic would
            # count ~30% of German words as "names" (see DECISOES D9).
            if x["lang"] in ("hi", "de"):
                continue
            c = class_errors(x["ref"], x["hyp"], x["lang"])
            cls[x["lang"]].update(c)
        rows_c = []
        for lang in COMMON_LANGS:
            if lang in cls:
                c = cls[lang]
                rn = c["name_errors"] / max(c["name_words"], 1)
                ro = c["other_errors"] / max(c["other_words"], 1)
                share = c["name_errors"] / max(c["name_errors"] + c["other_errors"], 1)
                rows_c.append([LANG[lang], pct(c["name_words"] / (c["name_words"] + c["other_words"])),
                               pct(rn), pct(ro), f"{rn / ro:.1f}×" if ro else "–", pct(share)])
        S["tables"].append({"title": "Nomes próprios vs. demais palavras (E1)",
                            "cols": ["Idioma", "% de nomes", "Erro em nomes", "Erro no resto", "Razão", "Fatia dos erros"],
                            "rows": rows_c,
                            "note": "Taxa de substituição+deleção por palavra de referência. Nome = palavra com inicial maiúscula fora do início da frase. Alemão excluído (todo substantivo é maiúsculo); Hindi excluído (sem caixa)."})
        md.append("\n### E1 · Nomes próprios vs. demais palavras\n")
        md.append(md_table(["Idioma", "% de palavras que são nomes", "Erro em nomes", "Erro no resto", "Razão", "Fatia de todos os erros"], rows_c))
        md.append("\nAlemão fica de fora: todo substantivo alemão é maiúsculo, e a heurística contaria ~30% das palavras como nomes.")

        # accent-only substitutions
        import unicodedata
        from eco.metrics import align as _align

        def _strip(w):
            return "".join(ch for ch in unicodedata.normalize("NFKD", w) if not unicodedata.combining(ch))
        acc_rows = []
        for lang in COMMON_LANGS:
            xs = [x for x in e1 if x["lang"] == lang]
            subs = acc = gem = words = errs = 0
            for x in xs:
                a = _align(normalize(x["ref"], lang).split(), normalize(x["hyp"], lang).split())
                words += a.ref_len
                errs += a.errors
                for op, r_, h_ in a.ops:
                    if op == "S":
                        subs += 1
                        acc += _strip(r_) == _strip(h_)
                        gem += r_ != h_ and re.sub(r"(.)\1", r"\1", r_) == re.sub(r"(.)\1", r"\1", h_)
            if xs:
                acc_rows.append([LANG[lang], subs, pct(acc / max(subs, 1), 0), pct(gem / max(subs, 1), 0),
                                 pct(errs / words), pct((errs - acc) / words)])
        S["tables"].append({"title": "Trocas só de acento ou de consoante dobrada (E1)",
                            "cols": ["Idioma", "Trocas", "Só acento", "Só dobra", "WER", "WER sem acentos"],
                            "rows": acc_rows, "note": "Ex.: indicara→indicará; atleti→attleti. Acento e geminação podem mudar o sentido, então seguem contando como erro no WER principal."})
        md.append("\n### E1 · Trocas que diferem só no acento ou numa consoante dobrada\n")
        md.append(md_table(["Idioma", "Trocas", "Só acento (% das trocas)", "Só consoante dobrada (%)", "WER", "WER ignorando acentos"], acc_rows))

        # most frequent confusions
        conf = Counter()
        from eco.metrics import align
        for x in e1:
            if x["lang"] in ("hi",):
                continue
            a = align(normalize(x["ref"], x["lang"]).split(), normalize(x["hyp"], x["lang"]).split())
            for op, r, h in a.ops:
                if op == "S":
                    conf[(x["lang"], r, h)] += 1
        top = [[LANG[l], r, h, n] for (l, r, h), n in conf.most_common(15)]
        md.append("\n### E1 · Trocas mais frequentes (referência → ouvido)\n")
        md.append(md_table(["Idioma", "Referência", "Ouvido", "Vezes"], top))

    # ------------------------------------------------------------- E2 noise
    e2 = load_records(RES / "e2_noise.jsonl")
    every += [x for x in e2 if x["condition"] != "clean"]
    if e2:
        agg = aggregate(e2, ("condition", "lang"))
        conds = sorted({r["condition"] for r in agg}, key=cond_order)
        langs = [l for l in COMMON_LANGS if any(r["lang"] == l for r in agg)]
        val = {(r["condition"], r["lang"]): r["wer"] for r in agg}
        mean7 = {c: sum(val.get((c, l), 0) for l in langs) / len(langs) for c in conds}
        S["noise"] = {"conditions": conds,
                      "series": [{"name": LANG[l], "ys": [val.get((c, l)) for c in conds]} for l in langs]
                      + [{"name": "média", "ys": [mean7[c] for c in conds]}]}
        md.append("\n### E2 · Robustez a ruído (WER, primeira voz de cada idioma)\n")
        hi_rows = {r["condition"]: r for r in agg if r["lang"] == "hi"}
        md.append(md_table(["Condição"] + [LANG[l] for l in langs] + ["Média (7)", "Hindi (CER rom.)"],
                           [[c] + [pct(val.get((c, l), float("nan"))) for l in langs] + [pct(mean7[c]),
                            pct(hi_rows[c]["cer_rom"]) if c in hi_rows and "cer_rom" in hi_rows[c] else "–"] for c in conds]))
        # where do the errors come from? babble at low SNR makes the decoder loop
        dec = []
        for c in conds:
            rs = [r for r in e2 if r["condition"] == c and r["lang"] in langs]
            a = aggregate(rs, ("condition",))[0]
            loops = [r for r in rs if is_runaway(r["ref_words"], r["hyp"])]
            ok = [r for r in rs if not is_runaway(r["ref_words"], r["hyp"])]
            wer_ok = sum(r["errors"] for r in ok) / max(sum(r["ref_words"] for r in ok), 1)
            per = sorted(r["errors"] / max(r["ref_words"], 1) for r in rs)
            dec.append([c, pct(a["wer"]), pct(a["sub"]), pct(a["del"]), pct(a["ins"]),
                        pct(per[len(per) // 2]), f"{len(loops)}/{len(rs)}", pct(wer_ok)])
        cols = ["Condição", "WER", "Subst.", "Omissões", "Inserções", "Mediana por frase", "Loops", "WER sem loops"]
        S["tables"].append({"title": "Ruído: de onde vêm os erros (E2, 7 idiomas)", "cols": cols, "rows": dec})
        md.append("\n#### E2 · Decomposição dos erros (7 idiomas juntos)\n")
        md.append(md_table(cols, dec))

    # ------------------------------------------------------------- E3 speed
    e3 = load_records(RES / "e3_speed.jsonl")
    every += e3
    if e3:
        agg = aggregate(e3, ("condition", "lang"))
        speeds = sorted({float(r["condition"][5:]) for r in agg})
        langs = [l for l in COMMON_LANGS if any(r["lang"] == l for r in agg)]
        val = {(float(r["condition"][5:]), r["lang"]): r for r in agg}
        S["speed"] = {"speeds": speeds,
                      "series": [{"name": LANG[l], "ys": [val[(s, l)]["wer"] if (s, l) in val else None for s in speeds]} for l in langs]}
        md.append("\n### E3 · Velocidade da fala (parâmetro `speed` do TTS) × WER\n")
        md.append(md_table(["speed"] + [LANG[l] for l in langs] + ["Duração média (s)"],
                           [[f"{s}×"] + [pct(val[(s, l)]["wer"]) if (s, l) in val else "–" for l in langs]
                            + [f"{sum(val[(s, l)]['audio_min'] for l in langs if (s, l) in val) * 60 / sum(val[(s, l)]['n'] for l in langs if (s, l) in val):.1f}"]
                            for s in speeds]))

    # ----------------------------------------------------------- E4 autolang
    e4 = load_records(RES / "e4_autolang.jsonl")
    if e4:
        agg = aggregate(e4, ("lang", "condition"))
        v = {(r["lang"], r["condition"]): r for r in agg}
        rows = [[LANG[l], pct(v[(l, "forced")]["wer"]), pct(v[(l, "auto")]["wer"])]
                for l in COMMON_LANGS if (l, "forced") in v and (l, "auto") in v]
        if ("hi", "forced") in v and ("hi", "auto") in v and "wer_rom" in v[("hi", "forced")]:
            rows.append(["Hindi (WER rom.)", pct(v[("hi", "forced")]["wer_rom"]), pct(v[("hi", "auto")]["wer_rom"])])
        S["tables"].append({"title": "Idioma forçado vs. detecção automática (E4)", "cols": ["Idioma", "Forçado", "Automático"], "rows": rows})
        md.append("\n### E4 · Idioma forçado vs. detecção automática no ASR (WER)\n")
        md.append(md_table(["Idioma", "Forçado", "Automático"], rows))

    # ------------------------------------------------------------ E5 int4
    e5 = load_records(RES / "e5_weights.jsonl")
    if e5:
        agg = aggregate(e5, ("lang", "condition"))
        v = {(r["lang"], r["condition"]): r for r in agg}
        rows = [[LANG[l], pct(v[(l, "int8")]["wer"]), pct(v[(l, "int4")]["wer"]),
                 f"{v[(l, 'int8')]['tts_rtf']:.3f}", f"{v[(l, 'int4')]['tts_rtf']:.3f}"]
                for l in COMMON_LANGS if (l, "int8") in v and (l, "int4") in v]
        tot = aggregate([x for x in e5 if x["lang"] in COMMON_LANGS], ("condition",))
        S["tables"].append({"title": "Pesos do TTS: int8 vs. int4 (E5)",
                            "cols": ["Idioma", "WER int8", "WER int4", "RTF int8", "RTF int4"], "rows": rows,
                            "note": "int4 = metade do tamanho (8,8 MB vs 17,4 MB por idioma)."})
        md.append("\n### E5 · Pesos do TTS int8 (17,4 MB) vs. int4 (8,8 MB)\n")
        md.append(md_table(["Idioma", "WER int8", "WER int4", "RTF int8", "RTF int4"], rows))
        md.append("\nTotal (7 idiomas, sem Hindi): " + ", ".join(f"{r['condition']} WER {pct(r['wer'])}" for r in tot))

    # ----------------------------------------------------------- E6 stress
    e6 = load_records(RES / "e6_stress.jsonl")
    every += e6
    if e6:
        from eco.stress import gold_match, load_stress
        items = {l: load_stress(l) for l in {x["lang"] for x in e6}}
        bycat = defaultdict(lambda: [0, 0])
        worst = []
        for x in e6:
            it = items[x["lang"]][x["idx"]]
            b = gold_match(it, x["hyp"], x["lang"])
            bycat[(it.category, x["lang"])][0] += b["errors"]
            bycat[(it.category, x["lang"])][1] += b["ref_words"]
            worst.append((b["wer"], x["lang"], it.category, it.written, x["hyp"], x["voice"]))
        cats = ["plain", "cardinal", "year", "date", "currency", "percent", "time", "abbrev", "acronym",
                "ordinal", "decimal", "phone", "web", "names"]
        ls = sorted(items)
        rows = [[c] + [pct(bycat[(c, l)][0] / max(bycat[(c, l)][1], 1)) for l in ls] for c in cats]
        e10 = load_records(RES / "e10_stressgold.jsonl")
        every += e10
        gold = defaultdict(lambda: [0, 0])
        for x in e10:
            it = items[x["lang"]][x["idx"]]
            b = gold_match(it, x["hyp"], x["lang"])
            gold[(it.category, x["lang"])][0] += b["errors"]
            gold[(it.category, x["lang"])][1] += b["ref_words"]
        if e10:
            rows10 = [[c] + [f"{pct(bycat[(c, l)][0] / max(bycat[(c, l)][1], 1))} → {pct(gold[(c, l)][0] / max(gold[(c, l)][1], 1))}"
                             for l in ls] for c in cats]
            md_e10 = md_table(["Categoria"] + [f"{LANG[l]} (escrito → falado)" for l in ls], rows10)
        S["tables"].append({"title": "Estresse de normalização (E6): WER por categoria", "cols": ["Categoria"] + [LANG[l] for l in ls], "rows": rows,
                            "note": "Melhor correspondência entre a forma escrita e as formas faladas aceitas; todas as vozes do idioma."})
        md.append("\n### E6 · Estresse de normalização de texto: WER por categoria (todas as vozes)\n")
        md.append(md_table(["Categoria"] + [LANG[l] for l in ls], rows))
        if e10:
            md.append("\n### E10 · Mesmos itens, TTS lendo a forma falada ideal (escrito → falado)\n")
            md.append("Quanto o erro cai quando o texto já chega verbalizado: o que sobra é limite da voz/ASR.\n")
            md.append(md_e10)
            S["tables"].append({"title": "E10: forma escrita → forma falada ideal na entrada do TTS",
                                "cols": ["Categoria"] + [LANG[l] for l in ls], "rows": rows10})
        # one example per (lang, category) where most voices failed
        md.append("\n### E6 · Exemplos de falhas (pior voz por item)\n")
        seen, ex = set(), []
        for w, l, c, wr, hy, v in sorted(worst, reverse=True):
            if (l, wr) in seen or w == 0:
                continue
            seen.add((l, wr))
            ex.append([LANG[l], c, wr, hy, v, pct(w, 0)])
            if len(ex) >= 20:
                break
        md.append(md_table(["Idioma", "Categoria", "Escrito", "Ouvido", "Voz", "WER"], ex))

    # ------------------------------------------------------------ E11 lint
    e11 = _load(RES / "e11_lint.jsonl")
    if e11:
        # rescore from the stored transcripts, so changes to `gold_match` (e.g. German
        # number compounds, D20) apply without rerunning the models
        from eco.stress import gold_match, load_stress
        _items = {l: load_stress(l) for l in {x["lang"] for x in e11}}
        for x in e11:
            if x.get("hyps"):
                it = _items[x["lang"]][x["idx"]]
                x["gold_wer"] = {k: sum(gold_match(it, h, x["lang"])["wer"] for h in hs) / len(hs)
                                 for k, hs in x["hyps"].items()}
        rows = []
        for l in sorted({x["lang"] for x in e11}) + ["total"]:
            xs = e11 if l == "total" else [x for x in e11 if x["lang"] == l]
            orig = sum(x["gold_wer"]["original"] for x in xs) / len(xs)
            chosen = sum(x["gold_wer"][x["chosen"]] for x in xs) / len(xs)
            oracle = sum(min(x["gold_wer"].values()) for x in xs) / len(xs)
            rewr = sum(x["chosen"] != "original" for x in xs)
            better = sum(x["gold_wer"][x["chosen"]] < x["gold_wer"]["original"] - 1e-9 for x in xs)
            worse = sum(x["gold_wer"][x["chosen"]] > x["gold_wer"]["original"] + 1e-9 for x in xs)
            rows.append([LANG.get(l, "Total"), len(xs), pct(orig), pct(chosen), pct(oracle), rewr, better, worse])
        cols = ["Idioma", "Itens", "WER original", "WER com lint", "Melhor possível", "Reescritos", "Melhoraram", "Pioraram"]
        S["tables"].append({"title": "eco lint avaliado contra o gabarito (E11)", "cols": cols, "rows": rows,
                            "note": "O linter escolhe sem ver o gabarito; a avaliação usa as formas faladas de referência do E6. 3 vozes."})
        md.append("\n### E11 · `eco lint`: reescrita automática avaliada contra o gabarito\n")
        md.append("O linter escolhe a reescrita só com o próprio critério (ida e volta); a coluna \"melhor possível\" é o oráculo que conhece o gabarito.\n")
        md.append(md_table(cols, rows))
        bycat = defaultdict(lambda: [0.0, 0.0, 0])
        for x in e11:
            b = bycat[x["category"]]
            b[0] += x["gold_wer"]["original"]; b[1] += x["gold_wer"][x["chosen"]]; b[2] += 1
        md.append("\n" + md_table(["Categoria", "WER original", "WER com lint"],
                                  [[c, pct(v[0] / v[2]), pct(v[1] / v[2])] for c, v in sorted(bycat.items(), key=lambda kv: kv[1][1] - kv[1][0])]))

    # ---------------------------------------------------------- E7 context
    e7 = load_records(RES / "e7_context.jsonl")
    if e7:
        rows = []
        for l in COMMON_LANGS:
            if l == "de":  # every German noun is capitalized: the name heuristic doesn't apply
                continue
            per = {}
            for cond in ("nocontext", "names"):
                xs = [x for x in e7 if x["lang"] == l and x["condition"] == cond]
                if not xs:
                    continue
                c = Counter()
                for x in xs:
                    c.update(class_errors(x["ref"], x["hyp"], l))
                tot = aggregate(xs, ("lang",))[0]["wer"]
                per[cond] = (tot, c["name_errors"] / max(c["name_words"], 1), c["other_errors"] / max(c["other_words"], 1))
            if len(per) == 2:
                rows.append([LANG[l], pct(per["nocontext"][0]), pct(per["names"][0]),
                             pct(per["nocontext"][1]), pct(per["names"][1]),
                             pct(per["nocontext"][2]), pct(per["names"][2])])
        S["tables"].append({"title": "Viés de contexto com nomes próprios (E7)",
                            "cols": ["Idioma", "WER sem", "WER com", "Nomes sem", "Nomes com", "Resto sem", "Resto com"], "rows": rows})
        md.append("\n### E7 · Contexto do ASR com os nomes próprios da frase\n")
        md.append(md_table(["Idioma", "WER sem contexto", "WER com nomes", "Erro em nomes (sem)", "Erro em nomes (com)",
                            "Erro no resto (sem)", "Erro no resto (com)"], rows))
        # D19: the `--auto-names` context (+ sentence-initial names, capped at 5, German-safe)
        auto = [[LANG[l]] + [pct(aggregate(xs, ("lang",))[0]["wer"]) if xs else "–"
                             for xs in ([x for x in e7 if x["lang"] == l and x["condition"] == c]
                                        for c in ("nocontext", "names", "names_auto"))]
                for l in COMMON_LANGS if any(x["lang"] == l and x["condition"] == "names_auto" for x in e7)]
        if auto:
            cols = ["Idioma", "Sem contexto", "Nomes (heurística E1)", "Nomes automáticos (D19)"]
            S["tables"].append({"title": "Contexto automático do --auto-names (E7, D19)", "cols": cols, "rows": auto})
            md.append("\n#### E7 · WER com o contexto automático do `--auto-names` (D19)\n")
            md.append(md_table(cols, auto))

    # ------------------------------------------------------------ E8 sizes
    e8 = load_records(RES / "e8_sizes.jsonl")
    every += e8
    if e8:
        from eco.engine import TTS_MODELS
        agg = aggregate(e8, ("condition", "lang"))
        v = {(r["condition"], r["lang"]): r for r in agg}
        models = [m for m in TTS_MODELS if any(r["condition"] == m for r in agg)]
        langs = [l for l in COMMON_LANGS if all((m, l) in v for m in models)]
        rows = []
        for l in langs:
            rows.append([LANG[l]] + [pct(v[(m, l)]["wer"]) for m in models])
        if "hi" in {r["lang"] for r in agg} and all((m, "hi") in v and "cer_rom" in v[(m, "hi")] for m in models):
            rows.append(["Hindi (CER rom.)"] + [pct(v[(m, "hi")]["cer_rom"]) for m in models])
        means = {m: sum(v[(m, l)]["wer"] for l in langs) / max(len(langs), 1) for m in models}
        rtf = {m: aggregate([x for x in e8 if x["condition"] == m], ("condition",))[0]["tts_rtf"] for m in models}
        rows.append(["**Média (7)**"] + [f"**{pct(means[m])}**" for m in models])
        rows.append(["TTS RTF (menor = mais rápido)"] + [f"{rtf[m]:.3f}" for m in models])
        cols = ["Idioma"] + [f"{m.capitalize()} ({TTS_MODELS[m][1]})" for m in models]
        S["sizes"] = {"models": [f"{m.capitalize()} {TTS_MODELS[m][1]}" for m in models],
                      "series": [{"name": LANG[l], "ys": [v[(m, l)]["wer"] for m in models]} for l in langs]
                      + [{"name": "média", "ys": [means[m] for m in models]}]}
        S["tables"].append({"title": "Tamanho do TTS × inteligibilidade (E8)", "cols": [c.replace("**", "") for c in cols],
                            "rows": [[c.replace("**", "") if isinstance(c, str) else c for c in r] for r in rows],
                            "note": "Mesmas 30 frases, 2 primeiras vozes de cada modelo por idioma. WER de ida e volta."})
        md.append("\n### E8 · Tamanho do TTS × inteligibilidade (mesmas frases, 2 vozes por idioma)\n")
        md.append(md_table(cols, rows))

    # -------------------------------------------------------- E9 mini langs
    e9 = load_records(RES / "e9_minilangs.jsonl")
    every += e9
    if e9:
        from eco.engine import NO_SPACE_LANGS
        LANG.update({"da": "Dinamarquês", "fi": "Finlandês", "ja": "Japonês", "ko": "Coreano",
                     "nl": "Holandês", "sv": "Sueco", "tr": "Turco"})
        def cer9(r):  # ja/ko: the ASR writes them in Latin letters, so compare romanized
            return r.get("cer_rom", r["cer"]) if r["lang"] in NO_SPACE_LANGS else r["cer"]

        agg = sorted(aggregate(e9, ("lang",)), key=cer9)
        rows = [[LANG[r["lang"]] + (" (rom.)" if r["lang"] in NO_SPACE_LANGS and "cer_rom" in r else ""), r["n"],
                 "–" if r["lang"] in NO_SPACE_LANGS else pct(r["wer"]), pct(cer9(r)), pct(r["perfect"], 0)] for r in agg]
        cols = ["Idioma", "Frases", "WER", "CER", "Frases perfeitas"]
        S["tables"].append({"title": "Idiomas extras do Kitten‑TTS 2 Mini (E9)", "cols": cols, "rows": rows,
                            "note": "Japonês e coreano: o ASR escreve em alfabeto latino; CER sobre a romanização, sem espaços."})
        md.append("\n### E9 · Os 7 idiomas extras do Kitten‑TTS 2 Mini\n")
        md.append(md_table(cols, rows))
        md.append("\nJaponês e coreano: o ASR responde em alfabeto latino, então o CER é calculado sobre a "
                  "romanização da referência, sem espaços (aproximado; ver D18).")

    # ------------------------------------------------------ E12 respelling
    e12 = _load(RES / "e12_respell.jsonl")
    if e12:
        def tally(rs):
            return (sum(r["hits"] for r in rs) / max(sum(len(r["names"]) for r in rs), 1),
                    sum(r["errors"] for r in rs) / max(sum(r["ref_words"] for r in rs), 1))

        conds = ["written", "respelled", "written+ctx", "respelled+ctx"]
        label = {"written": "Grafia original", "respelled": "Grafia fonética", "written+ctx": "Original + contexto",
                 "respelled+ctx": "Fonética + contexto", "pick": "Escolha por frase (validada)"}
        rows = []
        for l in ("en", "pt", "es"):
            rs = [r for r in e12 if r["lang"] == l]
            if not rs:
                continue
            vals = {c: tally([r for r in rs if r["condition"] == c]) for c in conds}
            # pick written+ctx or respelled+ctx per sentence by round-trip WER on half of the
            # voices, evaluate on the other half (2-fold over voices): no selection bias
            vs = list(dict.fromkeys(r["voice"] for r in rs))
            chosen = []
            for sel, ev in ((vs[: len(vs) // 2], vs[len(vs) // 2:]), (vs[len(vs) // 2:], vs[: len(vs) // 2])):
                for i in sorted({r["idx"] for r in rs}):
                    sc = {c: tally([r for r in rs if r["idx"] == i and r["condition"] == c and r["voice"] in sel])[1]
                          for c in ("written+ctx", "respelled+ctx")}
                    best = min(sc, key=lambda c: (round(sc[c], 9), c != "written+ctx"))
                    chosen += [r for r in rs if r["idx"] == i and r["condition"] == best and r["voice"] in ev]
            vals["pick"] = tally(chosen)
            rows.append([LANG[l]] + [f"{pct(vals[c][0], 0)} · {pct(vals[c][1])}" for c in conds + ["pick"]])
        cols = ["Idioma"] + [label[c] for c in conds + ["pick"]]
        S["tables"].append({"title": "Nomes estrangeiros: grafia fonética e contexto (E12)", "cols": cols, "rows": rows,
                            "note": "Cada célula: nomes reconhecidos · WER, sempre contra a grafia original."})
        md.append("\n### E12 · Nomes estrangeiros: grafia fonética para o TTS e contexto para o ASR\n")
        md.append("Cada célula: % dos nomes escritos certo (sem contar acentos) · WER da frase, sempre contra a grafia original. "
                  "10 frases × 4 vozes por idioma.\n")
        md.append(md_table(cols, rows))

    # ------------------------------------------------------ E13 reproducibility
    e13 = load_records(RES / "e13_repro.jsonl")
    if e13:
        from eco.metrics import normalize as _norm
        conds = ["batch", "batch2", "reversed", "alone", "resynth_batch"]
        label = {"batch": "Lote de 8 (como no benchmark)", "batch2": "O mesmo lote de novo",
                 "reversed": "Lote em ordem inversa", "alone": "Uma frase por vez",
                 "resynth_batch": "Áudio sintetizado de novo, em lote"}
        key = {(x["lang"], x["idx"], x["condition"]): x for x in e13}
        langs = [l for l in COMMON_LANGS if any(x["lang"] == l for x in e13)]

        def err(x):
            return (x["errors"], x["ref_words"])

        rows = []
        for c in conds:
            pairs = [(key[(l, i, "batch")], key[(l, i, c)]) for (l, i, cc) in key if cc == "batch" and l in langs
                     and (l, i, c) in key]
            same = sum(_norm(a["hyp"], a["lang"]) == _norm(b["hyp"], b["lang"]) for a, b in pairs)
            e = sum(err(b)[0] for _, b in pairs); w = sum(err(b)[1] for _, b in pairs)
            moved = sum(err(a)[0] != err(b)[0] for a, b in pairs)
            rows.append([label[c], pct(e / max(w, 1)), pct(same / max(len(pairs), 1), 0), moved])
        tts_same = sum(x["tts_identical"] for x in e13 if x["condition"] == "batch") / max(
            sum(1 for x in e13 if x["condition"] == "batch"), 1)
        cols = ["Como o áudio chega ao ASR", "WER (7 idiomas)", "Transcrição idêntica ao lote", "Frases com nº de erros diferente"]
        S["tables"].append({"title": "Reprodutibilidade de uma ida e volta (E13)", "cols": cols, "rows": rows,
                            "note": f"Mesmo texto e voz; muda só como o áudio chega ao ASR. TTS bit a bit idêntico em {pct(tts_same, 0)} das frases."})
        md.append("\n### E13 · Reprodutibilidade: o mesmo áudio, entregue ao ASR de jeitos diferentes\n")
        md.append(f"Primeira voz de cada idioma, {len({(x['lang'], x['idx']) for x in e13 if x['lang'] in langs}) // max(len(langs), 1)} frases por idioma. "
                  f"O TTS gerou áudio bit a bit idêntico em {pct(tts_same, 0)} das frases.\n")
        md.append(md_table(cols, rows))
        # per-language spread of the corpus WER across the four ASR deliveries of the same audio
        prow = []
        for l in langs:
            ws = []
            for c in conds[:4]:
                xs = [x for x in e13 if x["lang"] == l and x["condition"] == c]
                ws.append(sum(x["errors"] for x in xs) / max(sum(x["ref_words"] for x in xs), 1))
            prow.append([LANG[l]] + [pct(w) for w in ws] + [f"{100 * (max(ws) - min(ws)):.1f} pp"])
        md.append("\n" + md_table(["Idioma"] + [label[c] for c in conds[:4]] + ["Amplitude"], prow))

    # ---------------------------------------------------------------- KPIs
    clean7 = [x for x in e1 if x["lang"] in COMMON_LANGS]
    tts_sec = sum(x["tts_sec"] for x in every) or 1
    audio = sum(x["audio_sec"] for x in every)
    S["kpis"] = {
        "sentences": len(every) + len(e4) // 2 + len(e5) // 2 + len(e7),
        "audio_hours": (audio + sum(x["audio_sec"] for x in e4 + e5 + e7)) / 3600,
        "wer_7langs": aggregate(clean7, ("lang",)) and
        sum(r["wer"] for r in aggregate(clean7, ("lang",))) / len(aggregate(clean7, ("lang",))) or 0,
        "tts_x_realtime": audio / tts_sec,
    }
    md.insert(0, f"Gerado em {S['generated']} por `scripts/summarize.py`. "
                 f"{S['kpis']['sentences']:,} idas e voltas, {S['kpis']['audio_hours']:.1f} h de fala sintetizada, "
                 f"WER médio em 7 idiomas (áudio limpo): {pct(S['kpis']['wer_7langs'])}, "
                 f"TTS {S['kpis']['tts_x_realtime']:.0f}× mais rápido que tempo real.\n".replace(",", "."))

    (RES / "summary.json").write_text(json.dumps(S, ensure_ascii=False, indent=1))
    text = "\n".join(md) + "\n"
    (RES / "tables.md").write_text(text)
    print(text)
    if write_docs:
        doc = ROOT / "docs" / "RESULTADOS.md"
        s = doc.read_text()
        a, b = "<!-- AUTO:BEGIN -->", "<!-- AUTO:END -->"
        s = s[: s.index(a) + len(a)] + "\n" + text + s[s.index(b):]
        doc.write_text(s)
        print("docs/RESULTADOS.md updated")
        if S.get("by_lang"):
            (ROOT / "docs" / "eco-results.svg").write_text(results_svg(S["by_lang"]))
            print("docs/eco-results.svg updated")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-docs", action="store_true")
    main(ap.parse_args().write_docs)
