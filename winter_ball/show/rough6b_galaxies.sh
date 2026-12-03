#!/bin/bash
# rough cut 6b, part 3: galaxy fly-through (perform.py act3t -> frames60r6/act3t) + a 720p test. Runs after the moon tour.
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec; F=~/opt/openspace/frames60r6
S=~/projects/planetarium-dome-tools/outputs/winter_ball/show; FF=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
while ! grep -qE "MOONTEST" $S/rough6b_moons.log && pgrep -f rough6b_moons.sh > /dev/null; do sleep 20; done
kill $(pgrep -x OpenSpace) 2>/dev/null; sleep 5
~/opt/openspace/os_up.sh > /dev/null 2>&1; python3 -I gal_check.py
for try in 1 2 3; do
  ~/opt/openspace/os_up.sh > /dev/null 2>&1
  timeout 900 python3 -I perform.py act3t $R/act3t_rough6b.osrectxt && [ -s $R/act3t_rough6b.osrectxt ] && break
  echo "act3t record try $try failed"
done
grep -v -e "pathnavigation.createPath" -e "FlyAim" $R/act3t_rough6b.osrectxt > $R/act3t_rough6b_play.osrectxt
python3 -I smooth60.py $R/act3t_rough6b_play.osrectxt $R/act3t_rough6b_play60.osrectxt 60
echo "act3t recorded $(date +%H:%M)"
dur=$(grep '^camera' $R/act3t_rough6b_play.osrectxt | tail -1 | awk '{print int($2*60)}'); want=$(( dur - 6 ))
for try in 1 2 3 4; do
  rm -rf $F/act3t; ~/opt/openspace/os_up.sh > /dev/null 2>&1
  export TWEAKS=$PWD/r6_tweaks.lua WARM_S=999 ASSETS=
  timeout 7200 python3 -I playback60.py $R/act3t_rough6b_play60.osrectxt $F/act3t 60 | tail -1
  n=$(ls $F/act3t 2>/dev/null | wc -l); echo "act3t try $try: $n frames (want >= $want) $(date +%H:%M)"
  [ $n -ge $want ] && break
done
kill $(pgrep -x OpenSpace) 2>/dev/null
st=$(../../.venv/bin/python -c "
import sys; sys.argv=['x','--acts','1,2,3','--r6','--r6b','--fps60']; sys.path.insert(0,'.')
import compose_show as c; T,S,_=c.build_timeline([1,2,3]); print(round(S[[n for n,k,g in T].index('act3t')]/c.FPS-3,2))")
../../.venv/bin/python compose_show.py --acts 1,2,3 --r6 --r6b --fps60 --start $st --dur 54 --workers 8 --tag _r6b_gal_test | grep -v ^frame | tail -1
$FF -loglevel error -y -i $S/show_captioned_r6b_gal_test.mp4 -vf scale=720:720 -c:v libx264 -b:v 2500k -preset medium -movflags +faststart $S/preview/galaxy_flythrough_test_720.mp4
echo "GALTEST $(date +%H:%M)"
