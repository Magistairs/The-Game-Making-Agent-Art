# Tests

| Kind | Used | Why | Command |
|---|---|---|---|
| Unit | yes | see [What the unit tests check](#what-the-unit-tests-check) | `./tools/test.ps1` (the only form agents may run) |
| Integration | no | the processes are independent scripts; nothing to integrate yet | |
| Real play tests | yes, as functional tests | a test project re-runs each unattended process with `backend: none` (never one that calls agy) and compares the output to a reference | `.venv/bin/python tests/functional/run.py` (`.venv/Scripts/python.exe` on Windows), playtester only |
| Screenshots or captures | no | outputs are images already, compared directly | |
| UI tests | no | no UI | |

## What the unit tests check

One bullet per script or doc. To add coverage, add a bullet or extend that script's own
bullet, never another one: parallel PRs then change different lines and do not conflict.
Compare a text file a script writes with a committed one by `read_text`, as `tests/test_kit.py`
does: a Windows checkout has CRLF line endings, so `read_bytes` fails there (#457).

To run a script in a test, use `run_script` of `tests/script_runner.py`: it runs the script's
`__main__` block without starting an interpreter, which keeps the suite fast. Pass `real=True`
only when the process itself is under test (one case per script). Some older tests, and those
whose commands need a working directory (`tests/test_kit.py`), still start an interpreter.

- Declarations: lint; the `setup` skill and declaration are found; the declarations alone,
  skipping those with an empty `assetKinds`, select `code-drawn`, `rig` and `transition-tiles`
  for "no external tool"; for a pixel-art sprite (`sprites` in `assetKinds`, the entry
  `pixel art` in `styles`) they select `agy-sprite` and `code-drawn`, and with `backend: none`
  only `code-drawn`.
- `rig.py`: a part rotates around its pivot; a two-bone limb reaches its target and an
  unreachable one stops the run; parts are drawn in their order; a look is drawn upright; a joint gap takes the parent's
  edge colour, the outline is added and the strip and data file are byte-identical on re-run; a
  bad rig writes nothing; the data file holds the `recipe`; a GIF preview has one frame per pose;
  inputs and output on different Windows drives are refused.
- Code-drawn fixtures: coin and shaded character are re-drawn and compared to their
  reference pixel hashes.
- `draw_helpers.py` (`tests/test_code_drawn.py`): the script of `pixel-art.md` imports it through
  `draw.py` in a new interpreter; its masks are those of the shaded character, which holds its own
  copy; its round shading keeps the light on the same side once the shape is mirrored, and
  gives the shades of `examples/courier/`; the rim shading, the lone pixels, the outline and the
  ground tile are checked on small images.
- Example meadow (`examples/pixel-meadow/`): three shades or more of each main material in the
  scene; the ground tile variants differ, pass `tiles.py check` and are never laid next to
  themselves.
- `draw.py`: `--preview` enlarges every pixel and leaves the PNG unchanged; `--version`
  names Python and Pillow, and without Pillow it gives one line that names `check.py`; output folders are created; a bad palette, a missing colour, a
  missing `draw()` or a non-image result each give one line and exit code 2. An animation
  writes its strip, frame data (byte-identical on re-run) and looping GIF; each failing frame
  check (size, visible, grounded, integrity) and the palette check of the strip write nothing; a bad `FRAMES`, `FRAME_MS` or a GIF
  without `--ground` gives one line. A script with `VARIANTS` writes one row per combination
  and its `rows` data (byte-identical on re-run); a failing row is named and writes nothing;
  `--only` limits the preview. Without `FRAMES`, `--columns` lays the rows of the preview in a
  grid, on the `--ground` colour when given, and a GIF preview shows the rows one after the
  other, `FRAME_MS` each; `--columns` without a preview, with a GIF or without `VARIANTS` gives
  one line, and `redraw.py` fails a GIF preview of such a sheet.
- `turntable.py` (`tests/test_turntable.py`): a box seen from above is its top in one lit tone;
  the part nearer the camera is drawn last in 16 directions and three pitches, whatever the
  order of the model, and parts at the same depth keep that order whatever the last digit of
  the sums; the light stays on the same side of the image while the subject turns; a
  mark shows only when its face does, and keeps its palette colour when flat; the outline and
  the cast shadow can be turned off; a drawing that reaches the edge of the image is refused,
  and so is one that lies outside it; a wheel takes its number of sides and its bevel; a rod is a
  cylinder between its two points in every direction; `offset` gives the pixel a point of the model is drawn at; a part drawn on its own
  sheet without shadow, laid over the sheet of the subject, covers it where it stands;
  the script of `turntable.md` runs through `draw.py` and `redraw.py` in a new interpreter, and
  gives the same pixels again.
- `draw.py --palette-only`: accepts palette colours and full transparency, and writes
  nothing on an off-palette pixel.
- Docs: the `plugin install` lines of every doc match the plugin manifests; every local
  link and image exists; the README's prose says Antigravity, with `agy` only in code and links.
- `redraw.py`: reports changed, unchanged, failed and skipped assets on a temporary project;
  writes nothing with `--check` or for a `palette-only` asset with an off-palette pixel;
  writes an animation's strip and frame data (failing a failed frame check or a GIF preview);
  never runs or lists a script in `node_modules` or `vendor`; builds a transition set again from
  its redrawn tiles (with `--check`, sees it go stale and writes nothing), fails one with a
  missing tile and skips one without a recipe; rebuilds a rigged strip after a palette change
  (with `--check`, sees it go stale and writes nothing; keeps the keys `asset_data.py` added) and
  fails one with a missing input, leaving its files; rebuilds a breathing loop from its redrawn
  still (with `--check`, sees it go stale and writes nothing; equals a direct `breathe.py` run;
  `unchanged` on the second run; keeps `asset_data.py`'s keys), and from a still with no drawing
  script whose PNG was recoloured; fails a loop with a missing still, an unusable recipe or rows
  that no longer fit, leaving its files and the batch going.
- `kit_check.py` (`setup`): passes a coherent kit, with each asset's outline share and width in
  its table; fails a building at half scale, an asset
  without the contract's outline and one off the palette; also runs the checks of
  `check_asset.py`: names the one asset with too little contrast and counts it once, names the
  frame of a sheet that touches the top edge; gives one error line for a missing
  file, an unknown kind or a sheet whose data does not match; measures an animation sheet row
  by row and names the row that fails; warns, without changing the exit code, about an object that
  is hard to see on one ground tile and not on another (also a sheet row, and with an undecided
  `ground`), and prints nothing for a kit without a ground tile; prints one line per check skipped for an undecided field
  and still fails the others (with the `size` of one kind undecided, still fails the scale of an
  asset of another kind drawn at half scale).
- `kit_add.py` (`setup`): creates the list with the kind read from the plan; finds an existing list
  under another name, keeps its entries and adds no file twice; refuses with one line each a
  preview, guide, `.agy` image, transition sheet, loose frame, cut source image, empty or
  unreadable PNG and a sheet that does not match its data; writes nothing for an unknown entry or
  a `kit.json` that is not a list.
- Example kit (`examples/kit/`, `tests/test_kit.py`): the commands of its `render.json` give the
  committed pixels (PNG and GIF) and data files; `contract.py`, `kit_check.py` and `tiles.py
  check` pass and name no undecided field, and `kit_check.py` fails the shop at half scale.
- Example courier (`examples/courier/`): three shades or more per main material, six different
  frames or more per direction, and the same head in every frame of a direction.
- `check_frames.py` (`setup`): reports each defect of a strip drawn in the test with its frame
  and position, passes a clean one, follows the limits of the data file and `--island-size`,
  and gives JSON or a usage error.
- `asset_data.py` (`setup`): writes the data file of a character, a building with a
  footprint and a strip, byte-identical on re-run, and writes nothing on an error or when the
  anchor, or the unit a footprint needs, is undecided.
- `scene.py` (`setup`): gives a picture of the map's size times the scale, byte-identical on
  re-run; places bottom-centre, centre, data-file and strip anchors on their cell; draws the
  lower object in front; takes one tile of a sheet and refuses a tile number outside it;
  writes nothing on an error or when the unit or an object's anchor is undecided.
- `contact_sheet.py`: lays out a grid of equal cells on the ground colour, skips previews,
  intermediate outputs and `.agy.png` images, gives the same bytes for the same folder, fails on an empty one,
  and prints size, opaque colours and palette share.
- `motion_sheet.py` (`setup`): gives a sheet of the expected size for a known strip and for a
  sheet of variants, byte-identical on re-run; refuses a strip image whose size differs from
  the one its data gives, as `check_frames.py` does; `--track` draws the path on the onion skin.
- `breathe.py` (`setup`): on a character drawn in the test, the head then the chest sink by the
  depth and come back in the same order; everything below the chest and the frame size are those
  of the still; no new colour or alpha, and `check_frames.py` passes; the same files on re-run; bad
  rows or depth, an output over the still, an opaque image and a still and a strip on different
  drives (simulated) give one line, exit 2 and nothing written; the data holds the still's relative
  path and the head, chest and depth values.
- `ground.py` (`setup`): on the walks of `examples/kit/` (sailor), `examples/courier/` and
  `examples/rig-walk/`, writes back exactly the committed data file, `groundPerFrame` included, the
  same on a second run; on a strip whose feet are together, exits 1 and leaves the file as it is.
- `tools/icon.py`: the plugin icon matches what it draws.
- `tools/render-examples.ps1`: on a copy of `examples/` without `kit/` (covered above) and `army/`,
  writes the outputs of each folder's `render.json`, a folder it does not know included, with the
  pixels of the committed PNGs and GIFs and the text of the committed data files; exits non-zero when
  a command fails, and refuses an agy process before running anything. The sheets and data files of
  `army/` are drawn by their `draw:` lines and compared, nothing written. Without drawing anything,
  the `draw:` lines of the examples name the palette, output and preview of their `draw.py` commands.
- Environment (`tests/test_env.py`): the installed Pillow is the one `requirements.txt` pins.
- Plugin manifests: both name the author, the marketplace has a description, and no
  `CLAUDE.md` sits at the plugin root.
- `check.py` (`setup`): reports present, missing and too old prerequisites and which
  processes can run, from faked lookups, and runs without Pillow; without Pillow, adds the line
  that activates the current folder's `.venv` when the running Python does not use it.
- `ramp.py` (`setup`): builds known colours, adds them to a palette without replacing any,
  and checks that each set of shades rises in relative luminance with enough contrast.
- `light.py` (`setup`): shifts pixels along their ramps and clamps at the ends, keeps an
  emissive ramp from darkening, dithers the edge of a light, gives the same bytes on re-run and
  refuses an off-palette image.
- `plan.py` (`setup`): reports each fault of a kit plan (a name that is not a plain file
  name included) and prints its next entry; with a `Contract:` line it accepts the contract's
  kinds, reports a kind or size the contract does not give, accepts the size `?` only for a kind
  whose size is undecided, names the undecided fields of the next entry's kind, and exits 2 on an
  unreadable or invalid contract.
- `check_asset.py` (`setup`): passes and fails each of its checks on small images drawn in
  the test, and exits 2 on a usage error; passes the contrast of a figure in dark and light
  halves and of a red one on a green of the same brightness, and fails a flat figure a little
  lighter than the ground (#447); `--ground` replaces the contract's ground for contrast, and a
  name off the palette exits 2; the outline check prints its width and fails a 1-pixel outline
  where the contract asks for 3, passes a 3-pixel one, and checks no width when `outline.width`
  is 0; a kind's `joins` skips margin on those edges only and the margin line names them, and a
  kind's `ground` replaces the contract's for contrast, with `--ground` still winning (#465);
  checks an animation sheet frame by frame, naming the
  row and frame that fail; skips contrast, outline and margin for a ground tile, which must be
  opaque; for each undecided field, skips only the checks that need it; warns, with the exit
  code unchanged, when a walk sheet's stored `groundPerFrame` is stale, and stays quiet when it
  matches (#459).
- `agy-sprite` skill: asks agy for one image and no shell command; commits a still sprite only
  once `check_asset.py` passes, as the `code-drawn` and `rig` skills do for their assets.
  Its declaration lists pixel art, and the guide specification
  of its pixel art section draws the character's own pixels, enlarged in exact blocks.
- `setup` skill: step 6 writes the game data before the kit check, and builds the scene after it;
  its declaration names the files the skill writes and the two scripts that check them.
- `still.py` (`agy-sprite`): turns an agy-like JPEG into a PNG that `check_asset.py` passes,
  and writes nothing when the background cannot be cut out or a field it needs is undecided.
- `fetch_image.py`: copies the one image written since a given time from a fake agy folder
  and fails on none or several; ignores `.tempmediaStorage` copies; with no image, prints agy's
  recorded error and exits 3 (capacity), 4 (quota) or 5 (other).
- `sheet.py`: cuts, aligns and checks sheets drawn in the test, removes an earlier run's
  files and anchors a frame with an empty top third; writes a `<name>-strip.json` that
  matches the strip, byte-identical on re-run; handles sheets of several rows (names, mirror,
  one frame size, checks across rows, wrong row count) and a one-row sheet with its mirror; with a contract and a kind, writes
  the strip at the kind's size with one ratio, feet on one baseline, in a form that
  `check_asset.py` passes, and exits 2 on a bad contract or kind, or an undecided field it needs,
  without touching any file. Its background cut-out survives a filter size of 1, which crashes
  Pillow's `MaxFilter`.
  `sheet.py`, `tiles.py` and
  `contact_sheet.py` refuse an image of another format saved under a `.png` name; for the first two,
  as for a missing or unreadable sheet, with one line, exit 2 and no file written or removed.
- `objects.py` (`agy-sprite`, no agy call): cuts a sheet drawn in the test, on magenta and on a
  transparent background, into objects named in reading order, with their detached parts and without
  the pixels of a neighbour; gives every object one ratio; refuses to scale for a pixel art contract,
  and `pixel_grid.py` reads the drawn pixels again from the cut objects, with the `--grid` printed
  for each; writes nothing on a wrong
  number of objects or one that touches the edge.
- `pixel_grid.py` (`agy-sprite`, no agy call): turns each drawn block of an image drawn in the
  test, with even and uneven blocks, into one palette pixel; reads the sailor's committed sheet into
  the frames of the kit; refuses, with one line and nothing written, an
  image without a regular grid or with another block size, a drawing in 2x2 blocks (one drawn in the
  test, and the kit's first cottage), and a subject that would be cut; `--columns` leaves out the
  character beside the kit's fishing shop; `--frames` writes the strip's data file, with the given
  frame duration, and keeps its `groundPerFrame`.
- `recolour.py` (`agy-sprite`, no agy call): swaps two colours at once and gives every pixel the new
  colour of its entry; recolours the kit's committed sailor sheet with the same alpha and drawing,
  byte-identical on re-run; refuses, with one line and nothing written, an off-palette pixel, an
  entry in use missing from the new palette or with another alpha, and one old colour with two new ones.
- `steady.py` (`agy-sprite`, no agy call): on a walk drawn in the test whose head and outline differ
  between frames, puts the head of the first or of a chosen frame on each body, follows its bob,
  changes nothing below the head, byte-identical on re-run; with `--outline`, leaves one outline of 1
  pixel, at a waist between two wider parts included, and a strip that `check_frames.py` passes, and
  refuses a colour that is not opaque; compares the head of an idle image at and over the limit;
  refuses an empty frame with nothing written.
- `join_repaint.py` (`agy-sprite`, no agy call): `guide` places a piece drawn in the test at ×1 on
  the tiled ground tile, paints its zone magenta and writes a prompt that asks for the ground
  tile's own texture and no shadow, outline or grass band; `cut` writes the piece at its own size,
  agy's colours inside the zone only, its alpha kept, and refuses an image of another size than
  the guide.
- `pose.py`: one walking figure per cell on a shared baseline, in proportions that follow
  its height in heads, byte-identical on re-run; arms are drawn on request; the guide's folder is
  created, and a guide that cannot be written gives one line and exit 2.
- `tiles.py` (`agy-tiles`, no agy call): cuts a generated grid into tiles; a gradient
  square fails its seam score before and passes after but still fails on evenness; a
  brightness ramp passes the seam score but fails on evenness; bad arguments are refused
  before anything is written; a too-small cell fails. `tiles.py check` passes a
  checkerboard tile, fails a hard edge, writes sharp 3x3 previews without changing the tiles,
  and refuses a tile that is not square or not readable with exit 2 and nothing written.
- `transitions.py` (`transition-tiles`): puts the upper ground in the corners of each tile's
  bits, keeps the two inputs as tiles 0 and 15, matches every pair of edges, repeats byte for
  byte from its seed, writes its recipe in the JSON file, adds no colour with `--pixel-art`, and refuses tiles of different sizes
  or not square.
- `contract.py`: accepts the fixture contract with one line per kind, lists the undecided
  (`null`) fields after them (a `null` outline colour is not one), and reports a missing
  field (every one but `heightUnits`, `groundTile`, `joins` and a kind's `ground`), a wrong value, a ground tile that is
  not `unit` x `unit`, an unknown field, a palette not in the
  setup form and a file that is not a JSON object, each as one line starting with its field
  (or the path), exit 1.
- Art guide (`skills/art/`, `tests/test_art_guides.py`): names a tgma configuration key only as
  "in a tgma project".
- Functional run: compares outputs by pixel content and reports a missing or damaged one.
- `CHANGELOG.md`: the newest version section matches the version in
  `.claude-plugin/plugin.json`.
- `CONTRIBUTING.md` and `SECURITY.md`: stay under their line limits; the README links
  `CONTRIBUTING.md`, and its licence quote is the `LICENSE`'s own text.

## When the full suite runs

Unit tests run on every PR (`toolchain.test`). GitHub Actions also runs them on every PR and
push to `develop` or `main`, on Linux and Windows with Python 3.11 and 3.14
(`.github/workflows/test.yml`); a separate CI-only job (agents never run it) runs `claude plugin
validate .` on Linux, with a pinned Claude Code version, to check the plugin and marketplace manifests.
Functional runs belong to the playtester (table above).
Processes with a human step or a backend (agy) are checked by the human, never in a PR: no
test or CI job calls agy.

## Image outputs in unit tests

No unit test compares against a committed image (four exceptions below). A test renders its
fixture into a temporary folder and compares the SHA-256 of the raw pixels (`image.tobytes()`,
plus size and mode) with a hash kept as text in the repository. A missing reference fails the
test: a test never skips. Every script takes an explicit seed when it uses randomness.

The exceptions are `tests/test_icon.py` (the plugin icon, `.claude-plugin/icon.png`, is the
file under test, so its pixels are compared with what `tools/icon.py` draws),
`redraw.py --check` on `examples/rig-walk/`, `tests/test_kit.py`, which compares every drawn image of
`examples/kit/`, the scene and the GIFs included, with a new render, and
`tests/test_render_examples.py`, which does the same for the images that a `render.json` of the
other examples names (pixels, not bytes) and their data files, `examples/army/` included.

The functional run is not a unit test: it compares pixels with the images committed in
`tests/functional/project/`. `transition-tiles` and `rig` (the `examples/rig-walk/` walk) have
no reference there yet: only their exit code is checked.

An image a doc shows (the README examples) is committed with its script and palette, or, for
an agy example, with its prompt file (except `examples/sunquest/`, a temporary exception: a game's own scripts
finished it and are still in that game's repository; #397, #398 and #399 brought the same steps
into the plugin, but these images were not made again with them; its boat has no prompt; and except
the three previews of `examples/army/`, whose assembly scripts no longer exist: only its sheets are
redrawn by a test): `tests/test_plugin.py` fails on a local link or image
that does not exist (or a link to a heading a Markdown file does not have), and on a `plugin
install` line that does not match the manifests. It also fails when a skill description of
`processes/` or `skills/` does not start with `Use when` or is over 300 characters, when a
`SKILL.md` there is over 20,000 characters (about what Claude Code attaches again after a
compaction), and when
`runnable-scripts.json` is not exactly the scripts that guides under `processes/` call and no
`SKILL.md` names. `tests/test_native_size.py` checks that `scale_guide.py` pastes references
unscaled, fills a box, crops a reference and enlarges the guide with hard edges, and that `cut_sheet.py` keeps the native size, limits the colours and refuses a subject
larger than its canvas; that `specks`, `flatBottom`, `height` and `head` each do what they say, a
height outside its range exiting 1 and an invalid key 2, with nothing written.
Unattended runs rebuild the
`examples/<name>/` assets declared in a `render.json` with `./tools/render-examples.ps1`: a new
code-drawn example comes with its `render.json`, so the run that adds it commits its images.
The scripts of `agy-sprite` are refused there (an agy process): to use a committed agy image, a
drawing script imports their functions, as `examples/kit/agy.py` does.
They cannot render any other committed image: a ticket that adds or changes one is done in an
interactive session, or split so that its runner part commits no rendered image. One cannot be
split, as a test fails once the script or palette no longer matches the PNG: the plugin icon
(`tools/icon.py`).
