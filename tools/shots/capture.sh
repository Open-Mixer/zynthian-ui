#!/bin/bash
# Screenshots of the UI's control screens, one command: builds the shots image (tools/shots/Containerfile) when it is
# missing, then runs tools/panel_screens.py in it once per wiring x size x look (x RTA mode x signal), and writes an
# index.html beside the pictures. See tools/shots/README.md.
#
#   tools/shots/capture.sh [--ui DIR] [--sys DIR | --preset FILE] [--plugins "eq8 delay" | --uris "..." | --snapshot F]
#                          [--sizes "480x320 800x480"] [--looks "stock vintage"] [--wirings "V4 V5"]
#                          [--rta "post pre both delta"] [--sig "music=wav:/path.ogg sine1k=sine:1000"]
#                          [--values FILE] [--out DIR] [--channels "staging devel/<wave>"] [--debs DIR] [--image TAG]
#                          [--door LIB] [--env NAME=VALUE]... [--script tools/pi/look_timing.py] [--touch] [--dump] [--dry-run]
#
# --touch: the container may create a uinput device and read /dev/input (privileged, the host's /dev/input bound), for
# tools/panel_touch.py's virtual touch screen; run as root (sudo) on a host with the uinput module (modprobe uinput).
#
# Heavy: run it on a build host, never on the machine that runs the console.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ZUI=$(cd "$HERE/../.." && pwd)
SYS="" PRESET="" PLUGINS="strip comp eq8 delay reverb geq multiband" URIS="" SNAPSHOT=""
SIZES="480x320 800x480" LOOKS="stock vintage" WIRINGS="V4" RTA="" SIGS="" VALUES="" OUT=""
CHANNELS=staging DEBS="" IMAGE="" DOOR="" DUMP="" DRY="" EXTRA_ENV=() RUN_OPTS=()
die() { echo "capture.sh: $*" >&2; exit 2; }
locked() {  # <log> <command...>: run it, again (up to 6 times) while podman says its database is locked (a busy host)
  local log=$1 n; shift
  for n in 1 2 3 4 5 6; do
    "$@" > "$log" 2>&1 && return 0
    grep -q "database is locked" "$log" || return 1
    sleep $((n * 10))
  done
  return 1
}
while [ $# -gt 0 ]; do
  case "$1" in
    --ui) ZUI=$(cd "$2" && pwd) || die "no tree $2"; shift 2;;
    --sys) SYS=$(cd "$2" && pwd) || die "no tree $2"; shift 2;;
    --preset) PRESET=$(readlink -f "$2"); shift 2;;
    --plugins) PLUGINS=$2; shift 2;;
    --uris) URIS=$2; shift 2;;
    --snapshot) SNAPSHOT=$(readlink -f "$2"); shift 2;;
    --sizes) SIZES=$2; shift 2;;
    --looks) LOOKS=$2; shift 2;;
    --wirings) WIRINGS=$2; shift 2;;
    --rta) RTA=$2; shift 2;;
    --sig) SIGS=$2; shift 2;;
    --values) VALUES=$(readlink -f "$2"); shift 2;;
    --out) mkdir -p "$2" && OUT=$(cd "$2" && pwd); shift 2;;
    --channels) CHANNELS=$2; shift 2;;
    --debs) DEBS=$(cd "$2" && pwd) || die "no directory $2"; shift 2;;
    --image) IMAGE=$2; shift 2;;
    --door) DOOR=$(readlink -f "$2"); shift 2;;
    --env) EXTRA_ENV+=(-e "$2"); shift 2;;
    --script) EXTRA_ENV+=(-e "SCRIPT=$2"); shift 2;;
    --touch) RUN_OPTS+=(--privileged -v /dev/input:/dev/input); shift;;
    --dump) DUMP=1; shift;;
    --dry-run) DRY=1; shift;;
    -h|--help) sed -n '2,16p' "$0"; exit 0;;
    *) die "unknown argument $1 (see --help)";;
  esac
done
[ -f "$ZUI/tools/panel_screens.py" ] || die "$ZUI is not a zynthian-ui tree (no tools/panel_screens.py)"
case " $LOOKS " in *" vintage "*)
  if [ -z "$PRESET" ]; then
    [ -n "$SYS" ] || { [ -d "$ZUI/../zynthian-sys/config/ui-looks" ] && SYS=$(cd "$ZUI/../zynthian-sys" && pwd); }
    [ -n "$SYS" ] || die "a vintage picture needs the look preset: --sys <zynthian-sys tree> or --preset <file>"
    PRESET=$SYS/config/ui-looks/vintage.sh  # zynthian-sys#51 named the generated preset by its skin
  fi
  [ -f "$PRESET" ] || die "no look preset $PRESET";;
esac
if [ -z "$URIS" ] && [ -z "$SNAPSHOT" ]; then
  for p in $PLUGINS; do URIS="$URIS clap:/usr/lib/clap/omx-$p.clap#org.openmixer.$p"; done
fi
OUT=${OUT:-$HOME/Devel/audio/scratch/zynthian-screens/$(date +%Y%m%d-%H%M%S)}
mkdir -p "$OUT/logs"

