"""HTTP API tests for eco.server with the models replaced by a fake (fast, offline)."""
import io
import json
import threading
import urllib.error
import urllib.request

import numpy as np
import pytest
import soundfile as sf

import eco.server as server


class FakeEco:
    asr_device = "cpu"
    voices = {"en": ["Eleanor", "Otis"], "pt": ["Juliana"], "hi": ["Priya"],
              "de": ["Anna"], "es": ["Sofia"], "it": ["Giorgio"], "ru": ["Olga"], "fr": ["Gabriel"]}

    def __init__(self):
        self.heard = "the cat sat"

    def speak(self, text, voice=None, lang=None, speed=1.0):
        n = int(24000 * 0.5 / speed)
        return (0.1 * np.sin(np.arange(n) / 10)).astype(np.float32)

    def hear(self, audio, sr=24000, lang=None, context=""):
        self.context = context
        if isinstance(audio, list):
            return [self.heard if i == 0 else "the bat sat" for i in range(len(audio))]
        return self.heard


@pytest.fixture(scope="module")
def base():
    server._eco = FakeEco()
    srv = server.make_server("127.0.0.1", 0)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def req(base, path, data=None, ctype="application/json"):
    body = json.dumps(data).encode() if isinstance(data, dict) else data
    r = urllib.request.Request(base + path, data=body, headers={"Content-Type": ctype} if body is not None else {})
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, resp.headers.get("Content-Type"), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type"), e.read()


def test_index_served(base):
    code, ctype, body = req(base, "/")
    assert code == 200 and "text/html" in ctype and b"Eco" in body


def test_path_traversal_blocked(base):
    code, _, _ = req(base, "/../pyproject.toml")
    assert code == 404
    code, _, _ = req(base, "/%2e%2e/pyproject.toml")
    assert code == 404


def test_info(base):
    code, _, body = req(base, "/api/info")
    info = json.loads(body)
    assert code == 200 and "pt" in info["langs"] and info["voices"]["en"] == ["Eleanor", "Otis"]


@pytest.mark.parametrize("level", [1, 2, 3])
def test_sentence_levels(base, level):
    code, _, body = req(base, f"/api/sentence?lang=pt&level={level}")
    s = json.loads(body)
    assert code == 200 and s["text"] and s["level"] == level


def test_sentence_without_names_by_default(base):
    from eco.names import proper_nouns
    for _ in range(15):
        s = json.loads(req(base, "/api/sentence?lang=pt&level=2")[2])
        assert s["names"] is False and not proper_nouns(s["text"], "pt")
    s = json.loads(req(base, "/api/sentence?lang=pt&level=2&names=1")[2])
    assert s["names"] is True and s["text"]
    assert json.loads(req(base, "/api/sentence?lang=de&level=9")[2])["level"] == 1  # bad level -> 1


def test_sentence_bad_lang(base):
    assert req(base, "/api/sentence?lang=xx")[0] == 400


def test_speak_returns_wav(base):
    code, ctype, body = req(base, "/api/speak", {"text": "hello", "lang": "en"})
    assert code == 200 and ctype == "audio/wav"
    audio, sr = sf.read(io.BytesIO(body))
    assert sr == 24000 and len(audio) == 12000


@pytest.mark.parametrize("payload,msg", [
    ({"text": "", "lang": "en"}, "text"),
    ({"text": "x" * 601, "lang": "en"}, "text"),
    ({"text": "hi", "lang": "xx"}, "language"),
    ({"text": "hi", "lang": "en", "voice": "Nobody"}, "voice"),
    ({"text": "hi", "lang": "en", "speed": 9}, "speed"),
])
def test_speak_validation(base, payload, msg):
    code, _, body = req(base, "/api/speak", payload)
    assert code == 400 and msg in json.loads(body)["error"]


def _wav(sec=1.0, sr=16000):
    buf = io.BytesIO()
    sf.write(buf, (0.1 * np.sin(np.arange(int(sr * sec)) / 5)).astype(np.float32), sr, format="WAV")
    return buf.getvalue()


