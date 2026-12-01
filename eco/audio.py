"""Audio degradations used in robustness experiments (pure numpy, seeded)."""
from __future__ import annotations

import numpy as np


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)) + 1e-12))


def add_white_noise(x: np.ndarray, snr_db: float, seed: int = 0) -> np.ndarray:
    """Add Gaussian noise so that signal/noise power ratio equals `snr_db`."""
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(len(x)).astype(np.float32)
    target = rms(x) / (10 ** (snr_db / 20))
    return (x + noise * (target / rms(noise))).astype(np.float32)


def babble(x: np.ndarray, others: list[np.ndarray], snr_db: float) -> np.ndarray:
    """Mix competing speech (sum of `others`, looped/cropped to len(x)) at `snr_db`."""
    mix = np.zeros_like(x, dtype=np.float32)
    for o in others:
        reps = int(np.ceil(len(x) / max(len(o), 1)))
        mix += np.tile(o, reps)[: len(x)]
    target = rms(x) / (10 ** (snr_db / 20))
    return (x + mix * (target / rms(mix))).astype(np.float32)


def telephone(x: np.ndarray, sr: int) -> np.ndarray:
    """Crude narrowband channel: downsample to 8 kHz and back (300–3400 Hz-ish)."""
    from scipy.signal import resample_poly

    nb = resample_poly(x, 1, sr // 8000)
    return resample_poly(nb, sr // 8000, 1).astype(np.float32)[: len(x)]


def snr_db(clean: np.ndarray, noisy: np.ndarray) -> float:
    return 20 * np.log10(rms(clean) / rms(noisy - clean))
