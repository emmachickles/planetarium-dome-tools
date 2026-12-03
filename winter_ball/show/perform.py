"""perform.py: perform an OpenSpace show act in real time while session-recording it.
The recording is then played back frame-locked at 30 fps (playback.py) for smooth, repeatable frames.
usage: perform.py act2|act3 <recording.osrectxt>"""
import sys, time, math
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe")
from osctl import OS
c = OS()
HZ = 60.0
def ease(s): s = min(1, max(0, s)); return s * s * (3 - 2 * s)
def lua(s): c.lua(s, ret=False)
def v(x): return "{%r,%r,%r}" % tuple(float(a) for a in x)
def nav(anchor, pos, up, pitch=0.0, aim=None):
    a = f", Aim='{aim}'" if aim else ""
    return f"{{Anchor='{anchor}'{a}, Position={v(pos)}, Up={v(up)}, Pitch={pitch!r}}}"
def stream(T, fn):
    """call fn(s) -> nav-state lua string for s in [0,1] over T seconds of real time"""
    t0 = time.time()
    while True:
        s = (time.time() - t0) / T
        lua(f"openspace.navigation.setNavigationState({fn(min(1, s))})")
        if s >= 1: break
        time.sleep(1 / HZ)
def path(target_nav, T):
    lua(f"openspace.pathnavigation.createPath({{TargetType='NavigationState', NavigationState={target_nav}, Duration={T}}})")
    time.sleep(T + 0.3)
def sph(lat, lon, r):
    la, lo = math.radians(lat), math.radians(lon)
    return [r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la)]

# ---------- geometry ----------
CAM_LAT, CAM_LON = 42.36, -71.09
RE = 6371e3
north = [-math.sin(math.radians(CAM_LAT)) * math.cos(math.radians(CAM_LON)),
         -math.sin(math.radians(CAM_LAT)) * math.sin(math.radians(CAM_LON)), math.cos(math.radians(CAM_LAT))]
RJ = 71492e3; GRS_LAT, GRS_LON = -22.0, 245.0
RIO = 1821.6e3
Z = [0, 0, 1]

import numpy as np
def wp(n): return np.array(c.lua(f"return openspace.worldPosition('{n}')")['1'])
def wr(n):
    d = c.lua(f"return openspace.worldRotation('{n}')")['1']; return np.array([d[str(i)] for i in range(1, 10)]).reshape(3, 3)
def sun_lonlat(body, frm='Sun'):
    s = wp(frm) - wp(body); s /= np.linalg.norm(s); b = wr(body) @ s
    return math.degrees(math.atan2(b[1], b[0])) % 360, math.degrees(math.asin(b[2]))

