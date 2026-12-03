#!/usr/bin/env python3
"""compose_show.py: assemble the Winter Ball dome show from rendered layers -> two 2048^2 H.264 files:
   show_clean.mp4 (no text) and show_captioned.mp4 (narration captions at the front of the dome).
   usage: compose_show.py [--acts 1,2,3] [--start S --dur D (preview a slice)] [--workers N]"""
import argparse, os, subprocess, sys, glob
from multiprocessing import Pool
import numpy as np, cv2
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/winter_ball")
import domesky as ds
X = 2 if "--fps60" in sys.argv else 1   # rough cut 5: native 60 fps layers (Stellarium show60/, OpenSpace frames60/)
FPS = 30 * X; S = 2048
ST = "/home/echickle/opt/stellarium/scratch/show" + ("60" if X == 2 else "")
OSF = "/home/echickle/opt/openspace/frames" + ("60" if X == 2 else "") + ("r6" if "--r6" in sys.argv else "")
MET = "/home/echickle/opt/stellarium/scratch/show/meteors"             # PNGs extracted from the meteor layer
OUT = "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/show"
FF = "/home/echickle/miniforge3-fresh/envs/tts-local/bin/ffmpeg"
XF = 60 * X                                                             # crossfade length between parts (frames)

def rd(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None: raise FileNotFoundError(path)
    if im.shape[0] != S: im = cv2.resize(im, (S, S), interpolation=cv2.INTER_AREA)
    return im.astype(np.float32) / 255.0
def st(p, f): return rd(f"{ST}/{p}/f{f:05d}.png")
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------- Act I (Stellarium, global frames 0..6599) ----------------
A1 = 6600 * X
def act1(f):
    if f < 2400 * X: return st("city", f)
    if f < 3900 * X:
        w = sm(f, 2700 * X, 3600 * X)
        return st("city", f) * (1 - w) + st("dark", f) * w if 0 < w < 1 else st("dark" if w >= 1 else "city", f)
    if f < 5400 * X:
        v = sm(f, 3900 * X, 4200 * X) * (1 - sm(f, 5100 * X, 5399 * X))
        return st("dark", f) * (1 - v) + st("lines", f) * v
    m = f - 5400 * X
    base = st("dark2", f)
    mp = f"{MET}/f{m // X + 300:05d}.png"                # skip the meteor layer's first 10 s (30 fps layer: each frame held X times)
    if os.path.exists(mp):
        base = np.clip(base + rd(mp) * sm(m, 0, 60 * X), 0, 1)
    return base

# ---------------- Act 0 (rough 6): constellation tour from Stellarium stills ----------------
A0S = 80.0; A0 = int(A0S * FPS); D0 = "/home/echickle/opt/stellarium/scratch/act0"
HL0 = ["orion", "taurus", "gemini", "cma", "auriga", "perscas", "dipper"]; HL0_T0, HL0_DT = 12.0, 9.0
_a0 = {}
def act0(f):
    if not _a0:
        _a0["base"] = rd(f"{D0}/base.png"); b = _a0["base"]
        _a0["art"] = np.clip(rd(f"{D0}/allart.png") - b, 0, 1)
        for k in HL0: _a0[k] = np.clip(rd(f"{D0}/h_{k}.png") - b, 0, 1)
    t = f / FPS; img = _a0["base"].copy()
    hs = [sm(t, HL0_T0 + i * HL0_DT, HL0_T0 + i * HL0_DT + 1.5) * (1 - sm(t, HL0_T0 + (i + 1) * HL0_DT - 1.5, HL0_T0 + (i + 1) * HL0_DT)) for i in range(len(HL0))]
    a = sm(t, 3, 10) * (1 - 0.4 * max(hs)) * (1 - sm(t, A0S - 7, A0S - 2))
    img += 0.85 * a * _a0["art"]
    for h, k in zip(hs, HL0):
        if h > 0: img += 1.1 * h * _a0[k]
    return img

# ---------------- OpenSpace parts ----------------
R6B = "--r6b" in sys.argv   # rough cut 6b: re-rendered parts swapped in under the old part names (captions/pullback keyed on names)
def _nf(d): return len(glob.glob(f"{OSF}/{d}/f*.png"))
PDIR, KEEP = {}, {}            # part name -> frame dir; part name -> frame count to keep (= the old part's, so timing is unchanged)
if R6B:
    # smooth-glide re-renders (no createPath whips); fall back to the rough 6 dirs if a re-render is missing/short
    for old_, new_ in [("act2a6", "act2a7"), ("act2b4", "act2b7"), ("act2c6", "act2c8"), ("act3a6", "act3a8")]:
        if _nf(new_) >= 0.98 * _nf(old_): PDIR[old_] = new_
    if "act3a6" not in PDIR and _nf("act3a7") >= _nf("act3a6"): PDIR["act3a6"] = "act3a7"
    for n in PDIR: KEEP[n] = _nf(n)
MOONS = R6B and "--no-moons" not in sys.argv and _nf("act2c9") > 0      # smooth moon tour (perform.py act2c9)
if MOONS: PDIR["act2c7"] = "act2c9"
try:
    _L = open("/home/echickle/opt/openspace/act2c9_times.txt").read().split("\n")
    SAT7 = float(_L[0]) + 0.3 - 3.3                       # Saturn glide start vs act2c6's path start (part time)
    VIS7 = [float(x) for x in _L[1].split()]              # part times when the Europa / Ganymede / Callisto visits start
except (OSError, IndexError, ValueError): SAT7, VIS7 = 0.0, [15.0, 29.3, 43.6]
def osparts(names):
    parts = []
    for n in names:
        k = _nf(PDIR.get(n, n))
        if k: parts.append((n, KEEP.get(n, k)))
    return parts

R4 = "--r4" in sys.argv or "--r6" in sys.argv
R6 = "--r6" in sys.argv      # rough cut 6: constellation tour (act0), Earth/Saturn spin, closer Orion, slower cosmic web, look tweaks      # rough cut 4: solar-system overview, spinning Jupiter, continuous GRS -> Io (act2b4/act2c4)

PB = 7.0   # rough 6: seconds of "pull back" at the end of the Orion Nebula part (replaces the hard nebula -> Milky Way change)
def pullback(im, f, k):
    """last PB s of act3a6: the nebula shrinks toward the dome centre (as if flying away) and fades, so the Milky Way rises out of the dark"""
    L = int(PB * FPS); f0 = k - L
    if f < f0: return im
    u = sm(f, f0, k - 1)
    sc = 1.0 / (1.0 + 5.0 * u)
    n = max(2, int(round(S * sc))); o = (S - n) // 2
    z = np.zeros_like(im); z[o:o + n, o:o + n] = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA)
    return z * (1.0 - 0.9 * sm(f, f0 + 0.45 * L, k - 1))

