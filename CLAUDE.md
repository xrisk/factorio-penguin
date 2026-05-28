# penguin-mod

A Factorio mod (`penguin-character/`) that reskins the player character as a penguin
with a full 8-direction animated waddle and a green toy water pistol when armed.

## Layout
- `penguin-character/info.json` — mod manifest (`factorio_version: "2.0"`, depends `base`).
- `penguin-character/data-final-fixes.lua` — overwrites `data.raw.character.character.animations`.
- `penguin-character/graphics/*.png` — generated sheets. Per state there is a body sheet
  and a belly `_mask` sheet (team color). Frame size 72x92, drawn at `scale = 0.5`.
  - `run` / `idle` / `mine` / `idlegun` — 8 directions; `rungun` — 18 directions.
- `tools/gen_penguin.py` — the parametric generator. **Edit art here, not the PNGs.**
  `python3 tools/gen_penguin.py contact` writes preview contact sheets to /tmp;
  `python3 tools/gen_penguin.py build` regenerates every sheet into graphics/.

The installed copy lives at `~/Library/Application Support/factorio/mods/penguin-character/`
and is enabled in that dir's `mod-list.json`. Re-copy after edits (wipe graphics first,
the sheet set changes); Factorio must be **restarted** to pick up changes.

## Sprite-sheet conventions (verified against the base game)
- **Sheet layout is rows = directions, cols = frames, `line_length = frame_count`.**
  Confirmed via base `level1_running.png` = 1936x1056 = (88*22) x (132*8): 22 frame
  columns, 8 direction rows.
- **Direction index 0 = North (facing away), increasing clockwise** (N, NE, E, SE, S,
  SW, W, NW for 8). `gen_penguin.py` maps `theta = (index/dir_count)*2*pi`.
- Base direction counts: idle/idle_gun/running/mining = 8; **running_gun = 18**.

## Non-obvious gotchas
- **`running_with_gun` must have exactly 18 or 40 directions** (it encodes gun-aim x
  movement combos). The 18-direction mapping is **undocumented and buggy even in
  vanilla 2.0.76** (forum: "moonwalk" when moving one way while firing another). We
  do NOT try to make it directional — `rungun.png` tiles a single front/south pistol
  pose across all 18 directions (`south_only=True` in the generator). Looks
  non-directional but never broken. Directional aiming lives in `idle_with_gun` (8-dir,
  correct). Other fields accept any direction_count.
- A single `animations` entry with **no `armors` key** is the catch-all fallback, so
  one entry covers every armor state.
- **All movement-adjacent states must share the same direction_count (8).** If `running`
  is 8-dir but `idle` is 1-dir, the penguin snaps to front-facing the instant it stops.
- The green water pistol is on the **body** layer (untinted); only the belly is on the
  `apply_runtime_tint` mask layer.
- **ImageMagick `+append`/`-append` collapse if you add `-flatten`** — it re-crops to a
  single frame via page geometry. Assemble sheets with plain `+append`/`-append` on
  `PNG32:` inputs (preserves alpha). To preview transparent frames on a background use
  `-background <c> -alpha remove -alpha off`, never `-flatten`. No usable font for
  `-annotate` on this machine.
- **Headless validation while the game is open:** Factorio holds an exclusive `.lock`
  on the write-data dir. Redirect it via a custom config to run a second instance:
  ```
  factorio -c <tmp>/config.ini --mod-directory <tmp>/mods --dump-data
  ```
  config.ini `[path]` with `read-data=/Applications/factorio.app/Contents/data` and
  `write-data=<tmp>/write`. `--dump-data` runs the full data stage and writes
  `script-output/data-raw-dump.json` — catches structure/dimension/missing-file errors
  but does NOT confirm rendering, facing, or anchoring (those need launching the game).
- No PIL on this machine; generator shells out to `magick` per frame.

## Anchoring / tuning knobs (in gen_penguin.py + lua)
- `SHIFT = util.by_pixel(0, -17)` in the lua positions the feet on the entity origin.
  If the penguin floats above / sinks into the ground in-game, adjust this (and/or
  `SCALE`). This is the most likely thing to need a tweak after the first in-game look.
- Motion amplitudes: `RUN_MOTION` / `IDLE_MOTION` / `MINE_MOTION` dicts (sway/bob/foot/lean).
- Frame counts per state are the args to `build_sheet(...)`; `running` waddle is driven
  by the character's `distance_per_frame` (0.13), not `animation_speed`.

## Status / known limitations
- 8-direction animated waddle + directional water-pistol aiming (idle) are done and
  load cleanly (verified via --dump-data).
- `running_with_gun` (shoot-while-moving) is intentionally non-directional (see above).
- No shadows, no separate armor sprites (power armor etc. all show the same penguin).
- **Pending: in-game visual confirmation of facing direction and ground anchoring** —
  cannot be verified headless.