def test_hear_scores_against_reference(base):
    code, _, body = req(base, "/api/hear?lang=en&ref=The%20cat%20sat.", _wav(), "audio/wav")
    r = json.loads(body)
    assert code == 200 and r["wer"] == 0 and [d["op"] for d in r["diff"]] == ["=", "=", "="]


def test_hear_rejects_tiny_recording(base):
    code, _, body = req(base, "/api/hear?lang=en&ref=x", _wav(0.1), "audio/wav")
    assert code == 400 and "short" in json.loads(body)["error"]


def test_hear_rejects_garbage(base):
    code, _, body = req(base, "/api/hear?lang=en&ref=x", b"not a wav", "audio/wav")
    assert code == 400 and "decode" in json.loads(body)["error"]


def test_hear_hindi_is_romanized(base):
    server._eco.heard = "kamal"
    try:
        code, _, body = req(base, "/api/hear?lang=hi&ref=" + urllib.parse.quote("कमल"), _wav(), "audio/wav")
    finally:
        server._eco.heard = "the cat sat"
    r = json.loads(body)
    assert code == 200 and r["romanized"] and r["wer"] == 0


def test_roundtrip(base):
    code, _, body = req(base, "/api/roundtrip", {"text": "the cat sat", "lang": "en"})
    r = json.loads(body)
    assert code == 200 and r["wer"] == 0 and r["voice"] == "Eleanor" and r["audio_b64"]


def test_bestvoice_sorted(base):
    code, _, body = req(base, "/api/bestvoice", {"text": "the cat sat", "lang": "en"})
    rk = json.loads(body)["ranking"]
    assert code == 200 and [x["voice"] for x in rk] == ["Eleanor", "Otis"]
    assert rk[0]["wer"] <= rk[1]["wer"]


def test_unknown_route(base):
    assert req(base, "/api/nope", {"a": 1})[0] == 404


def test_lint_endpoint(base):
    code, _, body = req(base, "/api/lint", {"text": "the cat sat", "lang": "en"})
    r = json.loads(body)
    assert code == 200 and r["best"] == "original" and "scores" in r and "risky" in r


def test_compare_flags_decoder_loop():
    ref = "Embora uma vacina pareça reduzir a mortalidade"
    assert server.compare(ref, "uma cidade que não tem " * 15, "pt")["runaway"]
    assert not server.compare(ref, ref, "pt")["runaway"]


def test_roundtrip_passes_names_to_asr(base):
    code, _, _ = req(base, "/api/roundtrip", {"text": "the cat sat", "lang": "en", "context": "Siobhan, Joaquín"})
    assert code == 200 and server._eco.context == "Siobhan, Joaquín"
    code, _, body = req(base, "/api/roundtrip", {"text": "the cat sat", "lang": "en", "context": "x" * 201})
    assert code == 400 and b"context" in body


def test_roundtrip_caps_names_at_five(base):
    names = "A1, B2, C3, D4, E5, F6, G7"
    code, _, body = req(base, "/api/roundtrip", {"text": "the cat sat", "lang": "en", "context": names})
    r = json.loads(body)
    assert code == 200 and server._eco.context == "A1, B2, C3, D4, E5"
    assert r["context_dropped"] == ["F6", "G7"]


@pytest.mark.parametrize("body", [b"[]", b'"x"', b'{"text": "hi", "speed": [1]}', b'{"text": "hi", "lang": ["en"]}',
                                  b'{"text": "hi", "voice": ["Eleanor"]}'])
def test_bad_json_shapes_are_400(base, body):
    assert req(base, "/api/speak", body)[0] == 400


def test_negative_content_length_is_rejected(base):
    import http.client
    host, port = base.split("//")[1].split(":")
    c = http.client.HTTPConnection(host, int(port), timeout=5)
    c.putrequest("POST", "/api/speak")
    c.putheader("Content-Length", "-1")
    c.endheaders()
    assert c.getresponse().status == 400  # used to block until the client hung up