def act2a():
    """Cambridge at night -> lift off -> Earth recedes, turning to its sunlit side -> out into space (80 s)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    slon, slat = sun_lonlat('Earth')
    def s6(s):
        alt = 300 * (2.0e6 / 300) ** ease(s)
        pitch = math.pi * (1 - ease((s - 0.25) / 0.6))
        return nav('Earth', sph(CAM_LAT, CAM_LON, RE + alt), north, pitch)
    lua(f"openspace.navigation.setNavigationState({s6(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(40, s6)
    # S7: recede 2,000 km -> 400,000 km while swinging round to a gibbous, sunlit Earth (lat -5, lon = sun - 45)
    tlat, tlon = -5.0, slon - 45.0
    dlon = ((tlon - CAM_LON + 180) % 360) - 180
    stream(30, lambda s: nav('Earth', sph(CAM_LAT + (tlat - CAM_LAT) * ease(s), CAM_LON + dlon * ease(s),
                                         (RE + 2.0e6) * (1.5e8 / (RE + 2.0e6)) ** ease(s)), Z))
    # S8a: keep going until Earth is a dot (10 s)
    stream(10, lambda s: nav('Earth', sph(tlat, CAM_LON + dlon, 1.5e8 * (4e9 / 1.5e8) ** ease(s)), Z))

def act2b():
    """approach Jupiter (GRS sunlit at 11:10 UTC) -> GRS -> Io with Jupiter behind -> Saturn (~3 min)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 11:10:00')"); time.sleep(1)
    def j(s_lon, s_lat, r): return nav('Jupiter', sph(s_lat, s_lon, r), Z)
    lua(f"openspace.navigation.setNavigationState({j(GRS_LON - 30, GRS_LAT, 80 * RJ)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    # S8b approach 80 -> 6 R_J (20 s)
    stream(20, lambda s: j(GRS_LON - 30, GRS_LAT, RJ * 80 * (6 / 80) ** ease(s)))
    # S9 Jupiter fills the dome (30 s)
    stream(30, lambda s: j(GRS_LON - 30 + 22 * ease(s), GRS_LAT, RJ * 6 * (2.4 / 6) ** ease(s)))
    # S10 Great Red Spot (30 s)
    stream(30, lambda s: j(GRS_LON - 8 + 8 * ease(s), GRS_LAT, RJ * 2.4 * (1.3 / 2.4) ** ease(s)))

def act2c():
    """Io crossing in front of a full Jupiter (Sun behind the camera at this time), then Saturn (~75 s)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 04 18:30:00')"); time.sleep(1)
    surveys(0)
    # Jupiter is at Io-frame lon 0; Sun at ~lon 190 now, so sit on the anti-Jupiter side, a little off-axis
    def io(s):
        r = RIO * 9 * (5 / 9) ** ease(s)
        lon = math.radians(200 - 8 * ease(s))
        return nav('Io', [r * math.cos(lon), r * math.sin(lon), 0.08 * r], Z)
    lua(f"openspace.navigation.setNavigationState({io(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(35, io)
    # S12 Saturn from the sunlit side, rings lit (40 s)
    RS = 58232e3
    slon, slat = sun_lonlat('Saturn')
    clat = -25.0 if slat < 0 else 25.0
    def sat(s): return nav('Saturn', sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s)), Z)
    path(sat(0), 12)
    stream(15, sat)


PC = 3.0857e16; KPC = 1e3 * PC; MPC = 1e6 * PC
# 2dF dropped (Dec 2): its narrow, dense survey wedges show as a bright cyan stripe
SURVEYS = ['SloanDigitalSkySurvey', '2MASS', '6dF', 'TullyGalaxies', 'TullyGalaxiesImages', 'Abell', 'Quasars']
def surveys(alpha):
    lua("openspace.setPropertyValueSingle('Scene.2dF.Renderable.Enabled', false)")
    for n in SURVEYS:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', {'true' if alpha > 0.002 else 'false'})")
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Opacity', {alpha:.4f})")
def stream2(T, fn, side=None, every=0.25):
    """like stream(), plus side(s) called every `every` s (for fades)"""
    t0 = time.time(); last = -1
    while True:
        s = (time.time() - t0) / T
        lua(f"openspace.navigation.setNavigationState({fn(min(1, s))})")
        if side and (time.time() - last > every or s >= 1): side(min(1, s)); last = time.time()
        if s >= 1: break
        time.sleep(1 / HZ)

def act3a():
    """leave the solar system (Sun shrinks to a star) -> into the Orion Nebula (~80 s)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    d0 = [0.35, -0.6, 0.72]
    def sun(s): r = 1.5e12 * (3e16 / 1.5e12) ** ease(s); return nav('Sun', [x * r for x in d0], Z)
    lua(f"openspace.navigation.setNavigationState({sun(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(35, sun)
    # Orion Nebula from Earth's direction: path to 40 pc out (belt stars around it), then glide in to ~1.8 pc
    for n in ['OrionNebulaProplydsModel', 'OrionNebulaShocksModel']:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)")
    o = wp('OrionNebulaModel'); su = wp('Sun'); u = (su - o) / np.linalg.norm(su - o)
    def ori(d): return "{Anchor='OrionNebulaModel', ReferenceFrame='Root', Position=%s, Up={0,0,1}}" % v(u * d * PC)
    path(ori(40), 22)
    stream(23, lambda s: ori(40 * (1.8 / 40) ** ease(s)))

def act3b():
    """rise out of the Milky Way -> galaxies fade in -> cosmic web -> edge -> rush home to Cambridge (~2.7 min)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    # Sun sits at (-8 kpc, 0, 0) from the Milky Way node; rise to 45 kpc above the disk while swinging over the centre
    def mw(s):
        e = ease(s)
        x = -8 * KPC * (1 - e) - 4 * KPC * e; z = 0.4 * KPC * (1 - e) + 22 * KPC * e
        return nav('MilkyWayVolume', [x, 0.0, z], [1, 0, 0])
    lua(f"openspace.navigation.setNavigationState({mw(0)})"); time.sleep(4)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(40, mw)
    # out to 400 Mpc: galaxies fade in from 1 Mpc
    end = mw(1)
    dirn = [-4 * KPC, 0.0, 22 * KPC]; r0 = math.sqrt(sum(x * x for x in dirn)); u = [x / r0 for x in dirn]
    def out(s): r = r0 * (4e2 * MPC / r0) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    def fade(s):
        r = r0 * (4e2 * MPC / r0) ** ease(s)
        surveys(float(np.clip((math.log10(r) - math.log10(0.6 * MPC)) / (math.log10(6 * MPC) - math.log10(0.6 * MPC)), 0, 1)))
    stream2(40, out, fade)
    # edge of the map, 400 Mpc -> 3 Gpc (25 s)
    def edge(s): r = 4e2 * MPC * (3e3 / 4e2) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    stream(25, edge)
    # rush home: 3 Gpc -> 10 kpc (fade galaxies out), then fly into Earth, over Cambridge at night
    def back(s): r = 3e3 * MPC * (10 * KPC / (3e3 * MPC)) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    def unfade(s):
        r = 3e3 * MPC * (10 * KPC / (3e3 * MPC)) ** ease(s)
        surveys(float(np.clip((math.log10(r) - math.log10(0.6 * MPC)) / (math.log10(6 * MPC) - math.log10(0.6 * MPC)), 0, 1)))
    stream2(18, back, unfade)
    surveys(0)
    home = nav('Earth', sph(CAM_LAT, CAM_LON, RE + 2.0e6), north)
    path(home, 18)
    stream(10, lambda s: nav('Earth', sph(CAM_LAT, CAM_LON, RE + 2.0e6 * (1 - 0.3 * ease(s))), north))

# ======================= rough cut 4 (Dec 2 night) =======================
# act2b4: Earth dot -> solar system from above (orbits) -> dive to Jupiter while it spins (sim time runs fast)
#         -> Great Red Spot -> one continuous move out to Io with Jupiter behind it.
# act2c4: Io (same state/time as the end of act2b4) -> Saturn.
# Sim time is driven explicitly (setTime per frame from a second API connection), so playback is deterministic.
import threading
PLANET_TRAILS = ['MercuryTrail', 'VenusTrail', 'EarthTrail', 'MarsTrail', 'JupiterTrail', 'SaturnTrail', 'UranusTrail', 'NeptuneTrail']
def trails(a):
    for n in PLANET_TRAILS:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', {'true' if a > 0.002 else 'false'})")
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Opacity', {a:.4f})")
def j2000(utc):
    lua(f"openspace.time.setTime('{utc}')"); time.sleep(0.4)
    return float(c.lua("return openspace.time.currentTime()")['1'])
def settime(t): lua(f"openspace.time.setTime({t!r})")
def navR(anchor, pos, up, aim=None):
    a = f", Aim='{aim}'" if aim else ""
    return f"{{Anchor='{anchor}'{a}, ReferenceFrame='Root', Position={v(pos)}, Up={v(up)}}}"
def unit(x): x = np.asarray(x, float); return x / np.linalg.norm(x)
def slerp(a, b, s):
    a, b = unit(a), unit(b); om = math.acos(np.clip(a @ b, -1, 1))
    if om < 1e-6: return a
    return (math.sin((1 - s) * om) * a + math.sin(s * om) * b) / math.sin(om)

class Clock:
    """sets sim time = T(real seconds since start) at 60 Hz on its own connection"""
    def __init__(self, T): self.T, self.run = T, True; self.c2 = OS()
    def start(self):
        self.t0 = time.time(); self.th = threading.Thread(target=self.loop, daemon=True); self.th.start()
    def loop(self):
        while self.run:
            self.c2.lua(f"openspace.time.setTime({self.T(time.time() - self.t0)!r})", ret=False); time.sleep(1 / 60)
    def stop(self): self.run = False; self.th.join()

# segment lengths (real s): A path Earth->overview, B overview hold, C dive, D 80->6 RJ, E fill dome, F GRS, G GRS->Io, H Io
SEG4 = dict(A=14, B=10, C=14, D=20, E=28, F=28, G=24, H=16)
T_GRS = '2026 DEC 06 16:25:00'           # GRS just past the sub-solar point, Io near Jupiter's noon side (io-sun ~17 deg)
RD, RE_, RF0 = 800.0, 300.0, 1.0           # spin rates: 800x = one Jupiter day per ~45 s
def rate4(t, rB):
    """sim seconds per real second. Fast only while we look at the whole solar system (B), paused for the dive path (C),
    then a Jupiter day per ~2 min while it fills the dome, slowing to real time at the Great Red Spot."""
    S = SEG4; a = S['A']; b = a + S['B']; cc = b + S['C']; d = cc + S['D']; e = d + S['E']; f = e + S['F']
    if t < a: return 0.0
    if t < b: return rB * ease((t - a) / 2.0) * (1 - ease((t - (b - 2.0)) / 2.0))
    if t < cc: return 0.0
    if t < d: return RD * ease((t - cc) / 4.0)
    if t < e: return RD + (RE_ - RD) * ease((t - d) / S['E'])
    if t < f: return RE_ + (RF0 - RE_) * ease((t - e) / (0.6 * S['F']))
    return RF0
def clock4(T0, Tf):
    """returns T(t) with the rate scaled so T(end of F) == Tf exactly"""
    S = SEG4; tf = sum(S[k] for k in 'ABCDEF'); tt = np.arange(0, sum(S.values()) + 5, 0.01)
    def cum(rB):
        r = np.array([rate4(x, rB) for x in tt]); return np.concatenate([[0], np.cumsum(0.5 * (r[1:] + r[:-1]) * 0.01)])
    lo, hi = 300.0, 1e5
    for _ in range(50):
        m = 0.5 * (lo + hi); ct = cum(m); val = np.interp(tf, tt, ct)
        if val < Tf - T0: lo = m
        else: hi = m
    ct = cum(0.5 * (lo + hi)); print("rB", 0.5 * (lo + hi))
    return lambda t: T0 + float(np.interp(t, tt, ct))

def act2a_end():
    """the final nav state of act2a at its time (Earth a dot), to start act2b4 exactly there"""
    slon, slat = sun_lonlat('Earth'); tlat, tlon = -5.0, slon - 45.0
    dlon = ((tlon - CAM_LON + 180) % 360) - 180
    return nav('Earth', sph(tlat, CAM_LON + dlon, 4e9), Z)

def geom4():
    """everything that depends on planet positions, computed at the right sim times before recording"""
    G = {}
    G['T0'] = j2000('2026 DEC 05 03:00:00'); G['earth'] = act2a_end()
    G['Tf'] = j2000(T_GRS); Rf = wr('Jupiter'); G['Rf'] = Rf; G['axis'] = Rf.T @ np.array(Z, float)
    # ecliptic normal from Earth's motion
    e1 = wp('Earth') - wp('Sun'); j2000('2026 DEC 15 16:25:00'); e2 = wp('Earth') - wp('Sun'); n = unit(np.cross(e1, e2))
    G['n'] = n
    settime(G['Tf']); time.sleep(0.4)
    # Io end view at Tf + G + H: Io body frame, camera beyond Io on the sunlit side (sun ~lon 162 in Io frame)
    G['io_sunlon'] = sun_lonlat('Io')[0]
    return G

def act2b4():
    G = geom4(); S = SEG4; T = clock4(G['T0'], G['Tf']); Rf, n, ax = G['Rf'], G['n'], G['axis']
    lua("openspace.time.setPause(true)"); settime(G['T0']); time.sleep(1); surveys(0); trails(0)
    # overview: Sun-centred, 6.5e11 m out, 72 deg above the ecliptic; Jupiter's side of the system at the top of the view
    J0, S0 = wp('Jupiter'), wp('Sun'); hs = unit((J0 - S0) - ((J0 - S0) @ n) * n)
    def overn(s):   # slow drift: swing 10 deg around the vertical and ease in a little
        ang = math.radians(-5 + 10 * s); h2 = hs * math.cos(ang) + np.cross(n, hs) * math.sin(ang)
        el = math.radians(72); d = 6.5e11 * (1 - 0.08 * s)
        return d * (math.cos(el) * -h2 + math.sin(el) * n), h2
    dD = Rf.T @ np.array(sph(GRS_LAT, GRS_LON - 30, 1.0))
    def jr(lon, r): return Rf.T @ np.array(sph(GRS_LAT, lon, r))
    for nn in PLANET_TRAILS:
        lua(f"openspace.setPropertyValueSingle('Scene.{nn}.Renderable.Appearance.LineWidth', 5.0)")
        lua(f"openspace.setPropertyValueSingle('Scene.{nn}.Renderable.Appearance.EnableFade', false)")
    lua(f"openspace.navigation.setNavigationState({G['earth']})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(T); ck.start()
    # A: path from the Earth dot up and out to the overview (time paused); orbits fade in
    p0, u0 = overn(0)
    lua(f"openspace.pathnavigation.createPath({{TargetType='NavigationState', NavigationState={navR('Sun', p0, u0)}, Duration={S['A']}}})")
    t0 = time.time()
    while time.time() - t0 < S['A'] + 0.3:
        trails(ease((time.time() - t0 - 4) / 8)); time.sleep(0.25)
    trails(1)
    # B: hold over the solar system with a slow drift; sim time races (inner planets creep along their orbits)
    stream(S['B'], lambda s: navR('Sun', *overn(s)))
    # C: dive to Jupiter (camera path, time paused); orbits fade out on the way
    lua(f"openspace.pathnavigation.createPath({{TargetType='NavigationState', NavigationState={navR('Jupiter', dD * 80 * RJ, ax)}, Duration={S['C']}}})")
    t0 = time.time()
    while time.time() - t0 < S['C'] + 0.3:
        trails(1 - ease((time.time() - t0) / (0.4 * S['C']))); time.sleep(0.25)
    trails(0)
    # D/E/F: as rough 3 but in a fixed (non-rotating) frame, so Jupiter visibly spins underneath; the GRS arrives at the end
    stream(S['D'], lambda s: navR('Jupiter', jr(GRS_LON - 30, RJ * 80 * (6 / 80) ** ease(s)), ax))
    stream(S['E'], lambda s: navR('Jupiter', jr(GRS_LON - 30 + 22 * ease(s), RJ * 6 * (2.4 / 6) ** ease(s)), ax))
    stream(S['F'], lambda s: navR('Jupiter', jr(GRS_LON - 8 + 8 * ease(s), RJ * 2.4 * (1.3 / 2.4) ** ease(s)), ax))
    # G: one continuous move from the GRS back out to just behind Io (sunward side), always facing Jupiter.
    #    The radius grows early and the direction swings late, so the camera crosses Io's orbit well away from Io
    #    and Io then slides in from the edge of the dome to sit in front of Jupiter.
    def io_rel(): return wp('Io') - wp('Jupiter')
    def io_cam(r_io, a_deg):
        u = unit(io_rel()); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
        a = math.radians(a_deg); return io_rel() + r_io * RIO * (math.cos(a) * u + math.sin(a) * w)
    pg = jr(GRS_LON, 1.3 * RJ); rg = np.linalg.norm(pg)
    def gmove(s):
        tgt = io_cam(9, 12); rt = np.linalg.norm(tgt)
        r = rg * (rt / rg) ** ease(min(1, s / 0.6)); d = slerp(pg, tgt, ease(max(0, (s - 0.15) / 0.85)))
        return navR('Jupiter', d * r, ax)
    stream(S['G'], gmove)
    # H: drift in toward Io (9 -> 5 Io radii)
    #    (anchored on Io, still aimed at Jupiter: anchoring on far-away Jupiter breaks Io's globe rendering up close)
    def hio(s): return navR('Io', io_cam(9 * (5 / 9) ** ease(s), 12 - 3 * ease(s)) - io_rel(), ax, aim='Jupiter')
    stream(S['H'], hio)
    ck.stop()
    cam = io_cam(5, 9)
    print("act2b4 end time", c.lua("return openspace.time.UTC()")['1'])
    open('/home/echickle/opt/openspace/act2b4_end.txt', 'w').write(repr(float(c.lua("return openspace.time.currentTime()")['1'])) + "\n" + " ".join(repr(float(x)) for x in ax) + "\n")

def act2c4():
    """Io in front of Jupiter (exactly where act2b4 ends) -> Saturn"""
    L = open('/home/echickle/opt/openspace/act2b4_end.txt').read().split("\n")
    tend = float(L[0]); ax = np.array([float(x) for x in L[1].split()])
    lua("openspace.time.setPause(true)"); settime(tend); time.sleep(1); surveys(0)
    io = wp('Io') - wp('Jupiter'); u = unit(io); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
    a = math.radians(9); cam = io + 5 * RIO * (math.cos(a) * u + math.sin(a) * w)
    lua(f"openspace.navigation.setNavigationState({navR('Io', cam - io, ax, aim='Jupiter')})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    time.sleep(3)
    RS = 58232e3
    slon, slat = sun_lonlat('Saturn')
    clat = -25.0 if slat < 0 else 25.0
    def sat(s): return nav('Saturn', sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s)), Z)
    path(sat(0), 12)
    stream(15, sat)


# ======================= rough cut 6 (Dec 3 evening) =======================
# Emma: "include rotation of whatever object you zoom on"; "see the gas and structure and many stars".
# Sim time runs (eased) while we leave Earth and while we fly to Saturn; the camera is held in a frame frozen at
# the start time (ReferenceFrame Root), so the planet visibly turns underneath. Io is left as is (tidally locked).
def ramp_clock(T0, segs):
    """segs: list of (t_start, t_end, rate) in real s; rate eased in/out over 3 s at each end -> Clock T(t)"""
    tt = np.arange(0, max(b for a, b, r in segs) + 30, 0.01); rr = np.zeros_like(tt)
    for a, b, r in segs:
        rr += r * np.array([ease((x - a) / 3.0) * (1 - ease((x - (b - 3.0)) / 3.0)) if a <= x <= b else 0 for x in tt])
    ct = np.concatenate([[0], np.cumsum(0.5 * (rr[1:] + rr[:-1]) * 0.01)])
    return lambda t: T0 + float(np.interp(t, tt, ct))

def act2a6():
    """as act2a, but Earth turns (~1 rotation per 35 s) while we recede from it"""
    T0 = j2000('2026 DEC 05 03:00:00'); lua("openspace.time.setPause(true)"); time.sleep(1); surveys(0)
    Re = wr('Earth')                     # world -> Earth body frame at T0
    slon, slat = sun_lonlat('Earth')
    def s6(s):
        alt = 300 * (2.0e6 / 300) ** ease(s)
        pitch = math.pi * (1 - ease((s - 0.25) / 0.6))
        return nav('Earth', sph(CAM_LAT, CAM_LON, RE + alt), north, pitch)
    lua(f"openspace.navigation.setNavigationState({s6(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(ramp_clock(T0, [(40.5, 82.0, 2500.0)])); ck.start()
    stream(40, s6)
    tlat, tlon = -5.0, slon - 45.0
    dlon = ((tlon - CAM_LON + 180) % 360) - 180
    def W(x): return Re.T @ np.array(x, float)
    stream(30, lambda s: navR('Earth', W(sph(CAM_LAT + (tlat - CAM_LAT) * ease(s), CAM_LON + dlon * ease(s),
                                             (RE + 2.0e6) * (1.5e8 / (RE + 2.0e6)) ** ease(s))), W(Z)))
    stream(10, lambda s: navR('Earth', W(sph(tlat, CAM_LON + dlon, 1.5e8 * (4e9 / 1.5e8) ** ease(s))), W(Z)))
    ck.stop()

def act2c6():
    """as act2c4 (Io -> Saturn), but Saturn turns (~1 rotation per 30 s) during the approach"""
    L = open('/home/echickle/opt/openspace/act2b4_end.txt').read().split("\n")
    tend = float(L[0]); ax = np.array([float(x) for x in L[1].split()])
    lua("openspace.time.setPause(true)"); settime(tend); time.sleep(1); surveys(0)
    io = wp('Io') - wp('Jupiter'); u = unit(io); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
    a = math.radians(9); cam = io + 5 * RIO * (math.cos(a) * u + math.sin(a) * w)
    lua(f"openspace.navigation.setNavigationState({navR('Io', cam - io, ax, aim='Jupiter')})"); time.sleep(3)
    Rs = wr('Saturn'); RS = 58232e3
    slon, slat = sun_lonlat('Saturn'); clat = -25.0 if slat < 0 else 25.0
    def W(x): return Rs.T @ np.array(x, float)
    def sat(s): return navR('Saturn', W(sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s))), W(Z))
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(ramp_clock(tend, [(7.0, 34.0, 1300.0)])); ck.start()
    time.sleep(3)
    path(sat(0), 12)
    stream(15, sat)
    ck.stop()

def act2c7():
    """rough 6b: from Io (exactly where act2b4 ends) a quick tour of the four big moons, then Saturn as in act2c6.
    Io slides across Jupiter's face; Europa, Ganymede and Callisto each get ~8 s with the camera swinging 50 deg round
    them (sunlit side, Jupiter behind where the lighting allows). Sim time runs at 600x (Jupiter turns in the background),
    1300x for Saturn. Saturn path starts 48 s later than in act2c6 (51.3 s vs 3.3 s)."""
    L = open('/home/echickle/opt/openspace/act2b4_end.txt').read().split("\n")
    tend = float(L[0]); ax = unit([float(x) for x in L[1].split()])
    lua("openspace.time.setPause(true)"); settime(tend); time.sleep(1); surveys(0)
    def io_rel(): return wp('Io') - wp('Jupiter')
    def io_cam(r_io, a_deg):
        u = unit(io_rel()); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
        a = math.radians(a_deg); return io_rel() + r_io * RIO * (math.cos(a) * u + math.sin(a) * w)
    lua(f"openspace.navigation.setNavigationState({navR('Io', io_cam(5, 9) - io_rel(), ax, aim='Jupiter')})"); time.sleep(3)
    Rs = wr('Saturn'); RS = 58232e3
    slon, slat = sun_lonlat('Saturn'); clat = -25.0 if slat < 0 else 25.0
    def W(x): return Rs.T @ np.array(x, float)
    def sat(s): return navR('Saturn', W(sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s))), W(Z))
    def axrot(x, ang): return x * math.cos(ang) + np.cross(ax, x) * math.sin(ang) + ax * (ax @ x) * (1 - math.cos(ang))
    MOONS = [('Europa', 1560.8e3), ('Ganymede', 2634.1e3), ('Callisto', 2410.3e3)]
    def moon_base(m):
        out = unit(wp(m) - wp('Jupiter')); sdir = unit(wp('Sun') - wp(m))
        b = unit(out + 1.2 * sdir)                  # Jupiter behind the moon, but keep the moon well lit
        if b @ sdir < 0.45: b = unit(0.3 * out + sdir)
        return unit(b - (b @ ax) * ax * 0.7)        # stay near the equatorial plane (Up = Jupiter's axis)
    def mstate(m, rm, b, s): return navR(m, axrot(b, math.radians(-25 + 50 * ease(s))) * rm * (3.4 * (2.9 / 3.4) ** ease(s)), ax)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(ramp_clock(tend, [(0.0, 52.0, 600.0), (49.0, 80.0, 1300.0)])); ck.start()
    # Io: slides across Jupiter's face (the camera swings round it), drifting a little closer
    stream(9, lambda s: navR('Io', io_cam(5 * (4.2 / 5) ** ease(s), 9 - 44 * ease(s)) - io_rel(), ax, aim='Jupiter'))
    for m, rm in MOONS:
        b = moon_base(m)
        path(mstate(m, rm, b, 0), 6)
        stream(8, lambda s, m=m, rm=rm, b=b: mstate(m, rm, b, s))
    path(sat(0), 12)
    stream(15, sat)
    ck.stop()

def gal(l, b, d_kpc):
    """galactic (l, b, distance from the Sun) -> Milky Way node frame in metres (Sun at (-8 kpc, 0, 0), as in act3b)"""
    la, lo = math.radians(b), math.radians(l)
    return np.array([-8 * KPC, 0, 0]) + d_kpc * KPC * np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
M31 = gal(121.17, -21.57, 765.0); M33 = gal(133.61, -31.33, 840.0); VIRGO = gal(283.78, 74.49, 16500.0)   # M87 for the cluster centre
def mw_world():
    """MW node frame -> world: x_world = o + Rt @ x"""
    R = wr('MilkyWayVolume'); R = R / np.linalg.norm(R, axis=1, keepdims=True); return wp('MilkyWayVolume'), R.T
GAL_LOOK = ["openspace.setPropertyValueSingle('Scene.TullyGalaxies.Renderable.Labels.Enabled', false)"]
def act3t():
    """rough 6b: fly through the galaxies. From where act3b6 is cut (22 kpc above the Milky Way, looking down at it):
    turn to Andromeda and fly to it (M33 nearby), swing past it, turn to the Virgo Cluster and fly 16 Mpc into it with
    the Tully galaxy images streaming past, slowing and turning at the end. The camera is anchored on the Milky Way node
    and aimed at a helper node (FlyAim) that only exists while recording."""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    for l in GAL_LOOK: lua(l)
    o, Rt = mw_world()
    def W(x): return o + Rt @ np.asarray(x, float)
    lua("openspace.addSceneGraphNode({Identifier='FlyAim', Parent='Root', Transform={Translation={Type='StaticTranslation', Position=%s}}})" % v(W([0, 0, 0])))
    time.sleep(2)
    P0 = np.array([-4 * KPC, 0.0, 22 * KPC]); UP = [1, 0, 0]
    dA = np.linalg.norm(P0 - M31); nA = unit(P0 - M31)
    ax2 = unit(np.cross(nA, unit(VIRGO - M31)))                 # swing round Andromeda towards the Virgo side
    def rot(x, a, k):
        return x * math.cos(a) + np.cross(k, x) * math.sin(a) + k * (k @ x) * (1 - math.cos(a))
    TA, TB, TC = 14.0, 12.0, 24.0                               # to Andromeda, past it, to Virgo (turns kept under ~8 deg/s)
    def R(t, a, b):
        if t <= a: return 0.0
        if t >= b: return 0.5 * (b - a) + (t - b)
        x = (t - a) / (b - a); return (b - a) * (x ** 3 - x ** 4 / 2)
    def cam(t):
        if t <= TA:
            return M31 + nA * dA * (110 / (dA / KPC)) ** ease(t / TA)
        if t <= TA + TB:
            s = (t - TA) / TB
            return M31 + rot(nA, math.radians(70) * ease(s), ax2) * 110 * KPC * (55 / 110) ** ease(s)
        q = M31 + rot(nA, math.radians(70), ax2) * 55 * KPC
        s = (t - TA - TB) / TC; dV = np.linalg.norm(q - VIRGO); n = unit(q - VIRGO)
        k = unit(np.cross(n, UP))
        a0, a1 = TA + TB + 10, TA + TB + TC   # swing 25 deg round the cluster centre over the last 14 s
        return VIRGO + rot(n, math.radians(25) * R(t, a0, a1) / R(a1, a0, a1), k) * dV * (1200 / (dV / KPC)) ** ease(s)
    def aim(t, c):
        dM, dA_, dV = unit(-c), unit(M31 - c), unit(VIRGO - c)
        if t <= TA: return c + slerp(dM, dA_, ease(t / TA)) * 100 * KPC                  # ~73 deg over 14 s
        return c + slerp(dA_, dV, ease((t - TA - 1) / (TB + 5))) * 100 * KPC             # Andromeda -> Virgo over 17 s
    def alpha(t):     # images in quickly; the other surveys (as in act3b6 at ~9 Mpc) come up in the last 8 s
        return min(1, t / 3.0), ease((t - (TA + TB + TC - 8)) / 7)
    T = TA + TB + TC
    lua(f"openspace.navigation.setNavigationState({nav('MilkyWayVolume', P0, UP, aim='FlyAim')})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    t0 = time.time(); last = -1
    while True:
        t = min(T, time.time() - t0); c = cam(t)
        lua("openspace.setPropertyValueSingle('Scene.FlyAim.Translation.Position', %s)" % v(W(aim(t, c))))
        lua(f"openspace.navigation.setNavigationState({nav('MilkyWayVolume', c, UP, aim='FlyAim')})")
        if time.time() - last > 0.25 or t >= T:
            ai, ao = alpha(t); last = time.time()
            for n in SURVEYS:
                a = ai if n in ('TullyGalaxiesImages', 'TullyGalaxies') else ao
                if n == 'TullyGalaxies': a = 0.35 * ai + 0.65 * ao
                lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', {'true' if a > 0.002 else 'false'})")
                lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Opacity', {a:.4f})")
        if t >= T: break
        time.sleep(1 / HZ)

# ---------- rough 6b: smooth glides instead of pathnavigation.createPath (Emma: "careful of fast swinging") ----------
# createPath turns the camera to its target in the first ~1-3 s (up to 130 deg/s). glide() moves the camera on a
# log-distance arc towards the destination while the view direction turns smoothly over the whole move.
def fly_aim_node():
    lua("openspace.addSceneGraphNode({Identifier='FlyAim', Parent='Root', Transform={Translation={Type='StaticTranslation', Position={0,0,0}}}})")
    time.sleep(1)
def world_of(anchor, pos, up, frame='anchor'):
    """nav-state position/up (anchor frame, or Root) -> world position / up"""
    if frame == 'Root': return wp(anchor) + np.asarray(pos, float), unit(up)
    R = wr(anchor); R = R / np.linalg.norm(R, axis=1, keepdims=True)
    return wp(anchor) + R.T @ np.asarray(pos, float), unit(R.T @ np.asarray(up, float))
def glide(T, P0, aim0, up0, dest, end, side=None, turn=(0.0, 1.0)):
    """T s from world pose (P0, looking at world point aim0, up0) to end() -> (world pos, world aim point, up), all live,
    around the node `dest`. The camera's distance to dest changes log-linearly (eased), its direction from dest slerps,
    and the view direction / up slerp over the `turn` fraction of the move."""
    t0 = time.time(); d_a0 = unit(np.asarray(aim0) - P0)
    while True:
        s = min(1.0, (time.time() - t0) / T); e = ease(s); ew = ease((s - turn[0]) / (turn[1] - turn[0]))
        C = wp(dest); P1, A1, U1 = end()
        r0, r1 = np.linalg.norm(P0 - C), np.linalg.norm(P1 - C)
        P = C + slerp(P0 - C, P1 - C, e) * r0 * (r1 / r0) ** e
        dirn = slerp(d_a0, unit(A1 - P1), ew); up = slerp(up0, U1, ew)
        lua("openspace.setPropertyValueSingle('Scene.FlyAim.Translation.Position', %s)" % v(P + dirn * max(1e9, 0.5 * np.linalg.norm(P - C))))
        lua(f"openspace.navigation.setNavigationState({navR('Sun', P - wp('Sun'), up, aim='FlyAim')})")
        if side: side(s)
        if s >= 1: break
        time.sleep(1 / HZ)

def act2a7():
    """as act2a6, but the turn from looking up to looking down is spread over 32 s (was 24 s), and the swing round to the
    sunlit side runs over the whole 40 s recession (was 30 s): peak view turn < ~8.5 deg/s"""
    T0 = j2000('2026 DEC 05 03:00:00'); lua("openspace.time.setPause(true)"); time.sleep(1); surveys(0)
    Re = wr('Earth')
    slon, slat = sun_lonlat('Earth')
    def s6(s):
        alt = 300 * (2.0e6 / 300) ** ease(s)
        pitch = math.pi * (1 - ease((s - 0.15) / 0.8))
        return nav('Earth', sph(CAM_LAT, CAM_LON, RE + alt), north, pitch)
    lua(f"openspace.navigation.setNavigationState({s6(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(ramp_clock(T0, [(40.5, 82.0, 2500.0)])); ck.start()
    stream(40, s6)
    tlat, tlon = -5.0, slon - 45.0
    dlon = ((tlon - CAM_LON + 180) % 360) - 180
    def W(x): return Re.T @ np.array(x, float)
    def s78(s):
        t = 40 * s; e = ease(s)
        r = (RE + 2.0e6) * (1.5e8 / (RE + 2.0e6)) ** ease(t / 30) if t <= 30 else 1.5e8 * (4e9 / 1.5e8) ** ease((t - 30) / 10)
        return navR('Earth', W(sph(CAM_LAT + (tlat - CAM_LAT) * e, CAM_LON + dlon * e, r)), W(Z))
    stream(40, s78)
    ck.stop()

def act2b7():
    """as act2b4, with the two createPath moves (Earth -> solar-system overview, overview -> Jupiter) replaced by glides"""
    G = geom4(); S = SEG4; T = clock4(G['T0'], G['Tf']); Rf, n, ax = G['Rf'], G['n'], G['axis']
    lua("openspace.time.setPause(true)"); settime(G['T0']); time.sleep(1); surveys(0); trails(0)
    J0, S0 = wp('Jupiter'), wp('Sun'); hs = unit((J0 - S0) - ((J0 - S0) @ n) * n)
    def overn(s):
        ang = math.radians(-5 + 10 * s); h2 = hs * math.cos(ang) + np.cross(n, hs) * math.sin(ang)
        el = math.radians(72); d = 6.5e11 * (1 - 0.08 * s)
        return d * (math.cos(el) * -h2 + math.sin(el) * n), h2
    dD = Rf.T @ np.array(sph(GRS_LAT, GRS_LON - 30, 1.0))
    def jr(lon, r): return Rf.T @ np.array(sph(GRS_LAT, lon, r))
    for nn in PLANET_TRAILS:
        lua(f"openspace.setPropertyValueSingle('Scene.{nn}.Renderable.Appearance.LineWidth', 5.0)")
        lua(f"openspace.setPropertyValueSingle('Scene.{nn}.Renderable.Appearance.EnableFade', false)")
    fly_aim_node()
    lua(f"openspace.navigation.setNavigationState({G['earth']})"); time.sleep(3)
    slon, slat = sun_lonlat('Earth'); tlat, tlon = -5.0, slon - 45.0; dlon = ((tlon - CAM_LON + 180) % 360) - 180
    PE, UE = world_of('Earth', sph(tlat, CAM_LON + dlon, 4e9), Z)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(T); ck.start()
    # A: glide from the Earth dot up and out to the overview (time paused); orbits fade in
    p0, u0 = overn(0)
    glide(S['A'] + 0.3, PE, wp('Earth'), UE, 'Sun', lambda: (wp('Sun') + p0, wp('Sun'), unit(u0)),
          side=lambda s: trails(ease((s * (S['A'] + 0.3) - 4) / 8)))
    trails(1)
    stream(S['B'], lambda s: navR('Sun', *overn(s)))
    # C: glide down to Jupiter at 80 R_J (time paused); orbits fade out on the way
    p1, u1 = overn(1)
    glide(S['C'] + 0.3, wp('Sun') + p1, wp('Sun'), unit(u1), 'Jupiter', lambda: (wp('Jupiter') + dD * 80 * RJ, wp('Jupiter'), unit(ax)),
          side=lambda s: trails(1 - ease(s / 0.4)))
    trails(0)
    stream(S['D'], lambda s: navR('Jupiter', jr(GRS_LON - 30, RJ * 80 * (6 / 80) ** ease(s)), ax))
    stream(S['E'], lambda s: navR('Jupiter', jr(GRS_LON - 30 + 22 * ease(s), RJ * 6 * (2.4 / 6) ** ease(s)), ax))
    stream(S['F'], lambda s: navR('Jupiter', jr(GRS_LON - 8 + 8 * ease(s), RJ * 2.4 * (1.3 / 2.4) ** ease(s)), ax))
    def io_rel(): return wp('Io') - wp('Jupiter')
    def io_cam(r_io, a_deg):
        u = unit(io_rel()); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
        a = math.radians(a_deg); return io_rel() + r_io * RIO * (math.cos(a) * u + math.sin(a) * w)
    pg = jr(GRS_LON, 1.3 * RJ); rg = np.linalg.norm(pg)
    def gmove(s):
        tgt = io_cam(9, 12); rt = np.linalg.norm(tgt)
        r = rg * (rt / rg) ** ease(min(1, s / 0.6)); d = slerp(pg, tgt, ease(max(0, (s - 0.15) / 0.85)))
        return navR('Jupiter', d * r, ax)
    stream(S['G'], gmove)
    def hio(s): return navR('Io', io_cam(9 * (5 / 9) ** ease(s), 12 - 3 * ease(s)) - io_rel(), ax, aim='Jupiter')
    stream(S['H'], hio)
    ck.stop()
    open('/home/echickle/opt/openspace/act2b7_end.txt', 'w').write(repr(float(c.lua("return openspace.time.currentTime()")['1'])) + "\n" + " ".join(repr(float(x)) for x in ax) + "\n")

def act2c8():
    """as act2c6 (Io -> Saturn, Saturn turning), but the 12 s createPath is a glide: the view turns from Jupiter to
    Saturn over the whole 13.3 s instead of whipping round in ~1.3 s. Same length and Saturn timing as act2c6."""
    L = open('/home/echickle/opt/openspace/act2b7_end.txt').read().split("\n")
    tend = float(L[0]); ax = unit([float(x) for x in L[1].split()])
    lua("openspace.time.setPause(true)"); settime(tend); time.sleep(1); surveys(0)
    fly_aim_node()
    io = wp('Io') - wp('Jupiter'); u = unit(io); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
    a = math.radians(9); cam = io + 5 * RIO * (math.cos(a) * u + math.sin(a) * w)
    lua(f"openspace.navigation.setNavigationState({navR('Io', cam - io, ax, aim='Jupiter')})"); time.sleep(3)
    P0 = wp('Jupiter') + cam
    Rs = wr('Saturn'); Rs = Rs / np.linalg.norm(Rs, axis=1, keepdims=True); RS = 58232e3
    slon, slat = sun_lonlat('Saturn'); clat = -25.0 if slat < 0 else 25.0
    def W(x): return Rs.T @ np.array(x, float)
    def satp(s): return W(sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s)))
    def sat(s): return navR('Saturn', satp(s), W(Z))
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(ramp_clock(tend, [(7.0, 34.0, 1300.0)])); ck.start()
    time.sleep(2)
    glide(13.3, P0, wp('Jupiter'), ax, 'Saturn', lambda: (wp('Saturn') + satp(0), wp('Saturn'), unit(W(Z))))
    stream(15, sat)
    ck.stop()

def act3a8():
    """as act3a7, but the 22 s createPath from the Sun to Orion is a glide, and the orbit ends at 1.1 pc (was 1.0)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    lua(f"openspace.setPropertyValueSingle('Scene.OrionNebulaModel.Renderable.AmbientIntensity', {NEB['amb']})")
    lua(f"openspace.setPropertyValueSingle('Scene.OrionNebulaModel.Renderable.LightSources.Camera.Intensity', {NEB['cam']})")
    fly_aim_node()
    d0 = [0.35, -0.6, 0.72]
    def sun(s): r = 1.5e12 * (3e16 / 1.5e12) ** ease(s); return nav('Sun', [x * r for x in d0], Z)
    lua(f"openspace.navigation.setNavigationState({sun(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(35, sun)
    for n in ['OrionNebulaProplydsModel', 'OrionNebulaShocksModel']:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)")
    o = wp('OrionNebulaModel'); su = wp('Sun'); u = (su - o) / np.linalg.norm(su - o)
    def zrot(x, ang): ca, sa = math.cos(ang), math.sin(ang); return np.array([x[0] * ca - x[1] * sa, x[0] * sa + x[1] * ca, x[2]])
    def R(t, a, b):
        if t <= a: return 0.0
        if t >= b: return 0.5 * (b - a) + (t - b)
        x = (t - a) / (b - a); return (b - a) * (x ** 3 - x ** 4 / 2)
    W_ = math.radians(90) / R(44, 16, 30)
    def dist(t):
        if t <= 26: return 40 * (1.25 / 40) ** ease(t / 26)
        return 1.25 * (1.1 / 1.25) ** (R(t, 26, 32) / R(44, 26, 32))
    def pos(t): return zrot(u, W_ * R(t, 16, 30)) * dist(t) * PC
    def ori(t): return "{Anchor='OrionNebulaModel', ReferenceFrame='Root', Position=%s, Up={0,0,1}}" % v(pos(t))
    PS, US = world_of('Sun', [x * 3e16 for x in d0], Z)
    glide(22.3, PS, wp('Sun'), US, 'OrionNebulaModel', lambda: (wp('OrionNebulaModel') + pos(0), wp('OrionNebulaModel'), np.array([0.0, 0.0, 1.0])))
    TT = 46.0
    stream(TT, lambda s: ori(s * TT))

def act2c9():
    """rough 6b moon tour with smooth glides (replaces act2c7, whose createPaths whipped round at up to 200 deg/s).
    Io slides across Jupiter (30 deg swing), then glides to Europa, Ganymede and Callisto (8 s each, 36 deg swing round
    each) and on to Saturn. Each glide lasts long enough that the view turns at <= ~8.5 deg/s at its peak.
    Writes the Saturn-glide start time (part time, s) to act2c9_times.txt for the captions and the Saturn sound cue."""
    L = open('/home/echickle/opt/openspace/act2b7_end.txt').read().split("\n")
    tend = float(L[0]); ax = unit([float(x) for x in L[1].split()])
    lua("openspace.time.setPause(true)"); settime(tend); time.sleep(1); surveys(0)
    fly_aim_node()
    def io_rel(): return wp('Io') - wp('Jupiter')
    def io_cam(r_io, a_deg):
        u = unit(io_rel()); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
        a = math.radians(a_deg); return io_rel() + r_io * RIO * (math.cos(a) * u + math.sin(a) * w)
    lua(f"openspace.navigation.setNavigationState({navR('Io', io_cam(5, 9) - io_rel(), ax, aim='Jupiter')})"); time.sleep(3)
    Rs = wr('Saturn'); Rs = Rs / np.linalg.norm(Rs, axis=1, keepdims=True); RS = 58232e3
    slon, slat = sun_lonlat('Saturn'); clat = -25.0 if slat < 0 else 25.0
    def W(x): return Rs.T @ np.array(x, float)
    def satp(s): return W(sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s)))
    def sat(s): return navR('Saturn', satp(s), W(Z))
    def axrot(x, ang): return x * math.cos(ang) + np.cross(ax, x) * math.sin(ang) + ax * (ax @ x) * (1 - math.cos(ang))
    MOONS = [('Europa', 1560.8e3), ('Ganymede', 2634.1e3), ('Callisto', 2410.3e3)]
    def moon_base(m):
        out = unit(wp(m) - wp('Jupiter')); sdir = unit(wp('Sun') - wp(m))
        b = unit(out + 1.2 * sdir)
        if b @ sdir < 0.45: b = unit(0.3 * out + sdir)
        return unit(b - (b @ ax) * ax * 0.7)
    def moff(rm, b, s): return axrot(b, math.radians(-18 + 36 * ease(s))) * rm * (3.4 * (2.9 / 3.4) ** ease(s))
    def tglide(P0, A0, P1, A1, lo, hi):
        th = math.degrees(math.acos(np.clip(unit(A0 - P0) @ unit(A1 - P1), -1, 1)))
        return float(np.clip(1.5 * th / 8.5, lo, hi))
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    tr0 = time.time(); vis = []
    ck = Clock(ramp_clock(tend, [(0.0, 200.0, 600.0)])); ck.start()
    stream(9, lambda s: navR('Io', io_cam(5 * (4.2 / 5) ** ease(s), 9 - 30 * ease(s)) - io_rel(), ax, aim='Jupiter'))
    P, A, U = wp('Io') + io_cam(4.2, -21) - io_rel(), wp('Jupiter'), ax
    for m, rm in MOONS:
        b = moon_base(m)
        P1 = wp(m) + moff(rm, b, 0)
        T = tglide(P, A, P1, wp(m), 8.0, 16.0); print(m, "glide", round(T, 1), "s")
        glide(T, P, A, U, m, lambda m=m, rm=rm, b=b: (wp(m) + moff(rm, b, 0), wp(m), ax))
        vis.append(time.time() - tr0 + 0.3)
        stream(8, lambda s, m=m, rm=rm, b=b: navR(m, moff(rm, b, s), ax))
        P, A, U = wp(m) + moff(rm, b, 1), wp(m), ax
    ck.stop()
    ts = time.time() - tr0
    ck = Clock(ramp_clock(float(c.lua("return openspace.time.currentTime()")['1']), [(0.0, 40.0, 1300.0)])); ck.start()
    T = tglide(P, A, wp('Saturn') + satp(0), wp('Saturn'), 12.0, 18.0); print("Saturn glide", round(T, 1), "s at", round(ts, 1))
    glide(T, P, A, U, 'Saturn', lambda: (wp('Saturn') + satp(0), wp('Saturn'), unit(W(Z))))
    stream(15, sat)
    ck.stop()
    open('/home/echickle/opt/openspace/act2c9_times.txt', 'w').write(f"{ts:.2f}\n" + " ".join(f"{x:.2f}" for x in vis) + "\n")

