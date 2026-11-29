# What PH is

Zynthian has two ways to run LV2 effects: jalv, one process per plugin, and MOD-UI's mod-host, every plugin of every
pedalboard in one process. PH is a third: plugin-hostd, one daemon that speaks mod-host's protocol and runs plugins in
**workers**.

- **A worker** is one process and one JACK client. It runs one plugin, or a whole serial run of a chain (the audio
  passes from plugin to plugin inside it, with no JACK hop between them), or several plugins pooled.
- **A crash stays in its worker.** The daemon restarts the worker and puts its plugins back with their values; the
  rest of the rack keeps playing.
- **CLAP and LV2** in the same chain (omx-clap-host runs CLAP, and LV2 through an adapter).
- **Measured plugins.** plugin-qualify measures each installed plugin on this device (does it load, run, stay real-time
  safe, what does it cost) and the menus show it.

![A PH chain in the mixer](img/mixer-ph-chain.png)

What PH does not change: JACK (no PipeWire), Zynthian's routing, MIDI, the mixer, snapshots of other engines, MOD-UI
(which keeps its own backend unless you switch it). PH starts nothing until a chain holds a PH plugin.
