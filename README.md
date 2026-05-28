# Penguin Character — a Factorio mod

Reskins the player character as a penguin: a fully **8-direction animated waddle**, a
team-colorable belly, and a **green toy water pistol** when you're armed. 🐧

![preview](PREVIEW.png)

*(Top to bottom: the 8 facing directions, the same directions holding the water pistol,
and the south-facing waddle cycle.)*

## Features

- **Directional walk cycle** — the penguin faces its heading (N, NE, E, … NW) and
  waddles with a body sway and alternating feet, for idle, running, and mining.
- **Green water pistol** — when you have a gun equipped, the penguin holds a little
  green toy water pistol and aims it through all 8 directions while standing.
- **Player color** — your chosen color (`/color` or the in-game color picker) tints
  the penguin's belly, using Factorio's normal team-color system.
- Applies to every armor state (no armor, modular, power armor, …).

## Requirements

- Factorio **2.0** (developed/tested against 2.0.76). No other mod dependencies beyond `base`.

## Installation

The mod folder is [`penguin-character/`](penguin-character/) in this repo. Put it into
your Factorio **mods** directory, which lives at:

| OS | Mods folder |
| --- | --- |
| Windows | `%APPDATA%\Factorio\mods` |
| macOS | `~/Library/Application Support/factorio/mods` |
| Linux | `~/.factorio/mods` |

### Option A — unzipped folder (simplest for trying it / hacking on it)

```sh
git clone https://github.com/xrisk/factorio-penguin.git
# macOS example — copy just the mod subfolder into your mods dir:
cp -R factorio-penguin/penguin-character "$HOME/Library/Application Support/factorio/mods/"
```

The folder **must** be named exactly `penguin-character` (it matches `name` in
`info.json`).

### Option B — packaged zip (recommended for most users)

Download `penguin-character_0.1.0.zip` from the
[**Releases**](https://github.com/xrisk/factorio-penguin/releases) page and drop it
straight into your mods folder (no need to unzip — Factorio loads mod zips directly).

### Enable it

1. Start Factorio (or restart it if it was already running — mod changes only load on
   start).
2. **Mods** → make sure **Penguin Character** is checked, or check it directly in
   `mods/mod-list.json`:
   ```json
   { "name": "penguin-character", "enabled": true }
   ```
3. Load a save or start a new game. Set your color with `/color` to tint the belly.

## Known limitation

When **shooting while moving**, the penguin faces front (toward the camera) holding the
pistol rather than aiming directionally. This is intentional: Factorio's
`running_with_gun` state uses an 18-direction layout encoding gun-aim × movement combos
whose mapping is undocumented and buggy even in the vanilla character — so a single
safe front-facing pose is tiled across all 18 slots. Directional aiming works correctly
when **standing still** and armed.

There are also no character shadows, and all armor tiers share the same penguin sprite.

## Development

Sprites are **generated**, not hand-drawn — edit the generator, not the PNGs:

```sh
# requires python3 + ImageMagick (`magick`)
python3 tools/gen_penguin.py contact   # write preview contact sheets to /tmp
python3 tools/gen_penguin.py build     # regenerate every sheet into penguin-character/graphics/
```

`tools/gen_penguin.py` draws the penguin parametrically at any facing/waddle phase and
assembles the sheets in Factorio's layout (rows = directions, columns = frames,
`line_length = frame_count`). The mod itself overwrites
`data.raw.character.character.animations` in `penguin-character/data-final-fixes.lua`.

See [`CLAUDE.md`](CLAUDE.md) for the non-obvious Factorio sprite-sheet conventions and
gotchas discovered while building this.

## License

[MIT](LICENSE).
