# Changelog

All notable changes to this plugin are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project
follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

- `setup` adds the files of a finished entry to the kit list with one command, the new `kit_add.py`: the kind comes from the kit plan, no file is listed twice, and previews, guides, `.agy` images, transition sheets, loose frames and cut source images are refused. A new list is named `kit.json`, without asking
- New example: [an army](examples/army/README.md), eighteen vehicles, aircraft and buildings drawn by `code-drawn` in one look, with their scripts, their sheets and two palettes
- `cut_sheet.py` (`agy-sprite`) takes four optional keys per part: `specks` drops small detached parts, `head` centres a character by its first rows, `height` refuses a subject outside a height range, and `flatBottom` cuts a flat bottom under a scenery piece. A specification without them gives the same files as before.
- Pixel art with `agy-sprite` leaves less to the agent: `scale_guide.py` can fill a box, crop a reference and enlarge the guide, so the guide of a building is a JSON specification instead of a Python script; `pixel_grid.py --frames` writes the strip's `.json` (`--frame-ms`, 150 by default) and keeps its `groundPerFrame`; `objects.py --canvas` prints the `--grid` of each object
- The art guide says that image generation is a human step or a process the user chose (it said a human step only), and names the project's capture command where it named a tgma configuration key alone.
- The declaration of `setup` names the style contract among the files it writes, and the two scripts that check them (`contract.py`, `plan.py check`).
- `sheet.py` (`agy-sprite`) and `tiles.py` (`agy-tiles`) answer a sheet that is missing or is not a PNG or JPEG image with one line and exit code 2, instead of a traceback, and write nothing. `pose.py` creates the folder of its guide image.
- When Pillow is not found, `draw.py --version` (the first step of `code-drawn` and `rig`) says so in one line and names the script that prints the install line, instead of ending in a traceback. `check.py` (`setup`) adds the command that activates the `.venv` of the current folder when that folder has one that is not active.
- The art guide leaves the disc shadow under a walking character to your style document, as `code-drawn` does (before, the guide ruled it out whatever the style).

### Code-drawn art
- The `code-drawn` skill goes from 26,000 characters to under 15,000: pixel art and animation are now guides ([pixel art](processes/code-drawn/pixel-art.md), [animation](processes/code-drawn/animation.md)) that the agent reads only when the asset needs them, and the run commands come before the drawing techniques. The helper functions to copy into each drawing script are now a module to import, `draw_helpers.py` (`from draw_helpers import part, shade`). A script that holds its own copy still gives the same image
- `code-drawn` draws one subject in many directions, for a game seen from above or in isometric view: a vehicle, a turret or a crate is described once as volumes with marks on their faces, and the new `turntable.py` draws it at any angle with the same light, its hidden faces removed, an outline and a cast shadow. A drawing script imports it (`from turntable import Model, render`) and gives its directions as `VARIANTS`: one row per direction. The guide [One subject in many directions](processes/code-drawn/turntable.md) says what it suits (hard-edged things) and what it does not (characters, animals, pixel art), and how to review every direction
- `draw.py --preview <file.gif>` on a sheet of variants without frames shows its rows one after the other (a subject that turns), `--columns N` lays the rows of a `.png` preview in a grid, and `--ground` now also fills a `.png` preview (`rig.py` too)
- New example: [a truck](examples/truck/README.md) in 16 directions seen from above and 8 in isometric view, from one model
- A part that moves on its own on such a subject (a turret that turns on its hull, a barrel that recoils) is a second sheet the game draws over the first, at the same place: the guide says how to build the two so that drawing the part last is always right, and how to review them together. `turntable.py` gains `Model.rod` (a cylinder between two points: a gun barrel, a pipe) and `offset` (where a pivot away from the origin lands on the screen), and `render` now refuses a subject that lies entirely outside the image instead of giving a blank one
- New example: [a tank](examples/tank/README.md), its hull in 16 directions and its turret in 16 directions and 4 frames of a shot
- `Model.wheel` of `turntable.py` takes the number of sides and the bevel of the rim, for a small wheel or a thin disc

## v0.5.0 (2026-12-21)