NEB = dict(amb=0.35, cam=0.9)
def act3a6():
    """as act3a, but the glide ends closer (1.25 pc) and we then orbit 35 deg around the nebula for parallax"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    lua(f"openspace.setPropertyValueSingle('Scene.OrionNebulaModel.Renderable.AmbientIntensity', {NEB['amb']})")
    lua(f"openspace.setPropertyValueSingle('Scene.OrionNebulaModel.Renderable.LightSources.Camera.Intensity', {NEB['cam']})")
    d0 = [0.35, -0.6, 0.72]
    def sun(s): r = 1.5e12 * (3e16 / 1.5e12) ** ease(s); return nav('Sun', [x * r for x in d0], Z)
    lua(f"openspace.navigation.setNavigationState({sun(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(35, sun)
    for n in ['OrionNebulaProplydsModel', 'OrionNebulaShocksModel']:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)")
    o = wp('OrionNebulaModel'); su = wp('Sun'); u = (su - o) / np.linalg.norm(su - o)
    ax = unit(np.cross(u, [0, 0, 1]))
    def rot(x, ang):    # rotate x around ax
        return x * math.cos(ang) + np.cross(ax, x) * math.sin(ang) + ax * (ax @ x) * (1 - math.cos(ang))
    def ori_v(d, ang=0.0): return "{Anchor='OrionNebulaModel', ReferenceFrame='Root', Position=%s, Up={0,0,1}}" % v(rot(u, ang) * d * PC)   # Root: the model node's own frame is scaled
    path(ori_v(40), 22)
    stream(26, lambda s: ori_v(40 * (1.25 / 40) ** ease(s)))
    stream(18, lambda s: ori_v(1.25 * (1.1 / 1.25) ** ease(s), math.radians(35) * ease(s)))

def act3a7():
    """rough 6b: as act3a6, but the orbit starts during the glide and keeps going: ~90 deg round the nebula
    (about celestial north, so Up stays valid), easing in from 1.25 to 1.0 pc, still moving at the end"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    lua(f"openspace.setPropertyValueSingle('Scene.OrionNebulaModel.Renderable.AmbientIntensity', {NEB['amb']})")
    lua(f"openspace.setPropertyValueSingle('Scene.OrionNebulaModel.Renderable.LightSources.Camera.Intensity', {NEB['cam']})")
    d0 = [0.35, -0.6, 0.72]
    def sun(s): r = 1.5e12 * (3e16 / 1.5e12) ** ease(s); return nav('Sun', [x * r for x in d0], Z)
    lua(f"openspace.navigation.setNavigationState({sun(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(35, sun)
    for n in ['OrionNebulaProplydsModel', 'OrionNebulaShocksModel']:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)")
    o = wp('OrionNebulaModel'); su = wp('Sun'); u = (su - o) / np.linalg.norm(su - o)
    def zrot(x, ang): ca, sa = math.cos(ang), math.sin(ang); return np.array([x[0] * ca - x[1] * sa, x[0] * sa + x[1] * ca, x[2]])
    def R(t, a, b):     # integral of smoothstep((t-a)/(b-a)) dt: a speed that ramps up smoothly, then stays constant
        if t <= a: return 0.0
        if t >= b: return 0.5 * (b - a) + (t - b)
        x = (t - a) / (b - a); return (b - a) * (x ** 3 - x ** 4 / 2)
    W = math.radians(90) / R(44, 16, 30)            # 90 deg reached at the (trimmed) end of the part
    def dist(t):
        if t <= 26: return 40 * (1.25 / 40) ** ease(t / 26)
        return 1.25 * (1.0 / 1.25) ** (R(t, 26, 32) / R(44, 26, 32))
    def ori(t): return "{Anchor='OrionNebulaModel', ReferenceFrame='Root', Position=%s, Up={0,0,1}}" % v(zrot(u, W * R(t, 16, 30)) * dist(t) * PC)
    path(ori(0), 22)
    TT = 46.0                                       # 2 s longer than act3a6; compose trims to act3a6's frame count
    stream(TT, lambda s: ori(s * TT))

