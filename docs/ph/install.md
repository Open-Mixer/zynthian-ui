# Install and turn on

The packages come from the OpenMixer deb channel (Debian trixie, arm64 and amd64):

```
apt install plugin-hostd plugin-hostd-contract python3-plugin-hostd-protocol plugin-hostd-protocol-contract \
  python3-omx-contract omx-contract-data python3-plugin-db omx-clap-host omx-panel omx-panel-contract \
  omx-dsp-contract omx-rta-read libomxdsp-view0
apt install plugin-qualify omx-plugins   # optional: the measurements, and the omx effects
```

Turn it on in `/zynthian/config/zynthian_envars.sh` (or the web configurator's environment page), then restart the UI:

```
export ZYNTHIAN_PLUGIN_ENGINE="plugin-hostd"   # jalv is the default
export ZYNTHIAN_PLUGIN_HOSTD_PORT="5570"
systemctl restart zynthian
```

The daemon's settings are `/zynthian/config/plugin-hostd.conf`, copied once from zynthian-sys so you edit your copy.
Pins (only measured plugins load) are off by default (`require_pins 0`); the file explains first-use pinning.

**Turn it off:** `ZYNTHIAN_PLUGIN_ENGINE="jalv"` and restart. Removing the packages is safe: Zynthian runs as before.

**MOD-UI on plugin-hostd** (optional): `/zynthian/zynthian-sys/sbin/set_modhost_backend.sh plugin-hostd`; back with
`set_modhost_backend.sh jack_load`.
