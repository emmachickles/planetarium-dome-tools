"""Original lofi hip-hop bed for the dome show, fully synthesized (no samples, no licences).
usage: lofi.py DURATION_S OUT.wav [--seed N] [--bpm 76]
  Rhodes-style FM electric piano on a jazzy ii-V-I-vi in C (7th/9th voicings), sine sub bass,
  soft boom-bap drums (laid-back snare, swung hats), vinyl crackle + hiss, tape wow,
  low-passed ~6 kHz. Drums drop out for the opening, around the act changes and the ending.
"""
import sys, wave, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
dur = float(sys.argv[1]); out = sys.argv[2]
arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
rng = np.random.default_rng(arg('--seed', 11)); BPM = arg('--bpm', 76.0)
N = int(dur * SR); beat = 60.0 / BPM; bar = 4 * beat
L = np.zeros(N + SR * 4); R = np.zeros(N + SR * 4)
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def add(sig, t0, gl=1.0, gr=1.0):
    i = int(t0 * SR)
    if i < 0 or i >= N: return
    n = min(len(sig), len(L) - i); L[i:i + n] += gl * sig[:n]; R[i:i + n] += gr * sig[:n]

# ---- arrangement: act changes (rough cut 4 timeline, s) where the drums breathe out
ACT_CHANGES = [float(x) for x in arg('--acts', '218.0,480.4').split(',')]
def drums_on(t):
    if t < 26 or t > dur - 14: return 0.0
    for c in ACT_CHANGES:
        if c - 6 <= t <= c + 8: return 0.0
    return 1.0

# ---- electric piano (2-op FM, Rhodes-like bell attack, warm decay)
def epiano(m, vel, length):
    n = int(length * SR); tt = np.arange(n) / SR; f = hz(m)
    idx = 1.6 * vel * np.exp(-tt * 3.5) + 0.25
    mod = np.sin(2 * np.pi * f * tt) * idx
    car = np.sin(2 * np.pi * f * tt + mod) + 0.15 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 6)
    env = (1 - np.exp(-tt / 0.004)) * np.exp(-tt / (1.4 + 0.8 * (m < 60))) * vel
    rel = np.clip((length - tt) / 0.25, 0, 1)
    return car * env * rel * (0.9 if m > 72 else 1.0)

# ii-V-I-vi in C, then IV-iii-ii-V; open jazzy voicings (MIDI), 2 bars each
PROG = [
    (50, [53, 57, 60, 64]),        # Dm9   (F A C E over D)
    (43, [53, 57, 59, 64]),        # G13   (F A B E over G)
    (48, [52, 55, 59, 62]),        # Cmaj9 (E G B D)
    (45, [55, 59, 60, 64]),        # Am9   (G B C E)
    (41, [52, 55, 57, 60]),        # Fmaj7 (E G A C)
    (40, [50, 55, 59, 62]),        # Em9-ish (D G B D)
    (50, [53, 57, 60, 64]),        # Dm9
    (43, [53, 56, 59, 65]),        # G7b9  (F Ab B F)
]
def keys_level(t):
    return 0.85 if t < 26 or t > dur - 14 else 1.0

nbars = int(np.ceil(dur / bar)) + 1
for b in range(nbars):
    t_bar = b * bar
    if t_bar > dur: break
    root, voic = PROG[(b // 2) % len(PROG)]
    first = b % 2 == 0
    kl = keys_level(t_bar)
    # comping: long chord on 1 (first bar of each chord), lighter stabs on the and-of-2 and beat 4
    hits = [(0.0, 0.75, 2 * bar - 0.1)] if first else []
    hits += [(1.5 * beat, 0.42, 1.2 * beat), (3.0 * beat + 0.5 * beat * 0.16, 0.33, 0.9 * beat)] if rng.random() < 0.8 else []
    for off, vel, ln in hits:
        for j, m in enumerate(voic):
            strum = 0.012 * j + rng.normal(0, 0.004)
            v = vel * kl * (0.9 + 0.2 * rng.random())
            pan = 0.5 + 0.12 * (j - 1.5) / 1.5
            add(0.11 * epiano(m, v, ln), t_bar + off + strum, 1 - 0.4 * (pan - 0.5) * 2, 1 + 0.4 * (pan - 0.5) * 2)
    # sparse melodic fills on top every other chord (pentatonic-ish chord tones, an octave up)
    if not first and rng.random() < 0.55:
        tones = [voic[-1] + 12, voic[-2] + 12, voic[1] + 12]
        tf = t_bar + 2.5 * beat
        for k in range(rng.integers(2, 4)):
            add(0.07 * epiano(int(tones[k % 3]), 0.5 * kl, 0.7 * beat), tf + k * 0.5 * beat * (1.12 if k % 2 else 0.88), 0.8, 1.0)
    # bass: root on 1, fifth/octave on 3, a ghost note before the next bar
    for off, m, ln, v in [(0, root - 12, 1.6 * beat, 1.0), (2 * beat, root - 12 + (7 if rng.random() < 0.6 else 12), 1.2 * beat, 0.8),
                          (3.5 * beat * 1.04, root - 12, 0.4 * beat, 0.45)]:
        n = int(ln * SR); tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * hz(m) * tt); s = np.tanh(1.6 * s) / np.tanh(1.6)
        env = (1 - np.exp(-tt / 0.008)) * np.exp(-tt / 0.9) * np.clip((ln - tt) / 0.05, 0, 1)
        add(0.16 * v * keys_level(t_bar) * s * env, t_bar + off)

# ---- drums
def kick():
    n = int(0.45 * SR); tt = np.arange(n) / SR
    f = 45 + 75 * np.exp(-tt * 28); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * 7) + 0.15 * lp(rng.normal(0, 1, n), 1500) * np.exp(-tt * 120)
