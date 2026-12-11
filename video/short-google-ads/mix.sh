#!/bin/bash
# mix.sh  video-sans-son.mp4  sortie-avec-musique.mp4  sortie-sans-musique.mp4
set -e
V=${1:-rushes/video-sans-son.mp4}; OUTM=${2:-short-avec-musique.mp4}; OUTN=${3:-short-sans-musique.mp4}
D=88.6
VOX="[1:a]aformat=sample_rates=44100:channel_layouts=stereo,highpass=f=70,acompressor=threshold=0.1:ratio=3:attack=5:release=120:makeup=2,apad=whole_dur=$D[vox]"
ffmpeg -loglevel error -y -i $V -i rushes/voix.wav -i rushes/musique.wav -i rushes/sfx.wav -filter_complex "$VOX;
 [vox]asplit=2[v1][v2];
 [2:a]volume=0.55,atrim=0:$D[mus];
 [mus][v2]sidechaincompress=threshold=0.02:ratio=9:attack=15:release=450[duck];
 [3:a]volume=0.5,atrim=0:$D[fx];
 [v1][duck][fx]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,atrim=0:$D[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t $D $OUTM
ffmpeg -loglevel error -y -i $V -i rushes/voix.wav -i rushes/sfx.wav -filter_complex "$VOX;
 [2:a]volume=0.5,atrim=0:$D[fx];
 [vox][fx]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,atrim=0:$D[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t $D $OUTN
