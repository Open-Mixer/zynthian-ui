# tools/pi: proofs run on the Pi, by hand

Every script here runs on a real device (or a build host as a smoke run) and is not collected by CI.

| script | what it proves |
|---|---|
| `look_timing.py` | how long the look takes to draw: per-update p50/p99/max of a controller, of the plot task, of the plugin panel's refresh, and the knob face's build time (docs/ui-look-tk-widgets.md, zynthian-ui#93) |
| `drawn_panel_on_the_pi.py` | the drawn plugin panel on the Pi |
| `blit_per_frame_on_the_pi.py` | the renderer's blit per frame (docs/blit-per-frame-on-the-pi.md) |
| `pages_on_the_pi.py` | the controller pages of a real plugin against `omx-panel describe --pages` |
| `panel_gestures_on_the_pi.py` | the panel's gestures on the device |

## look_timing.py

It reuses `tools/panel_screens.py`'s harness: the UI's own control screen over a real plugin in plugin-hostd. For each
plugin, on its first page, it times:

- **controller**: each of the page's controllers is turned through `TIMING_N` (200) values. The clock covers that
  controller's plot and Tk's idle drawing. Budget: p99 under 1 ms.
- **plot-task**: the same values through the whole plot task (`plot_zctrls`: the page's controllers and its widget).
  Reported only.
- **face**: the knob's PIL face built from a cold cache, 10 times, at the controller's size (vintage). **face-photo**:
  its conversion to a Tk photo. Both reported only.
- **panel**: a plugin with its own panel screen. One of its controls is turned through 200 values, and the clock covers
  the widget's `refresh_gui` and Tk's drawing. Budget: p99 at most one display frame, 16.7 ms.

Each measure prints a `TIMING {json}` line, and all of them go to `$OUT/timing-<W>x<H>-<look>.json`. A measure over its
budget fails the run and is named. `TIMING_REPORT=1` reports and never fails; use it for a baseline, or on a loaded
build host.

### On x86 (the smoke run)

```
tools/shots/capture.sh --script tools/pi/look_timing.py --plugins "comp eq8" --sizes 800x480 \
  --preset <zynthian-sys>/config/ui-looks/vintage.sh --env TIMING_REPORT=1 --out /tmp/timing
grep -h ^TIMING /tmp/timing/logs/*.log
```

Add `--env PANEL_DRAW=image` to time omx-panel's renderer path, which zynthian-ui#93 stage 3 removes, for the
before/after comparison. That works only on a tree that has stage 2, where `PANEL_DRAW` exists.

### On the Pi (the owner's rig)

Stop the UI (`systemctl stop zynthian`) and keep plugin-hostd running. Run against the device's own display, or start an
Xvfb at the device's size:

```
cd /zynthian/zynthian-ui
Xvfb :9 -screen 0 1024x768x24 &
DISPLAY=:9 W=800 H=480 LOOK=vintage VINTAGE=/zynthian/zynthian-sys/config/ui-looks/vintage.sh OUT=/tmp/timing \
PHD_PORT=<plugin-hostd's port> PHD_URIS="clap:/usr/lib/clap/omx-comp.clap#org.openmixer.comp clap:/usr/lib/clap/omx-eq8.clap#org.openmixer.eq8" \
python3 -m pytest -s -o timeout=0 tools/pi/look_timing.py
```

Run it once on the base and once on the change. Compare `/tmp/timing/timing-800x480-vintage.json` between the two.