def snare():
    n = int(0.3 * SR); tt = np.arange(n) / SR
    body = np.sin(2 * np.pi * 185 * tt) * np.exp(-tt * 30) * 0.5
    nz = bp(rng.normal(0, 1, n), 1200, 5000) * np.exp(-tt * 16)
    return (body + 0.9 * nz) * 0.8
def hat(open_=False):
    n = int((0.16 if open_ else 0.05) * SR); tt = np.arange(n) / SR
    return hp(rng.normal(0, 1, n), 7000) * np.exp(-tt * (18 if open_ else 70))
KICK, SNARE = kick(), snare()
SW = 0.62          # swing: second 8th lands at 62% of the beat
nbeats = int(dur / beat) + 2
for k in range(nbeats):
    tb = k * beat
    if tb > dur: break
    d = drums_on(tb)
    # 1-bar crossfade in/out around the drum gaps
    d = np.mean([drums_on(tb + x) for x in np.linspace(-bar, bar, 9)])
    if d <= 0: continue
    pos = k % 4; barn = k // 4
    if pos == 0: add(0.42 * d * KICK, tb)
    if pos == 2 and rng.random() < 0.35: add(0.25 * d * KICK, tb)
    if pos == 1 and rng.random() < 0.5: add(0.30 * d * KICK, tb + SW * beat)          # the "and of 2"
    if pos == 3 and barn % 2 == 1: add(0.28 * d * KICK, tb + SW * beat)
    if pos in (1, 3): add(0.30 * d * SNARE, tb + 0.022 + rng.normal(0, 0.004))        # laid back
    for e, off in enumerate((0.0, SW * beat)):
        v = (0.07 if e == 0 else 0.045) * (0.8 + 0.4 * rng.random())
        add(v * d * hat(open_=(pos == 3 and e == 1 and barn % 4 == 3)), tb + off + rng.normal(0, 0.003), 0.85, 1.0)

L, R = L[:N], R[:N]
# ---- room: short synthetic reverb on everything (keeps it soft)
ir_n = int(1.6 * SR); it = np.arange(ir_n) / SR
for ch in (0, 1):
    ir = rng.normal(0, 1, ir_n) * np.exp(-it * 3.2); ir = lp(ir, 4000); ir /= np.sqrt((ir ** 2).sum())
    x = L if ch == 0 else R
    wet = fftconvolve(x, ir)[:N]
    if ch == 0: L = x + 0.22 * wet
    else: R = x + 0.22 * wet

# ---- vinyl crackle + hiss
nz = np.zeros(N); clicks = rng.random(N) < 6.0 / SR
nz[clicks] = rng.normal(0, 1, clicks.sum()) * 0.5
nz = bp(nz, 1500, 7000) + 0.004 * lp(rng.normal(0, 1, N), 5000)
L += 0.03 * nz; R += 0.03 * np.roll(nz, 37)

# ---- tape wow (slow pitch drift via a modulated fractional delay) + 6 kHz warmth
t = np.arange(N) / SR
dly = 0.0022 * np.sin(2 * np.pi * 0.55 * t) + 0.0008 * np.sin(2 * np.pi * 2.3 * t + 1.0)
src = np.clip(np.arange(N) - (dly + 0.004) * SR, 0, N - 1)
i0 = np.floor(src).astype(int); fr = src - i0; i1 = np.minimum(i0 + 1, N - 1)
L = L[i0] * (1 - fr) + L[i1] * fr; R = R[i0] * (1 - fr) + R[i1] * fr
L, R = lp(L, 6000, 4), lp(R, 6000, 4)
L, R = hp(L, 35), hp(R, 35)

# ---- overall fades (silent loop point) and gentle dips at the act changes
g = np.clip(t / 6.0, 0, 1) * np.clip((dur - t) / 8.0, 0, 1)
for c in ACT_CHANGES:
    g *= 1 - 0.35 * np.exp(-0.5 * ((t - c) / 2.5) ** 2)
L *= g; R *= g
pk = max(np.abs(L).max(), np.abs(R).max()); L, R = 0.7 * L / pk, 0.7 * R / pk
x = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())
print("wrote", out, f"{dur:.1f} s, {BPM} BPM")
