# Latency and the warm-up

- A chain in one worker adds **no JACK hop** between its plugins; the run's latency is the sum of what its plugins
  declare, reported to JACK by the worker.
- Each worker is one JACK client, like a jalv plugin; the menus' estimate line adds a chain's declared latencies
  before you add a plugin.
- JACK's own latency (period and periods) is Zynthian's audio setting, unchanged by PH.
- **The warm-up**: when a plugin is added or its worker restarts, its first blocks may carry the state settling.
  omx-dsp's hold/warm-up (omx-dsp#206) will let a worker hold the plugin's output for those blocks; it is not merged
  yet, and this page will say how to set it when it is.
- A measured round trip (a loopback cable from output to input) per host is in [Benchmarks](benchmarks.md) when taken.
