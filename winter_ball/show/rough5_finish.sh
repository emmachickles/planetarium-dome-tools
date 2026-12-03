#!/bin/bash
# rough cut 5: wait for the 60 fps Stellarium passes, compose at 60 fps, add the rough 4b soundtrack, preview, USB copy.
set -e
S=~/projects/planetarium-dome-tools/outputs/winter_ball/show; F=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
U=~/projects/planetarium-dome-tools/deliver/winter_ball_dome_usb; ST=~/opt/stellarium/scratch/show60
while [ $(ls $ST/city | wc -l) -lt 7800 ] || [ $(ls $ST/dark | wc -l) -lt 6000 ] || [ $(ls $ST/dark2 | wc -l) -lt 2400 ] || [ $(ls $ST/lines | wc -l) -lt 3000 ]; do sleep 30; done
sleep 10; echo "stellarium done $(date +%H:%M)"
cd ~/projects/planetarium-dome-tools/winter_ball/show
../../.venv/bin/python compose_show.py --acts 1,2,3 --r4 --fps60 --tag _rough5_60fps --workers 20 | grep -v "^frame"
echo "composed $(date +%H:%M)"
for v in captioned clean; do $F -loglevel error -y -i $S/show_${v}_rough5_60fps.mp4 -i $S/audio/show_soundtrack_rough4b.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart $S/show_${v}_rough5_60fps_audio.mp4; done
$F -loglevel error -y -i $S/show_captioned_rough5_60fps_audio.mp4 -vf scale=720:720 -c:v libx264 -crf 20 -preset fast -c:a aac -b:a 128k -movflags +faststart $S/preview/show_captioned_rough5_60fps_audio_720.mp4
$F -loglevel error -y -i $S/show_captioned_rough5_60fps.mp4 -vf "fps=1/30,scale=400:400,tile=6x4" -frames:v 1 $S/show_rough5_contact.jpg
ln -f $S/show_captioned_rough5_60fps_audio.mp4 $U/1_main_show/show_captioned_60fps_rough5.mp4
ln -f $S/show_clean_rough5_60fps_audio.mp4 $U/1_main_show/show_clean_60fps_rough5.mp4
ln -f $S/preview/show_captioned_rough5_60fps_audio_720.mp4 $U/3_previews_phone/show_captioned_60fps_rough5_720.mp4
echo "FINISHED $(date +%H:%M)"
