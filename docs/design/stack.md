# Stack

## Choice

**Python 3.11+ with Pillow 13.0.0**, scripts run from the plugin's skills. Chosen by the
owner on 2026-12-12 over two Node options:

| Option | For | Against |
|---|---|---|
| Node 20+, `@resvg/resvg-wasm` + `pngjs` | no native module, same runtime as tgma | WASM slower than native in Node ([resvg-js](https://github.com/thx/resvg-js)) |
| Node + `sharp` | one library for everything | native binaries, Windows status unverified |
| **Python + Pillow** (chosen) | mature image operations (alpha, palette quantization, resize, drawing) | every user must install Python |

What it cannot do: Pillow does not rasterize SVG. Code-drawn processes draw with
`PIL.ImageDraw` directly; adding SVG would need a new dependency (through `/tgma:tech`).

Risk accepted: the plugin's audience is broad, and every user must install Python 3.11+
and Pillow. The README and the setup assistant check and say so.

## Toolchain

- **install**: `pwsh -File tools/install.ps1` creates `.venv/` and runs
  `pip install --require-hashes --no-deps --only-binary :all: -r requirements.txt`.
  `requirements.txt` pins each package with the hashes of its wheels (CPython 3.11-3.14,
  Linux, Windows, macOS): it downloads nothing that file does not declare and builds no
  source package. A fresh worktree runs it first.
- **test**: `./tools/test.ps1` (never `pwsh -File`, which agent permissions do not match)
  runs `unittest` with the `.venv` Python; a failed test exits non-zero.
- **render examples**: `./tools/render-examples.ps1` rebuilds the example assets. It runs the
  commands of each `examples/<name>/render.json` from that folder: a script of
  `processes/<id>/scripts/` and its arguments. Before running anything, it refuses a script
  whose `process.json` is missing or declares `"backend": "agy"`.
- **build, headless, capture, serve, play**: `null` (a plugin has no build or game).
- Machine prerequisites: `python3` 3.11+ with `venv` (Debian/Ubuntu: `python3-venv`),
  and `pwsh` 7 for contributors only (users of the plugin need Python and Pillow, not
  `pwsh`; see the README).
- Distribution `claude-plugin`: the marketplace entry in this repository; nothing to build.
  Work is merged into `develop`; users install from `main`, which receives published versions only
  ([decisions.md](decisions.md), 2026-12-16).
  Claude Code refreshes an installed plugin only when `version` in
  `.claude-plugin/plugin.json` changes, so a release users must get bumps it (#94).

## Test strategy

See [tests.md](tests.md).

## Rules for the implementer

- Scripts live in `processes/<id>/scripts/` and use only the standard library and Pillow.
- Unattended, you start Python only through `./tools/test.ps1` (no argument, the whole suite) and `./tools/render-examples.ps1`: `python3 <script>` and `python3 -m unittest` are
  refused. See a script's result through a test, or a command in a `render.json`.
- A new dependency is never installed by an agent: list it under `## New dependencies`.
- Never edit `requirements.txt` hashes by hand.
- Paths with `pathlib`, no shell calls: scripts must run on Linux and Windows.

## Known pitfalls

- On the Windows CI jobs, the temporary folder and the repository can be on different drives, where
  `os.path.relpath` fails: a test of a script that writes relative paths first copies its
  inputs into its temporary folder.
- On Windows, Pillow's wheel contains native `.pyd` files; Smart App Control may flag them
  (unverified).
- `Image.getdata` is deprecated in Pillow 12 (removed in 14) and its replacement,
  `get_flattened_data`, does not exist in older versions: read and write pixels with
  `image.load()`, in tests too.
- The last digit of a float `sum()` differs between Python 3.11 and 3.12: `round` a computed value
  before it orders what is drawn, or the same script gives other pixels.
- `draw.py` and `redraw.py` do not put a drawing script's folder on `sys.path`: a script that
  imports a module of its own folder first inserts that folder, as `examples/kit/` and
  `examples/army/` do (#546).
- agy's JPEGs carry the magenta background's colour 3 to 4 pixels into the sprite: despill a
  wider band than the anti-aliased edge (`processes/agy-sprite/scripts/sheet.py`).
