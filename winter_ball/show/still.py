"""still.py rec_play60.osrectxt T out.png [lua-tweaks-file]: play the recording up to T s (real time, no frames),
apply optional tweak scripts, take one screenshot -> out.png. For quick look tests of property tweaks."""
import sys, time, glob, os, shutil
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe")
from osctl import OS
rec, T, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
tw = open(sys.argv[4]).read().splitlines() if len(sys.argv) > 4 else []
c = OS(); shotroot = os.path.dirname(c.lua("return openspace.absPath('${SCREENSHOTS}')")['1'])
L = open(rec).read().splitlines(); tmp = out + ".osrectxt"
open(tmp, "w").write("\n".join([L[0]] + [l for l in L[1:] if float(l.split()[1]) <= T]) + "\n")
c.lua(f"openspace.sessionRecording.startPlayback('{tmp}', false, true)", ret=False); time.sleep(2)
while c.lua("return openspace.sessionRecording.isPlayingBack()")['1']: time.sleep(0.5)
for s in tw:
    if s.strip(): c.lua(s, ret=False)
time.sleep(6)
before = set(glob.glob(shotroot + "/*/*.png")); c.lua("openspace.takeScreenshot()")
for _ in range(300):
    new = set(glob.glob(shotroot + "/*/*.png")) - before
    if new:
        f = new.pop(); time.sleep(1); shutil.move(f, out); break
    time.sleep(0.05)
os.remove(tmp); print(out)
