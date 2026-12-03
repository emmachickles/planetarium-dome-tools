#!/bin/bash
# rough cut 6b: rough 6 + orbiting Orion Nebula (act3a7) + Galilean moon tour (act2c7, which lengthens Act II; mix_r6b.sh retimes the cues)
set -e
S=~/projects/planetarium-dome-tools/outputs/winter_ball/show; F=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
cd ~/projects/planetarium-dome-tools/winter_ball/show
# wait for the moon-tour part (act2c7) to be rendered and approved: rough6b_moons.ready is touched when it is
while [ ! -e $S/rough6b_moons.ready ]; do sleep 60; done
../../.venv/bin/python compose_show.py --acts 1,2,3 --r6 --r6b --fps60 --tag _rough6b_60fps --workers 22 | grep -v "^frame" | tee $S/rough6b_timeline.txt
TOT=$(grep "^total" $S/rough6b_timeline.txt | awk '{print $2}' | tr -d s)
echo "composed $(date +%H:%M) total $TOT"
DL=$(grep "^r6b_audio" $S/rough6b_timeline.txt | awk '{print $3}'); S7=$(grep "^r6b_audio" $S/rough6b_timeline.txt | awk '{print $5}')
echo "moon tour adds $DL s, Saturn $S7 s later"
./mix_r6b.sh $TOT $DL $S7
for a in lofi pad; do for v in captioned clean; do
  $F -loglevel error -y -i $S/show_${v}_rough6b_60fps.mp4 -i $S/audio/show_soundtrack_r6b_$a.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart $S/show_${v}_rough6b_60fps_${a}_audio.mp4
done; done
$F -loglevel error -y -i $S/show_captioned_rough6b_60fps_lofi_audio.mp4 -vf "scale=540:540,fps=30" -c:v libx264 -b:v 250k -maxrate 300k -bufsize 600k -preset medium -c:a aac -b:a 64k -movflags +faststart $S/preview/show_captioned_rough6b_60fps_lofi_540.mp4
$F -loglevel error -y -i $S/show_captioned_rough6b_60fps.mp4 -vf "fps=1/30,scale=400:400,tile=7x4" -frames:v 1 $S/show_rough6b_contact.jpg
echo "FINISHED $(date +%H:%M)"
