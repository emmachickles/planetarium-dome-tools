"""angspeed2.py: camera view-turn rate (deg/s) from a session recording; lists runs above 8 deg/s, skipping anchor switches.
   usage: angspeed2.py rec_play60.osrectxt [...]"""
import sys, numpy as np
for fn in sys.argv[1:]:
    t, q, an = [], [], []
    for l in open(fn):
        if l.startswith("camera"):
            p = l.split(); t.append(float(p[1])); q.append([float(x) for x in p[6:10]]); an.append(p[-1])
    t, q = np.array(t), np.array(q); q /= np.linalg.norm(q, axis=1, keepdims=True)
    d = np.abs(np.sum(q[1:] * q[:-1], axis=1)).clip(0, 1); dt = np.diff(t).clip(1e-3)
    w = np.degrees(2 * np.arccos(d)) / dt
    sw = [i for i in range(1, len(an)) if an[i] != an[i - 1]]
    ok = np.ones(len(w), bool)
    for i in sw: ok[max(0, i - 3):i + 3] = False
    w2 = np.where(ok, w, 0)
    # runs above 8 deg/s
    runs = []; i = 0
    while i < len(w2):
        if w2[i] > 8:
            j = i
            while j < len(w2) and w2[j] > 4: j += 1
            if t[j] - t[i] > 0.15: runs.append((t[i], t[j], w2[i:j].max(), np.degrees(np.sum(2 * np.arccos(d[i:j])))))
            i = j
        else: i += 1
    print(fn.split('/')[-1], "anchor switches at", [round(t[i], 1) for i in sw])
    for a, b, m, tot in runs: print(f"   {a:6.1f}-{b:6.1f}s  peak {m:5.1f} deg/s  turns {tot:5.1f} deg")
