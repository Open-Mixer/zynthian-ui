# Presets and snapshots

- Every PH plugin shows two banks: **Factory** (the plugin's own presets) and **User** (yours, saved through the
  worker).

  ![Factory and User](img/presets.png)

- **Compare A/B/C/D** in the processor's options keeps four settings while you tune, with copy, undo and redo; a
  snapshot keeps them.

  ![Processor options](img/options.png)

- A snapshot keeps PH chains like any others. If plugin-hostd is slow at boot, a processor not built yet is kept in
  the snapshot until it is.
- **Moving old snapshots to PH**: `python3 /zynthian/zynthian-ui/tools/convert_snapshots_to_ph.py <folder>` writes
  `name.ph.zss` beside each snapshot with jalv plugins; it never changes the original.