def act3b6():
    """as act3b, slower through the cosmic web (out 52 s, edge 32 s)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    def mw(s):
        e = ease(s)
        x = -8 * KPC * (1 - e) - 4 * KPC * e; z = 0.4 * KPC * (1 - e) + 22 * KPC * e
        return nav('MilkyWayVolume', [x, 0.0, z], [1, 0, 0])
    lua(f"openspace.navigation.setNavigationState({mw(0)})"); time.sleep(4)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(40, mw)
    dirn = [-4 * KPC, 0.0, 22 * KPC]; r0 = math.sqrt(sum(x * x for x in dirn)); u = [x / r0 for x in dirn]
    def out(s): r = r0 * (4e2 * MPC / r0) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    def fade(s):
        r = r0 * (4e2 * MPC / r0) ** ease(s)
        surveys(float(np.clip((math.log10(r) - math.log10(0.6 * MPC)) / (math.log10(6 * MPC) - math.log10(0.6 * MPC)), 0, 1)))
    stream2(52, out, fade)
    def edge(s): r = 4e2 * MPC * (3e3 / 4e2) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    stream(32, edge)
    def back(s): r = 3e3 * MPC * (10 * KPC / (3e3 * MPC)) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    def unfade(s):
        r = 3e3 * MPC * (10 * KPC / (3e3 * MPC)) ** ease(s)
        surveys(float(np.clip((math.log10(r) - math.log10(0.6 * MPC)) / (math.log10(6 * MPC) - math.log10(0.6 * MPC)), 0, 1)))
    stream2(18, back, unfade)
    surveys(0)
    home = nav('Earth', sph(CAM_LAT, CAM_LON, RE + 2.0e6), north)
    path(home, 18)
    stream(10, lambda s: nav('Earth', sph(CAM_LAT, CAM_LON, RE + 2.0e6 * (1 - 0.3 * ease(s))), north))

if __name__ == "__main__":
    act, rec = sys.argv[1], sys.argv[2]
    {"act2a": act2a, "act2b": act2b, "act2c": act2c, "act3a": act3a, "act3b": act3b, "act2b4": act2b4, "act2c4": act2c4,
     "act2a6": act2a6, "act2c6": act2c6, "act3a6": act3a6, "act3a7": act3a7, "act2c7": act2c7, "act3t": act3t, "act2a7": act2a7, "act2b7": act2b7, "act2c8": act2c8, "act3a8": act3a8, "act2c9": act2c9, "act3b6": act3b6}[act]()
    time.sleep(0.5)
    lua(f"openspace.sessionRecording.stopRecording('{rec}', 'Ascii', true)")
    time.sleep(1)
    print("recorded", rec)
