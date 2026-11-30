# tools/shots: screenshots of the control screens, in one command

`tools/shots/capture.sh` takes pictures of the UI's own control screens for real OpenMixer plugins. It uses
`zyngui/zynthian_gui_control.py` and its four controllers, and the plugin panel's screen (`zynthian_widget_omx_panel`).
Everything runs in a container: real Tk on Xvfb, jackd (dummy), plugin-hostd, and optionally a signal for the RTA. The
pictures are those of `docs/openmixer-panels-on-zynthian.md`, and the docs and every lane compare against them.

```
tools/shots/capture.sh --plugins "eq8 delay" --sizes "480x320 800x480" --looks "stock vintage" --out /tmp/shots
xdg-open /tmp/shots/index.html
```

Run it on a build host, never on the machine that runs the console. A run is one container per wiring x size x look
(x RTA mode x signal), each about a minute.

## The docs' pictures, in one command

`tools/shots/docs-set.sh` takes every picture of `docs/openmixer-panels-on-zynthian.md`: it runs capture.sh for each
set (main, v5, strip, rta, sines) at the values of `docs-values.json` (the channel strip at zynthian-sys's example
snapshot), copies each picture to its name under `docs/panels/` and builds the three RTA montages again (`crops.sh`,
in the image's ImageMagick). A picture no set takes (the `-wide`, brass and `tk/` ones) is left and listed.

```
tools/shots/docs-set.sh --sys ../zynthian-sys --music ~/music/public-domain.ogg \
  --channels "staging devel/devel-wave-2026-11-30-n20"
```

`copy` alone takes nothing: it copies again from an `--out` that holds the runs.

## What it does

1. **The image.** `Containerfile` is Debian trixie (the Zynthian's base) with:
   - the OpenMixer apt channels given by `--channels`, each one more source; apt takes each package's highest version
     among them;
   - the packages the screens draw with: plugin-hostd, omx-panel, omx-plugins-clap, omx-clap-host and the Python
     clients;
   - Xvfb and ImageMagick to take the display.

   `--debs DIR` adds the `.deb` files in DIR to the same apt transaction, for a package not yet published or one a
   channel lacks for this architecture. The image is tagged by the hash of the Containerfile, the channels and the
   overlay, so it is built once and reused. `--image TAG` uses an image you already have.
2. **One run.** `inside.sh` runs in the container: Xvfb, jackd, plugin-hostd (`require_pins 0`, because a container has
   no qualification records), then `tools/panel_screens.py` with the settings below. With `--sig`, `siggen.py` also
   plays the signal into the plugin.
3. **The index.** `index.py` writes `index.html` with one section per run and a caption per picture (the page's title
   and its four controls). Each run's log is linked beside it.

The tree under test is mounted read-only at its own path (`--ui`, default this tree). A linked worktree's repository is
mounted too. The vintage look comes from zynthian-sys's preset (`--sys <zynthian-sys tree>`, default
`../zynthian-sys`, or `--preset <file>`).

## Options

| option | default | what |
|---|---|---|
| `--plugins "eq8 comp"` | the seven omx plugins | `clap:/usr/lib/clap/omx-<p>.clap#org.openmixer.<p>` each |
| `--uris "..."` | | any plugin URIs instead |
| `--snapshot F.zss` | | the snapshot's PH processors, set to its values (the channel-strip example) |
| `--sizes` | `480x320 800x480` | the display sizes |
| `--looks` | `stock vintage` | `ZYNTHIAN_UI_LOOK` |
| `--wirings` | `V4` | `V4` (knobs at the corners), `V5` (knobs at the right side, Z2) |
| `--rta "post pre both delta"` | | the RTA under a curve, per mode (`delta` is both with the difference) |
| `--sig "music=wav:/x.ogg sine1k=sine:1000 pink=pink"` | | the signals the RTA pictures play, by tag |
| `--values F.json` | | `{"omx-eq8": {"symbol": value}}` set through the engine and read back |
| `--out DIR` | `$HOME/Devel/audio/scratch/zynthian-screens/<time>` | pictures, `logs/`, `index.html` |
| `--channels` | `staging` | e.g. `"staging devel/devel-wave-2026-11-27-n3"` |
| `--debs DIR` | | an overlay of `.deb` files |
| `--image TAG` | | skip the build and use this image |
| `--door LIB` | | another build of omx-dsp's meter view door, `libomxdsp-view.so.0` (`ZYNTHIAN_OMX_METER_VIEW`) |
| `--env NAME=VALUE` | | any other variable for the run, e.g. `TIMING_REPORT=1` |
| `--script F` | `tools/panel_screens.py` | another script of the same harness: `tools/pi/look_timing.py` times the look (`tools/pi/README.md`) |
| `--dump` | | print every controller and each curve's reply |
| `--dry-run` | | list the runs and take nothing |

Pictures are named `<plugin>-<W>x<H>-<look>-[rta-<mode>-]<page>-<title>.png` in `<out>/<wiring>-<size>-<look>[-rta-<mode>-<tag>]/`.
The exit status is 1 when any run's pytest failed. The log names the page it stopped on.

## Examples

```
# the RTA under omx-eq8 with music, 800x480, both looks, V4 and V5
tools/shots/capture.sh --plugins eq8 --sizes 800x480 --wirings "V4 V5" --rta "post both delta" \
  --sig "music=wav:$HOME/music/public-domain.ogg"

# the channel-strip example snapshot
tools/shots/capture.sh --snapshot ../zynthian-sys/examples/channel-strip/004-Channel\ strip\ \(omx-strip\).zss

# omx-comp's meters through a meter view door built from an omx-dsp tree (before the channel serves libomxdsp-view0)
tools/shots/capture.sh --plugins comp --door ../omx-dsp/build/view-door/libomxdsp-view.so.0 --out /tmp/shots-tk
```

## Known, 2026-11-28

No channel carries `omx-plugins-clap` for amd64 (staging has 0.21.1 for arm64 only), so on x86 the plugins come from an
overlay: `--debs` with omx-plugins' debs. The devel waves also need plugin-hostd 0.22.4 and omx-clap-host 0.36.0, so
the run of the pictures in `docs/` was:

```
tools/shots/capture.sh --channels "staging devel/devel-wave-2026-11-27-bc2 devel/devel-wave-2026-11-27-n3" \
  --debs <a directory of those debs> ...
```
