## Redo an asset in the same style

1. Open the committed `<name>.prompt.md`.
2. Change only what must change, usually `Subject`. If the style document or the palette
   changed, copy the new rules and colours in.
3. Never give the current sprite as a reference: step 4 replaces it. Before the first run
   of this redo, copy it (its `.agy` image when it has one) once to
   `<asset folder>/<name>.previous.png` (or `.previous.jpg`, matching its extension; replace
   any older copy) and put that path under `Reference images`, or give another accepted
   sprite there.
4. [Run agy](SKILL.md#4-run-agy-headless). If the new extension differs, delete the old image
   only after [conversion and checks](SKILL.md#5-convert-check-and-commit) succeed.
   Commit with every reference image the prompt names.

For a new sprite of the same set, start from the prompt of an accepted one and give that
sprite as a reference: a new run gives the same style, not the same pixels.
