# Motion checklist

Answer each item from the review sheet of `motion_sheet.py`: **holds** or **does not hold**,
with what you saw (frame numbers count from 0, left to right). From the top, the sheet shows the
frames at 1x, their silhouettes at 1x, both again enlarged, then the onion skin, with the path of
the `--track` pixel when given.

- **Arcs.** Track the tip of what swings (hand, foot, weapon, head): give `--track` its pixel in
  frame 0 and run once per part. The path, from the cyan point, follows a smooth curve. A
  zigzag, a kink or an unwanted straight line does not hold. Each point is the opaque pixel
  nearest to that one place, not a followed part: when the part moves far, read its positions
  on the onion skin and the enlarged frames instead.
- **Weight and squash.** In the enlarged silhouettes, the body drops and widens on contact or
  impact, then rises and stretches on push-off or anticipation, keeping about the same area. A
  shape that only slides, at one height, looks floaty; a part that grows or shrinks does not hold.
- **Planted feet.** A foot on the ground stays on the same pixel row while it bears weight, and
  on the onion skin it slides back at one speed, without a jump. In a walk, the two contact
  frames have opposite legs in front. A front view goes wrong most often: check there that the
  arms swing against the legs and that the body bobs.
- **Silhouette readable at 1x.** In the 1x silhouettes alone, without zooming the sheet, you can
  name the action and tell the frames apart. Limbs merged into the body in the key poses do not
  hold.
- **Timing per frame.** Every frame lasts the same (the script prints it in ms), so speed is the
  spacing: close poses are slow, far poses fast. An action has an anticipation and a recovery,
  and eases in and out. Two identical neighbours that are not a wanted hold, or one jump much
  larger than the others, do not hold.
- **Same head, same outline.** In the enlarged frames, the head keeps its width unless it turns,
  and the outline its colour and thickness: one that comes and goes flickers in play. Reducing a
  larger image often causes that. Where the process may redraw frames (`code-drawn`, `rig`), draw
  one outline by script on every frame after the reduction, not a new image; `agy-sprite` edits a
  front or back walk only, with its `steady.py`, so for its other animations the item does not
  hold. Also compare the idle image with the walk in the same view, at game size: the same head width, not only the same height, or the character
  shrinks when it starts to walk.
- **Loop seam.** For a looping animation, compare the last column with the first: the step from
  the last frame to frame 0 is as large as the others, with no repeated pose and no jump. For a
  one-shot animation, say that it does not apply.

## Playing a walk in the game

For a walk, also give these rules in your report, with the numbers, to whoever codes the movement:

- The frame follows the distance covered, never a clock, or the feet slide. Ground per frame =
  2 x the distance between the two feet in a contact frame / the number of frames of the cycle, in
  pixels at game size. Never measure it by eye: run `ground.py` on the side view's data file
  (`python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/ground.py" <name>.json`, add
  `--row direction=<side>` for a sheet of variants; `python` on Windows). It prints the number and
  writes it under `groundPerFrame` in the `.json`, which every direction uses. Run it again after
  any redraw or retouch of a walk row (`check_asset.py` warns when the key is stale). When it says it
  cannot tell two feet apart in frame 1 (the contact), pick a side view, never a front or back one. Hand the key over: the
  game reads `groundPerFrame`, and your report only names it.
- The walking speed comes from the stride: ground per frame x frames per second (about 10 to 12
  looks natural for a 4-frame walk). `frameMs` is only the speed of the previews.
- Start on a contact frame. Show the idle sprite as soon as the character stops moving, blocked
  by a wall included.
- Judge the walk in play when the game runs: sliding feet do not show on a sheet.
