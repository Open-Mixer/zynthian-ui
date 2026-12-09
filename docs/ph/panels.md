# Panels on the touch screen

A PH plugin that describes a panel (the omx effects) shows it in place of the page list: its controls, its curve (an
EQ's response, a compressor's transfer curve, a delay's taps), its meters, its bar groups.

![omx-eq8 at 480x320](img/eq8-480x320.png) ![omx-eq8 on a V5](img/eq8-800x480-v5.png)

- **Touch**: drag a knob with a finger; tap a switch; a second finger on a held EQ band's handle changes its Q (a
  pinch); a long press opens the processor's options. The panel takes touch only while its screen is shown: a swipe
  on the options above it never moves it.

  ![A finger drag on the Pi](img/touch-drag-pi.png)

- **Meters** fall and hold their peak by omx-dsp's meter law (the `libomxdsp-view0` package); a gain reduction hangs
  from the top. Each meter is labelled by its own words beside its bar.

  ![omx-comp's meters on the Pi](img/comp-meters-pi.png)

- **The spectrum** under an EQ curve: choose post, pre, both or delta in the processor's options, and draw it as bars or a line.

  ![both](img/rta-both.png)

- **Looks**: `/zynthian/zynthian-sys/sbin/set_ui_look.sh vintage` (or `stock`) and restart.

omx-eq8's curve is drawn with plugin-hostd 0.23.2 (devel). omx-comp's, omx-delay's and omx-reverb's are not yet:
their panels declare no display with the packages of 2026-11-30 (zynthian-ui#196).
Every panel and page: [../openmixer-panels-on-zynthian.md](../openmixer-panels-on-zynthian.md).
