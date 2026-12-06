# Choosing plugins: verdicts, tiers and cost

plugin-qualify measures every installed plugin on the device once (and again when its files change), and keeps the
result in the qualification store (`/var/lib/omx/qualification/qualification.sqlite`). The menus read it.

| Verdict | Meaning | In PH |
|---|---|---|
| suitable | loads, runs, stays real-time safe under the sweep | may share a worker |
| isolated | runs, but allocated, locked or called the kernel in the audio thread | runs alone in a worker |
| unsuitable | crashes, hangs or does not load | not offered by PH; stays on jalv, listed with the reason |
| not measured | no record yet | offered, marked |

- The stars are the plugin's standing; the gears its cost (CPU and memory at this device's rate and quantum).
- Sort the list by state, name or latency from the list's menu; Admin > Plugin bar can hide unqualified plugins.
- A refused plugin says why in its menu row and when you try to add it.
- Each plugin's verdict, tier, cost and record date for the plugins in the benchmarks: [Benchmarks](benchmarks.md).

The first measurement of a device with many plugins is long (hours on a Pi); it runs in the background at the lowest
priority and only once per plugin set.
