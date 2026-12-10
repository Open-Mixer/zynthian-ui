# plugin-hostd coverage: which Zynthian processors PH runs, and the plan for the rest

The owner's priority of 2026-12-09: plugin-hostd (PH) runs the plugins of every Zynthian chain, instruments and
effects, in place of mod-host and jalv, for RAM, CPU and stability. Zynthian's chain model, its MIDI routing and
zynmixer stay Zynthian's. This page maps every processor type a chain can hold to the host that runs it today, says
whether PH can run it now and what blocks it, gives the measured gain where the bench has one, and names the lane
that closes each gap, ordered by gain against effort.

Sources, read on 2026-12-09:

- zynthian-ui `tomita` 1b7bbcfc: `zyngine/zynthian_chain_manager.py` (`engine2class`),
  `zyngine/zynthian_lv2.py` (`standalone_engine_info`), `zyngine/zynthian_plugin_hostd_catalogue.py`,
  `zyngine/zynthian_engine_plugin_hostd.py`, `docs/ph/`.
- zynthian-sys `tomita` b4acd73: `sbin/mod-host-backend.sh`, `sbin/plugin-hostd-start.sh`, `scripts/recipes/`.
- plugin-hostd `devel` 9111dccc (MPE, #467, merged): `docs/guide.md`, "Who runs an LV2 plugin" and the verb tables;
  `bench/scenarios.zynthian.json` and `tools/zynthian/engines-list.py`, the 42 items of zynthian.org/engines.
- omx-clap-core 3d77ba7d: `doc/reference.md` (note and MIDI output), `docs/clap-compatibility.md`.
- The n36 Pi bench, `pi-bench-grouped/20261208T0135Z-n36/figures.txt`: Raspberry Pi 5, JACK dummy driver,
  48000 Hz, 256 frames, 3 periods; plugin-hostd 0.23.12, omx-clap-host 0.38.2, jalv 1.6.8-1+b2, mod-host 0.10.11-1.
  Cited below as **n36**. PSS is the whole process set's.

## How a processor picks its host today

- **The menus.** `add_catalogue` makes a `PH/` entry for every LV2 `MIDI Synth` and `Audio Effect` that zynthian_lv2
  lists, and for every CLAP instrument and effect `omx-clap-scan` finds. With `ZYNTHIAN_PLUGIN_ENGINE` unset or
  `plugin-hostd` (the default since af1fb0be, 2026-10-26), the menus list the PH entry and hide its jalv twin.
  `ZYNTHIAN_PLUGIN_ENGINE=jalv` lists both. The `JV/` entries stay in the engine list, so a saved chain that holds one
  loads as it was saved. `tools/convert_snapshots_to_ph.py` (951f8e3e) moves the snapshots once.
- **What the catalogue leaves to jalv.** Nothing by type: `ENGINE_TYPES` is `("MIDI Synth", "Audio Effect", "MIDI Tool",
  "Audio Generator")`. A MIDI tool runs as omx-clap-host's note tool (notes in and out, no audio port,
  `effect_<N>:midi_out`, omx-clap-core#277). An audio generator is an instrument that takes no notes: the same
  instance in the chain's synth slot. An LV2 one is the type zynthian_lv2 gives it (class Oscillator or Generator, or
  audio out with no audio or note in); a CLAP one is an `instrument` whose scan declares no note input
  (`note_ports.inputs` 0; a scan that does not say keeps the feature's type). A plugin that qualification refuses is
  listed and marked, never handed to jalv.
- **MOD-UI.** `mod-host-backend.sh` runs plugin-hostd on 5555 by default (`ZYNTHIAN_MODHOST_BACKEND=plugin-hostd`), and
  mod-host as a jack internal client (`jack_load`) only when the user sets that, or when plugin-hostd is not
  installed.
- **Inside PH.** An LV2 plugin runs in an omx-clap-host worker through its LV2 adapter by default
  (`lv2_worker`). A plugin the adapter refuses is answered `-512` with its hosting code, "never handed to the
  other" host (plugin-hostd `docs/guide.md`, "Who runs an LV2 plugin"; the word `auto`, which ran a refused plugin on
  mod-host, is gone). plugin-hostd's `lv2_worker_set <uri> mod-host` verb exists; Zynthian's menus do not offer it
  (D1 below).
- **Native engines.** ZY, FS, SF, LS, BF, AE, PT, SL and the rest run as programs of their own (their own JACK client),
  started by their `zynthian_engine_*.py`.

## The rulings this plan is built on (owner, 2026-12-10)

