# Tank

A tank whose turret turns on its own, drawn by the
[code-drawn process](../../processes/code-drawn/SKILL.md) as two sheets: [the hull](hull.py) in
16 directions, and [the turret](turret.py) in 16 directions and 4 frames of a shot. The game
draws a row of the turret sheet over a row of the hull sheet, at the same place: 32 rows give
the 256 pairs of directions. [How a part that moves on its own is
made](../../processes/code-drawn/turntable.md#a-part-that-moves-on-its-own).

| The two sheets drawn one over the other | A shot, the turret alone |
|---|---|
| ![The turret turns on a still hull, then the hull turns under a turret that keeps its aim](tank.gif) | ![The barrel of the turret slides back and returns, in 4 frames](turret-shot.gif) |

The game uses [the hull sheet](hull.png) with [its data](hull.json), and
[the turret sheet](turret.png) with [its own](turret.json): one 128x128 row per direction, the
turret's pivot at the same pixel (64, 76) in every image of both. [tank.py](tank.py) is the
review of the two together, not a game asset: it draws [the rows](tank.png) of the GIF above.
The pictures are previews at 2x. With the same Pillow version (13.0.0 here), the scripts give
the same sheets on every run.

Draw the sheets, their data and the previews again, from this folder:

```
python ../../processes/code-drawn/scripts/draw.py hull.py palette.json hull.png
python ../../processes/code-drawn/scripts/draw.py turret.py palette.json turret.png --preview turret-shot.gif --only direction=22.5 --scale 2 --ground "#8a9a5b"
python ../../processes/code-drawn/scripts/draw.py tank.py palette.json tank.png --preview tank.gif --scale 2 --ground "#8a9a5b"
```

In the game, for a hull heading `h` degrees and a turret aiming `t` degrees on the screen (0 is
east, clockwise), with 16 rows per sheet:

```
row = round(angle / 22.5) % 16
draw hull.png,   row of h, at the tank's place
draw turret.png, row of t, the frame of the shot, at the same place
```
