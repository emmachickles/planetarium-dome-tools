"""smooth60.py: prepare a *_play.osrectxt for native high-fps frame-locked playback (rough cut 5, Dec 3).

The recordings were rendered at ~150 fps while the camera (setNavigationState) and sim time (setTime)
were driven by ~60 Hz scripts, so the camera keyframes form a staircase (runs of identical poses).
Played back at 30 fps that is invisible; at 60 fps it shows as repeated/uneven steps. Here:
  * camera keyframes: drop repeats (keep the first appearance of each pose), lightly smooth the
    timestamps inside continuous chains (gaps > 50 ms = holds are left alone);
  * setTime scripts: replaced by a resampled stream on the output frame grid;
  * setNavigationState scripts: dropped (the camera keyframes carry the same poses);
  * everything else (trail/survey toggles, pauses...) unchanged.
OpenSpace then interpolates between keyframes itself (incl. path segments, anchor changes).

usage: smooth60.py in_play.osrectxt out.osrectxt [fps=60]
"""
import sys
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
fps = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0
lines = open(src).read().splitlines()
header, cams, scripts, times = [], [], [], []
for l in lines:
    if l.startswith("camera"):
        cams.append(l)
    elif l.startswith("script"):
        p = l.split(" ", 4); s = p[4].strip()
        if "time.setTime(" in s and s.count("openspace.") == 1:
            try:
                times.append((float(p[1]), float(s[s.index("(") + 1:s.rindex(")")]))); continue
            except ValueError:
                pass                          # string time ('2026 DEC ...'): keep as a normal script
        if "setNavigationState" in s and s.count("openspace.") == 1:
            continue
        scripts.append((float(p[1]), l))
    else:
        header.append(l)

SIG = 4.0      # Gaussian smoothing of the camera path, in output frames (4 frames = 67 ms at 60 fps)
def gsmooth(y, sig=SIG):
    y = np.asarray(y, float)
    if y.ndim == 1: return gsmooth(y[:, None], sig)[:, 0]
    if sig <= 0 or len(y) < 3: return y
    r = int(3 * sig); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    yp = np.concatenate([np.repeat(y[:1], r, 0), y, np.repeat(y[-1:], r, 0)])
    return np.array([np.convolve(yp[:, i], k, mode="valid") for i in range(y.shape[1])]).T

# --- camera keyframes: drop staircase repeats, then per anchor segment resample onto the output frame grid
#     and smooth (log distance + direction for position, sign-continuous components for the quaternion)
C = [c.split() for c in cams]
ct = np.array([float(x[1]) for x in C])
def same(i, j): return C[i][3:10] == C[j][3:10] and C[i][11:] == C[j][11:]
keep = [0]
for i in range(1, len(C)):
    if not same(i, i - 1): keep.append(i)
    elif (i == len(C) - 1 or not same(i, i + 1)) and ct[i] - ct[keep[-1]] > 0.1: keep.append(i)   # end of a real hold
if keep[-1] != len(C) - 1: keep.append(len(C) - 1)
newcams = []
seg = [keep[0]]
def flush(idx):
    t = ct[idx]; X = [C[i] for i in idx]
    P = np.array([[float(v) for v in x[3:6]] for x in X]); Q = np.array([[float(v) for v in x[6:10]] for x in X])
    for j in range(1, len(Q)):
        if Q[j] @ Q[j - 1] < 0: Q[j] = -Q[j]
    sim = np.array([float(x[2]) for x in X]); sc = np.array([float(x[10]) for x in X])
    if len(t) < 3 or t[-1] - t[0] < 3 / fps:
        for x in X: newcams.append((float(x[1]), " ".join(x)))
        return
    g = np.arange(np.ceil(t[0] * fps) / fps, t[-1], 1 / fps)
    g = np.concatenate([[t[0]], g[g > t[0]], [t[-1]]])
    r = np.linalg.norm(P, axis=1); r = np.maximum(r, 1e-3); U = P / r[:, None]
    lr = gsmooth(np.interp(g, t, np.log(r))); Ug = gsmooth(np.array([np.interp(g, t, U[:, i]) for i in range(3)]).T)
    Ug /= np.linalg.norm(Ug, axis=1)[:, None]; Pg = Ug * np.exp(lr)[:, None]
    Qg = gsmooth(np.array([np.interp(g, t, Q[:, i]) for i in range(4)]).T); Qg /= np.linalg.norm(Qg, axis=1)[:, None]
    simg = np.interp(g, t, sim); scg = np.interp(g, t, sc)
    flag, anchor = X[0][11], X[0][12] if len(X[0]) > 12 else X[0][-1]
    for k in range(len(g)):
        newcams.append((float(g[k]), "camera %r %r %r %r %r %.8f %.8f %.8f %.8f %.7g %s %s" % (
            float(g[k]), float(simg[k]), *map(float, Pg[k]), *map(float, Qg[k]), float(scg[k]), flag, anchor)))
for i in keep[1:]:
    if C[i][11:] != C[seg[-1]][11:] or ct[i] - ct[seg[-1]] > 0.5:     # anchor/follow-mode change or long gap: new segment
        flush(seg); seg = [i]
    else:
        seg.append(i)
flush(seg)

# --- sim time: dedupe, then resample on the frame grid
out_times = []
if times:
    tt = np.array([a for a, _ in times]); tv = np.maximum.accumulate(np.array([b for _, b in times]))
    k = [0] + [i for i in range(1, len(tv)) if tv[i] != tv[i - 1]]
    tt, tv = tt[k], tv[k]
    t0, t1 = tt[0], max(tt[-1], ct[-1])
    grid = np.arange(np.ceil(t0 * fps) / fps, t1 + 1e-9, 1 / fps) - 0.25 / fps   # just before each frame
    grid = grid[grid >= t0]
    for g, v in zip(grid, np.interp(grid, tt, tv)):
        out_times.append((float(g), f"script {float(g)!r} {float(v)!r} 1 openspace.time.setTime({float(v)!r})"))

# --- prelude: the state perform.py set up before startRecording (it was never recorded; the 30 fps
#     playback inherited it because perform and playback ran in the same OpenSpace session)
sim0 = float(cams[0].split()[2])
pre = ["openspace.time.setPause(true)", f"openspace.time.setTime({sim0!r})"]
for n in ['2dF', 'SloanDigitalSkySurvey', '2MASS', '6dF', 'TullyGalaxies', 'TullyGalaxiesImages', 'Abell', 'Quasars']:
    pre.append(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)")   # perform.surveys(0)
if any("Trail.Renderable" in l for _, l in scripts):                                        # act2b4: trails(0)
    for n in ['Mercury', 'Venus', 'Earth', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune']:
        pre.append(f"openspace.setPropertyValueSingle('Scene.{n}Trail.Renderable.Enabled', false)")
        pre.append(f"openspace.setPropertyValueSingle('Scene.{n}Trail.Renderable.Opacity', 0)")
pre = [(-1.0, f"script 0 {sim0!r} 1 {x}") for x in pre]
body = sorted(pre + newcams + scripts + out_times, key=lambda x: x[0])
fixed = [l for _, l in body]
open(dst, "w").write("\n".join(header + fixed) + "\n")
print(f"{src}: cams {len(cams)} -> {len(newcams)}, setTime {len(times)} -> {len(out_times)}, "
      f"other scripts {len(scripts)}; dur {ct[-1]:.2f} s")