WARM = np.float32([0.72, 0.88, 1.0]) / 0.897      # BGR warm white with the luminance of white
def warm_galaxies(im, t):
    """rough 6b: act3b6's survey points use rainbow colour maps (Emma: "they don't look like galaxies").
    From the cosmic web until the galaxies fade on the way home (act3b6 part time ~70-134 s), pull colours towards a warm
    white of the same luminance (85%), keeping brightness so the filaments still read."""
    w = 0.85 * float(sm(t, 60.0, 62.0) * (1 - sm(t, 131.0, 136.0)))
    if w <= 0: return im
    L = im @ np.float32([0.114, 0.587, 0.299])
    return im * (1 - w) + (L[..., None] * WARM) * w

def build_timeline(acts):
    """list of (name, nframes, getter); consecutive parts overlap by XF frames (crossfade)"""
    T = []
    if R6 and 1 in acts: T.append(("act0", A0, act0))
    if 1 in acts: T.append(("act1", A1, act1))
    names = []
    if 2 in acts: names += (["act2a6", "act2b4", "act2c7" if MOONS else "act2c6"] if R6 else ["act2a", "act2b4", "act2c4"]) if R4 else ["act2a", "act2b", "act2c"]
    if 3 in acts: names += ["act3a6", "act3b6"] if R6 else ["act3a", "act3b"]
    parts = osparts(names)
    if R6B and GAL_N and any(n == "act3b6" for n, k in parts):   # act3b6[0:cut+X2] -> galaxy fly-through -> act3b6[RES:]
        i = [n for n, k in parts].index("act3b6"); k = parts[i][1]
        parts[i:i + 1] = [("act3b6", HCUT + HXF), ("act3t", GAL_N), ("act3b6b", k - RES)]
    for n, k in parts:
        g = (lambda d, m: lambda f: rd(f"{OSF}/{d}/f{min(f, m - 1):05d}.png"))(PDIR.get(n, n), _nf(PDIR.get(n, n)))   # hold the last frame if a re-render is a few frames short
        if R6 and n == "act3a6": g = (lambda g, k: lambda f: pullback(g(f), f, k))(g, k)
        if n == "act3b6b": g = (lambda f: warm_galaxies(rd(f"{OSF}/act3b6/f{f + RES:05d}.png"), (f + RES) / FPS))   # rejoin the way out at ~9 Mpc
        if R6 and n == "act3b6": g = (lambda g: lambda f: g(f) * (0.15 + 0.85 * sm(f, 0, 3.5 * FPS)) if f < 3.5 * FPS else g(f))(g)
        T.append((n, k, g))
    starts, t = [], 0
    for i, (n, k, g) in enumerate(T):
        starts.append(t); t += k - (xf_into(T[i + 1][0]) if i < len(T) - 1 else 0)
    return T, starts, t
