#!/bin/bash
# Uso: hacer_reel.sh carpeta_con_reel_NN.png musica.wav salida.mp4   (5 s por lámina, fundido 0,6 s)
set -e; D=$1; M=$2; O=$3; N=$(ls $D/[0-9][0-9].png | wc -l)
args=""; for f in $(ls $D/[0-9][0-9].png); do args="$args -loop 1 -t 5 -i $f"; done
fl=""; prev="0:v"; off=4.4; for k in $(seq 1 $((N-1))); do fl="$fl[$prev][$k:v]xfade=transition=fade:duration=0.6:offset=$off[x$k];"; prev="x$k"; off=$(python3 -c "print(round($off+4.4,1))"); done
T=$(python3 -c "print(round(4.4*$N+0.6,1))")
ffmpeg -y -loglevel error $args -i $M -filter_complex "${fl}[$N:a]atrim=0:$T,afade=t=in:d=1,afade=t=out:st=$(python3 -c "print($T-3)"):d=3,volume=0.9[a]" -map "[$prev]" -map "[a]" -t $T -c:v libx264 -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k $O