The plugin is still a work in progress: expect missing features and changes between releases. Full changes: [v0.4.0...v0.5.0](https://github.com/Magistairs/The-Game-Making-Agent-Art/compare/v0.4.0...v0.5.0).

### Art skills
- Shorter descriptions help select a process. `agy-sprite` now has separate guides for sheets, pixel art, redos and offline edits. TGMA can still run the [scripts in those guides](docs/declaration.md#scripts-for-unattended-runs) and manage image generation.
- `agy-sprite` follows a number of retouches per asset set in the project's `docs/design/art-pipeline.md`: after a failed check or review it runs agy again from the previous image, up to that number. Without it, agy still runs again only when the user asks. The native-size guide and cut specifications are named `<name>.guide.json` and `<name>.cut.json`
- `join_repaint.py` (`agy-sprite`) builds a masked guide from the pieces already placed (cliff or wall pieces that join their neighbours), so agy repaints only the joins, then cuts the repainted joins back into the pieces
- `agy-sprite` spends no retouch on a scale the style gives as a guide: a door up to an eighth taller or shorter than the character is right
- `transition-tiles` says what to check for a pixel-art set: its two tiles with `check_asset.py`, not its 16 transitions, and the sheet stays out of the kit list

### Style contract
- A kind can declare `joins` (a list of `left`, `right`, `top`): the pieces of a cliff or wall join their neighbours there, so `check_asset.py` skips `margin` on those edges only and its line names them. A kind can also name its own `ground`, used by `contrast` in place of the contract's (`--ground` still wins)

### Code-drawn art
- `code-drawn` pixel art now explains how to shade a rounded part from the direction its surface faces, and to mirror a view before shading it, so that the light stays on the same side in the left and right views

### Animation
- `ground.py` measures the ground a walk covers per frame on a side-view row (2 x the distance between the feet in a contact frame / the number of frames) and writes it as `groundPerFrame` in the sheet's `.json`; `draw.py`, `redraw.py`, `rig.py` and `sheet.py` keep the key. It says so, and writes nothing, when it cannot tell two feet apart. The walk guides tell the agent to run it instead of measuring by eye, and to run it again after any redraw or retouch of a walk row. `check_asset.py` prints a `warn groundPerFrame` line when the stored value matches no row `ground.py` can measure on the current image; it changes neither the checks nor the exit code.
- `breathe.py` turns one still character, made by `agy-sprite` or `code-drawn`, into a breathing loop (a strip and its `.json`) with no new image: you give the rows where the head and the chest end, and the depth in pixels
- `breathe.py` writes a `recipe` in the strip's `.json` (the still's path relative to it, and the head, chest and depth values), and `redraw.py` rebuilds each breathing loop from its still after a palette change or an `agy` recolour, with no extra step. A loop made before has no recipe: run `breathe.py` on it once more. A still and a strip on different Windows drives are refused

### Sprites from agy
- `pose.py` (`agy-sprite`) no longer has the `--view` option or the front and back walk guides, which the skill never used; the side-view guide is unchanged
- `steady.py` (`agy-sprite`) steadies a walk seen from the front or the back: the same head in every frame, on request one outline 1 pixel thick around all of them, and a warning when the head of the idle image is not as wide as the walk's
- `objects.py` (`agy-sprite`) cuts one image of several different objects (props, buildings, inhabitants) into one transparent PNG each, named in reading order, with no box to type. `--height` gives the height of one object and all the others follow at the same ratio. The skill says when to ask for such an image and how

### Checking assets
- `check_asset.py` measures the width of the asset's outline and compares it with `outline.width` of the style contract, and says so when it differs
- The contrast check of `check_asset.py`, and the `warn contrast` lines of `kit_check.py`, now measure the colour difference (CIE76 delta E, hue included) between the asset's edge and the ground, at least 20, instead of the brightness ratio of the asset's mean colour. A figure with dark and light parts, or a red one on a green of the same brightness, now passes; a flat figure a little lighter than the ground, in its hue, fails
- `kit_check.py` also compares each asset of a kind with `heightUnits` with each ground tile of the kit list (the asset's edge against the tile's mean colour, with the `check_asset.py` contrast measure) and prints a `warn contrast <asset> on <tile>` line when one is hard to see on a ground the contract's `ground` does not name. A warning changes neither the exit code nor the counts; `setup` and `code-drawn` give it to the user and change no asset unless asked

### Style contract and setup
- A style contract can leave a field undecided with `null` (any but `palette` and `kinds`): `contract.py` lists what is still open, `check_asset.py` and `kit_check.py` skip the checks that need it and say so, a kit plan may give `?` as the size, and `still.py`, `sheet.py`, `scene.py` and `asset_data.py` stop and name the field when they need it
- `setup` accepts "not decided yet" as the answer to any question and writes `null` in the style contract instead of a guess. It asks first only what the first asset needs (the game and its references, the view, pixel art or not, the colours, and the size and anchor of the first asset's kind), shows what is still open, and asks each open field when an asset needs it. A kit plan gives `?` as the size of a kind whose size is open
- `setup` says that the ground colour is only the reference of the contrast check, and that the `three-quarter` view includes a top-down view whose buildings are seen strictly from the front

## v0.4.0 (2026-12-17)

The plugin is still a work in progress: expect missing features and changes between releases. Full changes: [v0.3.0...v0.4.0](https://github.com/Magistairs/The-Game-Making-Agent-Art/compare/v0.3.0...v0.4.0).

### Examples and README
- The README explains first what the plugin does beyond drawing an image, puts the examples in one section and the first use right after the install, and calls the image generator by its name, Antigravity (`agy` is its command-line tool). How each example was made and the commands that draw it again are now in a README in its folder
- Examples from a real game in `examples/sunquest/`: a character walking in 4 directions, seven characters breathing and a boat.
- The pixel-art courier drawn by code (`examples/courier/`) is redrawn at 32x48, shaded from one light with five shades per material, with an 8-frame walk whose arms and bag move
- The README opens on the animated characters of `examples/sunquest/` and shows its boat; the scene of `examples/kit/` is now in the examples section. The potion, the explosion and the pixel potion share one row. The mercenary example (`examples/agy/`) is removed
- The pixel-art character and ground drawn by code (`examples/pixel-meadow/`) are redrawn as a composed scene, shown in the README: a herb gatherer on a path, with bushes, stones and flowers, on a ground of several tile variants

### Sprites from agy
- `agy-sprite` makes pixel art: the skill covers the prompt, a guide image that gives agy the size of a pixel beside an accepted character, and the conversion by `pixel_grid.py` at one pixel size for the whole project, whose new `--columns` option leaves out that character. `setup` and `code-drawn` point to both ways to make pixel art
- `recolour.py` (`agy-sprite`) recolours a pixel art sprite or strip made with agy after a palette change: same drawing, no agy call. It refuses an image with a colour that is not in the old palette, so it does not apply to smooth agy images.

## v0.3.0 (2026-12-16)

The plugin is still a work in progress: expect missing features and changes between releases.

### Style contract and setup
- `setup` asks a pixel-art project for its shades, light, outline and dithering, and builds the shades of each material in the palette
- `setup` settles the main character's size before the others, and characters get no disc shadow unless your style document asks for one
- With a style contract, `setup` keeps a kit list next to the asset kit plan and runs `kit_check.py` on it after each new asset, once it holds two; animation sheets are listed too, one table row per row
- A kind of the style contract can be marked as a ground tile: its assets must be exactly one unit square, and the contrast, outline and margin checks are skipped for them
- `setup` shows the kit as one scene, built with `scene.py`, once it has a ground tile and an object
- `setup` writes the game data file of each asset that stands in the world, after asking which tiles the asset blocks
- `scene.py` accepts one tile of a sheet in its tiles, so a scene can show a transition set

### Checking assets and kits
- With a style contract, `code-drawn` and `agy-sprite` run `check_asset.py` on each new still asset and commit it only when the check passes; `code-drawn` also runs it on animation strips and `VARIANTS` sheets
- `kit_check.py` now also runs every check of `check_asset.py` on each asset of the kit list, frame by frame for an animation sheet, and prints only the failures; `code-drawn` runs it after the batch command. A kit that passed before may fail now, on assets that were never checked
- `check_frames.py` checks every frame of an animation strip for holes, detached pixels, off-palette colours and size jumps. `code-drawn` now writes no animation with a hole, detached pixels or a size jump; a script sets `HOLE_PIXELS`, `ISLAND_SIZE` or `MAX_JUMP` for an effect
- `motion_sheet.py` turns an animation strip into a review sheet (frames at 1x and enlarged, silhouettes, onion skin and, on request, the path of a point), and `code-drawn` reviews each animation against a motion checklist before it is done; the checklist also covers an outline that flickers between frames and an idle image whose head is not as wide as in the walk

### Code-drawn art
- `code-drawn` pixel art now covers shading from one light, clean pixel clusters, outlines, sprites too large for a typed grid and ground tiles without a visible repeat, with a new example, a character and its ground
- `code-drawn` draws buildings seen from above or at three-quarter with visible volume, and keeps the details of a reference image
- `light.py` writes night, dusk or torch-lit variants of a pixel-art asset by moving its pixels along the palette's ramps, so no colour outside the palette appears
- A finished walk comes with the rules to play it without sliding feet (ground covered per frame, speed, idle)
- `redraw.py` also rebuilds the transition sets from their recipe, after the drawings: `transitions.py` now writes a recipe in the set's `.json`, and the batch reports each set `changed`, `unchanged`, `skipped` or `failed`; a set made before needs one more run of `transitions.py`
- `redraw.py` also rebuilds the `rig` strips after a palette or drawing change: `rig.py` now writes a `recipe` (the paths of the base drawing, rig, poses and palette) in the strip's `.json`, and the batch reports each strip `changed`, `unchanged` or `failed`; a strip made before needs one more run of `rig.py`, and the base drawing's script needs its `draw:` line

### Rigged characters
- New `rig` process: `rig.py` poses a drawn character cut into rigid parts, with two-bone limbs that reach a target point, into an animation strip that passes the frame checks; for characters seen from one side
- `rig` checks the finished strip against the style contract with `check_asset.py` before committing it; the base drawing is not checked, as its parts are loose and have no outline

### Sprites from agy
- `pixel_grid.py` (`agy-sprite`) reads pixel art drawn by agy, a sprite or a row of frames, at its own grid: each drawn block becomes exactly one pixel in your palette's colours, never scaled or blurred. It refuses an image without a regular grid and a drawing made of 2x2 blocks, twice too coarse
- `agy-sprite` reviews each animation sheet with the motion sheet and the motion checklist before it is done
- `agy-sprite` makes a character walk in several directions: one agy image per direction you name, announced before the first run, with the left walk mirrored from the right one for free if you accept it, and the directions compared at game size
- With a style contract, `agy-sprite` turns agy's image of a still sprite into a PNG at the size of its kind, and keeps agy's image next to it as `<name>.agy.png` or `.jpg`; this needs Pillow
- With a style contract and a kind, `sheet.py` (`agy-sprite`) writes each animation strip and its `.json` at the kind's size, one ratio for all frames and rows, and the skill runs `check_asset.py` on each strip before committing; without a contract its files are unchanged

### Examples and README
- `examples/kit/`: a small kit, a straw-hat sailor walking in four directions, a shopkeeper, a cottage and a fishing shop drawn by agy, two ground tiles made of grass tufts and sand ripples drawn by agy with their transition set, a style document, a palette and a contract, with a scene built from them and the commands that draw and check it all
- The README opens on the scene of `examples/kit/`, with a caption saying how its assets were made from agy images, and states the goal of game assets that work together in play. The island title-screen example is removed
- The README shows two walk cycles that explain the two ways to animate a character: a sprite sheet generated by agy (`examples/sailor/`) and frames drawn by code (`examples/courier/`)

## v0.2.1 (2026-12-14)

The plugin is still a work in progress: expect missing features and changes between releases.

### Security and requirements
- Pillow is pinned to 13.0.0, which fixes 30 security advisories of 12.3.0 (crafted TIFF, JPEG, PDF, GIF and other images). Python 3.11 or newer is now needed: Pillow 13 dropped Python 3.10, which reached its end of life in October 2026.

### Name and licence
- The plugin is named `tgma-art` again, and its skills are `/tgma-art:<process>`: if you installed it as `the-game-making-agent-art`, uninstall it, then run the README's install commands
- The licence changes from MIT to Apache 2.0 with the Commons Clause: you may use, modify and share the plugin, not sell it or a modified version, as a product or as a hosted or paid service; the assets you make are yours, and you may sell them
- The plugin has an icon

### Project setup and style
- `/tgma-art:setup` writes your project's style document, palette file and style contract with you, says which processes can run, plans your asset kit in the contract's kinds and makes its first asset. Names in the kit plan must be plain file names
- A style contract is a JSON file of the style facts that scripts can check (view, grid, sizes, scale, anchor, outline, ground), checked by `contract.py`
- A kit plan can name your style contract on a `Contract:` line: `plan.py check` then accepts the contract's kinds and checks each size against it
- `ramp.py` builds the shades of a material and checks those of your palette

### Code-drawn art
- `code-drawn` animations: a script with `FRAMES` and `draw(palette, frame)` gives a sprite strip, its frame data as JSON, an animated GIF preview and frame checks
- `code-drawn` variants: one script with `VARIANTS` draws every version of an object (directions, states) as one sheet, with the row of each version in its JSON; `--only` previews some of them
- `draw.py --palette-only` refuses to write an image that has a colour outside your palette
- `redraw.py` redraws every `code-drawn` asset of your project at once and says which ones changed; `--check` only reports. A drawing script needs a `draw:` line in its docstring, where `palette-only` keeps off-palette pixel art from being written
- `draw.py` reports palette mistakes and a wrong drawing function in one clear line, creates missing output folders and confirms what it wrote

### Sprites from agy
- `agy-sprite` asks agy for one image and copies it from agy's own folder into your project; it now needs Python 3.11 or newer, even for a still sprite
- `agy-sprite` follows your style document when a ticket or plan asks for another view angle or direction, and uses your game's images as references while no sprite of the set is accepted
- `agy-sprite` sprite sheets: the frames of an animation are cut, aligned on their feet, checked and shown in previews, with the frame data your game reads as JSON; sheets are PNG or JPEG, and this needs Pillow
- `agy-sprite` sheet script: sheets of several rows, one per facing direction, with a mirrored row, one frame size and checks across rows
- `agy-sprite` gives agy a free pose guide for a 4-frame side-view walk facing right; the guide script can also draw front and back walks, and arms in the side view
- The README shows example sprites and a walk cycle made with agy

### Ground tiles
- `agy-tiles` process: seamless ground textures from one agy image of materials, with a check for visible seams and uneven brightness; it needs agy and Pillow
- `tiles.py check` tells whether any finished square tile (PNG or JPEG), pixel art included, repeats without a visible seam or uneven brightness, and writes its 3x3 preview
- `transition-tiles`, a new process: builds the 16 transition tiles between two ground tiles, pixel art included, with a JSON file for your game and a preview map; free, without agy

### Checking assets and using them in a game
- `check_asset.py` checks a finished PNG against your style contract: size, placement, contrast with the ground, outline and palette share
- `kit_check.py` measures every asset of a list and reports those that disagree with your style contract's scale or with the other assets' outline and palette
- `contact_sheet.py` puts your PNG assets side by side on your game's ground colour, so you judge whether they look alike
- `scene.py` builds a mock-up of a game screen from your tiles, buildings and characters at their real size, so you judge them together as the player will see them
- `asset_data.py` writes, next to a PNG, the data file a game loads to place it, sort it and block the right tiles

## 0.2.0 (2026-12-13)

### Added
- `code-drawn` draws pixel art, on your pixel grid and with your palette colours
- `draw.py --preview` writes an enlarged copy of the image (`--scale` sets the size), and `--version` shows the Python and Pillow versions

### Changed
- The plugin is renamed from `tgma-art` to `the-game-making-agent-art`: uninstall the old name before you install the new one

## 0.1.0 (2026-12-12)

### Added
- `code-drawn` process: sprites, icons, interface elements, effects and backgrounds drawn by scripts that you keep and can run again, from your style document and palette
- `code-drawn` draws outlines and cel shading, and the agent looks at the image and corrects its script before it finishes
- `agy-sprite` process: a sprite generated by agy, with its prompt saved next to it
- Each process states in `process.json` how it runs, what it costs, its output licence, its styles and how its output is checked
- Potion and explosion examples with their scripts and palettes
