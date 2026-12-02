"""Model wrappers: lazy-loaded Kitten-TTS 2 Nano and Kitten-ASR Tiny.

Both models run fully on-device. TTS uses ONNX Runtime on CPU; ASR uses
PyTorch on Apple-Silicon MPS when available (about 2x faster than CPU on an M-series
Mac, measured in docs/DIARIO.md), else CPU.
"""
from __future__ import annotations

import os
import time
import warnings
from dataclasses import dataclass
from functools import cached_property

import numpy as np

warnings.filterwarnings("ignore")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

TTS_REPO = "KittenML/kitten-tts-2-nano"
ASR_REPO = "KittenML/kitten-asr-tiny"
SAMPLE_RATE = 24_000

# Languages both models support (TTS: en de es it pt ru hi fr; ASR: en fr de es it nl pl pt ru).
COMMON_LANGS = ["en", "de", "es", "it", "pt", "ru", "fr"]
ALL_LANGS = COMMON_LANGS + ["hi"]  # ASR lists Hindi too, but its model card does not advertise it
# Extra languages only Kitten-TTS 2 Mini speaks (and the ASR understands). ja/ko are scored by CER.
MINI_EXTRA_LANGS = ["da", "fi", "ja", "ko", "nl", "sv", "tr"]
NO_SPACE_LANGS = {"ja", "ko"}  # word error rate is not meaningful; use CER  (ko does use spaces, but
#                               its eojeol "words" are long agglutinated units, so CER is the fairer metric)
ISO3 = {"en": "eng", "de": "deu", "es": "spa", "it": "ita", "pt": "por", "ru": "rus", "fr": "fra", "hi": "hin",
        "da": "dan", "fi": "fin", "ja": "jpn", "ko": "kor", "nl": "nld", "sv": "swe", "tr": "tur"}
TTS_MODELS = {  # name -> (repo, parameters per language model, as published by KittenML)
    "pico": ("KittenML/kitten-tts-2-pico", "7M"),
    "nano": ("KittenML/kitten-tts-2-nano", "17M"),
    "mini": ("KittenML/kitten-tts-2-mini", "82M"),
}
# Names the ASR expects for its `language=` argument.
ASR_LANG_NAME = {
    "en": "English", "de": "German", "es": "Spanish", "it": "Italian",
    "pt": "Portuguese", "ru": "Russian", "fr": "French", "hi": "Hindi", "nl": "Dutch", "pl": "Polish",
    "da": "Danish", "fi": "Finnish", "ja": "Japanese", "ko": "Korean", "sv": "Swedish", "tr": "Turkish",
}


def _default_device() -> str:
    try:
        import torch

        if torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"


@dataclass
class Timed:
    value: object
    seconds: float


class Eco:
    """Facade over the two tiny models. Models load on first use."""

    def __init__(self, tts_weights: str | None = None, asr_device: str | None = None,
                 tts_repo: str = TTS_REPO):
        self.tts_repo = tts_repo
        self.tts_weights = tts_weights  # None (int8 default) | "int4" | ...
        self.asr_device = asr_device or _default_device()

    # ---------------------------------------------------------------- models
    @cached_property
    def tts(self):
        from kittenml import KittenTTS

        kw = {"weights": self.tts_weights} if self.tts_weights else {}
        return KittenTTS(self.tts_repo, **kw)

    @cached_property
    def asr(self):
        from kittenml import KittenASR
        import transformers

        transformers.logging.set_verbosity_error()
        return KittenASR(ASR_REPO, device=self.asr_device)

    @property
    def voices(self) -> dict[str, list[str]]:
        return self.tts.available_voices

    # ------------------------------------------------------------------ ops
    def speak(self, text: str, voice: str | None = None, lang: str | None = None,
              speed: float = 1.0) -> np.ndarray:
        return self.tts.generate(text, voice=voice, language=lang, speed=speed)

    def speak_timed(self, *a, **kw) -> Timed:
        t = time.perf_counter()
        audio = self.speak(*a, **kw)
        return Timed(audio, time.perf_counter() - t)

    def hear(self, audio, sr: int = SAMPLE_RATE, lang: str | None = None,
             context: str = "") -> str | list[str]:
        """Transcribe one waveform or a list of waveforms (batched)."""
        lang_name = ASR_LANG_NAME.get(lang) if lang else None
        try:
            if isinstance(audio, list):
                items = [(np.asarray(a, dtype=np.float32), sr) for a in audio]
                return self.asr.transcribe(items, context=context, language=lang_name)
            return self.asr.transcribe((np.asarray(audio, dtype=np.float32), sr),
                                       context=context, language=lang_name)
        finally:
            self._release_cache()

    def _release_cache(self) -> None:
        """Return cached GPU memory to the OS after each call.

        Without this, a multi-hour benchmark on MPS kept growing its cache until
        macOS swapped it out and ASR slowed down 8x (docs/DIARIO.md, 21:05).
        """
        if self.asr_device in ("mps", "cuda"):
            import torch

            (torch.mps if self.asr_device == "mps" else torch.cuda).empty_cache()