def xf_into(n): return HXF if n in ("act3t", "act3b6b") else XF   # crossfade length into part n (frames)

# ---------------- captions (global seconds; adjusted to part starts at runtime) ----------------
GOLD, WHITE, BLUE = (255, 214, 140), (245, 245, 250), (170, 205, 255)
def caption_list(T, starts):
    s0 = {n: starts[i] / FPS for i, (n, k, g) in enumerate(T)}
    klen = {n: k / FPS for n, k, g in T}
    C = []
    R6MAP = {"act2a": "act2a6", "act2c4": "act2c6", "act3a": "act3a6", "act3b": "act3b6"}
    def m3b(t):   # act3b -> act3b6 time (out 40->52 s, edge 25->32 s)
        if t <= 40: return t
        if t <= 80: return 40 + (t - 40) * 1.3
        if t <= 105: return 92 + (t - 80) * 1.28
        return t + 37
    def add(part, a, b, lines, cols=None, sizes=None, r6=False):
        if R6 and not r6:
            if part == "act1" and a == 2: return                       # title moves to act0
            if part == "act3a" and a == 61: a, b = 60, 80              # glide is 26 s now
            if part == "act3b": a, b = m3b(a), m3b(b)
            part = R6MAP.get(part, part)
            if R6B and GAL_N and part == "act3b6" and a * FPS >= HCUT:
                if a * FPS < RES: return                                   # skipped by the fly-through ("Every dot here is a galaxy")
                part, a, b = "act3b6b", a - RES / FPS, b - RES / FPS
            if MOONS and part == "act2c6": part, a, b = "act2c7", a + SAT7, b + SAT7   # Saturn comes after the moon tour
        if R6B and lines[0] == "...and home." and part in klen: a, b = klen[part] - 12.5, klen[part] - 2.0   # m3b put it past the end
        if part in s0: C.append((s0[part] + a, s0[part] + b, lines, cols or [WHITE] * len(lines), sizes or [104] * len(lines)))
    if R6:
        add("act0", 1, 10, ["Under the Geminids", "MIT Astrophysics Winter Ball"], [WHITE, GOLD], [128, 88], r6=True)
        for i, (l1, l2) in enumerate([("Orion the Hunter", "look for his belt: three stars in a row"),
                                      ("Taurus the Bull", "with the Pleiades star cluster"),
                                      ("Gemini the Twins", "Castor and Pollux"),
                                      ("Canis Major, the Great Dog", "Sirius: the brightest star at night"),
                                      ("Auriga the Charioteer", "and bright yellow Capella"),
                                      ("Perseus and Cassiopeia", "the hero and the queen"),
                                      ("The Big Dipper", "its pointer stars lead to Polaris")]):
            a = HL0_T0 + i * HL0_DT + 0.8
            add("act0", a, a + 7.6, [l1, l2], [BLUE, WHITE], [110, 84], r6=True)
        add("act1", 2, 11, ["Earlier this evening..."], [GOLD], [110], r6=True)
        if MOONS:   # moon tour (act2c7): Io 0-9 s, Europa ~15-23, Ganymede ~29-38, Callisto ~44-52, Saturn path from 52 s
            add("act2c7", 1.5, 9.5, ["Jupiter's four big moons:", "Io, Europa, Ganymede, Callisto"], [WHITE, GOLD], [100, 84], r6=True)
            for v0, (l1, l2, sz) in zip(VIS7, [("Europa", "an ocean hidden under the ice", 110),
                                                ("Ganymede: the biggest moon", "larger than the planet Mercury", 104),
                                                ("Callisto", "the most cratered world we know", 110)]):
                add("act2c7", v0 - 1.5, v0 + 8.0, [l1, l2], [BLUE, WHITE], [sz, 84], r6=True)
        if R6B:
            for a, b, l1, l2 in GAL_CAPS: add("act3t", a, b, [l1, l2], [WHITE, GOLD], [100, 84], r6=True)
        add("act3a6", 84, 99, ["Glowing gas, lit by", "the newborn stars inside it"], [WHITE, GOLD], r6=True)
    add("act1", 2, 12, ["Under the Geminids", "MIT Astrophysics Winter Ball"], [WHITE, GOLD], [128, 88])
    add("act1", 14, 36, ["Sunset over the Charles River", "MIT to the north, Boston to the south"], [WHITE, GOLD], [104, 84])
    add("act1", 46, 74, ["The first 'star' tonight", "is a planet: Saturn"], [WHITE, GOLD])
    add("act1", 84, 100, ["This is Cambridge's real night sky"])
    add("act1", 102, 128, ["Now let's turn off the city..."], [GOLD])
    add("act1", 134, 176, ["Orion the Hunter", "Taurus the Bull  ·  Gemini the Twins"], [BLUE, BLUE], [110, 92])
    add("act1", 184, 216, ["Geminid meteors: dust from asteroid Phaethon", "Peak night: December 13-14"], [WHITE, GOLD], [92, 84])
    add("act2a", 4, 22, ["Let's leave Earth"], [GOLD], [120])
    add("act2a", 26, 44, ["The East Coast at night"])
    add("act2a", 50, 76, ["Everyone you know", "lives on that blue dot"])
    if R4:
        add("act2b4", 16, 25, ["Our solar system from above", "Earth's orbit is the third ring"], [WHITE, GOLD], [100, 84])
        add("act2b4", 28, 44, ["Next stop: Jupiter", "more than 600 million km away"], [WHITE, GOLD], [110, 84])
        add("act2b4", 50, 76, ["Jupiter: 11 Earths across", "and a day there lasts just 10 hours"], [WHITE, GOLD], [104, 84])
        add("act2b4", 96, 118, ["The Great Red Spot", "a storm wider than Earth"], [WHITE, GOLD])
        add("act2b4", 126, 152, ["Io, Jupiter's volcano moon", "passing in front of the giant planet"], [WHITE, GOLD], [100, 84])
        add("act2c4", 6, 28, ["Remember that first 'star'?", "It's Saturn"], [WHITE, GOLD])
    else:
        add("act2b", 4, 22, ["Next stop: Jupiter", "more than 600 million km away"], [WHITE, GOLD], [110, 84])
        add("act2b", 26, 52, ["Jupiter: 11 Earths across"])
        add("act2b", 56, 80, ["The Great Red Spot", "a storm wider than Earth"], [WHITE, GOLD])
        add("act2c", 3, 33, ["Io, Jupiter's volcano moon", "passing in front of the giant planet"], [WHITE, GOLD], [100, 84])
        add("act2c", 37, 60, ["Remember that first 'star'?", "It's Saturn"], [WHITE, GOLD])
    add("act3a", 5, 30, ["Look back: our Sun shrinks", "to just another star"], [WHITE, GOLD])
    add("act3a", 38, 56, ["Back to Orion's sword..."], [BLUE])
    add("act3a", 61, 79, ["The Orion Nebula: a nursery of new stars", "1,300 light-years from home"], [WHITE, GOLD], [96, 84])
    add("act3b", 8, 38, ["Our galaxy, the Milky Way", "about 200 billion suns"], [WHITE, GOLD])
    add("act3b", 57, 68, ["Every dot here is a galaxy"], [WHITE], [112])
    add("act3b", 69, 80, ["Galaxies line up into", "walls and filaments: the cosmic web"], [WHITE, GOLD], [100, 86])
    add("act3b", 83, 103, ["Billions of light-years:", "the edge of the map"], [WHITE, GOLD])
    add("act3b", 139, 150, ["...and home."], [GOLD], [120])
    return C

