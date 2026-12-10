# Design: where a chain runs — plugin-hostd's placement, shown and chosen per chain

Status: built (2026-12-10). Slices 1 to 4 landed on `tomita`: #241 (domain and events), #242 (chain options),
#243 (mixer overlay), #244 (the action and the snapshot). Slices 5 (webconf) and 6 (pictures per kit) are not
built. Ruled 2026-12-09; the rulings are at the end, and what the build settled is in the body.

The PH engine hands every chain's serial runs to plugin-hostd, whose planner decides which members share a
worker process, which run alone, and (from plugin-hostd#484, planner slice (b)) which auto rack chains are
packed together into one worker, `pack:<k>`, up to eight chains. The person can see none of that per chain.
This note designs the view of that placement in zynthian-ui and webconf, and the one choice a person makes
about it. It writes no plan: the planner is the scheduler, the UI reads it and may only ask for a placement
MODE through `place` (owner, 2026-12-09; no `plan_put` exists or is asked for).

## Problem

- Processor options already show one plugin's **Grouping** (the reason word of its plan, as a sentence from the
  domain `plugin-hostd/grouping`) and its **Placement** (auto | own | chain | pool, the person's choice, #187).
  Neither says which OTHER chains the plugin shares a process with. With packs, a crash in chain 3's worker
  takes chains 5 and 7 down with it, and the mixer gives no clue they were together.
- A plan and what runs can differ: a member quarantined after a crash runs `own` while the plan says `chain`;
  a plan the daemon refused leaves every member alone; a run moved by the daemon itself (`history_regroup_s`)
  is seen only by the 2 s poll. The person never sees "planned != running".
- The engine follows the daemon by POLLING (`watch_workers`, `WATCH_S = 2.0`, `plan_get` per run) while the
  daemon's feedback port already tells it: `worker_died`, `worker_respawned`, `instance_restored`,
  `instance_quarantined`. The owner ruled: no polling where events exist.
- Nothing shows a worker's cost (CPU, RSS) next to what it runs, so "is packing worth it on this Pi" is a
  guess.

## Facts this builds on (verified 2026-12-09)

plugin-hostd-protocol, `contract.d/plugin-hostd-protocol/plugin-hostd-protocol.json` and `doc/protocol.md`
(branch `lane/planner-pack`, the one #484 needs):

- `worker_list` — one record per worker, `<worker>:<pid>:<format>:<state>:<core>:<pool>:<place>:<i>,<i>,...`;
  a packed worker's place is `pack:<k>`, its instances those of every chain it runs (`protocol.h`
  `PHD_PLACE_PACK_PREFIX`). `<core>` is always `-` (a worker is pinned to the whole audio-core set).
- `plan_get` (no argument) — the host-wide plan, one record per plan: `<chain>:<planned>:<running>`, the
  segments the plan gives now and the segments that run. `plan_get <chain>` — the segments, then
  `instance:reason` per member (a word of `PLUGIN_HOSTD_GROUPING_REASONS`, or `plan-refused:<code>`), then the
  cores.
- `rack_get <rack>` — `resp 0 <placement> <instance>/<request>/<placed>,...`: the mode the add or place ASKED
  (what persists in the rack; auto is decided again at load) and the placement it runs in NOW.
- `place <instance> <mode>` — `auto | own | chain | pool[:<name>]`; moves a running plugin, the reply names the
  placement, its reasons (`PLUGIN_HOSTD_PROTOCOL_PLACEMENT_REASONS`) and `restart` (a short gap in its audio)
  or `unchanged`; `-546` for a mode the qualification forbids (nothing moves), `-501` for chain of an instance
  in no rack. A person's placement is never packed (#484).
- Feedback events (NUL-terminated lines on the feedback port, `#<n>` sequence under the `seq` extension):
  `worker_died <worker> <pid> <exit:N | signal:N> <instance>,...`, `worker_respawned <worker> <pid>
  <replayed_count> <ms>`, `instance_restored <instance> <worker>`, `instance_quarantined <instance> <worker>`.
  ORDER: what a worker wrote before it died goes out before its `worker_died`.

zynthian-ui (this fork, `tomita`):

- `zyngine/zynthian_engine_plugin_hostd.py`: `daemon` (one per UI: `runs`, `plans`, `clients`, `reasons`,
  `grouping`, `chain_figures`), `worker_record()` (parses `worker_list`, knows `own` and `chain:<n>` only),
  `run_number()` (run 0 of Zynthian chain `c` is hostd chain `c`; run k>0 is `(c+1)*1000+k`),
  `declare_chain()`, `watch_workers()`/`follow_daemon()` (the poll), `read_clients()` (`plan_get <run>`),
  `placing()` (the daemon has `place`), and per engine `place_request` (the person's mode, saved in the
  snapshot through the engine's extended config `"place"`, restored at load), `place()`, `placement_options()`,
  `placement_text()`, `grouping_text()`, `apply_chain_request()`.
- `plugin_hostd_feedback.read()` decodes only `output_set` lines (the meters); every other feedback line is
  dropped on the floor. This is where the events arrive.
- `zyngine/zynthian_plugin_hostd_grouping.py`: `text(reason)` — the daemon's own sentence for a reason word,
  from the installed contract directory; never a word typed in the UI.
- `zyngui/zynthian_gui_chain_options.py`: the first row is the chain's figures footer
  (`daemon.chain_figures[chain_id][3]`), then `> PROCESSORS`, `> MANAGE`.
- `zyngui/zynthian_gui_processor_options.py`: `show_grouping()`, `choose_placement()` → `show_confirm(place_warning)`
  → `place_confirmed()`.
- `zyngui/zynthian_gui_mixer.py`: `zynthian_gui_mixer_strip` draws one chain; `zynthian_gui_mixer.refresh_status()`.
- `tests/fake_plugin_hostd.py`: answers `hello`, `worker_list`, `plan`, `plan_get <chain>`, `add` with
  `place=`, `place`, `instance_info`, `monitor_output`; `grouping=` and placement switches. No `rack_get`, no
  no-argument `plan_get`, no `pack:` records, emits no feedback events.
- Screens: V4 480x320, V5 800x480 (`tests/test_plugin_hostd_control_titles.py` holds a fit at both).

zynthian-webconf (`tomita`): no reference to plugin-hostd at all. Tornado handlers in `lib/`, routes in
`zynthian_webconf.py`, templates in `templates/`, tests in `tests/`.

## What is shown

### 1. The mixer: workers as a light overlay

The mixer is where chains are seen side by side, so sharing is shown there, lightly:

- Under the strips of the chains that run in one shared worker (`pack:<k>`, or several Zynthian chains in one
  `pool:<name>`), a thin band in one hue per worker, 3 px on V4, 4 px on V5, drawn in the strip's legend
  area so no control moves. A chain whose PH members all run in workers no other chain shares (own, or its
  own `chain:<rack>`) gets no band: nothing to say. A chain with no PH member gets nothing.
- **Planned != running**: a strip whose chain has a `plan_get` record with `planned != running` gets a hatched
  band (or a hatched corner mark when it has no band), and its footer in chain options says so (below).
- **Long-press** on a strip's band opens the chain's Placement screen (section 2); the first tap does what it
  does today. No new gesture is taken from the strip itself.
- The overlay is a section switch named **Workers** in Admin > USER INTERFACE (the mixer has no options menu;
  the ruling: section in/out is a switch labelled with the section name only). The person's setting persists in
  the UI's config as `ZYNTHIAN_UI_MIXER_WORKERS` (`0` = off), read by `zynthian_gui_config.mixer_workers`.
  Default: on (ruled, Q4). With the switch off nothing is asked of the daemon for the overlay. While the mixer
  is shown, the bands are redrawn on the daemon's events.
- Colours are a look token in `zynthian_gui_config`, `ZYNTHIAN_UI_COLOR_WORKER_BANDS` (comma-separated colours,
  set by zynthian-sys `config/ui-looks`, as the main menu's grid and the knob's metal take theirs,
  `docs/ui-look-tk-widgets.md`), never typed in the mixer: one ordered list of band hues, cycled by worker;
  unset, the stock list in `zynthian_gui_config`.

### 2. Chain options: the Workers row, and the Placement screen

A row right under the figures footer:

```
Workers 2: gate+amp+cab · delay              ← one line, ellipsis, tooltip on long-press
```

- One line, `min-width 0`, ellipsis, never sizing the layout; plugins by display name, never URI. The count is
  the number of workers that run this chain's PH members; the members are grouped by worker in signal order,
  `+` inside a worker, `·` between workers. When a worker is shared with other chains the group gets the
  suffix `(with 3, 5)`, the Zynthian chain ids; when `planned != running`, the row ends with ` ≠`.
- Selecting the row opens the **Placement** screen, a selector (`zynthian_gui_selector`) listing one row per
  worker that runs a member of this chain:

```
> WORKERS
pack 1 · with chains 3, 5         gate+amp+cab          RSS 41 MB  CPU 12%
own                               delay                 RSS 18 MB  CPU  4%   quarantined ≠
> PLACEMENT
☐ Run in its own process
```

  - The first column is the worker's place as `worker_list` says it (`pack <k>`, `chain`, `own`, `pool <name>`),
    the shared chains after it; the middle the members by display name; the right the figures where they can
    be read (section 3). A row whose running placement differs from the plan ends with `≠`; a quarantined
    member says `quarantined`.
  - **Long-press** on a worker row shows the reasons: for each member, `zynthian_plugin_hostd_grouping.text()`
    of its `plan_get <run>` reason, and the placement reasons the last add or place answered
    (`engine.placement_text()`). Sentences are the daemon's, from the contract directory.
  - A row is never wider than the screen: at 480x320 the figures column is dropped first, then the shared
    chains; what was dropped is in the long-press text. The two layouts are fixed by tests, pictures per kit
    follow when a slice lands.

### 3. Per-worker CPU and RSS

`worker_list` gives each worker's pid. RSS is one read of `/proc/<pid>/status` (`VmRSS`). CPU is a delta of
`utime+stime` of `/proc/<pid>/stat` between two reads over the elapsed time, so it exists only from the
second reading on. While the Placement screen is shown it re-reads `/proc` every 2 s (a local file read, no
daemon verb, the way the mixer's meters refresh while shown); the first row shows `CPU —` until the second
read. Nothing is read while the screen is hidden. If `/proc/<pid>` is unreadable (a worker that died between
the list and the read), the figures are blank, never an error.

### 4. Chain options: Placement, one action

Under `> PLACEMENT` in the Placement screen (and nowhere else), ONE action with two states:

- `☐ Run in its own process` — the chain's PH members run as the planner decides (auto). Selecting it sends
  `place <instance> chain` to every PH member of the chain, in signal order, after ONE confirmation that
  carries the engine's `place_warning()` (a move restarts a plugin: a short gap in its audio). `chain` is the
  rack's own worker `chain:<rack>`, which the planner never packs: the chain runs in a process of its own,
  shared with no other chain. (Why not `own`: that is one process PER PLUGIN and is already the per-processor
  option; the row says "its own process", singular. Ruled: `chain`, Q1.)
- `☒ Run in its own process` — selecting it sends `place <instance> auto` to every member: back to the
  planner's decision, packed again when it sees fit.
- A member whose qualification forbids `chain` (`-546`, needs-isolation) is NOT a failure of the action: the
  daemon keeps it `own`, the engine keeps its `place_refusal`, and the Placement screen shows that member's
  row as `own` with the reason on long-press. The action is "done" when every member answered; the screen's
  info line says `Chain in its own process; delay stays alone (needs isolation)`.
- The state of the mark is DERIVED, never stored: checked when every PH member that may share a worker
  (its last placement reply did not name `needs-isolation`) has `place_request == chain`; unchecked
  otherwise. A chain whose members the person mixed by hand in processor options (one `own`, one `chain`)
  shows unchecked with the footer `members placed one by one`, and the action, taken, places them all.
- A member the person put `own` or in a pool by hand in processor options rejoins the plan first: `chain` is the
  rack's worker, and only a member in the rack has one.
- The per-processor Placement in processor options stays as it is: the chain action is a convenience over it,
  not a second mechanism.

### 5. Saved in the snapshot: yes, as the members' requests

Recommended: the person's choice rides the snapshot, because a person's explicit choice persists (ruling) and
because the device is restarted far more often than it is re-configured. It costs no new key: each member's
`place_request` is already saved in the engine's extended config (`"place"`, `set_extended_config` →
restored at load, then `apply_chain_request()` sends `place <i> chain` once the plan made the rack). hostd's
`rack_get` holds the same request while the daemon runs, so the snapshot is the record across daemon
restarts and the rack is the record across UI restarts; at load the UI writes its record, and the two agree.

A plugin added later to a chain that is in its own process inherits `chain` when every other PH member of the
chain that may share a worker requests `chain` (derived from the members at the moment of the add, no stored
chain flag). Ruled so, Q2. The add itself still says `place=auto`: the daemon refuses `chain` for an instance
that is in no rack yet (`-501`), so the inherited request is the member's `place_request`, sent as
`place <i> chain` by `apply_chain_request()` once the plan made the rack, as at a snapshot load. A member
restored from a snapshot keeps its own saved choice: nothing is inherited when an extended config reached the
engine.

### 6. webconf: the fuller diagram

A new page **Plugin host** (`/lib-plugin-host`, `lib/plugin_host_handler.py`, template
`templates/plugin_host_block.html`), read-only:

- Reads plugin-hostd directly over its command port (the port zynthian-sys's start script uses, read from the
  same configuration the UI reads, `PHD_CONF`), with the installed Python client `plugin_hostd_protocol`
  (python3-plugin-hostd-protocol), never a copy of the codec: `worker_list`, `plan_get`, and for each chain
  `plan_get <chain>` and `rack_get <chain>`.
- Draws one box per worker (place, pid, state, RSS, CPU as in section 3), the chains inside it, the members
  inside each chain by display name (from the UI's catalogue, `zynthian_plugin_hostd_catalogue`, or the uri's
  last path word when the catalogue is not importable), the request/placed pair per member, the reasons
  under each, and a `≠` on any chain whose plan is not what runs. Chains that are Zynthian chains are labelled
  with the Zynthian id (`run_number()` inverted: `c` for `c < 1000`, else `c // 1000 - 1`, run `c % 1000`).
- Refresh: the page loads once, and reloads its data on the daemon's feedback events through the existing
  websocket handler pattern (`zynthian_websocket_handler.py`): the handler holds one feedback connection and
  pushes `refresh` to open pages on `worker_died`, `worker_respawned`, `instance_restored`,
  `instance_quarantined`. No timer.
- No `place` from webconf (ruled, Q6). When the daemon is not there, or answers no `worker_list`
  (mod-host), the page says `plugin-hostd is not running` and nothing else.

## Data flow

```
plugin-hostd ──feedback port──► plugin_hostd_feedback.read()
                                  ├─ output_set lines → panel meters (as today)
                                  └─ worker_died | worker_respawned | instance_restored | instance_quarantined
                                       → daemon.placement.invalidate(); zynsigman S_PLUGIN_HOSTD / SS_PLUGIN_HOSTD_PLACEMENT
                                           ├─ mixer (shown): redraw the bands
                                           ├─ chain options / Placement screen (shown): re-read, redraw
                                           └─ follow_daemon(): rebuild the routes (today's poll body, now event-driven)

screen open ──► daemon.placement.read():  worker_list, plan_get, plan_get <run>, rack_get <run> for the chain's runs
                 → placement map {worker: (place, pid, state, [members]), chain: (planned, running, reasons, requests)}
```

- **Read on open, refresh on events, no polling.** `zyngine/zynthian_plugin_hostd_placement.py` holds the
  map and its readers (pure functions over the records, testable without a socket). A screen reads the map
  when shown; an event marks it stale and signals; a shown screen re-reads. Nothing reads while nothing is
  shown — except `follow_daemon()`, whose job (routes follow a move) is needed shown or not, and which now
  runs on the event instead of every 2 s.
- **The poll goes.** `watch_workers()` stays only as the fallback for a daemon that gave no feedback port (an
  older daemon, or one another UI started): `plugin_hostd_feedback.sock is None` ⇒ poll as today; a feedback
  connection ⇒ no poll. One place decides it (`ensure_watch()`), and a test holds that with a connected fake
  no `plan_get` is sent over ten seconds without an event.
- **Absent or old**: `daemon.identify()` False (nothing on the port) or `placing()` False (a daemon with no
  `place`) ⇒ no Workers row, no Placement screen, no overlay, no webconf boxes: the feature is HIDDEN, never
  an error. A daemon that answers `worker_list` but a `plan_get` without argument it does not know (before
  `lane/planner-pack`) ⇒ grouping from `worker_list` alone (the members per worker are in its records), and
  no `≠` mark anywhere; a worker record with a place the UI does not know (`pack:<k>` before this lands, or a
  later word) is shown with the word as it is: `worker_record()` keeps the raw place.
- **Display names, never URIs**: members are named by the processor's name as the chain shows it; a member in
  `worker_list` that no processor of this UI owns (another controller's instance) is named by the catalogue,
  else by its instance number.

## What it does not do

- It does NOT change the chain: no routing, no order, no presets, no parameters, no MIDI learn. Only which
  process a member's audio runs in. The chain's `rebuild_audio_graph()` runs after a move exactly as it does
  today after the daemon moves a member by itself, because a member's jack client can change with its worker.
- It writes no plan. There is no `plan_put`; the only verb it sends is `place <instance> <mode>`, which asks
  for a mode and lets the daemon decide the rest (`-546` keeps a plugin where safety puts it).
- It configures nothing new in the daemon: no pack size, no grouping switch, no pool names. Derive, don't
  configure.

## Dependencies

- **plugin-hostd#484** (planner slice (b), stacked on #483, needs plugin-hostd-protocol `lane/planner-pack`):
  packs exist only once it lands; `worker_list` then says `pack:<k>`. Two gaps named there and being fixed in
  it, which sections 1 and 2 need for packs: (1) the no-argument `plan_get` must list the auto packs, else the
  `≠` mark cannot be computed for a packed chain and is not shown for it; (2) an unattributed crash must
  respawn the pack AS A PACK, else the overlay shows the chains as separated after a crash while the plan says
  packed — a true `≠`, which this view would then surface, correctly. Slices 1 to 3 work today against
  `chain:<rack>` and `own` and need nothing of #484 to land.
- plugin-hostd-protocol ≥ the version that declares `rack_get` reply shape and the feedback events' typed
  arguments (`PHD_EVENT_ARGS`, repo commit d1096f5): the UI decodes them with the client, never by hand.

## Tests to write

All with `tests/fake_plugin_hostd.py`, extended once for every slice: `verb_worker_list` records with
`pack:<k>` and several chains' members, a no-argument `verb_plan_get` (host-wide, `planned != running` when a
member is quarantined), `verb_rack_get`, and a feedback writer that emits the four events on demand.

- `test_plugin_hostd_placement_map.py`: from fixed records, the map groups chains per worker; `≠` only where
  planned != running; reasons by `zynthian_plugin_hostd_grouping.text()`; an unknown place word kept raw; a
  record of fewer fields ignored; mod-host or no daemon ⇒ empty map and `shown() is False`.
- `test_placement_events.py`: an emitted `worker_died` invalidates the map and `follow_daemon()` runs once; with
  the feedback connected, no `plan_get` is sent in ten seconds without an event (the poll is off); with no
  feedback port, the poll runs as today. Sabotage: comment the invalidation out, the first test goes red.
- `test_chain_placement_action.py`: the action sends `place <i> chain` to every PH member in signal order after
  ONE confirm; `-546` on one member leaves the others placed and the info line names it; the mark is derived
  (mixed members ⇒ unchecked); back to auto sends `place <i> auto`; a chain with no PH member has no row.
- `test_chain_placement_snapshot.py`: save with the chain in its own process, load into a fresh chain manager
  against the fake: every member's `place_request == chain` and the fake received `place <i> chain` after the
  plan; a member added after the load inherits `chain` as its `place_request`, sent as `place <i> chain` after
  the plan.
- `test_chain_placement_view.py` (built in slice 2 with the Workers row and the Placement screen, whose fit it
  holds): the Workers row and every Placement row fit on one line at 480x320 and 800x480
  with the longest display names of the catalogue fixture, the figures column dropped first; no label widens
  its frame (as `test_plugin_hostd_control_titles.py` holds its fit).
- `test_mixer_workers_overlay.py` (xvfb): bands drawn for shared workers only, one hue per worker, hatched on
  `≠`, none with the switch off; the switch persists through a config round-trip.
- webconf `tests/test_plugin_host_page.py`: the handler renders the boxes from the fake's records, says
  `plugin-hostd is not running` with nothing on the port, and never sends `place`.

## Slices

Slices 1 to 4 are built (#241, #242, #243, #244, each closing its issue #237 to #240); 5 and 6 are not.

1. **Domain and events** — `zynthian_plugin_hostd_placement.py` (the map), `worker_record()` keeps the raw
   place, the feedback reader dispatches the four events through zynsigman, `follow_daemon()` runs on them,
   the poll only without a feedback port. Fake: pack records, host-wide `plan_get`, `rack_get`, events.
2. **Chain options** — the Workers row and the Placement screen with reasons on long-press and RSS/CPU while
   shown.
3. **Mixer overlay** — the bands, the hatch, the long-press to the Placement screen, the Workers switch.
4. **The action and the snapshot** — "Run in its own process" / back to auto, the derived mark, the inherited
   `place=` on a later add.
5. **webconf** — the Plugin host page, event-driven refresh.
6. **Pictures per kit** — V4 and V5 screenshots in `docs/panels/` style once 2 and 3 land, and a row in
   `docs/ph/README.md` pointing at a user page (`docs/ph/workers-and-pools.md` grows the chain view).

## Rulings (2026-12-09)

The six questions the proposal carried are decided; slice 4 is unblocked.

- **Q1 — The chain-level action asks for `chain`** (owner): the chain in ONE process of its own, which the
  planner never packs; `own` (one process per plugin) stays the per-processor option.
- **Q2 — A plugin added later to a chain in its own process INHERITS `chain`** (owner): derived at the add from
  the other PH members' requests, no stored chain flag; the request follows the plan (section 5).
- **Q3 — RSS always, CPU only while the Placement screen is shown** (owner): RSS is one read of
  `/proc/<pid>/status`; CPU a `/proc` delta every 2 s while shown, nothing while hidden.
- **Q4 — The Workers overlay is ON by default** (owner): a person's off persists in the UI's config.
- **Q5 — Reasons are read on long-press of a worker row** in the Placement screen (coordinator, the
  recommended option under the owner's "decide with the recommended option" rule); the per-processor Grouping
  stays as it is.
- **Q6 — webconf is read-only, no `place` from it** (coordinator, same rule): the device takes the choice, the
  snapshot records it.

Recorded on zynthian-ui#229 the same day.
