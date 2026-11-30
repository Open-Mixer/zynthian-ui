# Control surfaces: the Mackie Control driver through libsurface

Zynthian's Mackie Control driver (`zyngine/ctrldev/zynthian_ctrldev_mackiecontrol.py`, its yaml profiles in
`zyngine/ctrldev/mackiecontrol/`) drives an X-Touch or any MCU-compatible surface. When
`libsurface-mackie.so.0` is installed (Debian `libsurface-mackie0`, in zynthian-sys's OpenMixer set), the
driver's motor faders go through [libsurface](https://github.com/Open-Mixer/libsurface), whose Mackie module
decodes and encodes the MIDI through [libmackie](https://github.com/Open-Mixer/libmackie), with the note and
channel numbers of the driver's own profile:

- a motor never moves a cap a finger holds, and a page or bank change (`refresh()`) leaves a held cap alone;
- on release the cap goes to the mixer's value, the latest one;
- the motor's own position reports are never taken for a gesture;
- a burst of mixer values drives the motor once, to the latest.

The buttons, V-Pots, rings and the LCD stay the driver's. Without the library, or with a profile whose master fader
is not on pitch-bend channel 9, the driver drives its faders itself, as before.

`zyngine/ctrldev/zynthian_ctrldev_base_libsurface.py` is the binding (ctypes, no build step). Its timers (the
trailing motor drive, the touch self-heal) run on a `threading.Timer` set to libsurface's next deadline.

## Tests

`tests/test_ctrldev_mackiecontrol_libsurface.py` runs the driver over the real libraries with the test's clock;
it skips, saying `libsurface-mackie.so.0 not installed`, without them, and the openmixer-tests workflow (Debian
trixie arm64, the channel's packages) refuses that skip. From built trees:

```
LD_LIBRARY_PATH=<libsurface tree>:<libmackie tree> ./run_tests.sh -k libsurface
```

Proven in tests only: no X-Touch has been driven by this code on a Zynthian yet.

## The Control|24

libsurface's DigiNet module (`libsurface-diginet0`, over libdiginet) drives a Control|24, which talks Ethernet,
not MIDI. Zynthian's control-device manager binds drivers to MIDI ports, so a Control|24 driver needs a device
that is not a MIDI port; the libraries are installed for it, the driver is not written yet.