if [ -z "$IMAGE" ]; then
  ctx=$(mktemp -d "$HOME/.cache/zynthian-shots-ctx.XXXXXX") || die "no build context"
  trap 'rm -rf "$ctx"' EXIT
  cp "$HERE/Containerfile" "$ctx/" && mkdir "$ctx/overlay"
  [ -n "$DEBS" ] && cp "$DEBS"/*.deb "$ctx/overlay/"
  sum=$( (cat "$ctx/Containerfile"; echo "$CHANNELS"; cd "$ctx/overlay" && sha256sum -- *.deb 2>/dev/null) | sha256sum | cut -c1-12)
  IMAGE=localhost/zynthian-shots:$sum
  if ! podman image exists "$IMAGE"; then
    echo "capture.sh: building $IMAGE (channels $CHANNELS${DEBS:+, overlay $DEBS})"
    [ -n "$DRY" ] || locked "$OUT/logs/image.log" nice -n 19 podman build --build-arg CHANNELS="$CHANNELS" -t "$IMAGE" "$ctx" \
      || { tail -20 "$OUT/logs/image.log"; die "the image did not build: $OUT/logs/image.log"; }
  fi
fi
echo "capture.sh: image $IMAGE, tree $ZUI ($(git -C "$ZUI" log -1 --format=%h 2>/dev/null)), out $OUT"

mounts=(-v "$ZUI:$ZUI:ro" -v "$OUT:$OUT")
common=$(git -C "$ZUI" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)  # a linked worktree's repository
case "$common" in ""|"$ZUI"/*) ;; *) mounts+=(-v "$common:$common:ro");; esac
[ -n "$PRESET" ] && mounts+=(-v "$PRESET:$PRESET:ro")
[ -n "$SNAPSHOT" ] && mounts+=(-v "$SNAPSHOT:$SNAPSHOT:ro")
[ -n "$DOOR" ] && mounts+=(-v "$DOOR:$DOOR:ro") && EXTRA_ENV+=(-e "ZYNTHIAN_OMX_METER_VIEW=$DOOR")
for s in $SIGS; do f=${s#*=}; f=${f#wav:}; f=${f%%:*}; [ -f "$f" ] && mounts+=(-v "$f:$f:ro"); done
values_json=""; [ -n "$VALUES" ] && values_json=$(cat "$VALUES")

runs=0 bad=0
one() {  # wiring size look rta-mode sig-tag sig
  local wiring=$1 size=$2 look=$3 mode=$4 tag=$5 sig=$6 m delta=0 name
  m=$mode; [ "$mode" = delta ] && { m=both; delta=1; }
  name=$wiring-$size-$look${mode:+-rta-$mode}${tag:+-$tag}
  mkdir -p "$OUT/$name"
  local env=(-e HOME=/root -e PYTHONDONTWRITEBYTECODE=1 -e ZUI="$ZUI" -e W="${size%x*}" -e H="${size#*x}" -e LOOK="$look"
             -e WIRING="$wiring" -e OUT="$OUT/$name" -e "PHD_URIS=$URIS" -e RTA="$m" -e RTA_DELTA="$delta"
             -e "SIG=$sig" -e "VALUES=$values_json" -e "DUMP=$DUMP")
  local pages=${RTA_PAGES:-${mode:+2}} settle=${SETTLE:-${mode:+4}}  # a curve's spectrum needs time to settle
  [ -n "$pages" ] && env+=(-e "RTA_PAGES=$pages")
  [ -n "$settle" ] && env+=(-e "SETTLE=$settle")
  [ -n "$PRESET" ] && env+=(-e "VINTAGE=$PRESET")
  [ -n "$SNAPSHOT" ] && env+=(-e "SNAPSHOT=$SNAPSHOT")
  runs=$((runs + 1))
  if [ -n "$DRY" ]; then echo "  would take $name"; return; fi
  locked "$OUT/logs/$name.log" nice -n 19 podman run --rm --shm-size=512m --security-opt label=disable "${RUN_OPTS[@]}" "${mounts[@]}" \
    -w "$ZUI" "${env[@]}" "${EXTRA_ENV[@]}" "$IMAGE" bash "$ZUI/tools/shots/inside.sh"
  local rc; rc=$(sed -n 's/^PYTEST //p' "$OUT/logs/$name.log" | tail -1)
  [ "$rc" = 0 ] || bad=$((bad + 1))
  echo "  $name: $(grep -c ' -> ' "$OUT/logs/$name.log") pictures, pytest ${rc:-did not run}"
}
for wiring in $WIRINGS; do for size in $SIZES; do for look in $LOOKS; do
  first=${SIGS%% *}
  if [ -z "$RTA" ]; then one "$wiring" "$size" "$look" "" "" "${first:+${first#*=}}"; continue; fi
  for mode in $RTA; do for s in ${SIGS:-"none="}; do
    one "$wiring" "$size" "$look" "$mode" "${s%%=*}" "${s#*=}"
  done; done
done; done; done
[ -n "$DRY" ] && exit 0
python3 -I "$HERE/index.py" "$OUT" && echo "capture.sh: $OUT/index.html"
[ "$bad" = 0 ] || { echo "capture.sh: $bad of $runs runs failed, see $OUT/logs"; exit 1; }
