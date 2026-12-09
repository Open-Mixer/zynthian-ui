# OpenMixer plugin panels on Zynthian

PH, the engine these panels run on, has its own user and admin chapter: [ph/](ph/README.md).

An OpenMixer plugin (the `omx-*` CLAP and LV2 plugins of omx-plugins) runs on Zynthian in plugin-hostd, the `PH/`
engine of this fork. Its controls reach the screen in one of two ways:

- **Controller pages.** Every plugin. omx-panel cuts the plugin's controls into pages of four, one page per screen,
  and the control screen lists the pages between the four controllers (knobs at the corners) or beside them (knobs
  on the right side, the V5's own layout, see [The V5 layout](#the-v5-layout-every-controller-on-the-right)) and puts
  the page's four controls on the knobs. The page sequence is omx-panel's one cut
  (`omx-panel describe --pages --per-page 4`, docs/panel-layout.md there): the Easy controls first, then the plugin's
  own pages, a group kept whole. When plugin-hostd runs the plugin, the pages are the ones the plugin declares (CLAP
  remote-controls), cut again at four.
- **The panel screen.** A plugin whose panel has a curve, a meter or a bar group also gets
  `zyngui/zynthian_widget_omx_panel.py` in the list's place: Zynthian's own toolkit (Tk and PIL,
  `zyngui/zynthian_omx_panel_tk.py`) draws the sections of the page's controls with their values, the curve's section
  above them on every page (plugin-hostd computes the curve from the plugin's values: `curve_bind`, `curve_points`),
  and the meters, through omx-dsp's meter view law (`libomxdsp-view.so.0`, the package `libomxdsp-view0`). omx-comp, omx-eq8, omx-geq, omx-multiband, omx-delay and omx-reverb have one; omx-strip has none and shows
  the controller pages alone.

A page is named by the labels the panel declares: `Gate`, `Gate 2/3`, `EQ: EQ 1`, `Bands: Band 1 – Band 2`. A
controller's title is its label and its unit's symbol as the contract writes it (`Trim dB`, `HPF Slope dB/oct`,
`Comp Mix %`); a control with no unit shows no unit.

## How the pictures are made

`tools/panel_screens.py` builds the UI's own control screen (`zyngui/zynthian_gui_control.py`, its four
controllers, the panel screen) on a Tk display of the Zynthian's size, adds each plugin to a real plugin-hostd
through this tree's engine, and takes every page the screen lists from the X display. Only the UI object is a
stand-in. `tools/shots/capture.sh` runs it in one command, in a container, once per wiring, size, look and RTA mode
(`tools/shots/README.md`; #166).

Every picture here was taken again on 2026-11-30 in one command, `tools/shots/docs-set.sh` (it runs capture.sh for
each set, copies each picture to its name here and builds the three RTA montages; the values every set sets are
`tools/shots/docs-values.json`), over this fork's `openmixer` 9734e23c (the Tk panel with #179 and #189 to #193), in an
image built by `capture.sh --channels "staging devel/devel-wave-2026-11-29-n12 devel/devel-wave-2026-11-29-n13
devel/devel-wave-2026-11-29-n14 devel/devel-wave-2026-11-29-n17 devel/devel-wave-2026-11-30-n18
devel/devel-wave-2026-11-30-n20"` (`localhost/zynthian-shots:1342c6280011`), with no overlay. apt takes each package's
highest version among the channels:

| Package | Version | From |
|---|---|---|
| omx-panel | 0.17.5 | staging |
| plugin-hostd | 0.23.2 | devel n17 |
| omx-clap-host | 0.37.0 | devel n20 |
| omx-plugins-clap | 0.22.5 | staging |
| omx-dsp-contract, omx-rta-read, libomxdsp-view0 (the meter view door) | 0.34.10 | devel n12 |

**omx-eq8's curve is drawn again** (plugin-hostd 0.23.2 computes it), under the RTA's spectrum too. **omx-comp,
omx-delay and omx-reverb still get no curve display**: the panel's description lists no display for them
(`displays []` in the capture log), so the transfer curve, the decay and the taps are not drawn, and omx-delay and
omx-reverb show their controller pages alone (#196). The meters are drawn through the packaged door (n12).

The looks are zynthian-sys's `config/ui-looks/stock.sh` and `vintage.sh` (zynthian-sys `openmixer` 9ababde: generated
from omx-panel's skins, zynthian-sys#51; the series' copy of `vintage.sh` holds the same values). Sizes 480x320 and 800x480 with the knobs at the corners
(`ZYNTHIAN_WIRING_LAYOUT=V4`), and 800x480 with every knob on the right (`ZYNTHIAN_WIRING_LAYOUT=V5`, the pictures
marked `z2`); the stock look unless said. Every value shown was set through
the engine and read back from plugin-hostd. The pictures under
[Wide panels](#wide-panels-a-panel-with-room-grows-omx-panel312) were taken with an unpublished omx-panel, built from
its pull request; that section says which.

The RTA pictures add a signal: a JACK client in the same container (`tools/shots/siggen.py`) plays a sine, pink noise
or music in a loop into the plugin's inputs, and `omx-rta-read` is the staging package's.

## The plugin panel drawn in Tk (zynthian-ui#93 stage 2)

Since #116 the panel screen is drawn by Zynthian's own toolkit (`zyngui/zynthian_omx_panel_tk.py`). It reads the
panel's layout as data, never as pixels, and draws a curve with its axis from the description, a matrix section as
heads x rows, a bar group as columns filled from 0 dB, and each control the way the controller is drawn: the PIL face
under vintage, the arc under stock. Each EQ band gets its handle on the curve. Stage 3 (#117) removed omx-panel's
renderer, which drew the panel before; every picture on this page is the Tk drawing, except the comparison below.
Since stage 3 a panel's meters are drawn too, through omx-dsp's meter view law (a gain reduction hangs from the top):

![omx-comp, meters, Tk](panels/tk/omx-comp-800x480-vintage-02-comp-meters.png)

The pictures below were taken with `tools/shots/capture.sh` (tools/shots/README.md) over lane/tk-panel-stage2, with
the vintage preset zynthian-sys generates (`config/ui-looks/vintage.sh`, b58e377) and plugin-hostd 0.22.4. The renderer's
picture of the same page, taken on the same tree before stage 3 removed it, is beside each one.

| Tk | omx-panel's renderer |
|---|---|
| ![omx-eq8, bands, Tk](panels/tk/omx-eq8-800x480-vintage-02-bands-band-1-band-2.png) | ![omx-eq8, bands, renderer](panels/tk/omx-eq8-800x480-vintage-02-bands-band-1-band-2-image.png) |
| ![omx-comp, V5, Tk](panels/tk/omx-comp-800x480-vintage-02-comp.png) | ![omx-comp, V5, renderer](panels/tk/omx-comp-800x480-vintage-02-comp-image.png) |

![omx-geq, stock, Tk](panels/tk/omx-geq-800x480-stock-02-geq.png)
![omx-delay taps, Tk](panels/tk/omx-delay-800x480-vintage-03-taps.png)
![omx-delay taps at 480x320, Tk](panels/tk/omx-delay-480x320-vintage-03-taps.png)

What is different from the renderer, and why:

- **Meters.** Each meter is drawn through omx-dsp's view law (owner ruling Q6, the door `libomxdsp-view.so.0`), and
  labelled by its own words, read upwards beside its bar (`compGr`, `compIn`, `compOut`, `compKey`), cut with an
  ellipsis where the bar is shorter than the label (#189). One reader decides which way a meter goes, omx-dsp's
  declaration: a gain reduction hangs from the top. A stereo meter reads the louder of its two channels (#163).
- **At 480x320 a cell drops its value text, then its label,** when it is too short for them. The four controllers
  around the panel still carry the values.
- **The layout uses Zynthian's own numbers:** the curve on top, then the sections, then the meters at the right. It
  does not use omx-panel's geometry.

## omx-strip, the channel strip, page by page

omx-strip is the console's channel strip in one plugin: input, filters, gate, a parametric EQ of up to 32 bands
(four shown at start, `EQ Bands`), compressor, and the order of the blocks. It has the most control groups of the
omx plugins. It has no curve or meter, so Zynthian shows it as controller pages. The page list, at 480x320, with
zynthian-sys's channel-strip example loaded (`examples/channel-strip`, set for a voice):

![omx-strip: the page list](panels/omx-strip-480x320-stock-home.png)

| Page | The four controls | What the group does |
|---|---|---|
| Easy | Trim dB, HPF Freq Hz, HPF Slope dB/oct, LPF Freq Hz | The controls a quick setup needs, as the plugin declares its Easy page: the input trim, the high-pass frequency and slope, the low-pass frequency. |
| Input | Input | The input stage on or off (its trim is on the Easy page). |
| Filters | Filters, HPF, LPF, LPF Slope dB/oct | The high-pass and low-pass filters: the block on, each filter on, the low-pass slope. |
| Gate, Gate 2/3, Gate 3/3 | Gate, Threshold dB, Ratio, Range dB; Attack ms, Release ms, Knee Start dB, Knee End dB; Hold ms, Hysteresis dB | The noise gate: on, where it opens, how hard and how far it closes, how fast, its soft knee, how long it holds open and the gap between opening and closing. |
| EQ: EQ 1, EQ: EQ 1 2/2 | EQ, EQ Bands, EQ 1 Type, EQ 1 Freq Hz; EQ 1 Gain dB, EQ 1 Q, EQ 1 | The EQ on, how many bands it has, then band 1: its shape (low shelf, bell, high shelf...), frequency, gain, width, on. |
| EQ: EQ 2 ... EQ: EQ 4 2/2 | Type, Freq Hz, Gain dB, Q; on | Bands 2 to 4, the same five controls each. A band past `EQ Bands` has no page. |
| Comp, Comp 2/3, Comp 3/3 | Comp, Threshold dB, Ratio, Knee dB; Attack ms, Release ms, Makeup dB, Kind; Mix %, Detector Oversampling | The compressor: on, where and how hard it works, its knee, how fast, the gain it gives back, its kind, the dry/wet mix, the detector's oversampling (Auto, Off, 4x). Kind is Compressor or Limiter. |
| Order | Order | The order the five stages run in: 0 is the console's own, input > filters > gate > EQ > comp; 1 to 119 every other order (omx-plugins docs/omx-strip-modgui.md). |

| | |
|---|---|
| ![Easy](panels/omx-strip-480x320-stock-00-easy.png) | ![Input](panels/omx-strip-480x320-stock-01-input.png) |
| ![Filters](panels/omx-strip-480x320-stock-02-filters.png) | ![Gate](panels/omx-strip-480x320-stock-03-gate.png) |
| ![Gate 2/3](panels/omx-strip-480x320-stock-04-gate-2-3.png) | ![Gate 3/3](panels/omx-strip-480x320-stock-05-gate-3-3.png) |
| ![EQ: EQ 1](panels/omx-strip-480x320-stock-06-eq-eq-1.png) | ![EQ: EQ 1 2/2](panels/omx-strip-480x320-stock-07-eq-eq-1-2-2.png) |
| ![EQ: EQ 2](panels/omx-strip-480x320-stock-08-eq-eq-2.png) | ![EQ: EQ 2 2/2](panels/omx-strip-480x320-stock-09-eq-eq-2-2-2.png) |
| ![EQ: EQ 3](panels/omx-strip-480x320-stock-10-eq-eq-3.png) | ![EQ: EQ 3 2/2](panels/omx-strip-480x320-stock-11-eq-eq-3-2-2.png) |
| ![EQ: EQ 4](panels/omx-strip-480x320-stock-12-eq-eq-4.png) | ![EQ: EQ 4 2/2](panels/omx-strip-480x320-stock-13-eq-eq-4-2-2.png) |
| ![Comp](panels/omx-strip-480x320-stock-14-comp.png) | ![Comp 2/3](panels/omx-strip-480x320-stock-15-comp-2-3.png) |
| ![Comp 3/3](panels/omx-strip-480x320-stock-16-comp-3-3.png) | ![Order](panels/omx-strip-480x320-stock-17-order.png) |

At 800x480 with the knobs at the corners the list is wider and the knobs larger (the V5's own layout puts all four
on the right: [The V5 layout](#the-v5-layout-every-controller-on-the-right)):

![omx-strip at 800x480: the page list](panels/omx-strip-800x480-stock-home.png)
![omx-strip at 800x480: EQ: EQ 1](panels/omx-strip-800x480-stock-06-eq-eq-1.png)

With the OpenMixer vintage look (zynthian-sys `config/ui-looks/vintage.sh`) this fork draws the controllers itself,
in Tk and PIL (#114): a knob with its tick ring, rim, knurl and pointer, a switch (and a choice of two) as a pill, a
longer choice as a strip. Every proportion of that drawing is a token of the look (#155), so a new skin changes it
without code (see [The looks](#the-looks-stock-vintage-and-a-new-skin)):

| | |
|---|---|
| ![omx-strip, vintage look: Gate](panels/omx-strip-480x320-vintage-03-gate.png) | ![omx-strip, vintage look, 800x480: Gate](panels/omx-strip-800x480-vintage-03-gate.png) |

## What changed on these screens on 2026-11-30

- **No word is broken** in a controller's value or title (#193): a word wider than its place keeps its own width, up
  to the widget's, instead of Tk cutting it (`Compressor`, not `Compresso r`; `Detector Oversampling` whole), and a
  wide value stays on its widget on the V5 layout. omx-comp's Comp page at 480x320 and with every knob on the right:

  ![omx-comp: Comp, 480x320](panels/omx-comp-480x320-stock-02-comp.png)
  ![omx-comp: Comp, V5, vintage](panels/omx-comp-800x480-z2-vintage-02-comp.png)
- **The vintage knob fits its widget** (#192): the face ends 2 px above the widget's bottom, so the bottom row's knob
  is whole, and the value is centred on the face and fitted to its cap (`KNOB_CAP`, a look token):

  ![omx-strip, vintage, 800x480: Gate](panels/omx-strip-800x480-vintage-03-gate.png)
- **Meters labelled by their words, one reader of their direction** (#189, above).
- **A bar group paints only with touch and pen** (#190): a mouse drag moves the bar it pressed and paints no other,
  as omx-panel's declaration has it (`paintWithMouse` off); omx-geq's 31 bands and the drawbars follow it.
- **Controller pages from the descriptions store** (#191): the PH engine cuts a plugin's pages with
  `omx-panel describe --stored` over the store's entry, so Zynthian reads the pages and does not derive them.
- **The panel takes touch only while its screen is shown** (#179): a swipe on the processor's options, which leave
  the panel under them, no longer moves the panel.

## Parameter groups: how a plugin's controls reach the knobs

Every plugin's controls are cut into **pages of four**, one page per screen, in one order: the **Easy** page first
(the controls a quick setup needs, as the plugin declares them), then the plugin's own **sections** (`Gate`, `EQ: EQ 1`,
`Comp`, `Split`), each kept whole. A section with more than four controls goes on over pages counted `n/m`
(`Gate`, `Gate 2/3`, `Gate 3/3`). A section with an inner group is named by both (`EQ: EQ 1`, `Bands: Band 1 – Band 2`).

On the encoders: in the page list, the **select** knob moves through the pages and a press opens the page; on a page
the **four knobs** move the four controls in the order the page shows them (top left, bottom left, top right, bottom
right with the knobs at the corners; top to bottom with every knob on the right). **Back** returns to the list. A
touch on a control selects it, a drag moves it.

The pictures below were taken with the values set through the engine and read back from plugin-hostd, not at the
plugin's defaults (omx-strip's are the channel-strip example's).

### omx-strip: every kind a controller page holds

omx-strip has no curve or meter, so it is controller pages alone. Each controller is drawn by its kind:

| Kind | What it shows | omx-strip example |
|---|---|---|
| a **knob** (a continuous value) | the value with its unit's symbol and an arc for where it stands in its range | Gate Threshold dB at -50.0, Gate Range dB at -30.0 |
| a **switch** (on/off) | `on` or `off`, the arc full or empty | Gate on, EQ on |
| a **choice** (an enumeration) | the chosen word | EQ 1 Type `Low Shelf` |
| a **count** (a whole number) | the number | EQ Bands 4, Order 0 |

| | |
|---|---|
| ![omx-strip: the page list](panels/omx-strip-480x320-stock-home.png) | ![omx-strip: Easy](panels/omx-strip-480x320-stock-00-easy.png) |
| ![omx-strip: Gate, a switch and three knobs](panels/omx-strip-480x320-stock-03-gate.png) | ![omx-strip: EQ: EQ 1, a switch, a count, a choice and a knob](panels/omx-strip-480x320-stock-06-eq-eq-1.png) |
| ![omx-strip: Order, the last page](panels/omx-strip-480x320-stock-17-order.png) | ![omx-strip at 800x480: the page list](panels/omx-strip-800x480-stock-home.png) |

With the OpenMixer vintage look the four controllers are this fork's Tk drawing:

![omx-strip, vintage look, 800x480: Gate](panels/omx-strip-800x480-vintage-03-gate.png)

### The panel's drawn groups, on other plugins

A plugin whose panel has a curve, a meter or a bar group shows the panel screen in the list's place: the page's
four controls are still on the knobs, and the panel draws the page's section with the groups the plugin declares.

| Group | What it shows | Plugin | Picture |
|---|---|---|---|
| **meters** | a level per meter, with its range (`-60 to 6 dBFS`) and its name; gain-reduction meters fill from the top of their range | omx-comp (four), omx-multiband (five) | ![omx-comp: Easy](panels/omx-comp-480x320-stock-00-easy.png) |
| **a bar group** | a row of faders, one per member of the group, each with its value under it | omx-geq (31 bands), omx-multiband (the crossovers) | ![omx-geq: Geq](panels/omx-geq-480x320-stock-02-geq.png) ![omx-multiband: Split](panels/omx-multiband-480x320-stock-02-split.png) |
| **a curve display** | what the plugin does to the signal, computed from its values (see Curves below) | omx-eq8, omx-comp, omx-reverb, omx-delay | ![omx-eq8: Bands: Band 1 – Band 2](panels/omx-eq8-480x320-stock-02-bands-band-1-band-2.png) |
| **switches and choices on the panel** | a switch as a toggle, a choice as a button with its word | omx-comp's Kind, Detector Oversampling | ![omx-comp: Comp](panels/omx-comp-480x320-stock-02-comp.png) |

At 800x480 the same panels, larger:

| | |
|---|---|
| ![omx-geq at 800x480](panels/omx-geq-800x480-stock-02-geq.png) | ![omx-multiband at 800x480: Split](panels/omx-multiband-800x480-stock-02-split.png) |
| ![omx-comp at 800x480: Easy](panels/omx-comp-800x480-stock-00-easy.png) | ![omx-eq8 at 800x480](panels/omx-eq8-800x480-stock-02-bands-band-1-band-2.png) |

## Curves

A curve display draws what the plugin does, computed by plugin-hostd from the plugin's values as they are now
(`curve_bind`, `curve_points`): it moves as a knob moves. The word `modelled` in its corner says it is computed from
the values, not measured. The curve kinds the panels declare (omx-panel's `eq_response`, `transfer_curve` and
`time_response`; its other display kinds, `meter` and `gain_reduction_bar`, are meters):

| Kind | Plugin, values set | The x axis | The y axis | Picture (480x320, 800x480) |
|---|---|---|---|---|
| **EQ response** (`eq_response`) | omx-eq8: HPF on at 40 Hz; band 1 low shelf 100 Hz +6 dB; band 4 bell 400 Hz -9 dB Q 1.5; band 6 bell 2500 Hz +9 dB; band 8 high shelf -6 dB | frequency, 20 Hz to 20 kHz on a log axis | gain in dB, 0 dB in the middle | ![omx-eq8](panels/omx-eq8-480x320-stock-02-bands-band-1-band-2.png) ![omx-eq8, 800x480](panels/omx-eq8-800x480-stock-02-bands-band-1-band-2.png) |
| **transfer curve** (`transfer_curve`) | omx-comp: threshold -30 dB, ratio 6, knee 12 dB, makeup 6 dB | the input level in dB | the output level in dB; the thin diagonal is 1:1, the curve bends under it past the threshold, softly across the knee | ![omx-comp](panels/omx-comp-480x320-stock-02-comp.png) ![omx-comp, 800x480](panels/omx-comp-800x480-stock-02-comp.png) |
| **time response, a decay** (`time_response`) | omx-reverb: Hall, size 0.9, damping 0.3, predelay 30 ms, low cut 100 Hz | time in ms from the input | level in dB, from 0 down to the -60 dB floor: silence until the predelay, then the tail falling to the floor | ![omx-reverb](panels/omx-reverb-480x320-stock-01-reverb.png) ![omx-reverb, 800x480](panels/omx-reverb-800x480-stock-01-reverb.png) |
| **time response, taps** (`time_response`) | omx-delay: 3 taps, time 400 ms, feedback 0.5, tap 2 gain 0.8 | time in ms from the input | each tap's level in dB, a stem from the floor, dimmer as the tone darkens it, with its leg's letter in ping-pong | ![omx-delay](panels/omx-delay-480x320-stock-03-taps.png) ![omx-delay, 800x480](panels/omx-delay-800x480-stock-03-taps.png) |

omx-multiband draws no curve: its split is a bar group of crossovers and its bands are gain-reduction meters (above).
The reverb with the vintage look, at 800x480:

![omx-reverb, vintage look, 800x480](panels/omx-reverb-800x480-vintage-01-reverb.png)

## RTA: the measured spectrum under a curve

Under an EQ response the panel draws the **measured spectrum** of the plugin's signal, the console's real-time
analyser: the curve says what the EQ is set to do, the spectrum shows what the audio is. Today omx-eq8 is the plugin
whose panel takes one (an `eq_response` display); a transfer curve or a time response has no frequency axis and takes
none.

While the panel is shown, `omx-rta-read` runs as the panel's child: it connects to the plugin's JACK ports (it only
listens, it never feeds the mix), and ten times a second it writes the levels of log-spaced bands, which the panel
hands to the renderer. When the panel is hidden the reader is stopped. The display then takes the console analyser's
axes: frequency 20 Hz to 20 kHz on a log axis, level in dBFS on the window omx-dsp declares in `rta.json` (today -72 to 0
dBFS, a graticule line every 12 dB).

The four modes are the console's:

| Mode | What is drawn |
|---|---|
| **post** | what the plugin gives: the output's spectrum, filled. The default. |
| **pre** | what the plugin is given: the input's spectrum, filled. |
| **both** | the output filled, the input as a dim line over it: where the fill stands above the line the EQ boosts, under it it cuts. |
| **delta** | the output's level less the input's, per band, as bars about the middle of the window: up in the boost colour where the output is louder, down in the cut colour where it is quieter, flat in the off colour within omx-dsp's deadband. |

Under the modes, **Draw** chooses how the spectrum is drawn: **bars** (the default), a bar per band as in the
pictures below, or **line**, a line joining the band levels. The reader gives log-spaced bands, so the line joins
those; it is no full-FFT trace. The line takes the text grey, apart from the red EQ curve; as a line, delta runs about
the middle in the boost and cut colours (flat within the deadband), and both draws the output as the line with the
input dashed over it.

Music through omx-eq8 (its curve set as in Curves above), at 800x480; the whole screen, then the display alone,
enlarged twice, in the four modes top to bottom:

| | |
|---|---|
| ![post](panels/omx-eq8-800x480-stock-rta-music-post.png) | ![pre](panels/omx-eq8-800x480-stock-rta-music-pre.png) |
| ![both](panels/omx-eq8-800x480-stock-rta-music-both.png) | ![delta](panels/omx-eq8-800x480-stock-rta-music-delta.png) |

![the four modes, music, the display enlarged](panels/omx-eq8-rta-music-modes.png)

At 480x320 (post, delta), and with the vintage look (both, 800x480):

![post at 480x320](panels/omx-eq8-480x320-stock-rta-music-post.png)
![delta at 480x320](panels/omx-eq8-480x320-stock-rta-music-delta.png)
![both, vintage look, 800x480](panels/omx-eq8-800x480-vintage-rta-music-both.png)

**The frequency axis, proved with sines.** A sine is one peak at its frequency. With omx-eq8 flat, a sine at 100 Hz,
1 kHz and 10 kHz (-12 dBFS) gives one peak each, at the point of the log axis where that frequency falls (the three
displays below, enlarged, top to bottom). Below a few hundred Hz a band is narrower than the analyser's resolution, so
a low sine lights a few neighbouring bands (the 100 Hz peak is wider).

![sines at 100 Hz, 1 kHz and 10 kHz](panels/omx-eq8-rta-sine-axis.png)

| | | |
|---|---|---|
| ![100 Hz](panels/omx-eq8-800x480-stock-rta-sine-100.png) | ![1 kHz](panels/omx-eq8-800x480-stock-rta-sine-1k.png) | ![10 kHz](panels/omx-eq8-800x480-stock-rta-sine-10k.png) |

Pink noise (equal energy per octave) shows the EQ's shape in the spectrum itself: post, and the delta, where the
boost around 2.5 kHz is in the boost colour and the cuts (around 400 Hz, under the 40 Hz high-pass, above 12 kHz) in
the cut colour:

| | |
|---|---|
| ![pink noise, post](panels/omx-eq8-800x480-stock-rta-pink-post.png) | ![pink noise, delta](panels/omx-eq8-800x480-stock-rta-pink-delta.png) |

![the four modes, pink noise, the display enlarged](panels/omx-eq8-rta-pink-modes.png)

**What it needs.** `omx-rta-read`, the package of that name built from omx-dsp, installed where the UI finds it on
`PATH` (`ZYNTHIAN_OMX_RTA_READ` names another); omx-dsp's `rta.json` in the contract directory (omx-dsp-contract);
omx-panel's renderer. Without the reader, or without `rta.json`, the curve is drawn with no spectrum and the reason
is logged once. The reader reads the plugin's own JACK client: a plugin that shares one client with others in a
grouped chain shows the input only if it is first, the output only if it is last, and no spectrum in the middle
("no spectrum inside a grouped chain").

**Switching the mode.** The mode is chosen in the processor's options, the menu the panel's long press (`more`)
and the control screen's menu open: under **Spectrum** it lists Post, Pre, Both and Delta, the shown one checked, the
way Compare lists its slots. Choosing one restarts the reader with the taps the new mode shows on the panel's next
refresh (the control screen keeps its panel under the options). The section is listed only for a processor whose panel shows a spectrum (a display that takes one, a reader
that started); a panel with no spectrum lists none. The mode is the processor's: a snapshot keeps it beside the
Compare slots (the engine's extended config, `rta`), and a processor that never chose one shows **post**. The
**Draw** rows (Draw bars, Draw line) follow the modes the same way; a snapshot keeps a line as `rta_draw`. The
screenshot tool chooses each mode the same way (`RTA=pre|post|both`, `RTA_DELTA=1`): it opens the options and picks
the row. The options as it opens them, with the cursor on the row it is about to choose and the shown mode still
checked (here Post shown, Pre and Delta about to be chosen); the right side says what the row under the cursor
shows:

| | |
|---|---|
| ![the options, the cursor on Spectrum pre](panels/omx-eq8-800x480-stock-rta-options-pre.png) | ![the options, the cursor on Spectrum delta](panels/omx-eq8-800x480-stock-rta-options-delta.png) |

## The V5 layout: every controller on the right

Zynthian has two layouts for the four controllers. The pictures above (and every 480x320 one) put two on the left and
two on the right of the list or the panel: **knobs at corners**. A V5 shows its own layout out of the box: **knobs at
right side**, the four stacked top to bottom on the right, each a quarter of the screen wide (200 px at 800x480), and
the list or the panel filling the rest on the left.

The setting is `ZYNTHIAN_UI_GRAPHIC_LAYOUT`, in the web configurator under Interface > UI Options, **Controller
widgets layout** (an advanced setting):

| Choice | Value | Layout |
|---|---|---|
| Auto | empty | knobs at right side when `ZYNTHIAN_WIRING_LAYOUT` begins with `Z2`, `V5` or `TOUCH_ONLY`, knobs at corners otherwise |
| Knobs at corners (V1-V4) | `V4` | two controllers left, two right, the list or the panel between them |
| Knobs at right side (Z2, V5, MINI) | `Z2` | all four on the right |

`zyngui/zynthian_gui_config.py` reads it; zynthian-sys's `config/zynthian_envars_V5.sh` (and `_V5_pi5.sh`) set
`ZYNTHIAN_WIRING_LAYOUT="V5"` and leave the layout empty, so a V5 is on Auto and shows the knobs on the right. The
controllers are always on the right side in this layout; there is no left variant. (Touch Navigation, on the same
page, puts the touch-only units' on-screen keypad at the left or the right; it does not move the controllers.) On the
encoders the four knobs move the page's four controls top to bottom.

The pictures marked `z2` were taken with `ZYNTHIAN_WIRING_LAYOUT=V5` and no layout set, as a V5 runs, the values set
and read back as above. The page list and a controller page:

| | |
|---|---|
| ![omx-strip, knobs at right side: the page list](panels/omx-strip-800x480-z2-stock-home.png) | ![omx-strip, knobs at right side: Gate](panels/omx-strip-800x480-z2-stock-03-gate.png) |

The panel has about 600 px of width instead of about 430, and a panel whose height allows it lays more controls in a
row: omx-comp's section takes eight knobs a row where the corners layout takes six, omx-geq's bars eight where it takes
seven. A panel that is tall for its width (omx-multiband's five bands, omx-delay's Taps) is drawn at the same size as
in the corners layout and leaves the rest of the width dark with the published omx-panel; omx-panel#312 fills it
(see [Wide panels](#wide-panels-a-panel-with-room-grows-omx-panel312)).

| | |
|---|---|
| ![omx-comp, knobs at right side: Easy, a transfer curve and four meters](panels/omx-comp-800x480-z2-stock-00-easy.png) | ![omx-geq, knobs at right side: Geq, a bar group](panels/omx-geq-800x480-z2-stock-02-geq.png) |
| ![omx-eq8, knobs at right side: an EQ response](panels/omx-eq8-800x480-z2-stock-02-bands-band-1-band-2.png) | ![omx-reverb, knobs at right side: a decay](panels/omx-reverb-800x480-z2-stock-01-reverb.png) |
| ![omx-delay, knobs at right side: Taps](panels/omx-delay-800x480-z2-stock-03-taps.png) | ![omx-multiband, knobs at right side: Easy](panels/omx-multiband-800x480-z2-stock-00-easy.png) |

The RTA, music through omx-eq8 set as in Curves, both and delta:

| | |
|---|---|
| ![both, knobs at right side](panels/omx-eq8-800x480-z2-stock-rta-music-both.png) | ![delta, knobs at right side](panels/omx-eq8-800x480-z2-stock-rta-music-delta.png) |

With the vintage look:

| | |
|---|---|
| ![omx-strip, vintage look, knobs at right side: EQ: EQ 1](panels/omx-strip-800x480-z2-vintage-06-eq-eq-1.png) | ![omx-comp, vintage look, knobs at right side: Comp](panels/omx-comp-800x480-z2-vintage-02-comp.png) |

## Wide panels: a panel with room grows (omx-panel#312)

omx-panel's renderer lays a panel's sections in one column and scales the whole to fit the surface, never above its
natural size: with every knob on the right, omx-multiband used 260 of its 600 px and omx-delay's Taps 280. omx-panel
pull request #312 (lane/sections-flow-into-columns, omx-panel#309, the owner's ruling of 2026-11-28: when a surface has
more room the widgets get larger) changes the layout: every widget and its text grow by one factor up to the look's
`fill.maxScale` (2: a 48 px knob at most 96 px), and a panel whose height is the limiting side flows its sections,
in order, into columns.

**Not published yet.** These pictures were taken with omx-panel built from the pull request's head (1cd098a, version
0.17.6) as debs in debian trixie (`dpkg-buildpackage`, no tests run) and installed over the image above with
`tools/shots/capture.sh --debs`; everything else is as above. Left the published omx-panel 0.17.4, right the pull
request's build, 800x480, knobs on the right (V5). omx-geq's bars already fill the width and come out the same, pixel
for pixel:

| omx-panel 0.17.4 | omx-panel#312 (0.17.6, unpublished) |
|---|---|
| ![omx-multiband, 0.17.4](panels/omx-multiband-800x480-z2-stock-00-easy.png) | ![omx-multiband, #312](panels/omx-multiband-800x480-z2-stock-00-easy-wide.png) |
| ![omx-delay Taps, 0.17.4](panels/omx-delay-800x480-z2-stock-03-taps.png) | ![omx-delay Taps, #312](panels/omx-delay-800x480-z2-stock-03-taps-wide.png) |
| ![omx-comp, 0.17.4](panels/omx-comp-800x480-z2-stock-00-easy.png) | ![omx-comp, #312](panels/omx-comp-800x480-z2-stock-00-easy-wide.png) |

With the knobs at the corners the panel has about 430 px of width. There a panel whose height binds grows or flows
too: omx-delay's Taps page in two columns, omx-reverb's knobs larger, omx-multiband's Split page with its crossovers
and its meters side by side. omx-multiband's Easy page does not change (its five band rows need the width they have),
nor do omx-comp's first pages, omx-eq8, omx-geq or omx-strip: 18 of the 82 corners pictures differ from 0.17.4's.

| | |
|---|---|
| ![omx-delay Taps, 0.17.4, corners](panels/omx-delay-800x480-stock-03-taps.png) | ![omx-delay Taps, #312, corners](panels/omx-delay-800x480-stock-03-taps-wide.png) |
| ![omx-multiband Split, 0.17.4, corners](panels/omx-multiband-800x480-stock-02-split.png) | ![omx-multiband Split, #312, corners](panels/omx-multiband-800x480-stock-02-split-wide.png) |

In omx-multiband's Split page the Bands selector and the four crossover faders wrap two to a row (fader 1 beside
Bands, 2 and 3 below, 4 below them), so the faders, a row before, stand in a staircase with their values under each.
That is for omx-panel#312's review.

With the vintage look, knobs on the right:

![omx-delay Taps, #312, vintage look, knobs on the right](panels/omx-delay-800x480-z2-vintage-03-taps-wide.png)

## The looks: stock, vintage and a new skin

A look is one generated file in zynthian-sys, `config/ui-looks/<skin>.sh`, from one omx-panel skin file (zynthian-sys
`docs/ui-looks.md`, zynthian-sys#51). Under the vintage drawing every colour and proportion of the controllers is
the look's: omx-panel's demonstration skin brass (seven ticks over 300 degrees, brass knobs, wood panels, a cyan
selection) is only another file. How to make one, with these pictures and the steps, is zynthian-sys
`docs/ui-looks.md`, "Making a new look". omx-strip's Gate page, stock, vintage and brass:

| stock | vintage | brass |
|---|---|---|
| ![stock](panels/omx-strip-480x320-stock-03-gate.png) | ![vintage](panels/omx-strip-480x320-vintage-03-gate.png) | ![brass](panels/omx-strip-480x320-brass-03-gate.png) |

A plugin's panel (omx-comp's, omx-eq8's) keeps omx-panel's own skin under every look: zynthian-ui#93's stage 2 draws
it in Tk and in the look.

## The guitar-rack example: no pictures yet

zynthian-sys `examples/guitar-rack` (zynthian-sys#42) hosts Hex Chain and Hex Forge (guitaramp-suite.lv2) in
plugin-hostd. Its pictures are not taken here: the bundle is released for aarch64 only (a Raspberry Pi 4 or 5), and
plugin-hostd hosts an LV2 plugin through mod-host, which the x86-64 capture image does not carry (plugin-hostd's log:
`mod-host is not installed: the lv2 row answers its adds -502`). They wait for a run on a Pi, or an arm64 image.

## What was fixed for these pictures

Taken first on 2026-11-28 with six faults, each fixed where it was caused and the pictures taken again. On
2026-11-29 every fix below is in this fork's `openmixer` or in the packages of the image, the published ones
(omx-panel 0.17.4 carries the one-Easy-page and vertical-step fixes) or the overlay's (the protocol library rebuilt over
omx-dsp's slope-unit fix, omx-clap-host's contract-symbol fix):

- **The panel screen drew no value.** The renderer's layout names a CLAP control by its contract symbol
  (`thresholdDb`) and gives the parameter number in `param`; the panel screen keyed the engine's controllers as
  `p<number>`, so no control was bound. It joins them by `param` now (this fork, lane/omx-panel-join-by-param).
- **No curve was drawn.** The engine binds a curve by the description's symbols (`threshold=thresholdDb:dB`), and
  omx-clap-core's host took a CLAP parameter by its number only (-103); it takes the symbol the plugin's parameter
  contract keeps now (omx-clap-core lane/param-of-contract-symbol). And `curve_points` answers a marks word after
  the count, which this fork read as the first point (lane/omx-curve-points-marks).
- **omx-strip showed two Easy pages.** omx-panel derived one Easy page from the scanned descriptor and kept the one
  omx-strip declares; the plugin's declared Easy page is the one Easy page now (omx-panel
  lane/easy-from-declared-page, docs/panel-layout.md there).
- **This fork loaded omx-panel's renderer by its 0.x soname**, which omx-panel 0.17 does not ship: a device drew no
  panel screen. It loaded `.so.1` (lane/zynthian-ui-47-rta-dual-trace-so1, #51) until stage 3 removed the renderer.
- **omx-eq8's response curve was an empty frame.** Its description gives the head filters' slope roles the unit
  `dBPerOct` (`hpf_slope=hpf_slope:dBPerOct`), the PARAM_UNITS id of the parameter, and omx-dsp's curve had no such
  unit, so plugin-hostd refused the binding (-538, reply.plugin-hostd.curve-unit-refused). omx-dsp reads a head
  filter's slope in `dBPerOct` now (omx-dsp lane/curve-slope-unit-word); the omx-eq8 pictures were taken with
  plugin-hostd's protocol library rebuilt over it.
- **omx-delay's taps were not drawn.** Its `time_response` answers no point, only the taps after the count
  (`stems ...`), and this fork read past them. The panel gives them to the renderer now
  (`omx_panel_view_set_stems`, this fork, lane/omx-delay-taps), each with its leg's letter.

- **No spectrum was drawn in post or both mode.** The panel asked JACK for the plugin's outputs with
  `get_ports(..., is_input=False)`, but JACK-Client's `is_input` is a filter flag and `False` filters nothing: the
  reader was given the inputs and the outputs as four POST legs and ended at once (status 2). The panel reads each
  port's direction now (this fork, lane/rta-post-taps-are-outputs).
- **omx-comp's compIn and compOut meters stayed empty** with pink noise playing into it, while compKey and compGr
  moved. Both are stereo: a meter of two channels is two outputs, `compIn_0` and `compIn_1` (omx-clap-host's
  `doc/reference.md`, Meters; omx-plugins' LV2 face names its ports the same), and the panel asked plugin-hostd for
  `compIn`, an output no host publishes. The panel reads each channel's output now and draws the louder leg (a gain
  reduction, the deepest) (this fork, lane/stereo-meter-channels, omx-plugins#253).
- **omx-reverb's decay was an empty frame for any predelay above 0 ms.** omx-dsp answers the onset as two points at
  one time (a vertical step at the predelay), and the renderer refused any curve whose x did not rise strictly. A
  time response may stand at one time twice now (omx-panel lane/curve-vertical-step).

## What these pictures still show wrong

- **`Ratio ratio`.** The contract's symbol for the unit `ratio` (omx-contract-data's param domain, PARAM_UNITS
  `ratio`, `x-symbol` "ratio") is the word itself; the contract declares no `:1` form, so the title shows the word.
- **With the knobs at the right side a tall panel does not use the width** with the published omx-panel (0.17.4):
  a panel whose height binds (omx-multiband: 260 of 600 px wide; omx-delay's Taps pages: 280) is drawn as in the
  corners layout, the rest of the width dark. omx-panel#312 fills it
  ([Wide panels](#wide-panels-a-panel-with-room-grows-omx-panel312)); it waits for that package to be published.
- **omx-eq8's matrix prints three decimals** (`80.000`, `1000.000`) and at 480x320 the texts of neighbouring
  columns run into one another (#195); the controllers around the panel print the same controls as `100.0`.
- **No curve for omx-comp, omx-delay and omx-reverb** (#196, above).
