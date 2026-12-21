# Retrospective: M4, a kit made with the plugin is played in a real game, and can be recoloured (#383)

## What worked

- Unattended runs since the last improver pass were clean: 16 runs on Claude (implementer,
  security, designer, gardener, playtester, reviews), 0 failures or blocks, 0 cross-review
  rejections, no quota stop, no wait and no idle lane.
- The undecided-field work was split into two linked tickets that each landed in one PR:
  `null` fields in the contract (#381, PR #393), then `setup` asking first only what the
  first asset needs (#382, PR #421).
- The Sunquest finishing steps came into the plugin one ticket each: `objects.py` (#397),
  `breathe.py` (#398) and `steady.py` (#399), PRs #413, #414 and #415.
- The three unit-test exit criteria have their tests merged: #381 (PR #393), #362 (PR #392)
  and #347 (PR #426).

## What slowed the agents

- Repeated implementer runs: in week 2026-W51, 25 tickets needed 3 or more implementer runs,
  $32.16 spent after the second run (median ticket $0.77; #130 took 11 runs, #160 7, #395 6
  with 3 final reviews). Most are M3 tickets closed that week, and the inputs do not say why
  each run started, so no cause could be fixed here (kit proposal filed by this pass).
- Base conflicts again: PR #416 (#402) was sent back by the human to merge `develop` and
  resolve a conflict, the same cause as in M2 (parallel tickets on shared docs and skills).
- Refused calls in 6 of 16 runs: implementers starting `python3` directly, which
  `docs/design/stack.md` already forbids, and `git grep` patterns holding `|` or `\|` (5 in
  the 2 security sweeps; kit #1610, #1715, #1969 cover them).

## Open for the human

- The two human exit criteria: one Sunquest screen loading a character, a building and a
  ground tile made with the plugin, with `kit_check.py` output quoted in #383, and the
  owner's verdict on scale, contrast and the walk.
- `examples/sunquest/` is still an exception to pillar 2 (`docs/design/product.md`): the
  images were not made again with `objects.py`, `breathe.py` and `steady.py`.
