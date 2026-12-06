#!/bin/bash
# Inside the shots image (tools/shots/Containerfile), one display size and one look: Xvfb, jackd (dummy), plugin-hostd,
# the signal generator when SIG is set, then tools/panel_screens.py (or SCRIPT, e.g. tools/pi/look_timing.py) over the zynthian-ui tree mounted at $ZUI. Every
# setting is panel_screens.py's own environment (W H LOOK WIRING OUT PHD_URIS SNAPSHOT VALUES RTA RTA_DELTA RTA_PAGES
# SETTLE DUMP VINTAGE); capture.sh sets them. The last line is "PYTEST <exit status>".
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
: "${ZUI:?the zynthian-ui tree}"
git config --global --add safe.directory '*'
mkdir -p /usr/local/share/fonts/zynthian && cp "$ZUI"/fonts/*/*.[ot]tf /usr/local/share/fonts/zynthian/ && fc-cache -f >/dev/null
Xvfb :9 -screen 0 1024x768x24 >/tmp/xvfb.log 2>&1 &
export DISPLAY=:9 JACK_NO_AUDIO_RESERVATION=1
jackd -r -d dummy -r 48000 -p 256 >/tmp/jackd.log 2>&1 &
sleep 2
export PHD_PORT=${PHD_PORT:-17556}
printf 'require_pins 0\nplacement none\n' >/tmp/phd.conf  # a container has no qualification records
plugin-hostd -p "$PHD_PORT" -f $((PHD_PORT + 1)) -c /tmp/phd.conf >/tmp/phd.log 2>&1 &
sleep 3
if [ -n "${SIG:-}" ]; then
  case "$SIG" in wav:*.ogg*) f=${SIG#wav:}; f=${f%%:*}; oggdec -Q -o /tmp/sig.wav "$f"; SIG="wav:/tmp/sig.wav${SIG#wav:$f}";; esac
  SIG="$SIG" python3 -I "$HERE/siggen.py" >/tmp/sig.log 2>&1 &
  sleep 2
fi
cd "$ZUI" || exit 2
timeout "${TIMEOUT:-900}" python3 -W ignore -m pytest -x -q -s -p no:cacheprovider -o timeout=0 ${PYTEST_EXTRA:-} \
  "${SCRIPT:-tools/panel_screens.py}" 2>&1 | grep -v '^$'
rc=${PIPESTATUS[0]}
[ -n "${SIG:-}" ] && cat /tmp/sig.log
tail -"${PHDN:-5}" /tmp/phd.log
echo "PYTEST $rc"
