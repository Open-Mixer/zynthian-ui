#!/bin/bash
# Inside the shots image (ImageMagick): the RTA display of omx-eq8 at 800x480 (knobs at the corners), cut out of each
# whole picture and enlarged 2x, stacked top to bottom with a caption, for docs/panels.
#   crops.sh <out.png> <label=picture>...
set -uo pipefail
out=$1; shift
GEOM=${GEOM:-412x188+194+48}  # the curve display of omx-eq8 at 800x480, V4
parts=()
for lp in "$@"; do
  l=${lp%%=*}; p=${lp#*=}; t=/tmp/crop-$l.png
  convert "$p" -crop "$GEOM" +repage -filter point -resize 200% \
    -background '#111' -fill '#ddd' -font DejaVu-Sans -pointsize 18 label:"$l" -gravity west -append "$t"
  parts+=("$t")
done
convert "${parts[@]}" -background '#111' -splice 0x6 -append "$out" && echo "crops.sh: $out"
