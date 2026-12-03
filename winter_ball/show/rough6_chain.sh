#!/bin/bash
# rough cut 6 (Dec 3 evening): re-record the changed OpenSpace acts (Earth/Saturn spin, closer Orion orbit, slower
# cosmic web), then play every OpenSpace part back natively at 60 fps with the look tweaks -> frames60r6/<part>
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec; F=~/opt/openspace/frames60r6; ORION=scene/milkyway/objects/orionnebula/orionnebula
addasset() { python3 -I -c "
import sys,time; sys.path.insert(0,'/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe')
from osctl import OS; c=OS(); c.lua(\"openspace.asset.add('$ORION')\", ret=False); time.sleep(20)"; }
if [ -z "$SKIPREC" ]; then
for a in ${R6ACTS:-act2a6 act2c6 act3a6 act3b6}; do
  for try in 1 2 3; do
    ~/opt/openspace/os_up.sh > /dev/null 2>&1; [ $a = act3a6 ] && addasset
    timeout 900 python3 -I perform.py $a $R/${a}_rough6.osrectxt && [ -s $R/${a}_rough6.osrectxt ] && break
    echo "$a record try $try failed"
  done
  grep -v "pathnavigation.createPath" $R/${a}_rough6.osrectxt > $R/${a}_rough6_play.osrectxt
  python3 -I smooth60.py $R/${a}_rough6_play.osrectxt $R/${a}_rough6_play60.osrectxt 60
  echo "$a recorded $(date +%H:%M)"
done
fi
for pr in ${R6PARTS:-act2a6:act2a6_rough6 act2b4:act2b4_rough4 act2c6:act2c6_rough6 act3a6:act3a6_rough6 act3b6:act3b6_rough6}; do
  p=${pr%%:*}; r=${pr##*:}
  dur=$(grep '^camera' $R/${r}_play.osrectxt | tail -1 | awk '{print int($2*60)}'); want=$(( dur - 6 ))
  for try in 1 2 3 4; do
    rm -rf $F/$p; ~/opt/openspace/os_up.sh > /dev/null 2>&1
    export TWEAKS=$PWD/r6_tweaks.lua WARM_S=0.3; [ $p = act3a6 ] && export ASSETS=$ORION || export ASSETS=
    timeout 5400 python3 -I playback60.py $R/${r}_play60.osrectxt $F/$p 60 | tail -1
    n=$(ls $F/$p 2>/dev/null | wc -l); echo "$p try $try: $n frames (want >= $want) $(date +%H:%M)"
    [ $n -ge $want ] && break
  done
done
kill $(pgrep -x OpenSpace) 2>/dev/null
echo CHAINDONE
