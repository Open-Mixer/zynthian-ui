# The guitar rack, step by step

A typical rack: gate, amp simulator, cabinet IR, EQ, delay, reverb, played live.

1. Add an Audio Input chain on your guitar's input.
2. Insert the six effects in order, each a PH plugin (the Hex Chain set, or any LV2 or CLAP plugins you have).
3. Open a processor's options > Grouping: it says where the plugin runs. A run of measured-safe plugins in one chain
   runs **in one worker**: one process, one JACK client for the whole run. A plugin that failed the real-time sweep runs
   **alone** in a worker of its own, so it cannot stall the others ([Workers and pools](workers-and-pools.md)).
4. Play. If a plugin crashes, its worker comes back with its values in well under a second, and the rest of the rack
   keeps playing ([Troubleshooting](troubleshooting.md)).
5. Save a snapshot; the zynthian-sys example `examples/guitar-rack/` has ready snapshots.

What it costs, measured on a Raspberry Pi 5 with the seven-plugin Hex Chain pedalboard at 48 kHz and 128 frames:

![DSP load and memory per host](img/pedal7-guitar-rack.png)

| Host | DSP load % | xruns | processes | memory (PSS) MB |
|---|---|---|---|---|
| PH, the chain in one worker | 11.38 | 0 | 2 | 45.7 |
| PH, pooled | 12.86 | 0 | 2 | 46.0 |
| PH, a worker per plugin | 13.49 | 0 | 8 | 118.7 |
| mod-host (MOD-UI) | 12.51 | 0 | 1 | 63.2 |
| jalv | 13.08 | 6 | 7 | 193.5 |

More, and how it was measured: [Benchmarks](benchmarks.md).
