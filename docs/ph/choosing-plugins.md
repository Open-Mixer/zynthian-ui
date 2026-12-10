# Choosing plugins: verdicts, tiers and cost

plugin-qualify measures every installed plugin on the device once (and again when its files change), and keeps the
result in the qualification store (`/var/lib/omx/qualification/qualification.sqlite`). The menus read it.

| Verdict | Meaning | In PH |
|---|---|---|
| suitable | loads, runs, stays real-time safe under the sweep | may share a worker |
| isolated | runs, but allocated, locked or called the kernel in the audio thread | runs alone in a worker |
| unsuitable | crashes, hangs or does not load | listed once, under PH, marked with the reason; never moved to another host by itself |
| not measured | no record yet | offered, marked |

- The stars are the plugin's standing; the gears its cost (CPU and memory at this device's rate and quantum).
- Sort the list by state, name or latency from the list's menu; Admin > Plugin bar can hide unqualified plugins.
- A refused plugin says why in its menu row and when you try to add it. PH never hands it to mod-host or jalv by
  itself: a refusal is filed as a defect of PH's adapter, to be fixed.
- Running a refused plugin anyway is your decision, per plugin, and there is one way: in an isolated PH worker (a
  worker of its own), after the warning. A refused plugin is listed under Admin > Plugin bar, "Load all", marked with
  its reason; choosing it asks first and offers "Run isolated". Nothing runs it by itself: without that choice the add
  is refused and says why. The choice is saved with the chain and the snapshot, so a loaded chain still runs the plugin
  alone. "Qualified only" never accepts a refused plugin. mod-host and jalv are not offered for a refused plugin;
  `ZYNTHIAN_PLUGIN_ENGINE=jalv` is the global setting that lists the jalv entry of every plugin.
- The native engines (ZynAddSubFX, FluidSynth, Sfizz, LinuxSampler, setBfree, Aeolus, Pianoteq, SooperLooper) stay in
  the list beside their PH forms.
- Each plugin's verdict, tier, cost and record date for the plugins in the benchmarks: [Benchmarks](benchmarks.md).

The first measurement of a device with many plugins is long (hours on a Pi); it runs in the background at the lowest
priority and only once per plugin set.
