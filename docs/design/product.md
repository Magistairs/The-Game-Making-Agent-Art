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

Each process is one folder with its declaration, its skill (the recipe an agent follows) and its own
scripts ([layout](../../processes/README.md)). tgma or the user chooses a process by its
[declaration](../declaration.md), then the agent calls its skill, `tgma-art:<id>`.

This section says what the user gets. How each process works is in the linked guide, and what no
guide holds is in the [process notes](../process-notes.md).

Built so far (M1 to M3, and the first M4 work; `setup` is described under First use):

Processes:
- `code-drawn`: sprites, icons, interface elements, effects and backgrounds drawn by a script
  committed with the image. Free, unattended, and the same pixels on every re-run with the same
  Pillow version ([guide](../../processes/code-drawn/SKILL.md)).
  - Pixel art: drawn on the project's own grid with its palette colours only, never scaled or blurred
    ([guide](../../processes/code-drawn/pixel-art.md)).
  - Animation: a strip the game can play, whose frames are checked by script and whose motion is
    reviewed before it is done ([guide](../../processes/code-drawn/animation.md)).
  - Variants: every version of an object (directions, states) from one script, in one sheet
    ([guide](../../processes/code-drawn/SKILL.md#variants)).
  - One subject in many directions: a vehicle, a turret or a crate described once as volumes, then
    drawn at any angle under the same light. Not for characters, side views or pixel art
    ([guide](../../processes/code-drawn/turntable.md)).
  - Batch redraw: after a palette change, one command makes again every scripted asset and what is
    built from them ([guide](../../processes/code-drawn/SKILL.md#run-and-re-run)).
- `agy-sprite`: sprites with a richer look, generated by Antigravity from a committed prompt. It uses
  the user's quota and is optional; a re-run gives the same style, not the same pixels
  ([guide](../../processes/agy-sprite/SKILL.md)).
  - Retouches: an image that fails a check is never edited to pass. agy runs again only when the user
    asks, or within the number the project allows
    ([rule](../../processes/agy-sprite/SKILL.md#retouches)).
  - Sheets and walks: an animation cut, aligned and checked for free, with one image per walking
    direction. A front or back walk can get one steady head, the only edit allowed
    ([guide](../../processes/agy-sprite/sheet.md)).
  - Pixel art: each block that agy drew becomes exactly one pixel, in the project's palette and at its
    single pixel size ([guide](../../processes/agy-sprite/pixel.md)).
  - Several objects: a set of props or inhabitants at one scale, for the quota of one image
    ([guide](../../processes/agy-sprite/objects.md)).
  - Native size: a guide image shows agy the size to draw, and the sprites are cut without resampling
    ([guide](../../processes/agy-sprite/SKILL.md#native-size-scale-guides-and-sheet-cuts)).
  - Joins: the seams between placed pieces, such as cliffs and walls, are repainted without touching
    the rest ([guide](../../processes/agy-sprite/joins.md)).
  - Recolour: a pixel-art sprite follows a palette change with the same drawing and no quota
    ([guide](../../processes/agy-sprite/recolour.md)).
- `agy-tiles`: seamless ground textures, several materials for the quota of one image, checked for
  visible seams and uneven light. Not for pixel art ([guide](../../processes/agy-tiles/SKILL.md)).
- `transition-tiles`: the 16 tiles that join two grounds the project already has, pixel art included.
  Free, without agy ([guide](../../processes/transition-tiles/SKILL.md)).
- `rig`: the animation of a character seen from one side, posed from rigid drawn parts. Free and
  replayable, but never the default way to animate ([guide](../../processes/rig/SKILL.md)).

Checks and tools that every process shares:
- Style contract: the facts of the project's style that a script can check, in one file, with no
  default. A fact can stay undecided: the checks that need it are skipped, and no value is invented
  ([reference](../style-contract.md)).
- Asset and kit checks: each asset is measured against the contract, then the assets against each
  other. An object that is hard to see on a ground of the kit is a warning, left to the user
  ([asset](../style-contract.md#check-an-asset), [kit](../style-contract.md#check-the-kit)).
- Game data: the game reads where an asset stands and which tiles it blocks, instead of hard-coding it
  ([reference](../style-contract.md#asset-data-for-a-game)).
- Scene mock-up: the tiles and objects of the project in one picture, at their real size, as the
  player sees them ([reference](../style-contract.md#mock-up-of-a-game-screen)).
- Contact sheet: all the assets side by side on the game's ground colour. It judges nothing
  ([how to use it](../../README.md#verify-your-assets)).
- Motion review: a sheet that shows an animation frame by frame, read against one checklist whatever
  made the frames ([checklist](../../processes/code-drawn/motion-checklist.md)).
- Breathing loop: an idle animation made from one still character, with no new drawing
  ([guide](../../processes/agy-sprite/breathe.md)).
- Ground of a walk: the distance covered per frame, measured by script and given to the game, so that
  the feet do not slide ([guide](../../processes/agy-sprite/sheet.md#measure-the-ground-of-a-walk)).
- Shades: the shades of each pixel-art material, built from the user's own numbers
  ([guide](../../processes/setup/SKILL.md#3-write-the-three-files)).
- Lit variants: a night or torch-lit version of a pixel-art asset, in palette colours only
  ([guide](../../processes/setup/SKILL.md#lit-variants)).

Around the processes:
- Art guide: optional advice to plan or review art direction, animation, effects and the asset
  pipeline. It makes no asset and has no declaration ([guide](../../skills/art/SKILL.md)).
- Unattended runs: tgma knows which scripts it may run, and can replace the call to agy by its own
  image command, once per image ([reference](../declaration.md#scripts-for-unattended-runs)).
- Install: the same two commands on Linux and Windows, and what each process needs
  ([README](../../README.md#install)).
- Examples: icons, animations, a scene, vehicles, an army and a complete kit, each with how it was
  made ([README](../../README.md#examples)).
- Images from a real game: [Sunquest](../../examples/sunquest/README.md) shows the level of finish to
  aim for. It is a temporary exception to pillar 2: the game's own scripts finished these images, and
  they were not made again with the plugin's (#397, #398, #399).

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
other sizes follow from it, #368; a building is scaled by its door, a guide and
not a check, written once in `skills/art/asset-pipeline.md`, #460, #555). "Not decided yet" is a valid answer to any question (#382):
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
