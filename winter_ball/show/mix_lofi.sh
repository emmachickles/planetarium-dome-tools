#!/bin/bash
# lofi soundtrack (Dec 3, Emma: "put some lofi music on in the background"): original synthesized lofi bed (lofi.py)
# as the main music, the ambient pad underneath at -10 dB, NASA sounds exactly as in rough 4b (softened),
# lofi ducked to 0.75 during the NASA cues. Output: show_soundtrack_lofi.wav (same timeline as rough 4/4b/5).
cd ~/projects/planetarium-dome-tools/outputs/winter_ball/show/audio && F=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
EQ="highpass=f=150,equalizer=f=2200:t=o:w=1.5:g=-7,lowpass=f=3200,lowpass=f=3200"
$F -loglevel error -y -i lofi_full.wav -i ambient_full_rough4.wav \
 -i nasa_raw/jno-bshock-16-176-0700-0900-blk.mp3 -i nasa_raw/jno-bkom-16-240.wav -i nasa_raw/SKR-03-324.wav -filter_complex "\
[2:a]aresample=44100,pan=stereo|c0=c0|c1=c0,$EQ,afade=t=in:d=3.5,afade=t=out:st=12.9:d=3.5,volume=0.2,adelay=321000|321000[bs];\
[3:a]aresample=44100,pan=stereo|c0=c0|c1=c0,$EQ,afade=t=in:d=4,afade=t=out:st=20.7:d=4,volume=0.3,adelay=353000|353000[ja];\
[4:a]aresample=44100,pan=stereo|c0=c0|c1=c0,atrim=0:30,$EQ,afade=t=in:d=4,afade=t=out:st=26:d=4,volume=0.3,adelay=455000|455000[sa];\
[0:a]volume=${LOFI_GAIN:-1.4},volume='if(between(t,319,380)+between(t,453,489),0.75,1)':eval=frame[lo];\
[1:a]volume=${PAD_GAIN:-0.3}[pad];\
[lo][pad][bs][ja][sa]amix=inputs=5:normalize=0:duration=first,alimiter=limit=0.8:level=false[out]" -map "[out]" -ar 44100 show_soundtrack_lofi.wav
