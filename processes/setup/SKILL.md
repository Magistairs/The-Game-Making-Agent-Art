---
name: setup
description: Use when setting up project art, planning a kit or making the first asset. Also use when a process lacks a style document, palette, style contract or tool. Report missing tools without installing them.
---

# Project setup

Writes the project's style document, palette file and style contract, says which processes
can run, plans the asset kit and has the planned process make the first asset. It installs nothing: tell
the user what is missing, never install it. Never ask for, read or write a key, a token or
an account detail.

## 1. Look for existing files

Follow the project's art skills when choosing files and processes.
Search its design docs, asset folders and `CLAUDE.md` for a style document
(art direction), a palette file, a style contract (a JSON file in the format of
[style-contract.md](../../docs/style-contract.md)) and an asset kit plan (step 5), and ask the
user when you are not sure which files they are.

- **All three exist:** give their paths and a short summary, say if the palette file does not
  have the form of step 3, run the contract check of step 3 and report what it prints, change
  nothing, and go to step 4. Change them only when the user asks, and then only what they ask.
- **Some exist:** keep them as they are and write only the missing ones, from them and the
  user's answers. Ask only the questions of step 2 that the existing files do not answer.
- **With no user to ask:** write nothing (no style document, palette file or contract);
  report which files are missing, then do step 4 and stop there.

## 2. Ask about the style

The style is the user's own. Offer no preset style, grid or palette, and no list of them to
pick from: ask open questions, a few at a time, and skip what the project already answers.

"Not decided yet" is a valid answer to any question. You may propose a value (from their
words, their references or the sizes already settled), but write it only once the user
accepts it: otherwise the field is `null` in the contract and the style document says it is
open. Never present a guess as their decision.

Ask first only what the first asset needs:

- What the game is, and the references (images, games, drawings) with what to take from each.
- The camera view: side, top-down or three-quarter. `three-quarter` includes a top-down view
  whose buildings are seen strictly from the front.
- Whether the game is pixel art. If it is, say that its characters and buildings can be made in two
  ways, chosen per asset in step 5: [agy-sprite](../agy-sprite/pixel.md) (richer look,
  agy quota, committed image) or [code-drawn](../code-drawn/SKILL.md#pixel-art) (exact, free,
  replayed from a script).
- The colours and the role of each. With shading, include the shade and light colours; for
  pixel art, also how many shades a material has.
- The asset the game needs first, the name of its kind (for example character, building,
  icon, tile), and that kind's size in pixels (for pixel art, its grid) and anchor (the
  point placed on the game position: the middle of its base for what stands on the ground,
  its centre for what floats or sits in the interface). When the game has a main character,
  settle its size first, as the other sizes follow: a building is scaled by its door, about as
  tall as the character, and a vehicle holds the steps they want to walk on it. The door is a
  guide, not a check: one up to about an eighth taller or shorter than the character is fine
  when it suits the building, and is never on its own a reason to redraw. Say that pixel art
  keeps one pixel size on screen: another character size later means drawing everything again,
  never scaling a sprite.

Then say what is still open, and ask the questions below only if the user wants to settle
them now; otherwise step 6 asks each field when an entry needs it:

- The size of one game unit on screen, in pixels (for example the side of a ground tile).
- The other kinds of assets, named by the user, with their size and anchor as above and,
  for what stands in the world, their height in game units (a house three characters tall,
  for instance).
- Shapes, outline (colour and width in pixels, or none), shading and lighting direction.
- When the game is pixel art, ask the light and the outline of the line above once, as open
  questions with no list to pick from (where the light comes from, what kind of outline they
  want if any), and whether they want dithering.
- What must stand out from what (player, dangers, pickups, background), and one ground
  colour, `ground`, for the contrast check. It is only the reference of that check, not the
  game's only ground.

When the user describes a colour in words, propose a hex value from their words and let
them correct it. When a size in game units and a size in pixels disagree (a kind 2 units
tall drawn 16 pixels high with a 16-pixel unit), point it out and let the user choose.

## 3. Write the three files

Propose a path for each file, next to the project's design docs or assets, and wait for the
user to confirm or change them. Show the content of each, then write after they agree.

- **Style document** (Markdown): only the user's answers, in their words, and the paths of
  the palette file and the style contract.
- **Palette file**: one JSON object of colour names to `#rrggbb` or `#rrggbbaa` strings,
  nothing else (no comment, no nesting). The names say the role; the drawing scripts use
  them.

```
{ "<name>": "#rrggbb", "<name>": "#rrggbbaa" }
```

