#!/bin/bash
# rough cut 6b, part 2: after the act3a7 orbit render (rough6b_chain.sh) is done with OpenSpace, record + render the
# Galilean moon tour (perform.py act2c7 -> frames60r6/act2c7) and a 60 s moon-tour test. One OpenSpace at a time.
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec; F=~/opt/openspace/frames60r6
S=~/projects/planetarium-dome-tools/outputs/winter_ball/show; FF=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
while ! grep -qE "ORBITTEST|short" $S/rough6b_chain.log; do sleep 30; done
kill $(pgrep -x OpenSpace) 2>/dev/null; sleep 5
for try in 1 2 3; do
  ~/opt/openspace/os_up.sh > /dev/null 2>&1
  timeout 900 python3 -I perform.py act2c7 $R/act2c7_rough6b.osrectxt && [ -s $R/act2c7_rough6b.osrectxt ] && break
  echo "act2c7 record try $try failed"
done
grep -v "pathnavigation.createPath" $R/act2c7_rough6b.osrectxt > $R/act2c7_rough6b_play.osrectxt
python3 -I smooth60.py $R/act2c7_rough6b_play.osrectxt $R/act2c7_rough6b_play60.osrectxt 60
echo "act2c7 recorded $(date +%H:%M)"
dur=$(grep '^camera' $R/act2c7_rough6b_play.osrectxt | tail -1 | awk '{print int($2*60)}'); want=$(( dur - 6 ))
for try in 1 2 3 4; do
  rm -rf $F/act2c7; ~/opt/openspace/os_up.sh > /dev/null 2>&1
  export TWEAKS=$PWD/r6_tweaks.lua WARM_S=999 ASSETS=     # warm-up plays the whole tour once so every moon's textures are loaded
  timeout 7200 python3 -I playback60.py $R/act2c7_rough6b_play60.osrectxt $F/act2c7 60 | tail -1
  n=$(ls $F/act2c7 2>/dev/null | wc -l); echo "act2c7 try $try: $n frames (want >= $want) $(date +%H:%M)"
  [ $n -ge $want ] && break
done
kill $(pgrep -x OpenSpace) 2>/dev/null
# 60 s moon-tour test: act2c7 starts where act2c6 did (529.2 s)
../../.venv/bin/python compose_show.py --acts 1,2,3 --r6 --r6b --fps60 --start 527 --dur 60 --workers 8 --tag _r6b_moon_test | grep -v ^frame | tail -1
$FF -loglevel error -y -i $S/show_captioned_r6b_moon_test.mp4 -vf scale=720:720 -c:v libx264 -b:v 2500k -preset medium -movflags +faststart $S/preview/moon_tour_test_720.mp4
echo "MOONTEST $(date +%H:%M)"
