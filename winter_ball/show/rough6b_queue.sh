#!/bin/bash
# rough cut 6b OpenSpace queue (one OpenSpace at a time): record + 60 fps playback of each re-done part, and its
# camera turn rate (angspeed2.py). Parts: smooth-glide fixes (act2b7, act2c8, act2a7, act3a8) and the galaxy fly-through (act3t).
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec; F=~/opt/openspace/frames60r6; ORION=scene/milkyway/objects/orionnebula/orionnebula
addasset() { python3 -I -c "
import sys,time; sys.path.insert(0,'/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe')
from osctl import OS; c=OS(); c.lua(\"openspace.asset.add('$ORION')\", ret=False); time.sleep(20)"; }
while pgrep -f "bash ./rough6b_moons.sh" > /dev/null; do sleep 15; done
kill $(pgrep -x OpenSpace) 2>/dev/null; sleep 5
for a in ${QPARTS:-act2b7 act2c8 act2a7 act3a8 act3t}; do
  for try in 1 2 3; do
    ~/opt/openspace/os_up.sh > /dev/null 2>&1; [ $a = act3a8 ] && addasset
    timeout 900 python3 -I perform.py $a $R/${a}_rough6b.osrectxt && [ -s $R/${a}_rough6b.osrectxt ] && break
    echo "$a record try $try failed"
  done
  grep -v -e "pathnavigation.createPath" -e "FlyAim" $R/${a}_rough6b.osrectxt > $R/${a}_rough6b_play.osrectxt
  python3 -I smooth60.py $R/${a}_rough6b_play.osrectxt $R/${a}_rough6b_play60.osrectxt 60
  python3 -I angspeed2.py $R/${a}_rough6b_play60.osrectxt
  echo "$a recorded $(date +%H:%M)"
  dur=$(grep '^camera' $R/${a}_rough6b_play.osrectxt | tail -1 | awk '{print int($2*60)}'); want=$(( dur - 6 ))
  for try in 1 2 3 4; do
    rm -rf $F/$a; ~/opt/openspace/os_up.sh > /dev/null 2>&1
    export TWEAKS=$PWD/r6_tweaks.lua WARM_S=0.3 ASSETS=; [ $a = act3a8 ] && export ASSETS=$ORION; [ $a = act3t ] && export WARM_S=999
    timeout 7200 python3 -I playback60.py $R/${a}_rough6b_play60.osrectxt $F/$a 60 | tail -1
    n=$(ls $F/$a 2>/dev/null | wc -l); echo "$a try $try: $n frames (want >= $want) $(date +%H:%M)"
    [ $n -ge $want ] && break
  done
  echo "PARTDONE $a $(date +%H:%M)"
done
kill $(pgrep -x OpenSpace) 2>/dev/null
echo QUEUEDONE
