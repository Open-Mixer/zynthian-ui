# Benchmarks

Measured on a Raspberry Pi 5 (4 cores, 4 GB) running Zynthian (Debian 13, kernel 6.18.50+rpt-rpi-2712). Each table
names its packages, rate and quantum, and the command. The real-time columns (the p99.9 and worst cycle against the
deadline, xruns per hour) and each plugin's qualification (verdict, tier, cost, record date) are added here as the runs
on the current packages complete.

## The guitar rack (2026-11-29)

Seven LV2 guitar plugins (the Hex Chain pedalboard, every stomp on), JACK on an Mbox 2, 48000 Hz, 128 frames (a 2.67 ms
cycle), three repeats. plugin-hostd 0.22.4, omx-clap-host 0.36.0, mod-host 0.10.6, jalv 1.6.9.
`bench/run.sh --class rpi5 --scenarios pedal7 --hosts H2,H3,H4 --rates 48000 --frames 128 --repeats 3 --alsa hw:M2 --periods 3`

![DSP load and memory](img/pedal7-guitar-rack.png)

| Host | DSP load % (max) | xruns | processes | PSS MB |
|---|---|---|---|---|
| PH, the chain in one worker | 11.38 (11.61) | 0 | 2 | 45.7 |
| PH, pooled | 12.86 (13.79) | 0 | 2 | 46.0 |
| PH, a worker per plugin | 13.49 (15.62) | 0 | 8 | 118.7 |
| mod-host | 12.51 (12.95) | 0 | 1 | 63.2 |
| jalv | 13.08 (13.82) | 6 | 7 | 193.5 |

At 64 frames (JACK's dummy driver): PH chain 17.52 %, 0 xruns; mod-host 19.70 %, 4 xruns; jalv 20.60 %, 15 xruns.

## Grouped against alone (2026-10-27)

16 plugins in series, 48000 Hz, 256 frames: the chain in one worker 10.16 % of a core, 66.1 MB PSS, 2 processes; jalv
11.39 %, 215.0 MB, 16 processes; mod-host 9.54 %, 76.4 MB, 1 process (plugin-hostd 0.12.0).

![Grouped against alone](img/grouped-vs-alone.svg)

## Qualification on the device

Of 1602 plugins tried on the Pi, 1385 qualified; for plugin-hostd's worker, LV2 1059 suitable, 185 isolated, 79
unsuitable.

![Suitability](img/suitability.svg)

## Crash recovery

A killed worker put back and re-wired in 347 ms at 48000 Hz (plugin-hostd 0.12.0); jalv and mod-host lose the process.
