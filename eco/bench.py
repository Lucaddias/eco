"""Round-trip benchmark: text -> TTS -> (optional degradation) -> ASR -> text.

Results are appended to a JSONL file one record per (lang, voice, sentence,
condition) so long runs can be interrupted and resumed.
"""
from __future__ import annotations

import json
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from collections.abc import Callable, Iterable

import numpy as np

from .engine import ISO3, SAMPLE_RATE, Eco
from .metrics import align, normalize

ROOT = Path(__file__).resolve().parent.parent
FLORES = ROOT / "data" / "flores101"


def load_flores(lang: str, split: str = "devtest", n: int | None = None, start: int = 0) -> list[str]:
    path = FLORES / split / f"{ISO3[lang]}.{split}"
    lines = [l.rstrip("\n") for l in path.open(encoding="utf-8")]
    return lines[start: start + n if n else None]


@dataclass
class Record:
    lang: str
    voice: str
    idx: int
    condition: str
    ref: str
    hyp: str
    ref_words: int
    errors: int
    subs: int
    dels: int
    ins: int
    char_errors: int
    ref_chars: int
    audio_sec: float
    tts_sec: float
    asr_sec: float
    rom_errors: int | None = None
    rom_words: int | None = None
    rom_char_errors: int | None = None
    rom_chars: int | None = None

    @property
    def key(self) -> tuple:
        return (self.lang, self.voice, self.idx, self.condition)


def score(ref: str, hyp: str, lang: str) -> dict:
    r, h = normalize(ref, lang), normalize(hyp, lang)
    wa = align(r.split(), h.split())
    ca = align(list(r), list(h))
    d = dict(ref_words=wa.ref_len, errors=wa.errors, subs=wa.substitutions,
             dels=wa.deletions, ins=wa.insertions,
             char_errors=ca.errors, ref_chars=len(r))
    if lang == "hi":  # script-agnostic approximation (ASR writes romanized Hindi)
        rr, hr = normalize(ref, lang, romanize=True), normalize(hyp, lang, romanize=True)
        d.update(rom_errors=align(rr.split(), hr.split()).errors, rom_words=len(rr.split()),
                 rom_char_errors=align(list(rr), list(hr)).errors, rom_chars=len(rr))
    elif lang in ("ja", "ko"):  # ASR writes romaji / romanized Korean: compare letters only
        from .translit import rom_key

        rr, hr = rom_key(ref, lang), rom_key(hyp, lang)
        if rr:
            d.update(rom_char_errors=align(list(rr), list(hr or "")).errors, rom_chars=len(rr))
    return d


def _done_keys(out: Path) -> set:
    if not out.exists():
        return set()
    keys = set()
    for line in out.open():
        d = json.loads(line)
        keys.add((d["lang"], d["voice"], d["idx"], d["condition"]))
    return keys


Degrade = Callable[[np.ndarray, int], np.ndarray]


def run(
    eco: Eco,
    jobs: Iterable[tuple[str, str, int, str]],  # (lang, voice, idx, text)
    out: Path,
    condition: str = "clean",
    degrade: Degrade | None = None,
    force_lang: bool = True,
    context: Callable[[str, str], str] | None = None,  # (lang, text) -> context
    speed: float = 1.0,
    batch: int = 8,
    log: Callable[[str], None] = print,
) -> int:
    """Run jobs not yet present in `out`. Returns number of new records."""
    out.parent.mkdir(parents=True, exist_ok=True)
    done = _done_keys(out)
    todo = [j for j in jobs if (j[0], j[1], j[2], condition) not in done]
    if not todo:
        return 0
    n_new, t0 = 0, time.time()
    # group by language so forced-language batches are homogeneous
    by_lang: dict[str, list] = defaultdict(list)
    for j in todo:
        by_lang[j[0]].append(j)
    with out.open("a", encoding="utf-8") as f:
        for lang, items in by_lang.items():
            for b in range(0, len(items), batch):
                chunk = items[b: b + batch]
                audios, tts_secs = [], []
                for (_, voice, _, text) in chunk:
                    t = time.perf_counter()
                    a = eco.speak(text, voice=voice, lang=lang, speed=speed)
                    tts_secs.append(time.perf_counter() - t)
                    if degrade is not None:
                        a = degrade(a, SAMPLE_RATE)
                    audios.append(a)
                ctx = [context(lang, j[3]) for j in chunk] if context else ""
                t = time.perf_counter()
                hyps = eco.hear(audios, lang=lang if force_lang else None, context=ctx)
                asr_sec = (time.perf_counter() - t) / len(chunk)
                for (l, voice, idx, text), a, ts, hyp in zip(chunk, audios, tts_secs, hyps, strict=True):
                    rec = Record(lang=l, voice=voice, idx=idx, condition=condition, ref=text,
                                 hyp=hyp, audio_sec=len(a) / SAMPLE_RATE, tts_sec=ts,
                                 asr_sec=asr_sec, **score(text, hyp, l))
                    f.write(json.dumps(asdict(rec), ensure_ascii=False) + "\n")
                    n_new += 1
                f.flush()
                el = time.time() - t0
                log(f"[{condition}] {lang} {n_new}/{len(todo)}  {el:6.0f}s  eta {el / n_new * (len(todo) - n_new):6.0f}s")
    return n_new


