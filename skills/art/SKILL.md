---
name: art
description: Use when planning or reviewing art direction, animation, visual effects or an asset pipeline.
---

# Art

Read the project's decisions, current milestone, stack and relevant code first.
Open only the guides that apply. For a design question, offer alternatives with trade-offs.
For implementation or review, use the rules and verification sections. Follow the project's
chosen processes. Keep human steps with the owner. In unattended runs stay within the ticket
and existing permissions, and report any missing decision or required process.

| Discipline | Question | Guide |
|---|---|---|
| Art | style, references, palette, shapes, readability, the coherence contract | [art-direction.md](art-direction.md) |
| Art | sprite frames, skeletal animation, tweens, animation states and timing | [animation.md](animation.md) |
| Art | particles, flashes, trails, shaders used as effects | [vfx.md](vfx.md) |
| Art | producing, generating, buying, importing, naming and licensing assets | [asset-pipeline.md](asset-pipeline.md) |

This is where agents are weakest: they cannot see without a capture and cannot
  draw freehand. Always say what agents can produce with the stack and what needs a human,
  bought assets or a generation step.

## Establish the visual direction

Ask for references and record what the team wants to learn from each one. A reference
does not grant rights to reuse an asset. Describe the camera, scale, palette, contrast,
outline, lighting and animation needs in the design doc. Identify where a human
must provide assets or judge the result.

Agree on asset directories, filenames, size budgets and which outputs are generated
once or at run time. Record how to reproduce a representative in-game capture.
