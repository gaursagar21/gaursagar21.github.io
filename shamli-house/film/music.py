#!/usr/bin/env python3
"""The film's sound: plucked strings and soft pads in D over a drone, rain and far thunder in the monsoon, a few far crackers at Diwali. All made here."""
import numpy as np, sys
from scipy.signal import lfilter, butter, sosfilt, fftconvolve
SR = 44100; T = 60.0; N = int(SR * (T + 1)); rng = np.random.default_rng(11); L, R = np.zeros(N), np.zeros(N)
f = lambda m: 440 * 2 ** ((m - 69) / 12)
def add(x, t, pan=0.0, g=1.0):
    i = int(t * SR); n = min(len(x), N - i)
    if n <= 0: return
    a = (pan + 1) * np.pi / 4; L[i:i + n] += x[:n] * g * np.cos(a); R[i:i + n] += x[:n] * g * np.sin(a)
def pluck(m, dur=3.2, vel=1.0, bright=0.5):                   # a struck pair of strings, slightly apart in pitch
    out = np.zeros(int(SR * dur))
    for det, g in ((1.0, .6), (1.0017, .45)):
        P = SR / (f(m) * det); n = int(P); fr = P - n; e = rng.uniform(-1, 1, n) ; e = lfilter([1 - .75 * (1 - bright)], [1, -.75 * (1 - bright)], e); e -= e.mean(); x = np.zeros(len(out)); x[:n] = e; g0 = 0.5 ** (1 / (f(m) * (1.1 + 60 / m))) ; s = .5 - .12 * bright
        a = np.zeros(n + 3); a[0] = 1; w = np.array([s, 1 - s]); a[n:n + 2] -= g0 * w * (1 - fr); a[n + 1:n + 3] -= g0 * w * fr; out += g * lfilter([1], a, x)
    k = np.arange(len(out)) / SR; out *= np.minimum(1, k / .0015) * np.clip((dur - k) / .5, 0, 1); return out * vel * .5
def pad(ms, dur, g):
    k = np.arange(int(SR * dur)) / SR; o = np.zeros((2, len(k)))
    for m in ms:
        for j, a in ((1, 1), (2, .28), (3, .10)):
            for c in (0, 1): o[c] += a * np.sin(2 * np.pi * f(m) * j * (1 + (.0012 if c else -.0012)) * k + rng.uniform(0, 6.28) + .25 * np.sin(2 * np.pi * .23 * k + c))
    e = np.minimum(1, k / 1.3) * np.clip((dur - k) / 1.5, 0, 1); e = e * e * (3 - 2 * e); return o * e * g / len(ms)
B = 60 / 72; CH = {'D': [50, 57, 62, 66], 'Bm': [47, 54, 59, 62], 'G': [43, 50, 59, 62], 'A': [45, 52, 57, 64], 'Em': [40, 52, 55, 59], 'D/F#': [42, 57, 62, 66]}
seq = ['D', 'D', 'Bm', 'D', 'Bm', 'G', 'A', 'D', 'Bm', 'G', 'Em', 'Em', 'Bm', 'G', 'A', 'D', 'G', 'D']
for i, c in enumerate(seq):
    t = i * 4 * B; q = pad(CH[c], 4 * B + 1.6, .085 if i < 15 else .10); j = int(t * SR); n = min(q.shape[1], N - j); L[j:j + n] += q[0][:n]; R[j:j + n] += q[1][:n]
    add(pluck(CH[c][0] if CH[c][0] > 41 else CH[c][0] + 12, 4.5, .55, .15), t, -.1)
    ar = [CH[c][1], CH[c][2], CH[c][3], CH[c][2] + 12, CH[c][3] + 12, CH[c][2] + 12, CH[c][3], CH[c][2]]
    quiet = i < 3; wet = 10 <= i <= 12; fest = i >= 14
    for k in range(8):
        if quiet and k not in ((0, 3, 5) if i else (2, 5)): continue
        if wet and k % 2: continue
        if i == 17 and k > 4: continue
        add(pluck(ar[k], 2.6, (.30 if quiet else .24 if wet else .34) * (1.12 if k in (0, 4) else .9) * rng.uniform(.9, 1.08), .28 if wet else .45), t + k * B / 2 + rng.uniform(-.008, .008), .45 * np.sin(k * 1.9))
        if fest and k % 2 == 0 and i < 17: add(pluck(ar[k] + 12, 1.8, .16, .7), t + k * B / 2 + B / 4, -.5 * np.sin(k * 1.9))