_cache = {}
def cap_bb(lines, cols, sizes):
    key = (tuple(lines),)
    if key not in _cache:
        im = ds.text_image(lines, sizes=sizes, colors=cols)
        if R6:   # keep the rendered cap height >= ~60 px on the dome: width-dependent panel FOV, capped at 92 deg
            hf = float(np.clip(im.size[0] * 0.09, 44.0, 100.0))
            alt = {"Orion the Hunter": 24.0, "Canis Major, the Great Dog": 47.0}.get(lines[0], 34.0)   # keep clear of the figure
            _cache[key] = DOME.billboard(im, alt, 0.0, hf)
        else:
            _cache[key] = DOME.billboard(im, 30.0, 0.0, 62.0)
    return _cache[key]

def init():
    global DOME, TL, STARTS, TOT, CAPS
    DOME = ds.Dome(S, front_az=180.0)

def frame(gk):
    """global frame gk -> (clean uint8, captioned uint8)"""
    img = None
    for i, (n, k, g) in enumerate(TL):
        a = STARTS[i]
        if a <= gk < a + k:
            x = g(gk - a)
            if img is None: img = x; w0 = a + k - XF
            else:
                w = sm(gk, a, a + xf_into(n))
                img = img * (1 - w) + x * w
    if img is None: img = np.zeros((S, S, 3), np.float32)
    g = gk / FPS
    img = img * (sm(gk, 0, 45 * X) * (1 - sm(gk, TOT - 60 * X, TOT - 1)))          # fade in at start, out at loop end
    if R6:   # +-1 LSB triangular dither: no banding in the sunset gradients
        rg = np.random.default_rng(gk); img = img + (rg.random(img.shape[:2], np.float32) - rg.random(img.shape[:2], np.float32))[..., None] / 255.0
    clean = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    cap = img.copy()
    for a, b, lines, cols, sizes in CAPS:
        if a <= g <= b:
            f = sm(g, a, a + 1.0) * (1 - sm(g, b - 1.0, b))
            ds.composite(cap, cap_bb(lines, cols, sizes), f)
    capd = (np.clip(cap, 0, 1) * 255).astype(np.uint8)
    return clean, capd

