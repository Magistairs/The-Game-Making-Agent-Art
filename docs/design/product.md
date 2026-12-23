# The Game Making Agent: Art — product design

Current milestone: #383 M4: a kit made with the plugin is played in a real game, and can be recoloured

## Exit criteria

- [ ] A unit test gives `contract.py` a contract where the size of one kind is undecided: it exits 0 and names that field, and `kit_check.py` skips the checks that need it while still failing another asset drawn at half scale (#381).
- [ ] A unit test reads the declarations alone: for a pixel-art sprite they select both `code-drawn` and `agy-sprite`, and with the constraint `backend: none` they no longer select `agy-sprite` (#347).
- [ ] A unit test recolours a pixel-art sprite made from a committed agy image after a palette change: same shape and alpha, every opaque pixel in the new palette, no agy call (#362).
- [ ] `./tools/test.ps1` passes on `develop`, in GitHub Actions on Linux and Windows.
- [ ] (human) In Sunquest, one screen loads at least one animated character, one building or large object and one ground tile made with the plugin, each committed with its script or prompt, and `kit_check.py` exits 0 on their kit list (output quoted in this epic).
- [ ] (human) Playing that screen, the owner accepts the scale of the assets side by side, the contrast of the character with the ground and the walk without sliding feet (verdict quoted in this epic, yes or no for each).

Last milestone: M3 — **A coherent top-down pixel-art kit, checked by script and shown as one scene** (#163), accepted by the human on 2026-12-16

Goal: the characters, buildings and ground of one top-down pixel-art project are checked by
script against its style contract and shown together in one scene at their real scale. The
example kit (#161) is the exit proof.
- In: style contract #147, #148; checks #149 (one asset), #150 (the kit), #154 (tile seams);
  animation #151, #158, #152, #153; tiles #155 (transitions); game data #156; scene #157;
  pixel-art craft #159, #160; example #161.
- Out: #162 (community files).

Exit criteria:

- [x] `examples/kit/` holds a top-down pixel-art project made only with the plugin: style document, palette, a style contract that `contract.py` accepts, one character walking in at least three directions and two different buildings, made from agy images committed with their prompts, and the drawing scripts of two ground tiles with their transition set (#161).
- [x] Every asset of that kit passes `check_asset.py` and the kit passes `kit_check.py`, with the commands in `examples/kit/README.md`; `./tools/test.ps1` shows `kit_check.py` failing on a building drawn at half scale.
- [x] `examples/kit/scene.png` is built by `scene.py` from a committed scene file, a GIF shows the walk, and the human accepts both by eye (verdict quoted in the PR of #161).
- [x] A unit test re-draws the example's scripts and gets the same pixels as the committed PNG files.
- [x] In the game Sunquest, a run of `setup` writes a style contract that `contract.py` accepts and a kit plan whose every entry names a kind of that contract, both committed there (yes/no, #304).
- [x] `./tools/test.ps1` passes on `develop`, in GitHub Actions on Linux and Windows, and `tools/lint_declarations.py` accepts every declaration.

## Design status

| Topic | State | Note |
|---|---|---|
| Pitch | decided | |
| Comparable tools | decided | see [market.md](market.md) |
| Audience | decided | |
| Core loop | decided | |
| Pillars and anti-pillars | decided | |
| Interface | decided | |
| Main features and trade-off | decided | |
| First use | decided | |
| Platforms | decided | |
| Final scope | decided | |
| First milestone | decided | |
| Test strategy | decided | |

## Pitch

A Claude Code plugin of proven processes to make **game assets that work together in play**:
pixel art first, coherent kits (characters, buildings, tiles), 2D animation, top-down and 3/4
views. Flat shapes and simple illustration stay covered, after pixel art. Each process ships a
**declaration** that says how it meets
the criteria of [The Game Making Agent](https://github.com/Magistairs/The-Game-Making-Agent)
(unattended-safe or human step, cost and API keys, licence of the output, styles covered,
how the output is verified), so a tgma project can choose between processes by reading
them. It works without tgma too.

Why use it: a solo developer with agents gets assets that fit one game (one view, one scale,
one outline, one palette) and can be **made again in the same style**, from a recipe
committed with the asset, instead of one-off generations that drift. Beautiful renders with no
link to gameplay are what image models already give; this plugin does not redo them (see
[decisions.md](decisions.md), 2026-12-14).

Context: kit decision The-Game-Making-Agent#1209 (craft processes live in separate
plugins), mechanism in #1208.

## Audience

Broad from the start: any solo developer using Claude Code who has no art skills, with or
without tgma. The first users are the tgma games Breakthru, Greenwood and Sunquest, which adopt
the processes and prove them in real use. A broad audience from M1 means install instructions and Linux + Windows support
are part of every process, not polish for later.

## Core loop

- **Per project**: choose one or more processes by their declarations (tgma's craft
  skills or the user do this), and record the choice in the project's design docs.
- **Per asset** (every few minutes): run the chosen process (an agent, or the human for a
  human step), then verify the output against the project's coherence contract.
- **Over the project's life**: re-run processes in batch to redo or extend assets in the
  same style.

## Pillars and anti-pillars

Pillars (each checkable):
1. **Declared**: every process has a complete declaration. A lint fails the build
   otherwise.
2. **Replayable**: every produced asset is committed with the prompt or script that made
   it, and running it again gives an asset in the same style (checked by the process's own
   verification).
3. **Works without tgma**: every process runs in a project that has no `.tgma/`.
4. **Coherent**: the assets of one project share its view, scale in game units, outline and
   palette, checked by script against its style contract (#147, #149, #150).

Anti-pillars:
1. **No preset**: no default style, grid, palette or art direction. Each project defines
   its own (kit #1169).
2. **No hosted service, no billing**: the plugin runs on the user's machine only.
3. **No per-use billing**: no process uses an API billed per call or per image. Allowed:
   code-drawn art, free tiers, and quotas of a subscription the user already has (such as
   Antigravity).
4. **No secrets**: never asks for, reads or commits an API key or credential.
5. **No picture that is not a game asset**: no standalone illustration (splash screens, key
   art); every output is used in play.

## Interface

One folder per process, `processes/<id>/`, holding:
- the declaration (`process.json`, read by tgma and by the craft skills); its fields are
  defined in [docs/declaration.md](../declaration.md) and
  `processes/declaration.schema.json` (`formatVersion` 1);
- the skill (`SKILL.md`, the recipe an agent follows), which may link to guides of its own
  folder for parts of the work (`agy-sprite` has `sheet.md`, `objects.md`, `pixel.md`,
  `redo.md`, `recolour.md` and `breathe.md`; the skill sends the agent to the one that matches
  the task before step 1; `code-drawn` has `pixel-art.md`, `animation.md` and `turntable.md`, read
  only when the asset needs them). Each skill's description starts with `Use when` and stays under
  300 characters, and each `SKILL.md` stays within 20,000 characters, about what Claude Code
  attaches again after a compaction (#554): unit tests check both;
- its scripts (post-processing, checks), owned by the process.

tgma finds the scripts it may run in an unattended run in every `SKILL.md`, not in linked
guides: `runnable-scripts.json`, at the plugin root, lists the scripts that a guide under
`processes/` calls and no `SKILL.md` names, and a unit test keeps that list exact
([docs/declaration.md](../declaration.md#scripts-for-unattended-runs)). When the host controls
image generation, step 4 of `agy-sprite` runs the host's image command once per image instead
of `agy -p` and `fetch_image.py`, and stops on a failure, a quota limit or anything other than
one unambiguous image; the output path and the checks stay the process's.

One skill is not a process: `skills/art/` (`tgma-art:art`, an optional guide for planning or
reviewing art direction, animation, visual effects and an asset pipeline, with one page per
topic). It has no declaration and makes no asset. The README mentions it under "Direction and
review".

The plugin manifest (`.claude-plugin/plugin.json`, plugin `tgma-art`, shown
as "The Game Making Agent: Art", in the marketplace `the-game-making-agent-art` of
`.claude-plugin/marketplace.json`) lists `./processes/` as its skills folder, so each process
is a skill named `tgma-art:<id>`; a new process needs no manifest change.
`tools/lint_declarations.py` checks every declaration, and the unit tests run it.

tgma (or the user) chooses; the agent then calls the chosen process's skill.

After M1: `setup` (see First use), a skill in the same folder layout, with a declaration whose
`assetKinds` is empty, since it makes no asset of its own (the first one is made by the
planned process).

Built so far (M1 to M3, and the first M4 work; `setup` is described under First use):
- `code-drawn`: the agent writes a drawing script `draw(palette)` committed next to its
  PNG; `scripts/draw.py` runs it with the project's palette file. Unattended, free,
  pixel-identical on re-run with the same Pillow version. Its skill teaches drawing each
  part as a mask, with computed lines (a thicker silhouette outline than inner lines), cel
  shading from palette shade and light entries, and translucent layers; the agent looks at
  an enlarged copy of the PNG after each run and does at least two fix rounds before
  committing. Seen from above or at three-quarter, a building or large object is drawn as a
  volume (top and front lit apart), and the details of a reference image are kept as far as the
  grid allows (#324). `draw.py` does every step itself, so the skill needs no inline Python
  (`python3 -c`, refused in unattended runs): `--preview <file>` also writes the
  nearest-neighbour enlarged copy (8x, or `--scale N`), and `--version` prints the Python
  and Pillow versions, or, when Pillow is missing, one line that names `setup`'s `check.py`, which
  prints the install line (exit 1). It creates missing output folders,
  prints one success line (file name and size), and reports a bad palette file, a missing
  colour, a missing `draw()` or a result that is not an image as one line with exit code 2
  (1 for an error inside the drawing script). When a colour is missing and no human can
  answer, the skill stops and reports the missing names. A shaded character
  (`tests/fixtures/code-drawn/character.py`) shows these techniques. Its declared styles
  include pixel art (see [decisions.md](decisions.md)): when the style document asks for it,
  the script draws at the grid size the style document gives (it stops and reports when none
  is given and no human can answer), never downscales or resizes, uses no anti-aliasing or
  blending, and places palette colours pixel by pixel, typically from a text grid of one
  character per pixel. It shades a small part by its rim and a rounded part with 4 shades or
  more by the direction its surface faces, and mirrors a view before shading it, so that the light
  stays on the same side in the left and right views (#402; `examples/courier/` shows the last two).
  The helpers for masks and pixel art are functions of `scripts/draw_helpers.py`, which a drawing
  script imports (#554); a script that holds its own copy of them still gives the same image.
  For pixel art the skill adds `--palette-only`: `draw.py` then writes
  nothing when a pixel that is not fully transparent has no palette colour (the RGB of a
  `#rrggbb` entry or the RGBA of a `#rrggbbaa` one), lists the off-palette colours (most
  pixels first, at most five) and exits 1. A script that defines `FRAMES` and
  `draw(palette, frame)` is an animation: `draw.py` writes the strip, its frame data
  (`<output>.json`, the keys of `agy-sprite`'s) and on request a looping GIF on a `--ground`
  colour, and writes nothing when a frame has another size, is empty (the last one may be) or,
  with `GROUNDED`, moves its lowest opaque row, or when `setup`'s `scripts/check_frames.py`
  finds a hole, a detached island or a size jump (#264; that script also checks any other
  strip, off-palette colours included). A script whose defect is meant (an effect) turns one
  check off with `HOLE_PIXELS = 0`, `ISLAND_SIZE = 1` or `MAX_JUMP = 1`, written to the frame
  data as `holePixels`, `islandSize` and `maxJump` (the explosion example sets all three).
  Once the strip passes, the skill renders its review sheet with `setup`'s
  `scripts/motion_sheet.py` (see below) and answers each item of
  `processes/code-drawn/motion-checklist.md` (arcs, weight and squash, planted feet, silhouette
  readable at 1x, timing per frame, same head and outline, loop seam) in its report, fixing and
  redrawing until each holds or reporting why one does not; an animation is not done before that
  (#265). For a walk, the report also gives the rules to play it without sliding feet, with their
  numbers (#368): the frame follows the distance covered, never a clock, and the speed comes from
  the stride. The ground per frame is measured by `ground.py` (below), never by eye. No character gets a disc shadow unless the style document asks for one.
  A script that defines `VARIANTS` (axis names to
  lists of values) is drawn once per combination into one sheet, one row each, with `rows`
  (variant and `y`) in the data file; `--only <axis>=<value>` limits the preview to some rows and
  `--columns N` lays them in a grid. Without `FRAMES`, a GIF preview shows the rows one after the
  other. `--ground` also fills a PNG preview.
  A hard-edged subject that turns, seen from above or in isometric view (a vehicle, a turret, a
  crate), is described once as convex volumes with marks on their faces (#489): the drawing script
  imports `scripts/turntable.py`, which draws it at any angle around one point, with the same light
  in every direction, an outline and a cast shadow, and gives its directions as `VARIANTS`. Each face
  takes one of five flat tones computed from the light, so this is not pixel art and `--palette-only`
  fails. It refuses a drawing that reaches the edge of the image or lies outside it. The guide
  `turntable.md` keeps it away from characters, animals and anything seen from the front or the side,
  and has every direction reviewed. A part that moves on its own (a turret on its hull, a barrel that
  recoils) is a second sheet, without cast shadow and wholly above the subject, which the game draws
  over the first; a third script reviews the two together (#492). Both turn around the same point of
  the image; when the part's pivot is elsewhere on the subject, `offset` of `turntable.py` gives the
  shift the game applies in each direction.
  In the directions of a character, what it wears on one side stays on that side of its body and
  shows its back from behind, mirrored views included. In a session with the user, the skill shows
  one still at game size before drawing the animation or the other views (#497).
  `scripts/redraw.py <project folder> [--check]`
  redraws in one batch every script whose docstring holds a `draw:` line, and reports which
  assets changed; `palette-only` on that line gives the same check, and the asset is reported
  `failed` and not written. For an animation the batch runs the same frame checks (integrity
  included, with the script's limits), writes the strip and its frame data, not its GIF
  preview. It skips hidden folders, `node_modules`, `vendor` and virtual environments: no
  third-party script there is run or listed (#283). After the drawings it builds again each
  transition set whose JSON file holds a `recipe` (#315, see `transition-tiles`) from its two
  tiles as they are after the run, without the preview map, and reports it like a drawing; a set
  without a recipe is `skipped`, and one with a missing or unusable tile is `failed`. `--check`
  writes nothing and exits 1 when a drawing or a set would change. Then it builds again each rigged
  strip whose data file holds the `recipe` that `rig.py` writes (#357: the paths of the base
  drawing, rig, poses and palette, relative to that file), from the base drawing as it is after
  the run, and reports it like a drawing; a missing or unusable input, an unusable recipe or a
  failed frame check is `failed` and leaves its files, `--check` exits 1 when a strip would
  change, and the keys `asset_data.py` added are kept. `draw.py` writing a strip drops an old
  `recipe`. A strip made before has no recipe and is not listed: run `rig.py` once more. After the batch, the skill
  runs `kit_check.py` when the project has a kit list (#328). When the project has a style contract, the skill runs `check_asset.py`
  on the asset after the last fix round, with the kind of its kit plan entry (asked, or the
  check skipped and reported when no user can answer), and commits only once it exits 0;
  animation strips and `VARIANTS` sheets are checked too, frame by frame (#290).
- Examples in `examples/` (shown in the README), drawn by `code-drawn`: a potion icon, an
  8-frame explosion animation (sprite strip, frame data and enlarged GIF preview), a
  16x16 pixel-art potion with its 8x preview, and a pixel-art meadow scene with its 5x preview
  (`examples/pixel-meadow/`, below), a truck described once as volumes, in 16 directions seen
  from above and 8 in isometric view (`examples/truck/`, #489), and a tank whose turret turns and
  fires on its own sheet (`examples/tank/`, #492). Each example folder has a README that says how the example
  was made (#385).
- An army, `examples/army/` (#517, #529): six vehicles, three aircraft and nine buildings
  drawn by `code-drawn` with `turntable.py`, with one camera, palette, light and outline, shown in
  the README as one animated scene. The buildings are drawn smaller than the scale of the vehicles,
  on purpose. The tank is the one of `examples/tank/`: its two scripts run the hull and turret of that
  folder in the army's palette (#539). The shadow of an aircraft is a sheet of its own, so that the game can raise the
  machine above the ground. The scripts, two palettes and the sheets are committed: the sheets use
  `sand.json`, and `slate.json` gives the same names other colours, for a second army from the same
  scripts. Only the scripts that put the sheets together in the three preview images no longer exist.
- Images from a real game, `examples/sunquest/` (#386, #388): a character walking in four
  directions and seven characters breathing open the README, and a boat opens its examples
  section. Antigravity drew them and the game's own scripts finished them: they show the level of
  finish to aim for. They are a temporary exception to pillar 2: making an asset again from its
  script or prompt is a generic feature of the plugin, and these images escape it only because
  the scripts that finished them are still in the game's repository. Tickets #397, #398 and #399
  brought the same steps into the plugin (`agy-sprite`'s `objects.py` and `steady.py`, `setup`'s
  `breathe.py`, below), but the images of this folder were not made again with them, so the
  exception still holds.
- Two walk cycles, just after the kit scene in the README, that explain the two main ways to
  animate a character (#161): `examples/courier/`, a 32x48 pixel-art courier drawn by `code-drawn` in four
  directions, and `examples/sailor/`, a front-view sailor generated by `agy-sprite` as one
  4-frame sheet and cut by `sheet.py`. The sailor's three walk sheets are also the character
  of the example kit of M3 (`examples/kit/`).
- The example kit of M3, `examples/kit/` (#161, #314; its scene is in the README's examples,
  above the two walk cycles): the sailor walking in four directions and a shopkeeper (48x64), a cottage
  and a fishing shop (208x160), grass and sand tiles (32x32) with their transition set, a
  style document, a palette, a three-quarter contract with no outline colour, a kit list and
  a scene. agy drew the characters, the buildings and the tufts and ripples of the grounds (images
  and prompts committed); the two ground scripts only place them in a tile (#348). The images
  are read by `agy-sprite`'s `pixel_grid.py` (#346, below); the kit's own `agy.py` keeps only its
  grids, sizes, colour groups, building shadows and ground layout. The drawing scripts run both
  through `draw.py`, so a rebuild is free and never calls agy.
- `agy-sprite`: the agent writes a prompt file (`<name>.prompt.md`) next to the sprite
  and runs `agy -p` headless, asking for one image and no shell command; agy writes it in
  its own folder (a transparent PNG or an opaque JPEG), and `scripts/fetch_image.py`
  (standard library only) copies the one image written since the run started to the asset
  folder with its real extension, never one of agy's copies of the reference images (its
  `.tempmediaStorage` folder); it fails when there is none; with several it lists them,
  and the agent keeps the one that matches the prompt or stops (`--newest` only when the user
  states no other run was active). With no image, it prints the error line agy recorded (any
  account address hidden) and exits 3 for a capacity error (no quota used, retry later), 4 for an
  exhausted quota and 5 for any other error, 1 when no such line was recorded (#444); the skill
  reads the reason from it, never by searching agy's folder. Unattended, subscription quota, optional (see
  [decisions.md](decisions.md)); same style on re-run, not the same pixels. It stops with
  no fallback when agy is missing, fails or writes no image. For a still sprite of a project
  with a style contract (#250), agy's image is kept as `<name>.agy.png` or `.jpg`, and
  `scripts/still.py` cuts the subject out and scales it into `<name>.png` at the kind's size
  (height `heightUnits` x `unit` when the kind has one, anchored as the kind says); the sprite
  is committed only when `still.py` and `check_asset.py` both pass (`still.py` writes nothing
  when no subject stands on a transparent or flat magenta background); the `.agy` image is
  committed with it, as the reference for later sprites and sheets. Without a kind and no user
  to ask, the skill skips the conversion and the check and says so. With a contract and a
  kind, an animation strip is written at the kind's size and checked before committing (#327):
  `sheet.py --contract --kind` gives all frames and rows one ratio, so a stride wider than the
  kind shrinks the whole strip (the skill reports the kind as too narrow), and the separate frame
  files keep the sheet's size. Without them, `--height` sizes only the previews.
  For a sprite sheet,
  `scripts/sheet.py` removes the background, cuts and aligns the frames, writes previews and
  checks frame count, heights, colours and a walk's foot rhythm for free; the skill runs it
  after every sheet and stops on a failed check. Once these checks pass, the skill renders the
  review sheet with `setup`'s `motion_sheet.py` and answers each item of the motion checklist in
  its report (#312), reading the silhouette at 1x from the game-size preview. An item that does
  not hold, such as a two-pose walk, counts as a failed check: the user accepts or rejects the
  sheet, and with no user nothing is committed; no frame is edited, except by `steady.py` (below), and
  agy is run again only when the user asks or within the retouches per asset that the project's
  `docs/design/art-pipeline.md` allows (#453), each from the previous image named first among the
  references, with only the failed point changed in the prompt; this holds for a still sprite too.
  A retouch follows a failed check or review only, never a stop, and never a scale the style gives
  as a guide: a door up to an eighth taller or shorter than the character is right (#462). When the still sprite's head is not as wide as the walk's at game size, the
  skill proposes a passing frame of the strip as the idle image (#370). `check_frames.py` is not run
  on these sheets, as an anti-aliased image cannot pass it; it is run on pixel art strips (below).
  Next to the strip, `sheet.py` writes
  `<name>-strip.json` (image, frame count, frame width and height, frame duration in ms),
  byte-identical for the same sheet, which the game reads instead of hard-coding the frames
  (#125). It first deletes the files of an earlier run
  of the same sheet, so a redo leaves none behind; a frame with an empty top third is anchored
  on its whole mass, and an empty frame fails. With `--rows` the script also takes a sheet with
  one row per facing direction, can write one more row as the mirror of another (`--mirror`),
  gives all rows one frame size and compares each row's height and colours with the first one
  (`--walk` checks the feet of the rows named `left` or `right` only). For a walk in several
  directions (#356), the skill asks agy for one sheet per direction instead, each cut as a one-row
  sheet (`--rows right`): the user or the style document names the directions, the user is told the
  number of images and asked whether `left` may mirror `right` (never without an answer), the first
  accepted sheet is a reference for the next ones, and each direction passes every check and is
  compared with the others at game size before agy runs again (something worn on one side that changes
  shoulder is a failed check, except in a mirror the user accepted). Once the motion review of a walk
  holds, the skill runs `ground.py` (below) on the side view's strip data and commits the changed
  data file with the sheet; `sheet.py` keeps the `groundPerFrame` key of an earlier run. The script opens a sheet only as PNG or JPEG (#236); one that is missing or
  unreadable gives one line and exit 2, before any earlier file is removed (#511). For a side-view walk, `scripts/pose.py` first
  draws a free pose guide (one stick figure per frame, proportions in heads) that agy gets as
  a second reference, for layout and poses only; it does not reliably set which leg leads.
  `pose.py` also draws arms (`--arms`); the skill's own rule uses a guide only for a 4-frame
  side-view walk facing right.
  `scripts/objects.py` (#397) cuts one agy image of several different still objects into one
  transparent PNG each, named in reading order (rows from the top, then left to right), with one empty
  pixel on every side. It reuses the background removal of `sheet.py` and finds the objects from the
  empty space between them: a part under 20% of the area of a larger one near it (a gap under 3% of the
  sheet's longer side) belongs to the nearest object, as does a speck anywhere. Nothing is
  scaled unless `--height` gives the height of one object, whose ratio all of them get; with a
  `pixelArt` contract `--height` is refused, and each object is read by `pixel_grid.py` instead, with
  the `--grid` that `objects.py` prints for it when `--canvas` gives the sheet's drawn pixels (#558). It
  writes nothing, prints one line with the number found and exits 1 when that is not the number of
  names or when an object touches the edge of the sheet. Objects with a kind in the style contract go
  through `still.py` one by one, so the contract gives their sizes. When the sprites keep the size agy
  drew (pixel art included), the skill compares a head's width with that of an accepted character
  first: a difference is a failed check, never fixed by shrinking the sprites (#497).
  `scripts/pixel_grid.py` (#346) reads an agy image of pixel art, a sprite or a row of frames, at
  its own grid: each drawn block gives one pixel (the median colour of its middle), which takes the
  nearest opaque colour of the palette file, and each subject stands on the bottom of its frame. It
  never scales or blurs. The grid is found from a size range of the blocks (`--block 8-10`) or given
  as even blocks (`--grid 256x192`); `--size`, `--frames` and `--head` (the rows that keep the
  frames of a walk aligned) are options too, so it holds no number of a project. It writes nothing,
  prints one line and exits 1 when the image has no regular grid (the colour changes inside the
  blocks are over half of those on the lines), when the drawing is made of 2x2 blocks of equal
  colour (60% or more of its colour changes fall on every second line, in both directions), or when
  the background is neither transparent nor flat magenta, or a subject is missing, crosses into the
  next frame or does not fit. Both limits were measured on
  the images of `examples/`. Same image, palette and options, same pixels. `--columns N` keeps the
  first drawn columns only, which leaves out the character drawn beside a building for scale (#347).
  The skill offers pixel art with it (#347): its own prompt wording, a guide image (an accepted
  character at its real size beside a plain block, drawn by `scale_guide.py` on the canvas asked of
  agy) that gives agy the size of a pixel, `pixel_grid.py` in place of `still.py` and `sheet.py`
  (whose checks alone are kept for a sheet), and one pixel size for the whole project: an asset is
  never scaled to fit. A pixel art strip must also pass `check_frames.py`. With `--frames`,
  `pixel_grid.py` writes its data file too (`--frame-ms`, 150 by default) and keeps the
  `groundPerFrame` of an earlier run (#558). No script writes a mirrored direction (the game flips the
  strip). A kind anchored at its centre, such as an icon, is left to `code-drawn`, as the script
  stands every subject on the bottom edge.
  Native-size guides and cuts (PR #437): `scripts/scale_guide.py <name>.guide.json <name>.guide.png`
  draws, from a committed JSON specification in the asset folder, a canvas (magenta by default) with empty frame boxes and
  accepted sprites pasted at their own size, as a reference that gives agy the size of each
  subject. Optional keys fill a box, crop a reference and enlarge the finished guide by a whole factor
  (#558). `scripts/cut_sheet.py <image> <name>.cut.json` then cuts each box of the committed cut
  specification out of agy's image: it removes the magenta background with `sheet.py`'s cut-out,
  makes alpha all or nothing, limits the opaque colours to `colours` (64 by default, an
  approximate reduction that does not take the palette's colours), trims the margins and places
  the subject on a canvas of the given size, anchored `bottom-centre` or `centre`, never resampled.
  Both refuse a path outside the project and a box outside the image, and the cut refuses a
  subject larger than its canvas, an empty box and two parts with one output (exit 2, nothing
  written then). A part may take four optional keys (#488), applied in this order: `specks` drops the
  detached parts under a number of opaque pixels, never the largest part; `flatBottom` drops the rows
  under the last one opaque over a share of the width, for scenery that stands on the ground; `height`
  refuses an opaque height outside a range (exit 1, no part written); `head` centres the subject by
  the middle of its first rows, for a character that holds something on one side, prints how far off
  centre its box ends, and refuses one that would leave the canvas (exit 2). None has a default
  value. The skill commits both specifications with the guide, the prompt, agy's image and
  the sprites, checks each sprite with `check_asset.py`, and forbids writing a per-ticket script
  for these steps.
  Join repaint: `scripts/join_repaint.py guide` places the cut pieces at ×1 on the tiled ground
  tile, paints the side, foot or top zones in magenta and writes a prompt stub; `cut` then
  writes each piece at its own canvas size, taking agy's colours only inside the zones (alpha
  kept, result never resized). `joins.md` states that the ground side takes the ground tile's
  texture and that a script-drawn shadow, outline or grass band is no fix.
  `scripts/steady.py` (#399) steadies a walk seen from the front or the back, from the strip of
  `sheet.py` or `pixel_grid.py` and its data: the head (the first rows, a number the agent gives) of
  one chosen frame replaces that of every frame. It moves by whole pixels with the upper body, found
  as the shift that changes the fewest colours, so the bob stays, and nothing changes below the head.
  `--outline`, for pixel art, replaces the outline in one opaque palette colour, up to 2 pixels thick,
  by one of 1 pixel around every frame; areas of 3x3 pixels or more in that colour and lines inside
  the drawing stay. `--idle` prints the head widths of the idle image and of the walk and exits 1 when
  they differ by more than 1 pixel (the strip is written all the same); it never scales. It is the one
  allowed edit of a generated image. A side view is left alone: there the head turns with the stride
  and the limbs cross the body, so no steady body can carry one head.
  `scripts/recolour.py` (#362) recolours such a sprite or strip after a palette change, with no agy
  call and the same drawing: it takes the PNG, the old palette and the new one, and gives each pixel
  the new colour of the same entry, all at once, so two colours can be swapped. Alpha and shape never
  change. It writes nothing, prints one line and exits 1 for a pixel off the old palette, an entry in
  use that the new palette lacks or gives another alpha, and entries that share an old colour but not
  a new one (used in the image or not). It is run by hand, never on a palette change, and does not
  apply to smooth agy images, whose gradients are not palette colours, nor to `agy-tiles`.
- `agy-tiles`: seamless ground textures for tiles (not pixel art, not transition tiles). The
  agent asks agy, in one image to save quota, for a grid of flat-lit materials made to
  repeat; `scripts/tiles.py` cuts the grid, cross-fades each square's edges so that it
  wraps, scales it to the tile size, writes a 3x3 preview and fails a seam score above 1.5 or
  an evenness (brightness gap between the parts of a 4 x 4 grid) above 16, a value to tune.
  It refuses bad arguments (rows, columns or size under 1, more names than cells, a name
  that is not a plain file name) before writing anything, accepts fewer names than cells,
  and fails a cell whose square is under 1.5 times the tile size, writing no file for it. A missing
  or unreadable sheet gives one line and exit 2, with nothing written (#511).
  `tiles.py check <tile.png>...` (#154) measures any finished square PNG or JPEG tile (the
  only formats `tiles.py` opens, #236), whatever made it (pixel art included), against the same two limits without changing it, and with
  `--preview-folder` writes its 3x3 repeat as `<name>-3x3.png` (a tile under 64 pixels
  enlarged nearest-neighbour); it exits 1 when a tile fails, 2 when one is unreadable, not
  square or under 2 pixels, and then prints and writes nothing. The `code-drawn` skill gives
  this command for ground tiles. Transitions between materials are built by `transition-tiles`.
- `transition-tiles`: from two square ground tiles of one size (code-drawn pixel-art ones
  included), `scripts/transitions.py` builds the 16 tiles of a corner-based set in a 4x4 image,
  a JSON file that says which corners each tile has and a preview map. It calls no backend
  (not agy), so it runs without it. The border is irregular, drawn from a seed, the same
  on any edge with the same two corners, and blended over about 4 pixels, even on a large tile, unless
  `--pixel-art`, which takes every pixel from one of the two tiles. Between large or detailed tiles
  it can read as a clean cut, and another seed only moves the line: the skill shows the preview map
  to the user before the game uses the set and, in that case, proposes small objects of the upper
  ground, drawn apart and placed by the game over the border (#520). Free, and the same bytes on
  re-run.
  The JSON file also holds the `recipe` of the set (#315): the two tile paths relative to it, the
  seed and the pixel-art option, from which `code-drawn`'s `redraw.py` builds the set again after
  a palette change. Tiles and output folder on different Windows drives are refused, since the
  recipe needs relative paths.
  With `--pixel-art`, every pixel comes from the two tiles at their size, so the skill has the
  two tiles checked with `check_asset.py`, never the 16 transitions, and keeps the sheet out of
  the kit list (#477).
  The script reuses the tile helpers of `agy-tiles/scripts/tiles.py`.
- `rig` (#266): `scripts/rig.py` poses a drawing of a character's rigid parts (rig and pose
  files in JSON, two-bone limbs with target points) into a strip and its data file, adds the
  outline and passes `check_frames.py`; for characters seen from one side, never the default.
  Unattended, free, pixel-identical on re-run. Turning samples the nearest pixel, so a small
  part may list other drawings (`looks`) that a pose picks, drawn upright (the feet of a walk).
  A gap of 1 to 4 pixels takes the edge colour of the parent part of the nearest joint. It
  refuses an off-palette base drawing, a part that leaves the frame and a target out of reach
  (exit 2), and writes nothing then or when a frame check fails (exit 1). It writes a `recipe`
  in the data file (#357: the paths of the base drawing, rig, poses and palette, relative to it)
  and refuses inputs and output on different Windows drives (exit 2). The skill draws the
  parts with a `code-drawn` script (distinct pieces such as boots or a belt get their own outline
  there when the style document asks, #324), reviews the strip with the motion sheet and checklist,
  then (#311) runs `check_asset.py` on the finished strip when the project has a contract and
  commits it only when that exits 0; the base drawing is not checked. `examples/rig-walk/` is a complete 6-frame walk.
- Style contract (#147, M3): [docs/style-contract.md](../style-contract.md) defines one JSON
  file per project holding the checkable facts of its style document (palette path, view
  among `side`, `top-down` and `three-quarter`, pixel art or not, pixels per game unit,
  ground colour, outline colour and width, and per asset kind its size, anchor and optional
  height in game units, and whether it is a ground tile that repeats, `groundTile`). Every
  field but `heightUnits`, `groundTile`, `joins` (edges of a `bottom-centre` kind that join its
  neighbours: `margin` skips them) and a kind's `ground` (the ground it sits on, for `contrast`
  instead of the contract's) is required (no default, no preset) and unknown
  fields are refused; a `groundTile` kind must be `unit` x `unit`. Any field but the palette and
  the kinds can be `null`, not decided yet (#381): `contract.py` lists it, the checks that need it
  are skipped with a `skip` line, and a script that cannot work without it (`still.py`,
  `sheet.py`, `scene.py`, `asset_data.py`) exits 2 naming it; none invents a value. `processes/setup/scripts/contract.py` checks a contract:
  exit 0 with one summary line per kind, or exit 1 with one line per problem, each starting
  with its field name. `processes/setup/scripts/check_asset.py` (#149) checks one PNG against
  the contract (size, alpha for pixel art, anchor, margin without the kind's `joins` edges, contrast,
  outline, and a palette
  share that is only reported) and exits 1 when a check fails, 2 on a usage error. Contrast is the
  mean CIE76 colour difference (delta E, hue included) between the asset's edge pixels and the
  ground colour, at least 20 (#456): a figure in dark and light parts, or a red one on a green of
  the same brightness, passes, a flat one a little lighter than the ground fails. The ground is the
  kind's `ground` when it has one, else the contract's, or the palette colour given with
  `--ground` for an asset that stands on
  another ground in the game (#446; a name off the palette is a usage error). The outline check
  also measures the outline's width (the median run of outline pixels inward from the edge) and
  fails it when it is more than half a pixel from a non-zero `outline.width` (#467). For a
  `groundTile` kind it checks the size and full opacity, and prints that contrast, outline and
  margin do not apply. A PNG whose `<asset>.json` holds `frames` is an animation sheet (#290):
  size, alpha and margin are checked on every frame, the other checks on the first frame of
  each row, so that a later pose may lean. It also prints one `warn groundPerFrame` line (#459)
  when the sheet's stored `groundPerFrame` matches no row `ground.py` can measure on the
  current image; the warning changes neither the checks nor the exit code.
  `processes/setup/scripts/kit_check.py` (#150) measures a list of assets the same way (a sheet
  row by row, on the first frame of each), runs the checks of `check_asset.py` on each asset and
  reports those off the contract's scale or far under the median palette share of the kit; its
  table also gives each asset's outline share and width. It
  also warns (`warn contrast`, no effect on the exit code) when an object's edge is hard to see on
  the mean colour of a ground tile of the list, with the same measure (#373). `processes/setup/scripts/asset_data.py` (#156)
  writes `<asset>.json` next to a PNG, the file a game loads instead of hard-coding numbers:
  size, anchor (from the kind's anchor in the contract), opaque box and, with `--footprint`,
  the tiles the object blocks in the contract's unit. For a strip it keeps the frame data and
  measures the first frame, and a `code-drawn` redraw keeps its keys. It never overwrites a
  JSON file that is not asset data, and writes nothing on an error (exit 2). The `code-drawn`
  skill says to run it again when an animation's drawing changes. Step 6 of `setup` (#313)
  runs it for each asset whose kind has `heightUnits`, before the kit check: it asks the user
  once which tiles the asset blocks (an answer of none is valid, never guessed), passes
  `--footprint` only then, and commits the data file with the asset. An icon, an interface
  asset or a ground tile gets none. The `setup` skill
  writes the contract with the user (#148), and `code-drawn`, `agy-sprite` and `agy-tiles`
  take the size, view and grid from it when the project has one.
- Scene mock-up (#157): `processes/setup/scripts/scene.py` places the project's tiles and
  objects on an orthogonal grid at their real size, each object's anchor (from its asset data
  file, else measured) on its cell, lower ones in front, and prints each object's height in
  pixels and game units. A ground tile is a whole PNG or one numbered tile of a sheet that has
  a data file (`tileSize`, `columns`), such as a set of `transition-tiles`. Step 6 of `setup`
  (#310) runs it once the kit list holds a ground tile and an object: it proposes a
  `scene.json` next to the kit list (a small map, with the cells from the game design
  documents) for the user to confirm, then adds each new asset to it, gives the user the
  picture and the height lines, and commits the scene file but not the picture.
- Contact sheet (#134): `processes/setup/scripts/contact_sheet.py` lays out every PNG of a
  folder (recursively, sorted by path, skipping the processes' previews, strips and frames,
  and agy's own `.agy.png` image of a still sprite, #250; each opened as PNG only, #236)
  at one nearest-neighbour scale on the game's ground colour, each standing on its row's
  line with its file name under it, and prints each file's size, distinct opaque colours and,
  with `--palette`, the share of opaque pixels off the palette. It judges nothing: a review
  aid that the README shows under "Verify your assets", not committed with the assets by
  default.
- Motion review sheet (#265): `processes/setup/scripts/motion_sheet.py` lays out an animation
  strip (or a sheet of variants, one block per row) as one column per frame: the frames and
  their silhouettes at 1x, both again enlarged (the longer side near 256 pixels, zoom 2 to 8),
  then an onion skin of all frames; `--track x,y` draws on it the path of the opaque pixel
  nearest that point in each frame. It reads the strip and its data with the reader of
  `check_frames.py` (#274), so it refuses every strip and data file that reader refuses (an
  image not exactly the size the data gives is a usage error), and also data without a whole
  `frameMs` of at least 1. On the `--ground` colour (grey without it), byte-identical
  on re-run, exit 2 on a usage error. It judges nothing: the `code-drawn`, `rig`
  and `agy-sprite` (#312) skills read it against the motion checklist.
- Breathing loop (#398): `processes/setup/scripts/breathe.py` makes a 4-frame idle strip and its
  data file from one transparent still character, drawn by agy or by code, with no new image. The
  user gives the rows where the head and the chest end and a depth in pixels (1 by default): the
  head sinks, then the chest, and they come back in the same order. The head covers the chest, the
  chest goes behind what is below it, which never moves, and the last row of the head fills the gap
  while the head alone is back up; every pixel is copied from the still. Rows outside the subject or
  in the wrong order, a depth larger than the chest, an opaque image or an output over the still
  exit 2 with nothing written, as a still and a strip on different Windows drives do. The data file
  holds a `recipe` (#436): the still's path relative to it and the head, chest and depth values.
  The `code-drawn` and `agy-sprite` skills use it for a character that only breathes, with one guide
  for both (`processes/agy-sprite/breathe.md`), and review its motion as any other animation.
  `redraw.py` rebuilds the loop from the still as it draws it (or as its file is, for an agy still once recoloured), with `breathe.py`'s limits and no frame
  check; a loop without a recipe is not listed, and a changed shape needs a new motion review.
- Ground per frame of a walk (#457): `processes/setup/scripts/ground.py <data.json> [--row
  AXIS=VALUE]` measures one side-view row of a walk strip or sheet (`--row` picks the row of a sheet
  of variants): in frame 1, a contact frame, the feet are the runs of opaque columns in the bottom
  tenth of the tallest frame's height, and the ground per frame is 2 x the distance between the
  middles of the outer two feet / the number of frames, rounded to 2 decimals. It prints it and
  writes it as `groundPerFrame` in the data file, right after `frameMs`, the other keys kept and the
  same bytes on re-run; the game reads the key instead of a number measured by eye. When it cannot
  tell two feet apart (a front or back view, feet together) it writes nothing and exits 1; a usage
  error exits 2. `draw.py`, `redraw.py`, `rig.py` and `sheet.py` keep the key as it is when they
  write the strip again; it is not measured again after a redraw, but `check_asset.py`
  warns when it is stale (#459, above). The walk guides
  of `code-drawn` (the motion checklist), `agy-sprite` and `skills/art/` send the agent to it. The
  walks of `examples/kit/`, `examples/courier/` and `examples/rig-walk/` hold the key.
- Shades of a material (#159): `processes/setup/scripts/ramp.py make` builds `<name>-1` to
  `<name>-N` from a base colour and the project's own numbers (steps, lightness range, hue
  shift; no default), refuses shades whose WCAG relative luminance does not rise, and with
  `--write` adds them to the palette file without replacing any name. `ramp.py check` fails a
  set of `<name>-<number>` entries whose luminance does not rise or whose neighbours are under
  the given WCAG contrast ratio. `setup` calls `make` for a pixel-art project (#160).
- Pixel-art craft (#160): `setup` asks in open questions for the shades per material, the light,
  the outline and the dithering, and the `code-drawn` skill teaches shading, pixel clusters,
  outlines, sprites built from shapes and ground tiles without a visible repeat.
  `examples/pixel-meadow/` shows them in one 120x84 scene of an invented project (#395): a herb
  gatherer on a path, with bushes, stones and flowers, on 32x32 ground tiles in four variants.
- Lit variants (#267): `processes/setup/scripts/light.py` moves every pixel of a PNG along its
  ramp: `--shift N` steps up or down, `--light x,y,radius` one step up inside the circle and one
  down outside with an ordered dither at the edge (both add up), `--emissive` ramps never
  darker. A colour in no ramp stays; an image with an off-palette pixel is refused (exit 1,
  nothing written). The `setup` skill mentions it.
- Plugin icon: `.claude-plugin/icon.png`, drawn by `tools/icon.py` with the code-drawn
  runner and `tools/icon-palette.json`; a unit test re-draws it and compares its pixels. The
  manifests also name the author, and the marketplace has a description.
- Install instructions in the README, for Linux and Windows: Python 3.11+ and Pillow in a
  virtual environment of the game project, then `claude plugin marketplace add` and
  `claude plugin install tgma-art@the-game-making-agent-art`; what each
  process needs (agy optional); a table summing up the declarations and the "no external
  tool" example (only `backend: none` remains, so `code-drawn`, `rig` and `transition-tiles`). `pwsh`
  is needed only to run this repository's tests. Unit tests check that the README install
  commands match the manifests and that the declarations alone select those three in that
  example.
- Repository files for users and contributors: `CHANGELOG.md` (Keep a Changelog, an
  `Unreleased` section, then one section per version; a test checks that its newest version
  matches `.claude-plugin/plugin.json`; `.gitattributes` merges it with git's `union` driver so
  that parallel pull requests adding lines under `Unreleased` do not conflict), `CONTRIBUTING.md` (linked from the README: report a
  bug, run the tests, pull request terms quoted from `LICENSE`, automated maintenance),
  `SECURITY.md` (private vulnerability reports) and a bug report form in
  `.github/ISSUE_TEMPLATE/`.

## Main features and trade-off

- Declarations and their lint.
- Processes: code-drawn art (still and animated), generation through a backend (agy),
  post-processing (palette mapping, background removal, sheet splitting, transition tiles),
  checks against the style contract (one asset, the kit), a scene mock-up at real scale.
- A setup assistant (see First use).

Trade-off: **replayable over best render**. A process that cannot be run again in the
same style (no committed prompt or script) does not enter the catalogue, even if it
renders better. Cost: fewer tools, some manual one-off renders excluded.

## First use

A setup assistant skill: it writes the project's style document, palette file (a JSON
object of colour names to hex strings; the user's own style, no preset) and style contract
(the checkable facts of the style, [docs/style-contract.md](../style-contract.md): view,
pixel art or not, the size of a game unit, and per kind of asset its size, anchor, height
in game units and whether it is a ground tile that repeats, all asked in open questions and
checked by `contract.py` before going on; the main character's size is settled first, as the
other sizes follow from it, #368; a building is scaled by its door, about as tall as the
character, a guide and not a check: a door up to about an eighth off is fine and never on its own
a reason to redraw, #460). "Not decided yet" is a valid answer to any question (#382):
the assistant may propose a value but writes it only once the user accepts it, otherwise the
field is `null`. It asks first only what the first asset needs (the game and its references,
the view, pixel art or not, the colours, and the size and anchor of the first asset's kind),
gives the user the `undecided:` lines of `contract.py` as what is still open, not as problems,
and asks the rest only if the user wants to settle it now. Before making an entry, it asks the
undecided fields that entry needs, and no other, writes the answers in the contract and the
plan, and runs `contract.py` and `plan.py check` again. The assistant then checks which backends are available (agy installed or not)
and says what each process needs (`setup/scripts/check.py`: standard library only, it prints
whether Python 3.11+, Pillow and agy are present, how to install what is missing on Linux or
Windows, how to activate the folder's `.venv` when Pillow is missing and that environment is not
active (#509), and which processes can run; exit 1 when Python or Pillow is missing, agy being
optional), plans a coherent asset kit from the game design (each asset with its process), then
produces a first asset. Cost: longer than a
zero-config first asset; it lands after M1 (M1 proves the processes first). The skill is
`setup` (`processes/setup/`).

The kit plan is a Markdown file in the game project, at a path the user confirms: a table
with one row per asset (done, name, kind (a kind of the style contract, named by the project;
sprite, icon, UI, effect or background only in a project without a contract), size (the
kind's size in the contract),
process, palette colour names, description following the style document). It comes from the
game design documents, or from the user's own list when there is none. A name becomes a file
name and a command argument, so `plan.py` refuses one that is not letters, digits, `-` and `_`
or that starts with `-` (#235). A plan names its style contract on a line of its own,
`Contract: <path>` (relative to the plan; only a project without a contract leaves it out);
`plan.py check` then reports a kind the contract lacks and a size that is not the kind's, and
only checks that the process is `none` or a known one, since a contract kind maps to no
declared asset kind (#234). The size is `?` while the contract leaves that kind's size
undecided, and only then; `plan.py next` lists the undecided fields of the entry's kind (#381).
A process is planned
only if it can run on this machine and covers the kind and style (`none` otherwise). When several
do, the user chooses from their costs and, for a pixel-art sprite, from the difference between
`code-drawn` and `agy-sprite` (#347). The
assistant checks the written plan (`plan.py check`, run again before making any entry, one the
user names included, and never makes an entry it reports), makes the asset of the first row not yet
done (`plan.py next`) with that process's skill and marks it done; the other assets are made
later, one at a time. If that process stops without an asset, the row stays
not done and the assistant switches to no other process. An existing kit plan is kept and
changed only as the user asks. With a contract, the assistant also keeps a kit list next to
the plan with `kit_add.py` (#556), which adds the PNG files of an entry with the kind of its row
(`kit.json` when there is no list; still images and animation sheets, not previews, guides,
`.agy` images, transition sheets, loose frames or a cut source image) and, once it holds two
assets, runs
`kit_check.py` after each entry it marks done; it reports the failures and changes no asset on
its own (#272).

With no user to answer, the assistant writes no style document, palette, contract or plan: it reports
what is missing and the backend check, then stops, since the plan's path needs the user's
confirmation.

## Platforms

Distribution: `claude-plugin` (a marketplace entry in this repository). Linux and
Windows, like tgma. Process scripts in Python with Pillow (see [stack.md](stack.md));
toolchain wrappers (`tools/install.ps1`, `tools/test.ps1`) in pwsh. Unit tests run on
Linux and Windows in GitHub Actions.

## Final scope

- Game assets that work together in play, pixel art first: coherent kits (characters,
  buildings, tiles) at one scale, checked against the project's style contract; 2D
  animation (strips and sheets drawn by code, one agy sheet per direction, 2D rigs of rigid
  parts), all checked by the same frame checks, review sheets and motion checklist; ground
  tiles and their transitions. Views: top-down and 3/4.
- **Isometric view**: open choice for the human. `code-drawn` draws a turning subject in isometric
  view (#489), but the style contract knows only `side`, `top-down` and `three-quarter`, and
  `scene.py` only an orthogonal grid. Whether isometric becomes a view of the scope, with its
  contract value and scene grid, is not settled. Placeholder: a drawing option of `turntable.py`
  only.
- Pixel art is made in two ways (see [decisions.md](decisions.md)). `code-drawn` is exact, free and
  replayed from a script, whichever model writes it; `agy-sprite` has a richer look, uses agy quota
  and reads a committed image, whose every drawn block becomes exactly one pixel. Both keep the
  project's grid and pixel size, no anti-aliasing, palette colours only.
  Other 2D styles (flat shapes, simple illustration) stay covered, after pixel art.
- 6 to 8 processes. Asset kinds: sprites, icons, UI, effects and particles, backgrounds
  (ground tiles are declared as `backgrounds`).
- Sources: code-drawn, agy backend, free tiers; post-processing; checks by script against the
  style contract; a scene mock-up.
- **Beyond the scope**: standalone illustrations (splash screens, key art); pixel art
  by scaling, blurring or approximating an image; 3D models and textures, 3D
  rigs and skeletal animation, video, a hosted service, buying assets, APIs billed per use.

## First milestone

M1 — **Declaration format and two processes**. Proves pillar 1 (declared) and the
choice: tgma can choose between two processes by reading their declarations.
- In: the declaration format and its lint; two processes from Greenwood: code-drawn art
  (free, unattended) and sprite generation through agy (best render, own quota; optional,
  skipped when agy is missing or out of quota); install
  instructions.
- Out: the setup assistant, other processes, post-processing beyond what the two need.

### Exit criteria

All verified on `main` on 2026-12-13 (#74).

- [x] `pwsh -File tools/test.ps1` fails (non-zero exit) when a process declaration lacks a required field, and passes on `main`.
- [x] `processes/` holds 2 processes, each with a declaration the lint accepts.
- [x] Running the code-drawn process twice with the same inputs gives byte-identical PNG files.
- [x] `claude plugin marketplace add` of this repository then `claude plugin install` lists the 2 process skills (yes/no).
- [x] Given the constraint "no external tool" (`backend: none`), reading only the two declarations selects the code-drawn process (yes/no, written in the README example).

Later milestones: M2 — **First use (setup to first asset) and free checks of agy sprite
sheets** (#109), closed on 2026-12-13 after its milestone gate; M3 was accepted on 2026-12-16
(top of this file).

## Test strategy

See [tests.md](tests.md).

## Balance

- **Option set**: the processes a project chooses between, today `code-drawn` and
  `agy-sprite` (both make sprites). This section covers sprites only, not `agy-tiles`; for
  `rig`, see *Character animation* below.
- **Meant to differ**: by design they are not equivalent. `code-drawn` is free, always
  available and pixel-identical on re-run with the same Pillow version; `agy-sprite` aims at
  the better render, costs subscription quota and is optional; both cover pixel art. Each must
  win in its own situation: a project without agy, or needing exact replays, picks `code-drawn`;
  a project with agy that wants richer sprites picks `agy-sprite`. For a character or a building seen
  from the front or the side, `code-drawn` gives the user both and recommends `agy-sprite` when agy
  is installed; with no user to ask, `code-drawn` goes on, and `agy-sprite` only when the ticket
  or the plan names it (#347).
- **Metric**: open choice for the human. Placeholder: for the same sprite brief, the human
  or the playtester judges whether each output matches the project's style document at
  display size.
- **Scenario**: open choice for the human. Placeholder: one sprite brief from a test
  project's style document, run through each process.
- **Tolerance**: open choice for the human. Placeholder: none set; a process whose output
  never matches the style document in that scenario is reported.
- **Ground textures**: open choice for the human. `agy-tiles` and `code-drawn` both declare
  `backgrounds`, so a project may choose between them for ground tiles; whether this is a
  second option set, and its metric and tolerance, is not settled. Placeholder: not covered
  by this section; `agy-tiles`' own seam score (fails above 1.5) and evenness (fails above 16)
  are its only measured checks.
- **Character animation**: an animated character can be made by `code-drawn` (frame by frame),
  `rig` or an `agy-sprite` sheet. They are meant to differ: each suits some characters and
  `rig` is never the default ([decisions.md](decisions.md), 2026-12-14). Metric, scenario and
  tolerance are an open choice for the human. Placeholder: one side-view walk of the same
  character made with each process that can run, judged by the human against the motion
  checklist; no tolerance set.

## Invariants

- No file in this repository holds a key, token or credential.

## Non-goals

- Choosing for the project: the choice belongs to tgma or the user; this plugin only
  declares.
- Turning any image into pixel art: downscaling, blur and approximate conversion are left to
  dedicated tools (see [market.md](market.md)). Only an image drawn on a readable pixel grid is
  read, one pixel per drawn block.

## Comparable tools

See [market.md](market.md): most comparable tools target pixel art and hosted or per-use
generation of single assets. The difference here is the declaration per process, replayable
recipes, and (since M3) kits checked by script to fit one game (view, scale, outline, palette).

## Trade-offs

- Replayable over best render (above).
- Broad audience from M1: install docs and two OSes cost time before the processes are
  proven.
- agy-sprite unattended and optional (see [decisions.md](decisions.md)): no human step,
  but no test, CI or playtester run can rely on it, so its output is only checked when
  agy is available.
- One agy sheet per walking direction (see [decisions.md](decisions.md), 2026-12-16): a bad
  direction is redone alone, but each drawn direction costs one agy image, and the directions
  are compared by eye, as no script compares separate sheets.
- Contrast on each ground tile is a warning, not a failure (#373): the kit list does not say which
  asset stands on which ground, so a warning never changes the exit code of `kit_check.py`: the user
  must read its `warn` lines and choose to change the asset, change the ground or accept it.
- Computed tones for a subject drawn in many directions (#489): shading 16 directions by hand is not
  practical, so `turntable.py` mixes each material with the palette's `light` and `shadow` entries.
  Many of its pixels are then not palette colours, while `kit_check.py` fails an asset more than 10
  points under the kit's median palette share, so it may fail in a kit of palette-only assets (not
  measured). How such a kit is judged is an open choice for the human; placeholder: the check stays
  as it is.
- One pixel size per project in pixel art: assets fit together on screen, but another character
  size later means drawing everything again, never scaling a sprite.