mel = [(3, 74, 2), (5, 78, 1), (6, 81, 2.5), (9, 78, 1), (10, 76, 1), (11, 74, 3), (16, 78, 1), (17, 81, 1), (18, 83, 2), (20.5, 81, 1.5), (22, 78, 2), (24.5, 76, 1), (25.5, 78, 1), (26.5, 76, 1.5), (28, 74, 3), (32, 78, 1), (33, 81, 1.5), (35, 83, 1), (36, 86, 2), (38, 83, 2), (41, 71, 2), (44, 74, 1.5), (46, 71, 2), (49, 69, 2), (52.5, 74, 1), (53.5, 76, 1), (54.5, 79, 1.5), (56.5, 81, 1), (57.5, 83, 1), (58.5, 85, 1), (60, 86, 2), (61.5, 81, .5), (62, 83, 1), (63, 86, 1), (64, 90, 2), (66, 88, 1), (67, 86, 1), (68, 86, 4)]
for b, m, d in mel: add(pluck(m, 3.4, .42, .55), b * B, .12); add(pluck(m - 12, 3.0, .16, .3), b * B + .012, -.2)
k = np.arange(N) / SR; env = lambda a, b, u, d: np.clip((k - a) / u, 0, 1) * np.clip((b - k) / d, 0, 1)
for ch, sd in ((L, 1), (R, 2)):                               # rain
    q = np.random.default_rng(sd).normal(0, 1, N); hi = sosfilt(butter(2, [900, 7500], 'band', fs=SR, output='sos'), q); lo = sosfilt(butter(2, [150, 900], 'band', fs=SR, output='sos'), q); ch += (hi * .032 + lo * .030) * env(33.6, 42.9, 1.3, 1.5) * (1 + .12 * np.sin(k * 1.7 + sd))
th = np.random.default_rng(9).normal(0, 1, SR * 6); th = sosfilt(butter(3, 95, 'low', fs=SR, output='sos'), th); q = np.arange(len(th)) / SR
for t, g in ((35.4, 1.0), (39.6, .7)): add(th * np.minimum(1, q / .25) * np.exp(-q / 1.5) * (1 + .6 * np.sin(q * 9) * np.exp(-q)), t, .2, 1.15 * g)
for t in (47.6, 48.8, 50.1, 51.7, 53.4, 55.9, 57.0, 58.1):                # far crackers
    n = int(SR * .7); s = rng.normal(0, 1, n); s = sosfilt(butter(2, [90, 900], 'band', fs=SR, output='sos'), s) * np.exp(-np.arange(n) / SR / .09); add(s, t + rng.uniform(0, .3), rng.uniform(-.6, .6), .055)
ir = np.random.default_rng(4).normal(0, 1, (2, int(SR * 2.4))) * np.exp(-np.arange(int(SR * 2.4)) / SR / .55); ir = sosfilt(butter(1, 4200, 'low', fs=SR, output='sos'), ir, axis=1); ir[:, :int(.018 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(1))[:, None]
wl, wr = fftconvolve(L, ir[0])[:N], fftconvolve(R, ir[1])[:N]; L, R = L + .33 * wl, R + .33 * wr
S = np.stack([L, R], 1)[:int(SR * T)]; S = sosfilt(butter(2, 32, 'high', fs=SR, output='sos'), S, axis=0); kk = np.arange(len(S)) / SR; S *= (np.minimum(1, kk / .4) * np.clip((T - kk) / 2.2, 0, 1))[:, None]; S *= .82 / np.percentile(np.abs(S), 99.95); S = np.tanh(S * 1.05) / np.tanh(1.05); S *= min(.86 / np.abs(S).max(), .15 / np.sqrt((S ** 2).mean()))
from scipy.io import wavfile; wavfile.write(sys.argv[1], SR, (np.clip(S, -1, 1) * 32767).astype(np.int16)); print('peak', np.abs(S).max(), 'rms per 5 s', [round(float(np.sqrt((S[i * SR * 5:(i + 1) * SR * 5] ** 2).mean())), 3) for i in range(12)])
