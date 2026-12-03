#!/bin/bash
# rough cut 6 soundtracks: the timeline gains the 78 s constellation tour up front and ~39 s in Act III.
# usage: mix_r6.sh TOTAL_S   -> show_soundtrack_r6_lofi.wav and show_soundtrack_r6_pad.wav (same NASA cues, +78 s)
set -e
TOT=$1; SH=78
cd ~/projects/planetarium-dome-tools/outputs/winter_ball/show/audio && F=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg; PY=../../../../.venv/bin/python; W=../../../../winter_ball/show
$PY $W/ambient.py $TOT ambient_full_r6.wav
$PY $W/lofi.py $TOT lofi_full_r6.wav --acts "$SH,$(echo "218+$SH" | bc),$(echo "480.4+$SH" | bc)"
EQ="highpass=f=150,equalizer=f=2200:t=o:w=1.5:g=-7,lowpass=f=3200,lowpass=f=3200"
b=$(( (321+SH)*1000 )); j=$(( (353+SH)*1000 )); s=$(( (455+SH)*1000 ))
D1a=$((319+SH)); D1b=$((380+SH)); D2a=$((453+SH)); D2b=$((489+SH))
NASA="[2:a]aresample=44100,pan=stereo|c0=c0|c1=c0,$EQ,afade=t=in:d=3.5,afade=t=out:st=12.9:d=3.5,volume=0.2,adelay=$b|$b[bs];\
[3:a]aresample=44100,pan=stereo|c0=c0|c1=c0,$EQ,afade=t=in:d=4,afade=t=out:st=20.7:d=4,volume=0.3,adelay=$j|$j[ja];\
[4:a]aresample=44100,pan=stereo|c0=c0|c1=c0,atrim=0:30,$EQ,afade=t=in:d=4,afade=t=out:st=26:d=4,volume=0.3,adelay=$s|$s[sa]"
IN="-i nasa_raw/jno-bshock-16-176-0700-0900-blk.mp3 -i nasa_raw/jno-bkom-16-240.wav -i nasa_raw/SKR-03-324.wav"
$F -loglevel error -y -i lofi_full_r6.wav -i ambient_full_r6.wav $IN -filter_complex "$NASA;\
[0:a]volume=1.4,volume='if(between(t,$D1a,$D1b)+between(t,$D2a,$D2b),0.75,1)':eval=frame[lo];[1:a]volume=0.3[pad];\
[lo][pad][bs][ja][sa]amix=inputs=5:normalize=0:duration=first,alimiter=limit=0.8:level=false[out]" -map "[out]" -ar 44100 show_soundtrack_r6_lofi.wav
$F -loglevel error -y -i ambient_full_r6.wav -i ambient_full_r6.wav $IN -filter_complex "$NASA;\
[0:a]volume='if(between(t,$D1a,$D1b)+between(t,$D2a,$D2b),0.85,1)':eval=frame[m];[1:a]volume=0[z];\
[m][z][bs][ja][sa]amix=inputs=5:normalize=0:duration=first,alimiter=limit=0.89:level=false[out]" -map "[out]" -ar 44100 show_soundtrack_r6_pad.wav
for f in show_soundtrack_r6_lofi show_soundtrack_r6_pad; do echo "$f $($F -hide_banner -i $f.wav -af ebur128=peak=true -f null - 2>&1 | grep -E '^\s+I:|Peak:' | tail -2 | tr -s ' ' | tr '\n' ' ')"; done
