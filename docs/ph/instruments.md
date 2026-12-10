# Instruments

Zynthian is first an instrument. Every engine on Zynthian's engine page is run as an LV2 or CLAP plugin under PH
wherever such a build exists, beside its native form and beside Pianoteq. This page says which of them play, at what
level, and what each still needs.

The Pi is a Raspberry Pi 5 whose sound card is a USB Audio CODEC (`hw:CODEC`) at 48000 Hz and 256 frames. Each figure
is the peak at the output, from one run at 48000 Hz and 256 frames, in Zynthian or on a private JACK server; "own" is a
worker of its own, "chain" a worker shared by the chain.

The pictures are Zynthian V4 (480x320) and Zynthian V5 (800x480), each taken on the Pi with that kit's envars
(zynthian-sys `config/zynthian_envars_V4.sh`, `zynthian_envars_V5.sh`: display, wiring and UI lines; the Pi's card kept).

The instrument list: each row is the plugin's name. The card beside it leads with the highlighted plugin's state, where
it runs and its latency against the line, then its format ("LV2, run by plugin-hostd"), why a member of the chain is
unknown when one is, and its description; a tap on the card shows its qualification in sentences. The line under the
lists is the chain's figures with the plugin in it.

![The instrument list and Dexed's card on Zynthian V4](img/v4-engines-ph-card.png)
![The instrument list and Dexed's card on Zynthian V5](img/v5-engines-ph-card.png)

## Zynthian's own engines, as plugins

| Engine | As a plugin under PH | Level | What it needs |
|---|---|---|---|
| ZynAddSubFX | LV2 3.0.6-7, from Debian trixie, installed and held (an older KXStudio package wins by its epoch otherwise) | -15.7 dBFS, three notes at velocity 100, own; a held C4 in a Zynthian chain -10.6 dBFS | on the fork's zynthian-sys; a shared chain refuses it until instrument chains ship |
| setBfree | `b_synth`, installed again by the setBfree recipe | -9.2 dBFS, own | on the fork's zynthian-sys; a shared chain refuses it until instrument chains ship |
| Dexed | LV2, built from source | a held C4 -25.4 dBFS in a Zynthian chain, beside ZynAddSubFX at -10.6 and Pianoteq at -23.0 dBFS; nothing approved by hand | in review: plugin-hostd#399 (the pin holds the binary that `Dexed.ttl` names, not only what the manifest names), plugin-qualify#261 (an entry whose bytes have no record is measured again), zynthian-sys#94 (the recipe, with a fix for a crash on the first note) |
| Sfizz | LV2, its SFZ file a controller | Accurate Salamander Grand: -47.3 / -29.0 / -15.0 dBFS at velocity 20 / 64 / 127; with no file it plays its default sine | a snapshot keeps the file through a save and a restore (zynthian-ui#214); the SF engine's banks and presets, the same folders (below) |
| LinuxSampler | native and LV2 | Accurate Salamander Grand: -37.8 / -22.0 / -9.1 dBFS at velocity 20 / 64 / 127, with LinuxSampler's own fix r3593 (2.2.0) on 2.1.1 | the 2.1.1 packages crash loading an SFZ piano whose regions depend on two controllers; a rebuild of `linuxsampler` and `linuxsampler-plugins` with r3593 (the device check: zynthian-sys#96). Its LV2 server always takes port 8888, so two instances collide |
| Pianoteq | Zynthian's own engine (the demo) | a held C4 -23.0 dBFS in a Zynthian chain | its LV2 under PH is not proven yet: the add timed out at 5 s with the worker on one shared core |

Sfizz's SFZ file is a controller on the Files page: the file the snapshot holds, the Accurate Salamander Grand here,
shown by name and chosen there (zynthian-ui#214). It is also chosen as the SF engine's SFZ is: the banks are the
`soundfonts/sfz` folders of Zynthian (User and System) and the presets their SFZ files, a choice reaching Sfizz as the
`patch_set` of its `sfzfile` property. No plugin is named for this: any LV2 plugin whose file property declares a type
Zynthian keeps a `soundfonts/<type>` folder of is browsed so. Sfizz under PH reads a processor saved with the native SF
engine as it is: its bank and preset rows, the SFZ named by its root (`<sfz:System>/Pianos/…`, zynthian_portable_path)
or, in an older snapshot, by its absolute path. A native snapshot keeps its native SF engine when it loads; the slot
moves to PH/Sfizz only when you run `tools/convert_snapshots_to_ph.py` on it, which changes the engine code alone and
writes `name.ph.zss` beside the original, never over it. The SFZ's own samples are its relative paths. Not measured on
a device yet (no bench).

![Sfizz's Files page on Zynthian V4](img/v4-sfizz-sfz-file.png)
![Sfizz's Files page on Zynthian V5](img/v5-sfizz-sfz-file.png)

Dexed as a PH plugin: its eleven controls in the plugin's panel, beside Zynthian's four controllers; the panel's
controls grow with the room the kit gives them.

![Dexed on Zynthian V4](img/v4-dexed.png)
![Dexed on Zynthian V5](img/v5-dexed.png)

Layering today is Zynthian's own: two chains on one MIDI channel play together. Sfizz (PH) and Pianoteq (Zynthian's
engine) both on channel 1, Dexed on channel 2:

![Sfizz and Pianoteq layered on Zynthian V4](img/v4-layer-sfizz-pianoteq.png)
![Sfizz and Pianoteq layered on Zynthian V5](img/v5-layer-sfizz-pianoteq.png)

Among the effects, Gx Tape Stereo plays at -2.8 dBFS own and -2.6 dBFS in a chain: the guitarix recipe gives it
guitarix's stereo noise generator, without which it crashes on its first block on the Pi.

## A plugin waiting for its check

A plugin with no qualification record yet is checked on its first use. Until the check ends, the menu shows it as
waiting, not as a dead daemon. With the default bar (Warn on crashes) it is approved and plays in a worker of its own;
with Qualified only, the add is taken back and the menu says the plugin has not been checked yet. In review:
zynthian-ui#210, and zynthian-ui#215, which reads the state plugin-hostd declares for a held instance.

## Coming

- Wave n27 (plugin-hostd 0.23.11, omx-clap-core 0.38.2, plugin-hostd-protocol 0.22.4): instrument chains and layering
  (Sfizz and Pianoteq in one chain peak at -24.30 dBFS); the LV2 instrument class; rack segments past 64; a held
  instance's state declared by the protocol; pins read only at load, so an idle daemon spends no CPU; an LV2 worker
  thread that sleeps between requests (a Zynthian set wakes 16.6 times per block at 48 kHz instead of 26.6).
- Plugins that share a binary are grouped when they are placed: a Zynthian set holds up to seven Sfizz or LinuxSampler
  instances, and setBfree three times (plugin-hostd#400).
- Qualification moves to plugin-hostd's level: one engine, used by the prequalifier ahead of time and by plugin-hostd
  to complete a plugin's check on its first use, both writing one store.
