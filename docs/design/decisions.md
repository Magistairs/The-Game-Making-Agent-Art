# Design decisions

## 2026-12-12 Palette file: JSON of named colours
- **Decision:** a project's palette file is a JSON object of colour names to `"#rrggbb"` or `"#rrggbbaa"` strings. Every process and the setup assistant read this format; scripts take colours by name, never inline.
- **Why:** named colours keep drawing scripts readable and the palette swappable; roles or ramps can be added later without breaking it.
- **Replaces:** nothing (the placeholder chosen in PR #20, #21).
- **Refused:** a GIMP `.gpl` file, a plain list of hex colours.

## 2026-12-12 agy-sprite is unattended and optional
- **Decision:** the agy sprite process is `unattended`: the agent runs agy headless itself. It is optional: when agy is not installed or has no quota, tgma skips it and uses another process (code-drawn); no test, CI or playtester run needs agy, and no other process or milestone criterion depends on it.
- **Why:** the user wants the agent to run it without a human step, but has no paid agy plan, so agy must never block the work.
- **Replaces:** the `human-step` placeholder of PR #22 (#23).
- **Refused:** `human-step` as the default mode.

## 2026-12-12 Breakthru and Greenwood are the first users
- **Decision:** the tgma games Breakthru and Greenwood are the first real users of the art processes: each adopts them through its own tickets and design docs, and reports what fails. They are not the plugin's functional test project: functional runs use a test project inside this repository, so no run touches their repositories or spends agy quota. Breakthru (Phaser, simple shapes) covers code-drawn art; Greenwood tries image assets, animations included, in a prototype (instead of its Canvas drawing) and, if adopted, covers agy sprites and the animation process.
- **Why:** two different styles, one per M1 process, in games that are actively built.
- **Replaces:** "The first users are the tgma projects (Greenwood, Orbis)" in product.md.
- **Refused:** Orbis as a first user (a C++ tgma adoption project with no identified 2D art need); running the plugin's functional tests in the games' repositories; Greenwood keeping procedural animations with only fixed agy sprites.

## 2026-12-13 Pixel art as a declared style of code-drawn
- **Decision:** pixel art is in scope as a style of the `code-drawn` process: the drawing script draws on the project's pixel grid, with no anti-aliasing and only palette colours, and the declaration lists the style so tgma can choose it. agy pixel sprites and pixel post-processing (downscaling, palette reduction of generated images) stay out of scope. The style takes ideas from free pixel-art tools (grid format, no-smoothing rules, palette handling) but no code unless its licence is checked and permissive, and depends on none of them: Python and Pillow only.
- **Why:** a future game of the user needs pixel art, and it is the style most indie developers ask for. Free pixel-art tools for Claude Code already exist (Pixelbolt, pixel-art-gen, codeart2d), so pixel art is not the difference: the declaration and the committed recipe are.
- **Replaces:** "Simple 2D only ... Pixel art is out" (product.md Final scope, Non-goals) and "Scope: simple 2D, not pixel art" (market.md Decisions).
- **Refused:** keeping pixel art out of scope; full pixel-art support (agy pixel sprites and a pixel post-processing process). Not now: a declared process that drives a third-party pixel-art plugin (Node and an outside plugin as dependencies); to reconsider when a game needs it.

## 2026-12-14 Goal: game assets that work together in play
- **Decision:** the plugin makes **game assets that work together in play**: pixel art first, coherent kits (characters, buildings, tiles), 2D animation, top-down and 3/4 views. Flat shapes and simple illustration stay covered, after pixel art.
- **Human's answer:** yes, in the human's words (triage of #163). The human, 2026-12-14: "video game assets: pixel art, coherence between different characters and buildings, 2D animation, cameras from above or at 3/4. The goal is not to redo what Nano Banana already does (very beautiful renders with no link to gameplay)."
- **Why:** on real projects on 2026-12-13 the human dropped plugin-made splash screens ("they do not reflect the games' style at all") and an agy side-view walk for a 3/4 game, and moved to pixel-art tiles and drawings by code.
- **Replaces:** "the simple 2D art of a game" (product.md Pitch, Final scope; market.md Target audience, What this tool brings).
- **Refused:** keeping simple non-pixel 2D as the main target.

## 2026-12-14 No picture that is not a game asset
- **Decision:** standalone illustrations (splash screens, key art) are out of scope, as an anti-pillar: every process makes assets used in play.
- **Human's answer:** yes, out of scope as an anti-pillar (triage of #163).
- **Why:** the verdict of 2026-12-13 on plugin-made splash screens; image models already make such pictures.
- **Replaces:** nothing (the scope did not name them).
- **Refused:** illustrations as a secondary asset kind.

## 2026-12-14 Pixel art is drawn by code
- **Decision:** the refusal of 2026-12-13 stands: no pixel art through agy or by converting an image (downscaling, palette reduction). Pixel art is drawn by code, by whichever model writes the drawing script.
- **Human's answer:** yes, the refusal stands (triage of #163).
- **Why:** a drawing script keeps the grid, the palette and the replay exact; a converted image does not.
- **Replaces:** nothing; it confirms "Pixel art as a declared style of code-drawn" (2026-12-13).
- **Refused:** agy pixel sprites; a process that converts generated images to pixel art.

## 2026-12-14 Animation: #43 replaced by three tickets
- **Decision:** the icebox animation process (#43) is closed and replaced by animations drawn by code (#151), every version of one object drawn by one script (#158) and agy sheets of several rows, one per facing direction (#152).
- **Human's answer:** yes, #43 is closed (triage of #163).
- **Why:** an animation must follow the project's view and grid; one agy strip seen from the side did not.
- **Replaces:** "#43 (animation process)" in the Out list of M2 (product.md).
- **Refused:** keeping #43 as one process for all animation.

## 2026-12-14 Transition tiles in the plugin
- **Decision:** transition tiles between two grounds move into the plugin (#155), as a script of `agy-tiles` that also accepts code-drawn tiles.
- **Human's answer:** yes, as a script of `agy-tiles` that also accepts code-drawn tiles (triage of #163).
- **Why:** a top-down map needs them, and every project would otherwise write the same code.
- **Replaces:** "Transitions between materials are left to code" (product.md, `agy-tiles`). The `agy-tiles` declaration ("not transition tiles") changes with #155.
- **Refused:** leaving transitions to each game's code; a separate process for them.

## 2026-12-14 Transition tiles are their own process
- **Decision:** `transitions.py` is its own process, `transition-tiles`, whose declaration has no agy backend.
- **Human's answer:** move it out of `agy-tiles` (review of PR #211).
- **Why:** it needs no agy, so `setup` must report it as available on a machine without agy.
- **Replaces:** "as a script of `agy-tiles`" and the refusal of a separate process ("Transition tiles in the plugin", 2026-12-14).
- **Refused:** keeping the script in `agy-tiles`.

## 2026-12-14 M3: a coherent top-down pixel-art kit
- **Decision:** the next milestone is M3, "a coherent top-down pixel-art kit, checked by script and shown as one scene", with the example kit (#161) as its exit proof.
- **Human's answer:** yes (triage of #163).
- **Why:** one kit of one game, checked and shown together, proves the new goal; single assets do not.
- **Replaces:** M2 as the current milestone (product.md).
- **Refused:** a milestone per ticket group (contract, checks, animation, tiles) with no shared proof.

## 2026-12-14 Animation: a harness for every method, rigs included
- **Decision:** the plugin gives every 2D animation the same harness and feedback loop (frame checks, review sheets, a motion checklist), whichever way its frames were made: strips and sheets drawn by code, agy sheets, or a 2D rig of rigid parts and pivots for the characters it suits (#266). Tracked in epic #263.
- **Human's answer:** yes, the human said on 2026-12-14 that a rig suits some characters and games while other styles need sprite sheets, and that the plugin must make the animation good in every case.
- **Why:** an animation is judged in motion; checks and review sheets catch broken frames whatever the method.
- **Replaces:** "rigs and skeletal animation" in the Beyond the scope list (product.md).
- **Refused:** one animation method for every game; 3D skeletal animation stays out.

## 2026-12-16 Pixel art read from an agy image is in scope
- **Decision:** pixel art can also be made from an agy image, when each drawn block of the image becomes exactly one pixel, at the project's single pixel size, and the colours are then brought to the project's palette. The image and its prompt are committed, so a rebuild is exact, free and never calls agy. `agy-sprite` will offer it (#346, #347); until then only the example kit does it. `code-drawn` keeps pixel art too.
- **Human's answer:** allow agy in pixel art (triage of #337).
- **Why:** the kit's characters and buildings made this way are the best-looking result of the plugin, and its own rule told users not to make them. The old refusal aimed at blurred or approximate conversions; reading one pixel per block keeps the grid, the palette and the replay exact.
- **Replaces:** "Pixel art is drawn by code" (2026-12-14); the agy part of "Pixel art as a declared style of code-drawn" (2026-12-13); "agy assets in the example kit" in the M3 *Out* list (product.md).
- **Refused:** keeping the kit as a stated exception to the rule; drawing the kit again by code. Still refused: downscaling, scaling to fit a size, blur and any approximate conversion of an image to pixel art.

## 2026-12-16 One agy sheet per walking direction
- **Decision:** `agy-sprite` makes a walk in several directions with one agy sheet per drawn direction; a side may be the free mirror of the other one when the user accepts it. `sheet.py` keeps reading sheets of several rows.
- **Human's answer:** one sheet per direction (#356).
- **Why:** the example sailor was made this way, and a bad direction is redone alone. The cost is one agy image per drawn direction, and no script compares the heights of separate sheets, so the skill has the directions compared at game size. The evidence is one character, in pixel art.
- **Replaces:** "agy sheets of several rows, one per facing direction (#152)" in "Animation: #43 replaced by three tickets" (2026-12-14).
- **Refused:** one sheet with a row per direction: never tried here, and one bad row means redoing all of them.

## 2026-12-16 Work on develop, publish on main
- **Decision:** every change is merged into `develop`. `main` stays the default branch and receives published versions only, through a release PR `develop` → `main` merged with a merge commit, then tagged.
- **Why:** users install the plugin from `main`, so a new install received unreleased work under the last version number, and the README described features that version did not have.
- **Replaces:** merging every change directly into `main`.
- **Refused:** nothing

## 2026-12-16 The M3 setup proof is a run in Sunquest
- **Decision:** the M3 exit criterion about `setup` is proven by one run of `/tgma-art:setup` by the human in the game Sunquest, not in this repository's test project. The style contract and the kit plan it writes are committed in Sunquest, through that game's own issue and PR, and #304 links them.
- **Why:** the human does not want to set up another project for a proof. Sunquest already uses the plugin, so the contract and the plan will serve a real game, and the run shows whether the questions are clear to a real user.
- **Replaces:** the M3 exit criterion "In the plugin's test project, a run of `setup` writes a style contract..." (product.md) and the choice of 2026-12-15 on #304 (a run in `tests/functional/project/`). The entry of 2026-12-12 on the first users still holds: the functional tests stay in this repository, and Sunquest joins Breakthru and Greenwood as a user.
- **Refused:** a run in the test project; a new project made for the proof.

## 2026-12-17 M4 is the next milestone, played in Sunquest
- **Decision:** M4 (#383) is the next milestone, "a kit made with the plugin is played in a real game, and can be recoloured". It replaces M3 as the current milestone. The game is Sunquest.
- **Why:** M3 proved a coherent kit inside this repository as a still mock-up. The goal of the plugin is assets that work together in play, and no exit criterion has tested that yet. In Sunquest, M3 only asked for the contract and the kit plan, not for the assets. A real kit, carried to the screen of a game, is the most likely way to find the next problems.
- **Replaces:** the line "Current milestone: to be proposed for phase production" in product.md (which named no milestone for the production phase).
- **Refused:** a kit of interface assets first (icons, panels, buttons), as it adds scope before the existing scope is proven in a game.

## 2026-12-19 Show a complete kit in play

**Keep Art public.** A developer should be able to see whether characters,
buildings and tiles share a palette and scale at the game's actual display size.

For future release examples, show a scene assembled from the kit alongside the
source assets and the steps to reproduce it. A second palette applied to the same
scene can show what is reusable. Follow the [Sunquest example](../../examples/sunquest/README.md)
in explaining which steps use the plugin and which require game-specific work.

This is guidance for choosing examples. The current milestone stays unchanged.

## 2026-12-21 Optional art guide skill
- **Decision:** the plugin keeps an optional art guide skill (`tgma-art:art`, `skills/art/`) for planning and reviewing art direction, animation, effects and asset pipelines. It makes no asset and has no declaration.
- **Human's answer:** keep the skill as optional guidance (review of PR #440).
- **Why:** commit 313eb17 added it; guidance on direction and review helps choose and check the processes without adding a process.
- **Replaces:** the non-goal "Teaching art direction: that is tgma's `art` skill" in product.md.
- **Refused:** removing the skill or its art-direction page.

## 2026-12-21 A project may allow agy retouches
- **Decision:** `agy-sprite` runs agy again for the same asset when the user asks, or within a number of retouches per asset that the project's `docs/design/art-pipeline.md` sets; each retouch takes the previous image as its first reference and changes only what fixes the failed point. Without that setting, one run per asset, as before.
- **Why:** in Sunquest the user chose unattended drawing tickets with a first draw and up to 2 retouches decided by the agent, as the first images were already very good; the skill's "only when the user asks" contradicted that project choice.
- **Replaces:** "agy is not run again unless the user asks" in product.md and the three skill lines that said it.
- **Refused:** a retouch limit set by the plugin itself (each project decides how to spend its quota); retouching after a quota or run failure.

## 2026-12-22 The army example is published with its scripts
- **Decision:** `examples/army/` holds the scripts, palettes and sheets of its vehicles, aircraft and buildings, copied from the owner's game. The rest of that game's art stays out.
- **Why:** pillar 2 asks for the script next to every asset, and the folder showed previews nobody could make again (#529).
- **Replaces:** the open choice in product.md about this folder.
- **Refused:** a recorded exception that keeps the previews alone.
