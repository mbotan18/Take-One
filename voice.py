"""Reading audio, pitch and loudness. Plain numpy, after Boersma (1993), checked against Praat."""
import wave

import numpy as np

SR = 16000
STEP = 160  # 10 ms


def read_wav(path):
    with wave.open(str(path)) as w:
        if w.getsampwidth() != 2:
            raise ValueError("expected 16-bit audio")
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(axis=1)
        rate = w.getframerate()
    if rate != SR:
        x = np.interp(np.arange(0, len(x), rate / SR), np.arange(len(x)), x).astype(np.float32)
    return x


def _frames(x, size):
    n = 1 + max(0, len(x) - size) // STEP
    return x[np.arange(size) + STEP * np.arange(n)[:, None]]


def pitch(x, lo=65.0, hi=400.0, voicing=0.45, silence=0.03, octave=0.01, jump=0.35, switch=0.14):
    """Returns (times, f0) with f0 = 0 where unvoiced."""
    size = int(3 * SR / lo)
    if len(x) < size:
        x = np.pad(x, (0, size - len(x)))
    win, nfft = np.hanning(size), 4096
    rw = np.fft.irfft(np.abs(np.fft.rfft(win, nfft)) ** 2)[: size // 2]
    rw /= rw[0]
    a, b = int(SR / hi), min(int(SR / lo), size // 2 - 2)
    lags = np.arange(a, b + 1)
    peak_all = max(np.abs(x - x.mean()).max(), 1e-9)
    F, S = [], []  # candidate frequencies and strengths, column 0 = unvoiced
    K = 6
    for c in range(0, 1 + (len(x) - size) // STEP, 1000):
        fr = _frames(x[c * STEP: (c + 999) * STEP + size], size).astype(np.float64)
        fr = fr - fr.mean(axis=1, keepdims=True)
        local = np.abs(fr).max(axis=1)
        r = np.fft.irfft(np.abs(np.fft.rfft(fr * win, nfft, axis=1)) ** 2, axis=1)[:, : size // 2]
        r = r / np.maximum(r[:, :1], 1e-12) / rw
        mid = r[:, lags]
        left, right = r[:, lags - 1], r[:, lags + 1]
        is_peak = (mid > left) & (mid >= right) & (mid > 0.2)
        den = left - 2 * mid + right
        off = np.where(is_peak, 0.5 * (left - right) / np.where(np.abs(den) < 1e-12, -1e-12, den), 0)
        val = np.where(is_peak, mid - 0.25 * (left - right) * off, -1)
        freq = SR / (lags + off)
        strength = np.where(is_peak, np.minimum(val, 1) - octave * np.log2(lo / freq), -9)
        top = np.argsort(-strength, axis=1)[:, :K]
        rows = np.arange(len(fr))[:, None]
        f, s = freq[rows, top], strength[rows, top]
        s = np.where(s < 0, -9, s)
        unv = voicing + np.maximum(0, 2 - (local / peak_all) / (silence / (1 + voicing)))
        F.append(np.hstack([np.zeros((len(fr), 1)), f]))
        S.append(np.hstack([unv[:, None], s]))
    F, S = np.vstack(F), np.vstack(S)
    n = len(F)
    score, back = S[0].copy(), np.zeros((n, K + 1), int)
    for i in range(1, n):  # cheapest path through the candidates
        fa, fb = F[i - 1][:, None], F[i][None, :]
        va, vb = fa > 0, fb > 0
        cost = np.where(va != vb, switch, 0.0)
        both = va & vb
        cost = cost + np.where(both, jump * np.abs(np.log2(np.where(both, fa, 1) / np.where(both, fb, 1))), 0)
        tot = score[:, None] - cost
        back[i] = tot.argmax(axis=0)
        score = tot.max(axis=0) + S[i]
    k, f0 = int(score.argmax()), np.zeros(n)
    for i in range(n - 1, -1, -1):
        f0[i] = F[i, k]
        k = back[i, k]
    return (np.arange(n) * STEP + size / 2) / SR, f0


def loudness(x, t):
    """Level in dB at times t, smoothed over about 40 ms."""
    w = np.hanning(684)
    p = np.convolve((x - x.mean()).astype(np.float64) ** 2, w / w.sum(), "same")
    i = np.clip((t * SR).astype(int), 0, len(x) - 1)
    return np.maximum(10 * np.log10(np.maximum(p[i], 1e-12) / 4e-10), 0)
