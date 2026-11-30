# Troubleshooting and crash recovery

| Symptom | What to check |
|---|---|
| No PH entries in the menus | `ZYNTHIAN_PLUGIN_ENGINE` is `plugin-hostd`; the packages are installed (the entries say what is missing) |
| An add waits, then is refused | `pgrep -a plugin-hostd` (on 5570); `journalctl -u zynthian`; the refusal names its reason |
| A plugin is refused | its verdict ([Choosing plugins](choosing-plugins.md)); it stays available on jalv |
| A chain went quiet for a moment | a worker crashed and was restarted: the journal says which; the chain comes back with its values |
| No meters on a panel | `libomxdsp-view0` installed? the journal says "meters are not drawn" once if not; a stale stored descriptor (rescan the plugin) |
| An empty curve frame | the packages: curves need the next omx-clap and plugin-qualify releases with omx-plugins 0.22.5 |
| The touch screen stops answering the panel | the journal: "cannot be read any more" means the device went away; restart the UI after reconnecting |

**Crash recovery.** When a worker dies, plugin-hostd starts a new one, puts its plugins back with their values, preset
and state, and the engine re-links their JACK ports. Other workers and other engines play on. On a Pi 5 the daemon put a
killed worker back and re-wired it in 347 ms (plugin-hostd 0.12.0); with today's packages the figure is in
[Benchmarks](benchmarks.md).

**Logs.** `journalctl -u zynthian` (the UI and the engine), `/run/plugin-hostd/plugin-hostd-5570.log` (the daemon),
`/run/plugin-hostd/plugin-hostd/<pid>/w<n>.log` (each worker).
