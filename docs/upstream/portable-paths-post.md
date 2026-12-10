# Portable file paths in snapshots

Text for the pull requests to zynthian/zynthian-ui (not posted from here).

## What changed

A snapshot used to store absolute paths for the files an engine has loaded (SoundFonts, samples,
presets). A new helper, `zyngine/zynthian_portable_path.py`, writes a path under a data root as a
token `<type:Root>/relative` and resolves it again on load. Roots are `User`
(`ZYNTHIAN_MY_DATA_DIR`), `System` (`ZYNTHIAN_DATA_DIR`) and `External/<label>` (a device under
`ZYNTHIAN_EX_DATA_DIR`). The type names a folder under the root from one table, `TYPE_FOLDERS`
(`sfz` is `soundfonts/sfz`, `sf2`, `gig`, `files`, `collections`, `lv2`, `puredata`,
`zynaddsubfx`, `zynbanks`, `sooperlooper`, `sysex`). Example:

```
before: "/zynthian/zynthian-my-data/soundfonts/sfz/Pianos/Grand/grand.sfz"
after:  "<sfz:User>/Pianos/Grand/grand.sfz"
```

`zynthian_processor` and the state manager apply it to the path rows of a processor's state
(`bank_info`, `bank_subdir_info`, `preset_info`, `preset_subdir_info`) and to the value of every
controller that is a path (`zctrl.is_path`), so a LV2 plugin's `atom:Path` property (sample, kit,
IR) is covered without code per plugin. A `file://` URI of a user's LV2 preset is written as
`file://` plus the token.

## Why

Snapshots broke when the data directories moved, on another image or device, or when a USB stick
mounted under another label: the stored absolute path no longer existed.

## Old snapshots

Nothing is migrated. On load, a token resolves under the current roots. An old absolute path is
used as it is if the file exists; otherwise it is mapped by its place under a type folder, or under
an external mount, onto the current roots. A token of an unmounted external label is looked up on
the other mounted devices. A path under no root is kept as written. A snapshot file is never
rewritten on load; the new form is written on the next save.

## Covered, and not

Covered: Sfizz, FluidSynth, LinuxSampler (selectors `<file.sf2>/<preset>` and
`<file.gig>#<instrument>` travel with the path), LV2 path controllers and user LV2 presets, Pure
Data, ZynAddSubFX (user and system banks), SooperLooper, the audio player and SysEx.

Not covered: a plugin's own binary state blob, and any file outside the roots (kept as it is).

## Adding an engine or folder

One row in `TYPE_FOLDERS`. A test imports every engine class and fails, naming the folder, if a
`root_bank_dirs` entry is not under a row.

## Tests

`tests/integration/test_portable_paths.py`, `test_portable_lv2_paths.py` and
`test_portable_native_paths.py` use the real engine classes with only their process I/O recorded.
Each covers: save, move the data root, load, the engine is handed the same file; an old absolute
snapshot after the root moved, and with its file still there; a relabelled USB stick; a path outside
every root kept; the snapshot file unchanged by a load. The native suite also holds the coverage
check. Run with `python -m pytest tests/integration/test_portable_*.py`. See `docs/portable-paths.md`.
