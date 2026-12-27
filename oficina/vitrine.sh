#!/bin/bash
# Prepara docs/img com as fotos de vitrine.py. Uso: bash oficina/vitrine.sh PASTA_DAS_FOTOS [en]
set -e
F=$1;D=$(cd "$(dirname "$0")/.." && pwd)/docs/img;mkdir -p "$D";cd "$F"
[ "$2" = en ]&&D=$D/en&&mkdir -p "$D"
for n in analise tres-analise relatorio cburnett cburnett-3d crazyhouse;do magick $n.png -quality 86 -define webp:method=6 "$D/$n.webp";done
[ "$2" = en ]&&exit
for n in Barroco:barroco Vivo:vivo Vapor:vapor Mármore:marmore Fibonacci:fibonacci Bronze:bronze;do magick "3d-${n%%:*}.png" -crop 852x852+184+76 +repage -resize 640x640 -quality 86 -define webp:method=6 "$D/3d-${n##*:}.webp";done
for n in Barroco Egito Porcelana Fossa Sertão Vapor;do magick "2d-$n.png" -crop 386x386+382+284 +repage "c-$n.png";done
magick montage c-{Barroco,Egito,Porcelana,Fossa,Sertão,Vapor}.png -background '#161a1b' -tile 3x -geometry +8+8 -quality 88 "$D/conjuntos.webp"
