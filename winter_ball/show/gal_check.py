"""gal_check.py: sanity-check that the Milky Way node frame is galactic (Sun at -8 kpc on x): prints the angle between
the world direction Sun->Orion Nebula and the one computed from its galactic l, b (should be ~0-2 deg)."""
import sys, math
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/winter_ball/show")
sys.argv = ["perform.py"]
import numpy as np
import perform as P
import time
P.lua("openspace.asset.add('scene/milkyway/objects/orionnebula/orionnebula')"); time.sleep(20)
o, Rt = P.mw_world()
sun_w = P.wp('Sun'); print("Sun world vs MW(-8 kpc,0,0) [kpc]:", (sun_w - (o + Rt @ np.array([-8 * P.KPC, 0, 0]))) / P.KPC)
neb = P.wp('OrionNebulaModel') if True else None
d_w = P.unit(neb - sun_w); d_g = P.unit(Rt @ (P.gal(209.01, -19.38, 0.412) - np.array([-8 * P.KPC, 0, 0])))
print("Orion Nebula direction mismatch [deg]:", math.degrees(math.acos(np.clip(d_w @ d_g, -1, 1))))
