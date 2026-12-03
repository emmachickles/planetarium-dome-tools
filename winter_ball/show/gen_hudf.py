#!/usr/bin/env python3
"""gen_hudf.py: Hubble Ultra Deep Field segment for the dome (rough 6b).
Slow push-in + gentle turn on the HUDF (ESA/Hubble heic0406a, 6200 px), written as 2048^2 fisheye-disc frames
(equidistant placement of the flat image; fine for a field of galaxies). Credit: NASA, ESA, S. Beckwith (STScI) and the HUDF Team.
usage: gen_hudf.py OUTDIR [--secs 30] [--fps 60] [--workers 16]"""
import argparse, os, sys
from multiprocessing import Pool
import numpy as np, cv2
SRC = "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/hudf/heic0406a.jpg"
S = 2048; N0 = 6200
C0, C1 = 6200.0, 1700.0              # crop side: whole field -> ~3.6x closer
P0, P1 = (3100.0, 3100.0), (3100.0, 4840.0)   # drift toward the big spirals in the lower part of the field
ROT = 22.0                           # degrees of turn over the segment
def sm(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); r = np.hypot(xx - S / 2 + 0.5, yy - S / 2 + 0.5) / (S / 2)
VIG = np.clip((1.0 - r) / 0.18, 0, 1).astype(np.float32); VIG = (VIG * VIG * (3 - 2 * VIG))[..., None]   # soft fade to the horizon
IM = None
def init():
    global IM; IM = cv2.imread(SRC, cv2.IMREAD_COLOR)
def frame(args):
    i, n, out = args
    t = sm(i / (n - 1))
    c = C0 * (C1 / C0) ** t
    cx = P0[0] + (P1[0] - P0[0]) * t; cy = P0[1] + (P1[1] - P0[1]) * t
    cx = min(max(cx, c / 2), N0 - c / 2); cy = min(max(cy, c / 2), N0 - c / 2)
    x0, y0 = cx - c / 2, cy - c / 2
    sc = S / c   # affine crop+scale with sub-pixel position (no jitter); pre-blur when shrinking to avoid sparkle
    src = IM
    if sc < 1:
        k = 1.0 / sc; src = cv2.GaussianBlur(IM, (0, 0), 0.45 * k)
    ang = np.radians(ROT * (i / (n - 1)))
    ca, sa = np.cos(ang) * sc, np.sin(ang) * sc
    # dst = R*sc*(src - centre) + S/2
    M = np.float32([[ca, -sa, S / 2 - (ca * cx - sa * cy)], [sa, ca, S / 2 - (sa * cx + ca * cy)]])
    img = cv2.warpAffine(src, M, (S, S), flags=cv2.INTER_LINEAR if sc < 1 else cv2.INTER_CUBIC, borderValue=(0, 0, 0))
    img = (img.astype(np.float32) * VIG).clip(0, 255).astype(np.uint8)
    cv2.imwrite(f"{out}/f{i:05d}.png", img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return i
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--secs", type=float, default=30)
    ap.add_argument("--fps", type=int, default=60); ap.add_argument("--workers", type=int, default=16); ap.add_argument("--only", type=str, default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); n = int(a.secs * a.fps)
    idx = [int(x) for x in a.only.split(",")] if a.only else range(n)
    with Pool(a.workers, initializer=init) as p:
        for k in p.imap_unordered(frame, [(i, n, a.out) for i in idx], chunksize=8):
            pass
    print("wrote", len(idx), "frames to", a.out)
