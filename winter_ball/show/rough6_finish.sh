#!/bin/bash
# rough cut 6: compose at 60 fps (act0 tour + rough 6 OpenSpace parts), soundtracks retimed, previews, USB copy
set -e
S=~/projects/planetarium-dome-tools/outputs/winter_ball/show; F=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
U=~/projects/planetarium-dome-tools/deliver/winter_ball_dome_usb
cd ~/projects/planetarium-dome-tools/winter_ball/show
../../.venv/bin/python compose_show.py --acts 1,2,3 --r6 --fps60 --tag _rough6_60fps --workers 22 | grep -v "^frame" | tee $S/rough6_timeline.txt
TOT=$(grep "^total" $S/rough6_timeline.txt | awk '{print $2}' | tr -d s)
echo "composed $(date +%H:%M) total $TOT"
./mix_r6.sh $TOT
for a in lofi pad; do for v in captioned clean; do
  $F -loglevel error -y -i $S/show_${v}_rough6_60fps.mp4 -i $S/audio/show_soundtrack_r6_$a.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart $S/show_${v}_rough6_60fps_${a}_audio.mp4
done; done
$F -loglevel error -y -i $S/show_captioned_rough6_60fps_lofi_audio.mp4 -vf "scale=540:540,fps=30" -c:v libx264 -b:v 250k -maxrate 300k -bufsize 600k -preset medium -c:a aac -b:a 64k -movflags +faststart $S/preview/show_captioned_rough6_60fps_lofi_540.mp4
$F -loglevel error -y -i $S/show_captioned_rough6_60fps.mp4 -vf "fps=1/30,scale=400:400,tile=7x4" -frames:v 1 $S/show_rough6_contact.jpg
echo "FINISHED $(date +%H:%M)"
