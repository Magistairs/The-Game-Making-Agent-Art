# Kit: style

An invented project: a calm top-down game about a sailor on a coast. It is the style document
of this example only, not a default: every project writes its own.

- **View:** three-quarter, seen from slightly above: characters face the viewer, buildings show
  their front wall straight on and a roof seen from above, never a side wall, and everything stands on
  the ground and drops a shadow on it.
- **Pixel art:** yes. "Modern, not 8-bit: soft volumes, many shades, a face I can read."
- **Unit:** 32 pixels. A ground tile is one unit, the sailor is about 1.75 units high, the
  buildings about 4.8: the same number of pixels per unit everywhere, which `kit_check.py`
  measures.
- **Sailor:** 48x64, about 36 x 57 pixels: woven straw hat with a blue band, face with cheeks and a
  smile, coral jacket open over a cream shirt, leather satchel and strap, rolled-up blue jeans,
  brown boots. He walks down, left, right and up, 4 frames each.
- **Shopkeeper:** a fishmonger of about sixty, as high as the sailor: grey bun, mustard headscarf,
  green sweater, cream apron, navy skirt, red boots. She walks down only, 4 frames.
- **Buildings:** a cottage (terracotta tiles, blue door, stone chimney, flower box) and a fishing
  shop (teal shingles, striped awning, fish sign, net), both 208x160 and about 178 pixels wide.
  Cream plaster, wooden posts and stone base, so that they read as one village. The roof is kept low,
  about as high as the wall, to hide less of the ground behind; the door is nearly as high as a character.
- **Pixel size:** the same for every asset. Nothing is ever scaled: an image at another size is
  drawn again. Outlines and highlights are one pixel thick, never blocks of 2x2 equal pixels.
- **Ground:** grass and sand, 32x32 each, seamless, with the 16 transition tiles between them
  (`shore-transitions.png`, grass over sand).
- **Shades:** five per material, the dark ones cooler or redder, the light ones warmer. The sand has
  two more between its dark ones, `sand-dent` and `sand-slope`, for soft ripples.
- **Light:** from the upper left. The sailor walking left is a mirrored image, so his light comes
  from the other side and his satchel changes hips.
- **Outline:** one dark pixel round every character and building, plum or a dark shade of the
  material it borders, never pure black. It has no single colour, so the contract sets none.
- **Dithering:** none on the ground; a light weave on the straw hat.
- **Ground:** short tufts of grass and low ripples of sand, each drawn as clearly as a roof tile, lit
  from the upper left. Deep and quiet: it must never pull the eye from what stands on it, so the sand
  leaves out its darkest and lightest shades, and the squares must not show.

Palette: [palette.json](palette.json). The `sailor-<n>`, `keeper-<n>` and `building-<n>` colours, from
dark to light (the last building colours are the bright ones, such as the flowers and the awning),
were measured on the agy images: they are the main colours of each drawing. `ink` is the dark plum of the outlines. The grass and sand shades were
chosen by hand. The grass is dark: `check_asset.py` asks for a colour difference (delta E) of at
least 20 between the edge of an asset and the ground colour of the contract (`grass-3`).

The contract is [contract.json](contract.json): one kind for the characters, one for the
buildings and one ground tile kind. [README.md](README.md) gives the commands.
