"""Act 0 (rough cut 6): winter-sky constellation tour, Stellarium stills composited in compose_show.py.
Same Cambridge sky, Dec 5 2026 05:00 UTC (midnight EST). Layers (one still each):
  base   : dark sky (Bortle 2), no figures
  allart : every visible constellation's illustration + lines + names (tour backdrop)
  h_<k>  : one highlighted figure (or pair), isolated: brighter art, lines, larger name
Lines 3 px wide (low effective dome resolution)."""
import os
from gen_act1 import COMMON
OUT = "/home/echickle/opt/stellarium/scratch/act0"
HL = {"orion": ["Orion"], "taurus": ["Taurus"], "gemini": ["Gemini"], "cma": ["Canis Major"],
      "auriga": ["Auriga"], "perscas": ["Perseus", "Cassiopeia"], "dipper": ["Ursa Major", "Ursa Minor"]}
SKY = 'core.setDate("2026-12-05T05:00:00", "utc"); core.setBortleScaleIndex(2); SolarSystem.setLabelsAmount(0); SolarSystem.setFlagLabels(false);'
LOOK = "ConstellationMgr.setConstellationLineThickness(3); ConstellationMgr.setFontSize(46);"
def ssc(name, setup):
    return f"""try {{
{COMMON}
{SKY}
{LOOK}
{setup}
core.wait(4);
core.screenshot("{name}", false, "{OUT}/", true, "png");
core.wait(1); core.output("DONE");
}} catch (e) {{ core.output("ERR " + e); }}
core.quitStellarium();
"""
L = {"base": "",
     "allart": "ConstellationMgr.setFlagIsolateSelected(false); ConstellationMgr.setFlagArt(true); ConstellationMgr.setArtIntensity(0.42); "
               "ConstellationMgr.setFlagLines(true); ConstellationMgr.setFlagLabels(true);"}
for k, cons in HL.items():
    sel = " ".join(f'ConstellationMgr.selectConstellation("{c}");' for c in cons)
    L["h_" + k] = ("ConstellationMgr.setFlagIsolateSelected(true); " + sel +
                   " ConstellationMgr.setFlagArt(true); ConstellationMgr.setArtIntensity(0.75);"
                   " ConstellationMgr.setFlagLines(true); ConstellationMgr.setFlagLabels(true); ConstellationMgr.setFontSize(58);")
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n, s in L.items():
        open(f"/home/echickle/opt/stellarium/scripts/act0_{n}.ssc", "w").write(ssc(n, s)); print(n)