def enc(path):
    return subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{S}x{S}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                             "-profile:v", "high", "-level", "5.1" if X == 1 else "5.2", "-pix_fmt", "yuv420p", "-g", str(FPS),
                             "-movflags", "+faststart", path], stdin=subprocess.PIPE)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--acts", default="1,2,3"); ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--dur", type=float, default=0); ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--tag", default=""); ap.add_argument("--r4", action="store_true"); ap.add_argument("--fps60", action="store_true"); ap.add_argument("--r6", action="store_true"); ap.add_argument("--r6b", action="store_true")
    a = ap.parse_args()
    acts = [int(x) for x in a.acts.split(",")]
    TL, STARTS, TOT = build_timeline(acts)
    CAPS = caption_list(TL, STARTS)
    for (n, k, g), s in zip(TL, STARTS): print(f"{n:6s} start {s/FPS:7.1f}s  len {k/FPS:6.1f}s")
    print(f"total {TOT/FPS:.1f}s")
    if R6B:   # for mix_r6b.sh: how much longer Act II got (moon tour) and how much later Saturn arrives
        k7 = dict((n, k) for n, k, g in TL).get("act2c7", 0)
        print(f"r6b_audio DL {((k7 - _nf('act2c6')) / FPS) if MOONS else 0.0:.3f} S7 {SAT7 if MOONS else 0.0:.3f}")
    f0 = int(a.start * FPS); f1 = TOT if a.dur <= 0 else min(TOT, f0 + int(a.dur * FPS))
    os.makedirs(OUT, exist_ok=True)
    pc, pk = enc(f"{OUT}/show_clean{a.tag}.mp4"), enc(f"{OUT}/show_captioned{a.tag}.mp4")
    with Pool(a.workers, initializer=init) as pool:
        for i, (cl, cp) in enumerate(pool.imap(frame, range(f0, f1), chunksize=4)):
            pc.stdin.write(cl.tobytes()); pk.stdin.write(cp.tobytes())
            if i % 300 == 0: print("frame", f0 + i, flush=True)
    for p in (pc, pk): p.stdin.close(); p.wait()
    print("wrote", f"{OUT}/show_clean{a.tag}.mp4", f"{OUT}/show_captioned{a.tag}.mp4")
