# Truck

A truck and its load in 16 directions seen from above, and in 8 directions in isometric view,
drawn by the [code-drawn process](../../processes/code-drawn/SKILL.md) from one description. The
truck is described once as volumes with marks on their faces ([script](truck.py),
[palette](palette.json)); [`turntable.py`](../../processes/code-drawn/turntable.md) draws it at
each angle, with the same light. [The isometric script](truck-isometric.py) changes the camera
and draws nothing again.

![The truck turning through its 16 directions](truck.gif)

| Seen from above, 16 directions | Isometric, 8 directions |
|---|---|
| <img src="truck-preview.png" alt="The truck seen from above in 16 directions, with crates, a barrel and a sack on its bed" width="420"> | <img src="truck-isometric-preview.png" alt="The same truck in isometric view in 8 directions" width="420"> |

The game uses [the sheet](truck.png), one 128x128 row per direction, and [its data](truck.json);
the [isometric sheet](truck-isometric.png) has [its own](truck-isometric.json). The pictures above
are previews at 2x. With the same Pillow version (13.0.0 here), the scripts give the same sheets
on every run.

Draw the sheets, their data and the previews again, from this folder:

```
python ../../processes/code-drawn/scripts/draw.py truck.py palette.json truck.png --preview truck.gif --scale 2 --ground "#8a9a5b"
python ../../processes/code-drawn/scripts/draw.py truck.py palette.json truck.png --preview truck-preview.png --scale 2 --columns 4 --ground "#8a9a5b"
python ../../processes/code-drawn/scripts/draw.py truck-isometric.py palette.json truck-isometric.png --preview truck-isometric-preview.png --scale 2 --columns 4 --ground "#8a9a5b"
```

What this way of drawing suits: things with hard edges that turn (vehicles, boats, turrets,
crates, buildings). It does not suit characters or animals, and it is not pixel art: the edges
are smoothed and the tones are computed from the light.
