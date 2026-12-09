# PH: plugin-hostd as a Zynthian engine

PH is an optional plugin engine. It runs LV2 and CLAP plugins in worker processes managed by one plugin-hostd daemon,
keeps a crash inside one worker, can run a whole chain in one worker, and builds its menus from what was measured on
this device. It sits beside jalv; with it off, nothing changes.

| Page | For |
|---|---|
| [What PH is](what-is-ph.md) | everyone: what it changes, and what it does not |
| [Install and turn on](install.md) | admins: the packages and the settings |
| [A first rack](first-rack.md) | users: add a PH plugin, play, save |
| [The guitar rack, step by step](guitar-rack.md) | users: gate, amp, cab, EQ, delay, reverb as one rack |
| [Workers and pools](workers-and-pools.md) | users and admins: where each plugin runs, and why |
| [Instruments](instruments.md) | everyone: Zynthian's own engines as plugins, their levels, what each needs |
| [Choosing plugins](choosing-plugins.md) | users: the qualification verdicts, tiers and cost in the menus |
| [Presets and snapshots](presets-and-snapshots.md) | users |
| [Panels on the touch screen](panels.md) | users: curves, meters, bars, touch, the spectrum, the looks |
| [Latency and the warm-up](latency.md) | users and admins |
| [Troubleshooting and crash recovery](troubleshooting.md) | admins |
| [Benchmarks](benchmarks.md) | everyone: measured on a Raspberry Pi 5 |
| [FAQ](faq.md) | everyone |

The panels' full picture set is [../openmixer-panels-on-zynthian.md](../openmixer-panels-on-zynthian.md).
