"""Eco Coach: a local web app over the two tiny models (stdlib HTTP server).

    python -m eco.server            # http://127.0.0.1:8790

Endpoints (JSON unless noted):
    GET  /api/info                       languages, voices, device
    GET  /api/sentence?lang=pt&level=1&names=0   random practice sentence (FLORES dev split;
                                         names=0: without proper nouns, the default)
    POST /api/speak     {text, lang, voice, speed}       -> audio/wav
    POST /api/hear?lang=pt&ref=...  (body: audio/wav)    -> {hyp, wer, cer, diff}
    POST /api/roundtrip {text, lang, voice, speed, context?} -> {hyp, wer, cer, diff}
                                         (context: names the ASR should expect, E7/E12)
    POST /api/bestvoice {text, lang}                     -> ranking of voices by round-trip error
    GET  /api/results                    experiment summary (results/summary.json)
Everything runs on this machine; nothing is sent anywhere.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np
import soundfile as sf

from .bench import ROOT, load_flores
from .engine import ALL_LANGS, ASR_LANG_NAME, SAMPLE_RATE, Eco
from .metrics import cer, is_runaway, normalize, wer, word_diff
from .names import CONTEXT_LIMIT

WEB = ROOT / "web"
MAX_TEXT = 600          # characters per synthesis request
MAX_CONTEXT = 200       # a short list of names, not a document
MAX_UPLOAD = 8_000_000  # bytes (~ 4 min of 16 kHz mono 16-bit WAV)

_eco = Eco()
_lock = threading.Lock()  # the models are not re-entrant; serialize inference


def _levels(lang: str) -> dict[tuple[int, bool], list[str]]:
    """Bucket FLORES dev sentences by word count into 3 difficulty levels, and by
    whether they contain proper nouns.

    Why the second split: names cause ~60% of the ASR's own errors (E1), so a learner
    loses points on names the machine itself can't get. German is not split, because
    there every noun is capitalized and the name heuristic would drop every sentence.
    """
    from .names import proper_nouns

    buckets: dict[tuple[int, bool], list[str]] = {(lv, nm): [] for lv in (1, 2, 3) for nm in (False, True)}
    for s in load_flores(lang, "dev"):
        n = len(s.split())
        has_names = lang != "de" and bool(proper_nouns(s, lang))
        buckets[(1 if n <= 14 else 2 if n <= 22 else 3, has_names)].append(s)
    return buckets


_LEVEL_CACHE: dict[str, dict[tuple[int, bool], list[str]]] = {}


def wav_bytes(audio: np.ndarray, sr: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, audio, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def compare(ref: str, hyp: str, lang: str) -> dict:
    out = {"hyp": hyp, "wer": wer(ref, hyp, lang), "cer": cer(ref, hyp, lang),
           "diff": word_diff(ref, hyp, lang),
           # decoder stuck repeating itself (seen in E2 with competing voices)
           "runaway": is_runaway(len(normalize(ref, lang).split()), normalize(hyp, lang))}
    if lang == "hi":  # ASR writes romanized Hindi; score script-agnostically
        r, h = normalize(ref, lang, romanize=True), normalize(hyp, lang, romanize=True)
        out["wer"], out["cer"] = wer(r, h, normalized=True), cer(r, h, normalized=True)
        out["diff"] = [{"op": op["op"], "ref": op["ref"], "hyp": op["hyp"]}
                       for op in _diff_norm(r, h)]
        out["romanized"] = True
    return out


def _diff_norm(r: str, h: str) -> list[dict]:
    from .metrics import align

    return [{"op": o, "ref": a, "hyp": b} for o, a, b in align(r.split(), h.split()).ops]


class Handler(BaseHTTPRequestHandler):
    server_version = "EcoCoach/1.0"

    # ----------------------------------------------------------- helpers
    def log_message(self, fmt, *args):  # quieter logs
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _err(self, msg: str, code: int = 400):
        self._json({"error": msg}, code)

    def _body(self) -> bytes:
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ValueError("bad Content-Length") from None
        if n < 0:  # rfile.read(-1) would block until the client hangs up
            raise ValueError("bad Content-Length")
        if n > MAX_UPLOAD:
            raise ValueError("upload too large")
        return self.rfile.read(n)

    def _params(self) -> dict:
        data = json.loads(self._body() or b"{}")
        if not isinstance(data, dict):
            raise ValueError("body must be a JSON object")
        text = str(data.get("text", "")).strip()
        lang = data.get("lang", "en")
        if not isinstance(lang, str) or lang not in ALL_LANGS:
            raise ValueError(f"unsupported language {lang!r}")
        if not text or len(text) > MAX_TEXT:
            raise ValueError(f"text must have 1..{MAX_TEXT} characters")
        voice = data.get("voice") or _eco.voices[lang][0]
        if not isinstance(voice, str) or voice not in _eco.voices[lang]:
            raise ValueError(f"voice {voice!r} not available for {lang}")
        try:
            speed = float(data.get("speed", 1.0))
        except TypeError:
            raise ValueError("speed must be a number") from None
        if not 0.5 <= speed <= 2.0:
            raise ValueError("speed must be in [0.5, 2.0]")
        context = str(data.get("context", "")).strip()
        if len(context) > MAX_CONTEXT:
            raise ValueError(f"context must have at most {MAX_CONTEXT} characters")
        names = [n.strip() for n in context.split(",") if n.strip()]
        # with 6+ names the ASR sometimes copies the list as its transcript (D19)
        context = ", ".join(names[:CONTEXT_LIMIT])
        return {"text": text, "lang": lang, "voice": voice, "speed": speed, "context": context,
                "context_dropped": names[CONTEXT_LIMIT:]}

    # ------------------------------------------------------------ routes
    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/info":
                return self._json({"langs": ALL_LANGS, "voices": _eco.voices,
                                   "asr_langs": list(ASR_LANG_NAME), "device": _eco.asr_device})
            if url.path == "/api/sentence":
                lang = q.get("lang", "en")
                if lang not in ALL_LANGS:
                    return self._err("unsupported language")
                level = int(q.get("level", 1)) if q.get("level", "1") in ("1", "2", "3") else 1
                names = q.get("names", "0") == "1"  # default: sentences without proper nouns
                if lang not in _LEVEL_CACHE:
                    _LEVEL_CACHE[lang] = _levels(lang)
                b = _LEVEL_CACHE[lang]
                pool = b[(level, False)] + (b[(level, True)] if names else [])
                pool = pool if len(pool) >= 5 else b[(level, False)] + b[(level, True)]
                return self._json({"text": random.choice(pool), "level": level, "names": names})
            if url.path == "/api/results":
                p = ROOT / "results" / "summary.json"
                return self._send(200, p.read_bytes(), "application/json") if p.exists() \
                    else self._err("no results yet; run scripts/summarize.py", 404)
            return self._static(url.path)
        except Exception as e:  # pragma: no cover - defensive
            return self._err(str(e), 500)

    def _static(self, path: str):
        if path in ("", "/"):
            path = "/index.html"
        f = (WEB / path.lstrip("/")).resolve()
        if WEB.resolve() not in f.parents or not f.is_file():
            return self._err("not found", 404)
        ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript",
                 ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json",
                 ".wav": "audio/wav", ".png": "image/png"}.get(f.suffix, "application/octet-stream")
        self._send(200, f.read_bytes(), ctype)

    def do_POST(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/speak":
                p = self._params()
                with _lock:
                    audio = _eco.speak(p["text"], voice=p["voice"], lang=p["lang"], speed=p["speed"])
                return self._send(200, wav_bytes(audio), "audio/wav")

            if url.path == "/api/hear":
                lang = q.get("lang", "en")
                if lang not in ALL_LANGS:
                    return self._err("unsupported language")
                ref = q.get("ref", "")
                try:
                    audio, sr = sf.read(io.BytesIO(self._body()), dtype="float32", always_2d=True)
                except sf.LibsndfileError as e:
                    raise ValueError(f"could not decode audio (send WAV): {e}") from e
                audio = audio.mean(axis=1)
                if len(audio) < sr * 0.3:
                    return self._err("recording too short")
                t = time.perf_counter()
                with _lock:
                    hyp = _eco.hear(audio, sr=sr, lang=lang)
                res = compare(ref, hyp, lang) if ref else {"hyp": hyp}
                res["asr_sec"] = time.perf_counter() - t
                return self._json(res)

            if url.path == "/api/roundtrip":
                p = self._params()
                with _lock:
                    t = time.perf_counter()
                    audio = _eco.speak(p["text"], voice=p["voice"], lang=p["lang"], speed=p["speed"])
                    tts = time.perf_counter() - t
                    hyp = _eco.hear(audio, lang=p["lang"], context=p["context"])
                    asr = time.perf_counter() - t - tts
                res = compare(p["text"], hyp, p["lang"])
                res.update(context=p["context"], context_dropped=p["context_dropped"])
                res.update(tts_sec=tts, asr_sec=asr, audio_sec=len(audio) / SAMPLE_RATE, voice=p["voice"],
                           audio_b64=base64.b64encode(wav_bytes(audio)).decode())
                return self._json(res)

            if url.path == "/api/bestvoice":
                p = self._params()
                voices = _eco.voices[p["lang"]]
                with _lock:
                    audios = [_eco.speak(p["text"], voice=v, lang=p["lang"]) for v in voices]
                    hyps = _eco.hear(audios, lang=p["lang"])
                ranking = []
                for v, h in zip(voices, hyps, strict=True):
                    c = compare(p["text"], h, p["lang"])
                    ranking.append({"voice": v, "hyp": h, "wer": c["wer"], "cer": c["cer"]})
                ranking.sort(key=lambda r: (r["wer"], r["cer"]))
                return self._json({"ranking": ranking})

            if url.path == "/api/lint":
                from .lint import lint_sentence

                p = self._params()
                with _lock:
                    r = lint_sentence(_eco, p["text"], p["lang"], _eco.voices[p["lang"]][:3])
                return self._json({"scores": r.scores, "rewrites": r.rewrites, "best": r.best,
                                   "improves": r.improves, "risky": r.risky})

            return self._err("not found", 404)
        except ValueError as e:
            return self._err(str(e), 400)
        except Exception as e:  # pragma: no cover - defensive
            return self._err(f"{type(e).__name__}: {e}", 500)


def make_server(host: str = "127.0.0.1", port: int = 8790) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)


def main():
    ap = argparse.ArgumentParser(description="Eco Coach local server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--no-warmup", action="store_true")
    a = ap.parse_args()
    if not a.no_warmup:
        print("Loading models (first run downloads ~1 GB)…", flush=True)
        _eco.speak("Ready.", lang="en")
        _eco.hear(np.zeros(SAMPLE_RATE, dtype=np.float32), lang="en")
    srv = make_server(a.host, a.port)
    print(f"Eco Coach on http://{a.host}:{a.port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
