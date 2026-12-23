# Army

Six vehicles, three aircraft and nine buildings in one look, all drawn by the
[code-drawn process](../../processes/code-drawn/SKILL.md): each one is described once as volumes,
and [`turntable.py`](../../processes/code-drawn/turntable.md) draws it at each angle. The same
camera (55 degrees), palette, light and outline make them fit together in a scene.

![The army on a field: a tank circles a defence turret, a helicopter hovers over its pad, a fighter and a bomber fly over the buildings](army-base.gif)

| The vehicles, turning | The vehicles, in 5 directions |
|---|---|
| <img src="army-roster.gif" alt="Six military vehicles turning with their turrets" width="384"> | <img src="army-roster.png" alt="A tank, a wheeled carrier, an anti-aircraft gun, a rocket launcher, a scout car and a transport truck, each in 5 directions" width="384"> |

Each subject is a script of this folder, and its sheet is in [`sheets/`](sheets/) with its data.
The tank comes from [`examples/tank/`](../tank/README.md): `tank.py` and `tank_turret.py` run the
models of its hull and turret, so change the tank there.
[`army.py`](army.py) is no subject: it holds the shapes and the flat shadow that several scripts share.
After a change, draw the examples again, from the root of the repository (`--check` writes
nothing and names the sheets that would change):

```
python processes/code-drawn/scripts/redraw.py examples
```

The sheets use [`sand.json`](sand.json). [`slate.json`](slate.json) holds the same names in other
colours, for a second army from the same scripts. For one sheet, from this folder:

```
python ../../processes/code-drawn/scripts/draw.py tank.py slate.json slate-tank.png
```

With the same Pillow version (13.0.0 here), the scripts give the same sheets on every run.

- The vehicles and aircraft have 16 directions, the buildings 4.
- What turns on its own (`tank_turret.py`, `helicopter_rotor.py`, `radar_dish.py`...) is a second
  sheet, drawn over the first at the same place. [How such a part is
  made](../../processes/code-drawn/turntable.md#a-part-that-moves-on-its-own).
- The shadow of an aircraft is a sheet of its own (`jet_shadow.py`...). For a machine `h` pixels
  above the ground, draw the machine `0.574 * h` pixels higher than its place on the ground, and
  its shadow `0.385 * h` to the right of that place and `0.239 * h` above it. Those factors come
  from the camera and the light of the scripts.
- The buildings are drawn smaller than the scale of the vehicles, as strategy games do.
- The three pictures above are previews of the sheets put together. The scripts that assembled
  them no longer exist, so a change of a sheet does not change them.
