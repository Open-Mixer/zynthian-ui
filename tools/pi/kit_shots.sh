#!/bin/bash
# kit_shots.sh, on the Pi: Zynthian's UI under a kit's envars, for the docs' pictures (owner 2026-12-02: pictures per kit,
# V4 480x320 and V5 800x480, each with that kit's envars).
#   kit_shots.sh begin            take /root/pi-busy, back up envars, last state, engine list, UI tree head
#   kit_shots.sh ui <ref>         the UI tree at <ref> (a commit fetched from the fork) for the run
#   kit_shots.sh kit V4|V5 <zss>  the kit's display, wiring and UI lines over the Pi's envars (the Pi's card, JACK and LV2
#                           lines kept; boot-only lines DISPLAY_CONFIG FRAMEBUFFER DISPLAY_KERNEL_OPTIONS skipped), the
#                           snapshot as last state, zynthian restarted
#   kit_shots.sh shot <name>      the kit's screen (W x H at the origin of :0) to $D/<name>.png
#   kit_shots.sh cuia <A> [args]  a CUIA by OSC
#   kit_shots.sh end              everything put back, zynthian + jack2 active, lock released
#
# BAR=qualified-only|warn-on-crashes|load-all with `kit` sets ZYNTHIAN_PLUGIN_BAR for the run. A snapshot naming a PH
# plugin the engine list lacks ("Engine 'PH/sfizz' not found!") needs zynthian_lv2.generate_engines_config_file()
# first; `end` puts the list back. 2026-12-03: the first zynthian restart left jackd refusing clients ("CheckRes
# error"): `systemctl restart jack2`, then `kit` again.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
set -u
D=${KIT_SHOTS_DIR:-/root/kit-shots}; B=$D/backup; E=/zynthian/config/zynthian_envars.sh; L=/zynthian/zynthian-my-data/snapshots/last_state.zss
UI=/zynthian/zynthian-ui; KITS=/zynthian/zynthian-sys/config
mkdir -p $D
case "$1" in
begin)
  [ -e /root/pi-busy ] && { echo "BUSY: $(cat /root/pi-busy)"; exit 75; }
  printf 'holder: %s, zynthian docs kit pictures V4/V5 (zynthian restarts, envars swapped, restored after)\nsince: %s\n' \
    "${HOLDER:-linuxnow-kit-shots}" "$(date -u +%FT%TZ)" > /root/pi-busy
  mkdir -p $B; cp -a $E $L /zynthian/config/engine_config.json $B/
  git -C $UI rev-parse HEAD > $B/ui-head; git -C $UI status --porcelain > $B/ui-status
  echo "BEGIN ui $(cat $B/ui-head | cut -c1-8), backup $B";;
ui)
  git -C $UI fetch -q openmixer "$2" && git -C $UI -c user.name=shots -c user.email=shots@localhost checkout -q --detach \
    "$(cat $B/ui-head)" && git -C $UI -c user.name=shots -c user.email=shots@localhost merge -q --no-edit FETCH_HEAD \
    && echo "UI $(git -C $UI log -1 --format='%h %s' | cut -c1-80)";;
kit)
  k=$2; f=$KITS/zynthian_envars_$k.sh; [ -f "$f" ] || { echo "no kit $k"; exit 2; }
  { grep -v -E '^export (DISPLAY_|ZYNTHIAN_UI_|ZYNTHIAN_WIRING_|ZYNTHIAN_KIT_VERSION|FRAMEBUFFER)' $B/zynthian_envars.sh
    grep -E '^export (DISPLAY_|ZYNTHIAN_UI_|ZYNTHIAN_WIRING_|ZYNTHIAN_KIT_VERSION)' "$f" \
      | grep -v -E '^export (DISPLAY_CONFIG|DISPLAY_KERNEL_OPTIONS|ZYNTHIAN_UI_DIR)='
    [ -n "${BAR:-}" ] && echo "export ZYNTHIAN_PLUGIN_BAR=\"$BAR\""; } > $E
  echo "KIT $k: $(grep -E '^export (ZYNTHIAN_KIT_VERSION|DISPLAY_WIDTH|DISPLAY_HEIGHT|ZYNTHIAN_WIRING_LAYOUT|ZYNTHIAN_UI_FONT_SIZE|ZYNTHIAN_PLUGIN_BAR)=' $E | cut -c8- | paste -sd' ')"
  systemctl stop zynthian; [ -n "${3:-}" ] && cp "$3" $L; systemctl start zynthian
  for _ in $(seq 90); do journalctl -u zynthian --since "-3min" -o cat | grep -q -E 'Starting|STARTUP|Loading last state|Restoring' && break; sleep 1; done
  sleep ${WAIT:-45}; echo "zynthian $(systemctl is-active zynthian)";;
shot)
  . $E; out=$D/$2.png
  DISPLAY=:0 XAUTHORITY=$(ls -t /tmp/serverauth.* | head -1) import -window root -crop "${DISPLAY_WIDTH}x${DISPLAY_HEIGHT}+0+0" +repage "$out" \
    && echo "SHOT $out $(identify -format '%wx%h' "$out")";;
cuia)
  shift; a=$1; shift; oscsend localhost 1370 "/CUIA/$a" ${1:+"$@"}; sleep ${PAUSE:-1.5};;
end)
  systemctl stop zynthian
  cp -a $B/zynthian_envars.sh $E; cp -a $B/last_state.zss $L; cp -a $B/engine_config.json /zynthian/config/
  git -C $UI checkout -q --detach "$(cat $B/ui-head)"
  systemctl start zynthian; sleep 20
  systemctl is-active jack2 >/dev/null || systemctl start jack2
  echo "RESTORED ui $(git -C $UI rev-parse --short HEAD) status-same=$(git -C $UI status --porcelain | cmp -s - $B/ui-status && echo yes || echo NO) envars-same=$(cmp -s $B/zynthian_envars.sh $E && echo yes || echo NO) zynthian=$(systemctl is-active zynthian) jack2=$(systemctl is-active jack2) card=$(grep -o 'hw:CODEC' $E | head -1)"
  rm -f /root/pi-busy; echo "lock $([ -e /root/pi-busy ] && echo held || echo free)";;
esac
