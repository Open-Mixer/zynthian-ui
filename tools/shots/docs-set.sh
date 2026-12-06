#!/bin/bash
# docs-set.sh --sys <zynthian-sys tree> --music <file.ogg> [--channels "..."] [--out DIR] [--dry-run] [set...]
# Every picture of docs/openmixer-panels-on-zynthian.md (docs/panels/), in one command: the capture runs through
# capture.sh, then each docs picture is copied from the run that takes it, by its name, and the three RTA montages are
# built again (crops.sh). Sets: main v5 strip rta sines (all by default); copy alone takes nothing and copies again. The values every set sets are
# docs-values.json; the channel strip is zynthian-sys's example snapshot, at its own values.
#   docs/panels/<p>-<W>x<H>-<look>-<page>.png         <- main/V4-<W>x<H>-<look>/<p>-<W>x<H>-<look>-<page>.png
#   docs/panels/<p>-<W>x<H>-z2-<look>-<page>.png      <- v5/V5-...  (z2: every knob on the right, the V5 wiring)
#   docs/panels/omx-strip-...                         <- strip/, strip-v5/ (the snapshot), else main/ and v5/
#   docs/panels/omx-eq8-<W>x<H>[-z2]-<look>-rta-<signal>-<mode>.png <- rta/V?-<W>x<H>-<look>-rta-<mode>-<signal>/..-00-easy
#   docs/panels/omx-eq8-800x480-stock-rta-options-<mode>.png       <- the options screen the run chose <mode> on
#   docs/panels/omx-eq8-800x480-stock-rta-sine-<f>.png             <- sines/ (omx-eq8 flat, post)
# A docs picture no run takes (the -wide ones, brass, tk/) is left as it is and listed.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ZUI=$(cd "$HERE/../.." && pwd)
SYS="" MUSIC="" CHANNELS=staging OUT="" DRY="" SETS=""
while [ $# -gt 0 ]; do case $1 in
  --sys) SYS=$(readlink -f "$2"); shift 2;;
  --music) MUSIC=$(readlink -f "$2"); shift 2;;
  --channels) CHANNELS=$2; shift 2;;
  --out) OUT=$2; shift 2;;
  --dry-run) DRY=1; shift;;
  -h|--help) sed -n '2,15p' "$0"; exit 0;;
  -*) echo "docs-set.sh: unknown option $1" >&2; exit 2;;
  *) SETS="$SETS $1"; shift;;
esac; done
[ -n "$SYS" ] && [ -f "$SYS/config/ui-looks/vintage.sh" ] || { echo "docs-set.sh: --sys <zynthian-sys tree> is needed" >&2; exit 2; }
SETS=${SETS:-main v5 strip rta sines}
case " $SETS " in *" rta "*) [ -f "$MUSIC" ] || { echo "docs-set.sh: the rta set needs --music <file.ogg>" >&2; exit 2; };; esac
OUT=${OUT:-$HOME/Devel/audio/scratch/zynthian-screens/docs-$(date -u +%Y%m%dT%H%M)}
VALUES=$HERE/docs-values.json SNAP="$SYS/examples/channel-strip/004-Channel strip (omx-strip).zss"
ALL="strip comp eq8 delay reverb geq multiband"
c() { echo "== $*"; "$HERE/capture.sh" --ui "$ZUI" --sys "$SYS" --channels "$CHANNELS" ${DRY:+--dry-run} "$@"; }
bad=0
for set in $SETS; do case $set in
  main) c --plugins "$ALL" --values "$VALUES" --sizes "480x320 800x480" --wirings V4 --out "$OUT/main" || bad=1;;
  v5) c --plugins "$ALL" --values "$VALUES" --sizes 800x480 --wirings V5 --out "$OUT/v5" || bad=1;;
  strip) c --snapshot "$SNAP" --sizes "480x320 800x480" --wirings V4 --out "$OUT/strip" || bad=1
         c --snapshot "$SNAP" --sizes 800x480 --wirings V5 --out "$OUT/strip-v5" || bad=1;;
  rta) c --plugins eq8 --values "$VALUES" --sizes 800x480 --looks stock --wirings "V4 V5" --rta "post pre both delta" \
         --sig "music=wav:$MUSIC pink=pink" --out "$OUT/rta" || bad=1
       c --plugins eq8 --values "$VALUES" --sizes 480x320 --looks stock --wirings V4 --rta "post delta" \
         --sig "music=wav:$MUSIC" --out "$OUT/rta" || bad=1
       c --plugins eq8 --values "$VALUES" --sizes 800x480 --looks vintage --wirings "V4 V5" --rta both \
         --sig "music=wav:$MUSIC" --out "$OUT/rta" || bad=1;;
  sines) c --plugins eq8 --sizes 800x480 --looks stock --wirings V4 --rta post \
           --sig "sine-100=sine:100 sine-1k=sine:1000 sine-10k=sine:10000" --out "$OUT/sines" || bad=1;;
  copy) ;;  # no run: copy from an --out that holds the runs, and build the montages again
  *) echo "docs-set.sh: unknown set $set" >&2; exit 2;;