**A refused plugin: no automatic fallback (D1).** PH is the default host. A plugin PH refuses is never handed to
mod-host or jalv by itself. This keeps plugin-hostd's rule ("What our host cannot run is a defect to fix, not a
reason to run something else"; a refused plugin is "never handed to the other" host, and the automatic `auto`
fallback was removed) and the catalogue's (`test_the_catalogue_asks_nothing_about_a_plugin_and_puts_up_no_wall_of_its_own`).
A refused plugin is a marked row that says why, and each one is filed as an adapter defect.

The user's one override for a refused plugin: run it anyway in an isolated PH worker (a worker of its own), after the
warning. That is the user's decision, made on the plugin, never an automatic one. mod-host and jalv are never offered
as choices for a refused plugin. `ZYNTHIAN_PLUGIN_ENGINE=jalv` stays what it is, the existing global setting that lists
the jalv entry of every plugin, not a per-plugin choice.

What exists today: the Admin > Plugin bar setting "Warn on crashes" lists a plugin below the bar, asks first, and runs
it in a PH worker of its own. A refused row (listed under "Load all", marked with its reason) asks first and offers
"Run isolated" (lane **L12**, done): the one override, saved with the chain and the snapshot. `docs/ph/choosing-plugins.md` says the same as this section.

**Native engines stay.** The native engines (ZY, FS, SF, LS, BF, AE, PT, SL) run beside their PH forms and stay
selectable. PH becomes the default where it works. No lane of this plan hides or removes a native engine; removing
them is a later step, not part of this plan.

**Snapshots are converted only when the user asks.** `tools/convert_snapshots_to_ph.py` is an opt-in tool, run by
hand. Zynthian never rewrites a snapshot when it loads one. The tool writes its result beside the snapshot
(`foo.zss` as `foo.ph.zss`) and never overwrites it, so the original is kept and going back means loading it.

**The lane order** below is the order of work.

## Coverage by processor type

States: **PH** = PH runs it by default today. **PH-lane** = a plugin build exists and a Zynthian-side lane moves it.
**native** = no plugin build that keeps the engine's features, so it stays Zynthian's own program. **n/a** = not a
plugin engine: Zynthian's own code, outside PH's job.