- **Style contract**: one JSON object in the format of
  [style-contract.md](../../docs/style-contract.md), from the user's answers only: the
  palette path (relative to the contract), view, pixel art or not, unit, ground and outline
  colour names from the palette file, and one entry per kind with its size, anchor and,
  for what stands in the world, its height in game units. Every field the user has not
  decided is `null` ([undecided fields](../../docs/style-contract.md#undecided-fields)), never
  a guess; `"outline": null` is an open outline, not "no outline". Ask the user which kinds are ground
  tiles that repeat (size `unit` x `unit`) and give those `"groundTile": true` (`null` for
  a kind they have not decided), with no default: a wrong answer skips the contrast, outline and margin checks. Light,
  shading and mood stay in the style document. `check_asset.py` only knows an outline that
  goes all round: for any other kind, set `outline.colour` to `null`; the style document
  keeps the rule.

**Shades, for pixel art:** build each material that has two shades or more with `ramp.py`
(Python 3.11+ and Pillow; if one is missing, tell the user how step 4 says to install it, and
stop). On a palette file the user already had, ask before adding shades to it.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/ramp.py" make <material> --from "#rrggbb" --steps <N> --light <MIN> <MAX> --hue-shift <DEGREES>
```

`N` is the user's number of shades. Propose the colour, the lightness range and the hue shift
from their words, show the shades it prints and let them correct. Once they agree, run it
again with `--write <palette path>`, after the palette file is written: it adds
`<material>-1` (darkest) to `<material>-N`. A contract colour may be one of these names.

Read the palette file back and check that it has this form. Then check the contract:

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/contract.py" <contract path>
```

(on Windows, `python`). It exits 0 with one line per kind, then one `undecided:` line per
field left open, or 1 with one line per problem, each starting with its field. Give the user
the `undecided:` lines as what is still open: they are not problems, and step 6 asks each one
when an entry needs it. Fix every problem with the user, write the file again and check
again: do not go on while it fails.

## 4. Check the processes

Run:

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check.py"
```

It says whether Python, Pillow and agy are present, how to install what is not, and in its
`<id>:` lines which processes can run with them. On Windows, use `python` instead of
`python3`. If the command does not run, Python is missing.

Then read every `${CLAUDE_PLUGIN_ROOT}/processes/*/process.json` whose `assetKinds` is not
empty, and for each process say whether it can run now and what is missing:

- every one of them needs the style document and the palette file, in the form of step 3
  (the style contract is not needed to run, but a project without one cannot check its assets),
  except `transition-tiles`, which needs two ground tiles instead (plan its asset after them);
  `rig` also needs a drawing of the character's parts, and is never the default for an
  animation ([when to choose it](../rig/SKILL.md#rig-or-frame-by-frame));
- a process folder with `scripts/` needs Python 3.11+ and Pillow;
- a `backend` other than `none` needs the command of that name on PATH (`agy`). Finding it
  does not show that it is signed in: say so;
- `keys` are names of environment variables the user must set: list them, do not read them.

The [README](../../README.md#prerequisites) says how the user installs what is missing.

With no user to ask, stop here: the plan's path needs their confirmation.

## 5. Plan the asset kit

If the project already has a kit plan, keep it, change only what the user asks, and go to
step 6.

Read the project's game design documents (its design docs, `CLAUDE.md`, README). List the
assets the game they describe needs, and no others. **With no game design document**, ask
the user for the list of assets: never invent it.

Write one entry per asset, what the game needs first at the top:

- **Name**: the base name of its files: letters, digits, `-` and `_` only, not starting with
  `-`.
- **Kind**: the name of a kind of the style contract. When an asset fits no kind, ask the
  user, add the kind to the contract with them (its fields `null` unless they decide them)
  and check it again as in step 3. Only a
  project without a contract (set up before it existed, and whose user does not want one)
  uses `sprite`, `icon`, `UI`, `effect` or `background`.
- **Size**: that kind's size in the contract, as `<width>x<height>`, or `?` when the
  contract leaves that size undecided. Without a contract, in
  pixels from the style document (the grid size for pixel art); ask when it gives none.
- **Process**: only one that step 4 found able to run now on this machine, whose
  `assetKinds` covers what the asset is (there in the plural: `sprites`, `icons`, `ui`,
  `effects`, `backgrounds`) and whose `styles` cover the project's style. When several do, ask the user
  which, giving each one's `cost` and, for a pixel-art sprite, the difference between the two ways
  of step 2. When none does, write `none` and tell the user what is
  missing.
- **Colours**: palette colour names only, never a hex value. If an asset needs a colour the
  palette lacks, ask the user before adding it to the palette file.
- **Description**: what it shows, following the style document's rules (view angle, shapes,
  outline, shading, what must stand out).

```markdown
# Asset kit plan

Style document: <path>. Palette: <path>.
Contract: <path>

| Done | Name | Kind | Size | Process | Colours | Description |
|---|---|---|---|---|---|---|
| no | <name> | <kind> | <width>x<height> | <process id> | <name>, <name> | <description> |
```

Propose a path for the plan, next to the style document, and wait for the user to confirm or
change it. Show the content, then write after they agree.
Both paths are relative to the plan; the `Contract:` line stands alone on its line, and only
a project without a contract leaves it out.
Then run `python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/plan.py" check <plan path>`
(on Windows, `python`) and fix what it reports before going on: with a contract it reports a
kind the contract lacks and a size that is not the kind's. A `skip size` line, for a `?`
size, is not a problem.

## 6. Make the first asset

Before making any entry, the first one or one the user names later, run `plan.py check` as in
step 5, and never make an entry it reports.

Take the entry that `python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/plan.py" next <plan path>`
prints (on Windows, `python`). If it prints `all done`, or the entry's process is `none` or
cannot run now, say so, commit as at the end of this step and stop.

**Settle what the entry needs** first, when the plan has a `Contract:` line. The entry needs
the fields of its `undecided:` lines (its kind's size, anchor, height in game units and
whether it is a ground tile), and `unit` when that is undecided and the kind has a height in
game units or is a ground tile. Ask the user for each of them as in step 2, and for no other
field; "not decided yet" stays valid. Write the answers in the contract, and a new size in
place of `?` in every row of that kind in the plan, then run the contract check of step 3 and
`plan.py check` again. A field still undecided stays `null`: a process that needs it stops
and names it, and the entry stays `no`.

Call its process's skill, `tgma-art:<process id>`, and follow it to the
end, with the entry's name, size, colours and description. When the asset is made and
committed as that skill says, set `Done` to `yes` for this entry and change nothing else in
the plan. If the process stops without an asset, leave `no` and report why; do not switch to
another process unless the user changes the plan.

**Write its game data** before the kit check, when the plan has a `Contract:` line and the entry's
kind has `heightUnits` (an icon, an interface asset or a ground tile gets none: run nothing and
ask nothing). Ask the user once which tiles the asset blocks (`<columns>x<rows>`, for example
`3x2`), with "it blocks nothing" as a valid answer, and never guess. Run (on Windows, `python`):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/asset_data.py" <contract path> <asset png> --kind <kind> [--footprint <columns>x<rows>]
```

Pass `--footprint` only when the user gave tiles. It writes `<name>.json` next to the PNG, in the
[format of the game data](../../docs/style-contract.md#asset-data-for-a-game). On exit 2, give the
user its error line and never edit the JSON file by hand. Run the command again each time the image
is redrawn, so that the data keeps its anchor, with the same `--footprint` as before (read it
from the data file: the script drops it when the option is missing). Commit the data file with the asset.

**Check the kit** after each entry marked `yes`, when the plan has a `Contract:` line (without
one, there is no kit list and no kit check). The kit list is a JSON file next to the plan, in
the [kit list format](../../docs/style-contract.md#check-the-kit), its paths relative to it.
A JSON file next to the plan in that format is the kit list; use it. If there is none, propose
`kit.json`, wait for the user to confirm or change the name, and put in it the assets of the
entries already `yes` too. Add one `{"file": ..., "kind": ...}` object, with the entry's kind,
for each PNG made for the game that holds one still image or an animation sheet (an animation
strip or a variant sheet, whose `<name>.json` holds `frames`), not a preview, a guide or an
`.agy` image, and never list a file twice. A sheet gives one table row per row, measured on its
first frame. `kit_check.py` measures any other file as one image, so leave out those that hold
several (transition sheets, the `agy-tiles` grid) and loose animation frames, and name in your
report the ones you left out.

Once the list holds at least two assets, run (on Windows, `python`):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/kit_check.py" <contract path> <kit list>
```

Give the user its output, with each `fail`, `error` and `warn` line (on exit 2, its message). A
`warn contrast <asset> on <tile>` line says an object is hard to see on one of the kit's ground
tiles: it leaves the exit code alone, and the user chooses to change the asset, change the ground
or accept it. On a failure or a warning, the new asset stays committed and `yes`: do not redraw
or edit it or any other asset unless the user asks.

**Show the kit as one scene** after the kit check, once the kit list holds at least one asset of
a kind with `groundTile` and one of a kind with `heightUnits` (before that, say nothing of a
scene). The scene file is next to the kit list, in the
[scene file format](../../docs/style-contract.md#mock-up-of-a-game-screen). If there is none,
propose its path (`scene.json`) and a small map, with the cell of each object from the game
design documents, and write it once the user confirms both. If there is one, keep it and only
add the new asset (its tile or its object). Place as objects only the kinds with `heightUnits`,
never an icon or an interface asset. Run (on Windows, `python`):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/scene.py" <contract path> <scene file> <picture path>
```

Give the user the picture's path and the height lines it prints, or its error line on exit 2.
To choose a size, show a map that fills the game's whole screen, at its real scale.
Change no asset unless the user asks. The picture is not committed, like a contact sheet.

In every case, commit the plan, the kit list and the data files (and the scene file, when there is one), with
the style document, the palette file and the style contract if they are not committed yet.

Make only this asset. The user names the others one at a time: make each the same way.

## Lit variants

For a night variant of a pixel-art asset: `python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/light.py" <in.png> <palette.json> <out.png> --shift -1`
(on Windows, `python`; `--light x,y,radius` adds a torch: one step up inside, one down outside; `--emissive <ramp names>` for flames).
