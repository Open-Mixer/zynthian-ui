# Workers and pools

| Placement | What runs | When |
|---|---|---|
| **chain** | one worker for a serial run of a chain: one process, one JACK client | the default for measured-safe plugins in a chain |
| **alone** | one worker per plugin | a plugin that failed the real-time sweep, or grouping off |
| **pooled** | plugins added into a shared worker | when the daemon's configuration pools workers |

- Fewer workers mean fewer processes and JACK clients: less memory (each process loads its own libraries) and fewer
  context switches per cycle.
- More workers mean more isolation: a plugin that misbehaves takes only its own worker.
- PH decides per plugin from its measured verdict: a plugin that is safe shares; one that is not runs alone.
- Processor options > **Grouping** shows the placement of a plugin and the reason in words.

For example:

```
zynthian-ui ── PH engine ──► plugin-hostd (port 5570)
                                ├─ worker: gate → amp → cab → EQ    (one JACK client)
                                ├─ worker: delay                    (alone: failed the sweep)
                                └─ worker: reverb
```