def load_records(*paths: Path) -> list[dict]:
    recs = []
    for p in paths:
        if Path(p).exists():
            recs.extend(json.loads(l) for l in Path(p).open(encoding="utf-8"))
    return recs


def aggregate(recs: list[dict], by: tuple[str, ...]) -> list[dict]:
    """Corpus-level WER/CER (sum of errors / sum of ref length) grouped by keys."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in recs:
        groups[tuple(r[k] for k in by)].append(r)
    rows = []
    for key, rs in sorted(groups.items()):
        words = sum(r["ref_words"] for r in rs) or 1
        chars = sum(r["ref_chars"] for r in rs) or 1
        audio = sum(r["audio_sec"] for r in rs)
        rows.append({
            **dict(zip(by, key, strict=True)),
            "n": len(rs),
            "wer": sum(r["errors"] for r in rs) / words,
            "cer": sum(r["char_errors"] for r in rs) / chars,
            "sub": sum(r["subs"] for r in rs) / words,
            "del": sum(r["dels"] for r in rs) / words,
            "ins": sum(r["ins"] for r in rs) / words,
            "perfect": sum(1 for r in rs if r["errors"] == 0) / len(rs),
            "tts_rtf": sum(r["tts_sec"] for r in rs) / audio if audio else 0.0,
            "asr_rtf": sum(r["asr_sec"] for r in rs) / audio if audio else 0.0,
            "audio_min": audio / 60,
        })
        if all(r.get("rom_words") for r in rs):
            rows[-1]["wer_rom"] = sum(r["rom_errors"] for r in rs) / sum(r["rom_words"] for r in rs)
        if all(r.get("rom_chars") for r in rs):
            rows[-1]["cer_rom"] = sum(r["rom_char_errors"] for r in rs) / sum(r["rom_chars"] for r in rs)
    return rows


def bootstrap_ci(recs: list[dict], iters: int = 1000, seed: int = 0) -> tuple[float, float]:
    """95% bootstrap CI of corpus WER, resampling sentences."""
    if not recs:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    e = np.array([r["errors"] for r in recs], dtype=float)
    w = np.array([r["ref_words"] for r in recs], dtype=float)
    idx = rng.integers(0, len(recs), size=(iters, len(recs)))
    stats = e[idx].sum(1) / np.maximum(w[idx].sum(1), 1)
    return float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))


def rescored(recs: list[dict]) -> list[dict]:
    """Return copies of records with metric fields recomputed from ref/hyp (in memory)."""
    out = []
    for r in recs:
        r = {k: v for k, v in r.items() if not k.startswith("rom_")}
        r.update(score(r["ref"], r["hyp"], r["lang"]))
        out.append(r)
    return out


def rescore(path: Path) -> int:
    """Recompute metric fields of a JSONL in place from its stored ref/hyp.

    Lets us improve normalization without re-running the models. Never run it
    on a file that a benchmark is still appending to.
    """
    path = Path(path)
    recs = load_records(path)
    for r in recs:
        for k in ("rom_errors", "rom_words", "rom_char_errors", "rom_chars"):
            r.pop(k, None)
        r.update(score(r["ref"], r["hyp"], r["lang"]))
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)
    return len(recs)
