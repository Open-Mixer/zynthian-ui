# Portable file paths in snapshots

A snapshot names the sample, SoundFont, patch or preset each engine has loaded. Those names are
written by their **root**, not as absolute paths, so a snapshot keeps working when the data
directories move or a USB stick mounts under another label. The code is
`zyngine/zynthian_portable_path.py`.

## For users

- A snapshot taken on one device or image loads on another as long as the files are in the same
  place under the data folders (`zynthian-my-data` or `zynthian-data`).
- Files on a USB stick or other external storage are found even when the stick mounts under a
  different name: if the stick of the same name is not mounted, the file is looked for, by its
  relative path, on the other mounted devices.
- Snapshots saved before this change still load. If the file is where the snapshot says, it is
  used as it is; otherwise it is looked for under the same place in the current folders.
- A file outside the data folders and the external storage is kept as written, and is loaded if it
  is there.
- Loading never modifies the snapshot file. A snapshot is written in the new form the next time
  you save it.
- Not covered: the state a plugin keeps in its own binary blob, and any file outside the roots
  above.

## The token format

A path is written as `<type:Root>/relative/path`.

| Root | Directory |
|---|---|
| `User` | `ZYNTHIAN_MY_DATA_DIR` |
| `System` | `ZYNTHIAN_DATA_DIR` |
| `External/<label>` | a device mounted under `ZYNTHIAN_EX_DATA_DIR`, as listed by `zynconf.get_external_storage_dirs` |

The type names the folder under a User or System root (the `TYPE_FOLDERS` table at the top of
`zynthian_portable_path.py`, the one place it is declared):

| Type | Folder |
|---|---|
| `sfz` | `soundfonts/sfz` |
| `sf2` | `soundfonts/sf2` |
| `gig` | `soundfonts/gig` |
| `files` | `files` (file browser: `Samples`, `Audio`, `IRs`, ...) |
| `collections` | `collections` |
| `lv2` | `presets/lv2` |
| `puredata` | `presets/puredata` |
| `zynaddsubfx` | `presets/zynaddsubfx` |
| `zynbanks` | `zynbanks` |
| `sooperlooper` | `presets/sooperlooper` |
| `sysex` | `presets/sysex` |

On an external device the path is relative to the mount and the type is `file`. A `file://` URI
(a user's LV2 preset) is written as `file://` followed by the token. A path may carry a selector
after its file (`<file.sf2>/<preset>` for FluidSynth, `<file.gig>#<instrument>` for LinuxSampler);
it travels with the path.

Example, a Sfizz preset row in a processor state:

```
before: "preset_info": ["/zynthian/zynthian-my-data/soundfonts/sfz/Pianos/Grand/grand.sfz", 0, "Grand", "sfz", "Grand/grand.sfz"]
after:  "preset_info": ["<sfz:User>/Pianos/Grand/grand.sfz", 0, "Grand", "sfz", "Grand/grand.sfz"]
```

## Loading

`resolve(value)` is applied to every path field of a state:

1. A token is resolved under the current roots. A token of an external label that is not mounted
   is looked up by its relative path on every mounted device. An unknown type is kept as it is
   (with a warning).
2. An old absolute path is kept if its file exists. Otherwise it is mapped by its place under a
   known type folder (`.../soundfonts/sf2/<rel>`) onto the current User and System roots, or by
   its place under the external mount directory onto the other mounted devices.
3. Anything else, including a path under no root, is kept as it is.

Saving uses `to_portable`, loading uses `resolve`; the state manager and `zynthian_processor` apply
them to every processor state. The snapshot file itself is never rewritten on load.

## What is covered

The path rows of a processor's state (`bank_info`, `bank_subdir_info`, `preset_info`,
`preset_subdir_info`) and the value of every controller that is a path (`zctrl.is_path`).

| Engine | What is mapped |
|---|---|
| Sfizz | `.sfz` files and banks (`sfz`) |
| FluidSynth | `.sf2` files and `<file>/<preset>` rows (`sf2`) |
| LinuxSampler | `.gig` files and `<file>#<instrument>` rows (`gig`) |
| LV2 plugins (Jalv) | any controller that is an `atom:Path` property (sample, kit, IR), and the user's `file://` presets (`lv2`) |
| Pure Data | patch folders (`puredata`) |
| ZynAddSubFX | user banks (`zynaddsubfx`) and system banks (`zynbanks`) |
| SooperLooper | sessions (`sooperlooper`) |
| Audio player | files under `files` |
| SysEx | files under `presets/sysex` (`sysex`) |

Not covered: a plugin's own binary state blob (a plugin that stores an absolute path inside it
keeps doing so), and any file outside the roots.

## Adding an engine or a type folder

- A type folder is one row in `TYPE_FOLDERS`. Nothing else is typed per engine.
- An engine whose files live under an existing row needs no code: its `bank_info`/`preset_info`
  rows are mapped by the processor.
- An engine with a bank folder under a new location needs a new `TYPE_FOLDERS` row. The check
  `test_every_folder_an_engine_lists_its_banks_from_is_in_the_table` (in
  `tests/integration/test_portable_native_paths.py`) imports every engine class and fails, naming
  the engine and folder, if a folder in its `root_bank_dirs` is not under a row.
- A new engine adds one entry to the engine table of the test that matches its kind.

## Tests

```
python -m pytest tests/integration/test_portable_paths.py tests/integration/test_portable_lv2_paths.py tests/integration/test_portable_native_paths.py
```

- `test_portable_paths.py`: Sfizz, FluidSynth and LinuxSampler (real engine classes, process I/O
  recorded): save, move the data root, load, the engine is given the same file; old absolute
  snapshots (file there, and root moved); a relabelled stick; a path outside every root kept; the
  snapshot file not rewritten on load; the snapshot's state names the file by its root.
- `test_portable_lv2_paths.py`: the same jobs for an LV2 sample held by a path controller, the
  user's `file://` presets, and that only path controllers are mapped.
- `test_portable_native_paths.py`: the same jobs for Pure Data, ZynAddSubFX, SooperLooper, the
  audio player and SysEx, plus the coverage check above.
