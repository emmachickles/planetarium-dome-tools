#!/bin/bash
# rough cut 6b (Dec 3 night): re-record the Orion Nebula part with a 90 deg orbit (perform.py act3a7), play it back at
# 60 fps into frames60r6/act3a7 (trimmed to act3a6's 6129 frames, so the timeline, captions and audio are unchanged),
# render a 25 s orbit test, then wait for the rough 6 finisher to end and run rough6b_finish.sh
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec; F=~/opt/openspace/frames60r6; ORION=scene/milkyway/objects/orionnebula/orionnebula
S=~/projects/planetarium-dome-tools/outputs/winter_ball/show; FF=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
K=$(ls $F/act3a6 | wc -l)
addasset() { python3 -I -c "
import sys,time; sys.path.insert(0,'/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe')
from osctl import OS; c=OS(); c.lua(\"openspace.asset.add('$ORION')\", ret=False); time.sleep(20)"; }
if [ -z "$SKIPREC" ]; then
for try in 1 2 3; do
  ~/opt/openspace/os_up.sh > /dev/null 2>&1; addasset
  timeout 900 python3 -I perform.py act3a7 $R/act3a7_rough6b.osrectxt && [ -s $R/act3a7_rough6b.osrectxt ] && break
  echo "act3a7 record try $try failed"
done
grep -v "pathnavigation.createPath" $R/act3a7_rough6b.osrectxt > $R/act3a7_rough6b_play.osrectxt
python3 -I smooth60.py $R/act3a7_rough6b_play.osrectxt $R/act3a7_rough6b_play60.osrectxt 60
echo "act3a7 recorded $(date +%H:%M)"
fi
for try in 1 2 3 4; do
  rm -rf $F/act3a7; ~/opt/openspace/os_up.sh > /dev/null 2>&1
  export TWEAKS=$PWD/r6_tweaks.lua WARM_S=0.3 ASSETS=$ORION
  timeout 5400 python3 -I playback60.py $R/act3a7_rough6b_play60.osrectxt $F/act3a7 60 | tail -1
  n=$(ls $F/act3a7 2>/dev/null | wc -l); echo "act3a7 try $try: $n frames (want >= $K) $(date +%H:%M)"
  [ $n -ge $K ] && break
done
kill $(pgrep -x OpenSpace) 2>/dev/null
n=$(ls $F/act3a7 | wc -l)
[ $n -lt $K ] && { echo "act3a7 short: $n < $K, not queuing rough6b"; exit 1; }
for f in $(ls $F/act3a7 | sort | tail -n +$((K+1))); do rm $F/act3a7/$f; done     # trim the extra ~2 s (only in act3a7)
echo "act3a7 trimmed to $(ls $F/act3a7 | wc -l) frames"
# 25 s orbit test (part starts at 558.33 s; orbit runs from ~+75 s)
../../.venv/bin/python compose_show.py --acts 1,2,3 --r6 --r6b --fps60 --start 625 --dur 25 --workers 8 --tag _r6b_orbit_test | grep -v ^frame | tail -1
$FF -loglevel error -y -i $S/show_captioned_r6b_orbit_test.mp4 -vf scale=720:720 -c:v libx264 -b:v 2500k -preset medium -movflags +faststart $S/preview/nebula_orbit_test_720.mp4
echo "ORBITTEST $(date +%H:%M)"
# wait for the rough 6 compose + finisher to end
while pgrep -f "compose_show.py.*_rough6_60fps" > /dev/null || ! [ $S/show_rough6_contact.jpg -nt $S/show_captioned_rough6_60fps.mp4 ]; do sleep 60; done
./rough6b_finish.sh