esac; done
[ -n "$DRY" ] && exit 0

# each docs picture from the run that takes it
P=$ZUI/docs/panels copied=0 left=()
file_mode() { [ "$1" = delta ] && echo both-delta || echo "$1"; }  # panel_screens.py names delta as both with the delta
src_of() {  # docs picture name -> the capture file, or nothing
  local n=${1%.png} p wh rest look z="" wiring=V4 dir=main
  [[ $n =~ ^(omx-[a-z0-9]+)-([0-9]+x[0-9]+)-(.*)$ ]] || return
  p=${BASH_REMATCH[1]} wh=${BASH_REMATCH[2]} rest=${BASH_REMATCH[3]}
  case $rest in z2-*) rest=${rest#z2-}; wiring=V5; dir=v5;; esac
  look=${rest%%-*}; rest=${rest#*-}
  if [[ $rest =~ ^rta-options-(.*)$ ]]; then
    local m=${BASH_REMATCH[1]}; echo "$OUT/rta/$wiring-$wh-$look-rta-$m-music/$p-$wh-$look-rta-$(file_mode "$m")-options.png"
  elif [[ $rest =~ ^rta-(sine-[0-9k]+)$ ]]; then
    echo "$OUT/sines/$wiring-$wh-$look-rta-post-${BASH_REMATCH[1]}/$p-$wh-$look-rta-post-00-easy.png"
  elif [[ $rest =~ ^rta-([a-z]+)-([a-z]+)$ ]]; then
    local s=${BASH_REMATCH[1]} m=${BASH_REMATCH[2]}; echo "$OUT/rta/$wiring-$wh-$look-rta-$m-$s/$p-$wh-$look-rta-$(file_mode "$m")-00-easy.png"
  elif [[ $rest == *-wide ]]; then return
  else
    local f="$OUT/$dir/$wiring-$wh-$look/$p-$wh-$look-$rest.png"
    [ "$p" = omx-strip ] && { [ "$dir" = v5 ] && dir=strip-v5 || dir=strip; local g="$OUT/$dir/$wiring-$wh-$look/$p-$wh-$look-$rest.png"; [ -f "$g" ] && f=$g; }
    echo "$f"
  fi
}
for d in "$P"/*.png; do
  case $d in *-modes.png|*-axis.png) continue;; esac  # the montages, built below
  s=$(src_of "$(basename "$d")")
  if [ -n "$s" ] && [ -f "$s" ]; then cp "$s" "$d"; copied=$((copied + 1)); else left+=("$(basename "$d")"); fi
done
echo "docs-set.sh: $copied docs pictures copied from $OUT"

# the RTA montages: the display cut out and enlarged, in the image's ImageMagick (crops.sh)
IMAGE=$("$HERE/capture.sh" --ui "$ZUI" --sys "$SYS" --channels "$CHANNELS" --plugins eq8 --sizes 800x480 --looks stock \
  --out "$OUT/.image" --dry-run 2>/dev/null | sed -n 's/^capture.sh: image \([^,]*\),.*/\1/p')
mont() {  # out label=docs-picture-name..., each taken from its run (src_of), so a mode the page does not show is there too
  local o=$1 a=() f; shift
  for lp in "$@"; do f=$(src_of "${lp#*=}"); [ -f "$f" ] || { echo "docs-set.sh: no run took ${lp#*=}" >&2; return; }; a+=("${lp%%=*}=$f"); done
  podman run --rm --security-opt label=disable -e GEOM="${GEOM:-412x188+194+48}" -v "$P:$P" -v "$OUT:$OUT:ro" \
    -v "$HERE:$HERE:ro" "$IMAGE" bash "$HERE/crops.sh" "$P/$o" "${a[@]}" >/dev/null && montages=$((montages + 1))
}
montages=0
if [ -n "$IMAGE" ]; then
  for s in music pink; do
    mont omx-eq8-rta-$s-modes.png $(for m in post pre both delta; do echo "$m=omx-eq8-800x480-stock-rta-$s-$m.png"; done)
  done
  mont omx-eq8-rta-sine-axis.png "100 Hz=omx-eq8-800x480-stock-rta-sine-100.png" "1 kHz=omx-eq8-800x480-stock-rta-sine-1k.png" \
    "10 kHz=omx-eq8-800x480-stock-rta-sine-10k.png"
fi
echo "docs-set.sh: $montages montages built${IMAGE:+ in $IMAGE}"
[ ${#left[@]} -gt 0 ] && printf 'docs-set.sh: left as they were (no run takes them): %s\n' "${left[*]}"
exit $bad
