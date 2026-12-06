# FAQ

**Do I have to use PH?** No. jalv stays the default; PH is one setting, and off again with the same setting.

**Does PH replace MOD-UI?** No. MOD-UI keeps mod-host unless you switch its backend to plugin-hostd. PH is an engine for
Zynthian's own chains.

**Can I mix PH and jalv plugins in one chain?** Yes; each processor runs in its own engine.

**Which plugins can I use?** Any LV2 or CLAP plugin installed on the device; the menus show which were measured safe.

**How do I choose a sampler's file (an SFZ for Sfizz, a kit, a sample)?** A plugin that takes a file through an LV2
path property has a Files page with one controller per file; it opens the file browser on the types the plugin names.
Snapshots and user presets keep the file, and a restarted worker gets it again. CLAP plugins have no such property.

**What happens if a plugin crashes?** Its worker is restarted with its values; the rest keeps playing.

**Does PH change JACK or use PipeWire?** No.

**Why are some curve frames empty?** The packages: curves come with the next omx-clap and plugin-qualify releases.

**Where are the logs?** [Troubleshooting](troubleshooting.md#logs).

**How do I go back?** `ZYNTHIAN_PLUGIN_ENGINE="jalv"`, restart. Snapshots converted to PH were written beside the
originals, which are untouched.