| # | Processor type (engine code) | Today's host | PH can host it now | What blocks it | Measured win (n36 unless noted) | Lane, size | State |
|---|---|---|---|---|---|---|---|
| 1 | LV2 instrument (`PH/<lv2>`, `MIDI Synth`) | PH (menus), jalv twin hidden | yes | first-use qualification; per-plugin adapter refusals (`-512`) | see the per-plugin table | done (af1fb0be) | PH |
| 2 | LV2 effect (`PH/<lv2>`, `Audio Effect`) | PH | yes | as row 1 | Guitarix 3 FX ×8: PSS 929.75 MB / 8 processes (jalv) to 123.8 MB / 2 (PH pool), DSP 3.25 to 2.22 % (PH chain) | done | PH |
| 3 | CLAP instrument or effect (`PH/clap:…`) | PH, the only host | yes | none | Surge XT ×8: PH pool 192.2 MB, DSP 5.2 %; jalv failed and mod-host was silent | done | PH |
| 4 | LV2 MIDI tool (`JV/<lv2>`, `MIDI Tool`) | jalv | omx-clap-host hosts note tools as pass-through, and an LV2 MIDI output as `midi_out` | the catalogue's `ENGINE_TYPES`; the PH engine's MIDI-tool path is untested | none measured (a jalv process per tool today) | **L1**, S | PH-lane |
| 5 | LV2 or CLAP audio generator (`PH/<lv2>`, `Audio Generator`) | PH (menus; the jalv twin hidden) | yes: an instrument without notes, tested with the fake daemon; not run on the Pi | the plugin's own qualification | none measured | done (L2) | PH |
| 6 | MOD-UI pedalboards (`MD`) | PH on 5555 (`mod-host-backend.sh`) | yes | none; `jack_load` mod-host only by choice | guitar rack 7 FX (docs/ph/benchmarks.md, 2026-11-29): PH chain 45.7 MB, 0 xruns; mod-host 63.2 MB; jalv 193.5 MB, 6 xruns | done | PH |
| 7 | ZynAddSubFX (`ZY`) | native (`zynaddsubfx -I jack -O jack`) | yes: the `zynaddsubfx-lv2` 3.0.6-7 build plays under PH (docs/ph/instruments.md: -15.7 dBFS own) | bank and `.xiz` browsing, and the OSC MIDI-learn the native engine gives, against the LV2 build's state: unchecked | ×8: native per process 85.1 MB at ×1; PH pool 129.0 MB / 2 processes against jalv 221.1 / 8 and mod-host 140.4 / 1 | **L4**, M | PH-lane |
| 8 | FluidSynth (`FS`) | native | per SoundFont only: FluidPlug is one LV2 bundle per SF2 (`fluidplug_fluidgm`); an arbitrary SF2 needs Calf Fluidsynth, whose file setting is not checked | loading any SF2 by path | FluidPlug ×8: PH pool 271.3 MB / 2 against jalv 1391.6 / 8 and mod-host 292.6 / 1; DSP 2.4 / 2.3 / 2.2 % | **L6**, M | PH-lane |
| 9 | Sfizz (`SF`) | native (`sfizz_jack`) | yes: the LV2 build plays under PH, its SFZ file a path controller | none: #214 merged, and #234 gives the SF engine's banks, presets and portable snapshot paths | Salamander: -47.3 / -29.0 / -15.0 dBFS at velocity 20 / 64 / 127 (docs/ph/instruments.md) | **L5**: done in #234 | PH-lane |
| 10 | LinuxSampler (`LS`) | native | LV2 build exists (`linuxsampler-plugins`) | its LV2 server always takes port 8888, so two instances collide; 2.1.1 crashes on two-controller SFZ regions (rebuild with r3593, zynthian-sys#96) | Salamander -37.8 / -22.0 / -9.1 dBFS (docs/ph/instruments.md) | **L7**, M | PH-lane |
| 11 | setBfree (`BF`) | native (`setBfree`) | yes: `b_synth` LV2, installed again by the recipe (zynthian-sys upstream-series-t20261203 4c3a5d6) | the native engine's controller and preset mapping against b_synth's: unchecked | ×8: PH pool 37.9 MB / 2 against jalv 189.0 / 8 and mod-host 48.1 / 1; native 34.3 MB at ×1 | **L4**, M (with ZY) | PH-lane |
| 12 | Aeolus (`AE`) | native (zynthian/aeolus, `install_aeolus.sh`) | no LV2 build in zynthian-sys's recipes (`install_aeolus.sh` and `install_aeolus_kokki.sh` build the JACK program); `engines-list.py --resolve` on the Pi has not run, so this is unconfirmed | no plugin build found | none | **L9**, S: check on the Pi | native |
| 13 | Pianoteq (`PT`) | native (`pianoteq --headless`) | LV2 build in Modartt's binary distribution; under PH it timed out at 5 s with the worker on one shared core (docs/ph/instruments.md) | add time; ×8 own read SILENT (n36 `pianoteq-hostd-48000 NOT-DONE`); the native row also failed in n36 | ×4: PH pool 449.6 MB / 2, DSP 29.2 %, against jalv 792.2 / 4, 30.3 % and mod-host 464.0 / 1, 29.1 % | **L8**, M (zynthian-sys `upstream-series-t20261204/pianoteq-lv2-ph`) | PH-lane |
| 14 | SooperLooper (`SL`) | native (OSC to `sooperlooper`) | `sooperlooper-lv2-plugin` (MOD's) is in the recipes, but it is one loop, and Zynthian's engine drives the multi-loop program over OSC | the features would shrink | none | none: stays | native |
| 15 | Audio player (`AP`), Clippy (`CL`), Internet radio (`IR`), PureData (`PD`), SysEx (`SX`), MIDI control (`MC`), tempo (`TP`), audio-to-MIDI (`AM`), mixers (`MI`, `MR`, `MX`) | Zynthian's own code or program | not plugins | none | none | none | n/a |

Counts: 15 rows. **PH** 4 (1, 2, 3, 6). **PH-lane** 8 (4, 5, 7, 8, 9, 10, 11, 13). **native** 2 (12, 14). **n/a** 1
(15, which groups 11 engine codes).

## The zynthian.org/engines items (42, from plugin-hostd `bench/scenarios.zynthian.json`)

Instruments and effects that are LV2 or CLAP plugins: **PH by default** (rows 1 to 3). Each is qualified on its first
use (docs/ph/instruments.md, "A plugin waiting for its check"). On the Pi, plugin-qualify tried 1602 plugins and
qualified 1385. For PH's worker, 1059 LV2 plugins are suitable, 185 isolated and 79 unsuitable
(docs/ph/benchmarks.md).

| Item | Kind | Today | Known blocker under PH | Lane |
|---|---|---|---|---|
| Dexed | instrument, LV2 | PH | plugin-hostd#399 (the pin holds the binary `Dexed.ttl` names), plugin-qualify#261, zynthian-sys#94 (crash on the first note): all in review | in flight |
| OBX-D, MDA ePiano, TAL NoizeMaker, Helm, Raffo, AMSynth, MDA JX-10, Calf Monosynth, Odin2, JC303, Monique, TAL-U-NO-LX | instrument, LV2 | PH | none known; first-use qualification | none |
| SynthV1 | instrument, LV2 | PH | synthv1, samplv1 and drumkv1 abort in instantiate on mod-host through Qt when no display is set (plugin-hostd guide). On the default omx-clap-host worker they are not measured on the Pi | **L10**, S: measure |
| Surge XT | instrument, CLAP (+LV2) | PH | none: CLAP and MPE proven (#467) | none |
| Sfizz | instrument, LV2 | PH (and native `SF`) | none (#214 merged) | L5: done in #234 |
| Pianoteq | instrument | native | row 13 | L8 |
| ZynAddSubFX, FluidSynth, setBfree, LinuxSampler, Aeolus | native engines | native | rows 7, 8, 11, 10, 12 | L4, L6, L7, L9 |
| Arpeggiator, x42 MIDI-filters | MIDI tool, LV2 | jalv | row 4 | **L1** |
| Argotlunar, Calf Studio Gear, Guitarix, ArtyFX, ZAM, MVerb, dRowAudio, x42 Whirl, x42 Autotune, x42 Compressor, abGate, x42 Equalizer, Dragonfly, YK Chorus, LSP | effect, LV2 | PH | Gx Tape Stereo needs the guitarix recipe's stereo noise generator, or it crashes on its first block (docs/ph/instruments.md) | none |
| AIDA-X, NAM, Ratatouille | effect, LV2, model file | PH | the model file is a path property (`property_set`, which mod-host gets as `patch_set`). The sampler mechanism is the same (`test_plugin_hostd_samples.py`), but no model round trip is measured | **L11**, S |

Samplers (samplv1, drumkv1, Sfizz, LinuxSampler) load and save their samples through the property verbs, and the
ledger replays them to a respawned worker. The owner's rule (samples load, save and restore, with portable paths) is
held for samplv1 and drumkv1 by `test_plugin_hostd_samples.py`, and for Sfizz by #214.

## The placement cost that the bench shows

n36 shows `chain` and `auto` placement of identical instruments costing DSP: FluidPlug ×8 runs at 11.8 % (chain) and
12.1 % (auto) against 2.4 % (pool), Surge XT ×8 at 32.3 % against 5.2 %, setBfree ×8 at 18.7 % against 4.4 %. With
chain placement, the members after the first sit behind the head's JACK client and their notes go into the head. That
is the planner fix A of 2026-12-08 (siblings to the pool), and it belongs to plugin-hostd, not here. Until it lands,
the gains above are the pool's, and `auto` does not reach them for parallel instruments.

## The plan, by gain against effort

| Lane | What | Repo | Size | Gain |
|---|---|---|---|---|
| L0 | PH is the default host for LV2 and CLAP instruments and effects, and for MOD-UI | zynthian-ui, zynthian-sys | done | rows 1 to 3 and 6 |
| D1 | No automatic fallback; the user's one override is an isolated PH worker (the rulings above); `docs/ph/choosing-plugins.md` matches | zynthian-ui | done | a page and the code say the same thing |
| **L1** | LV2 MIDI tools offered through PH: `MIDI Tool` joins the catalogue's types, and the PH engine's MIDI-tool path is tested with the fake daemon | zynthian-ui | S | one jalv process fewer per MIDI tool; every chain type is then under PH |
| L2 | LV2 and CLAP audio generators through PH, the same way (done) | zynthian-ui | S | as L1 |
| L5 (done in #234) | Sfizz under PH as the `SF` engine's plugin form, after #214 | zynthian-ui | S | one host for the samplers |
| L10, L11 | Measure SynthV1, samplv1 and drumkv1 on the default worker, and the NAM, AIDA-X and Ratatouille model round trip | plugin-hostd bench, zynthian-ui test | S each | turns "not measured" into a verdict |
| L4 | ZynAddSubFX and setBfree under PH by default: a feature-parity check (banks, presets, MIDI learn), then the menu entry. Native stays selectable | zynthian-ui | M | ×8: ZY 221 to 129 MB against jalv; setBfree 189 to 38 MB |
| L8 | Pianoteq LV2 under PH: the add time on a shared core, and the ×8 silence | zynthian-sys, plugin-hostd | M | ×4: 792 to 450 MB against jalv |
| L6 | FluidSynth: any SF2 by path under PH (check Calf Fluidsynth's file setting, else a FluidPlug-style bundle per SF2) | zynthian-ui, zynthian-sys | M | ×8: 1392 to 271 MB against jalv |
| L7 | LinuxSampler LV2: the fixed port 8888 (one instance per PH host), and the r3593 rebuild | zynthian-sys, upstream | M | one sampler host |
| L9 | Aeolus: confirm on the Pi that there is no LV2 build (`engines-list.py --resolve`); if none, it stays native | plugin-hostd bench | S | settles the row |
| L12 | A refused row offers "Run isolated" with its warning: that plugin runs in a PH worker of its own, the choice saved with the chain and the snapshot. No mod-host or jalv choice (done) | zynthian-ui | S | the user's one override of D1 on the row itself |

Started with this page: **L1**.
