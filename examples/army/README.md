# Army

Six vehicles, three aircraft and nine buildings in one look, all drawn by the
[code-drawn process](../../processes/code-drawn/SKILL.md): each one is described once as volumes,
and [`turntable.py`](../../processes/code-drawn/turntable.md) draws it at each angle. The same
camera (55 degrees), palette, light and outline make them fit together in a scene.

![The army on a field: a tank circles a defence turret, a helicopter hovers over its pad, a fighter and a bomber fly over the buildings](army-base.gif)

| The vehicles, turning | The vehicles, in 5 directions |
|---|---|
| <img src="army-roster.gif" alt="Six military vehicles turning with their turrets" width="384"> | <img src="army-roster.png" alt="A tank, a wheeled carrier, an anti-aircraft gun, a rocket launcher, a scout car and a transport truck, each in 5 directions" width="384"> |

These are previews only: the scripts and the sheets are not in this repository. For a complete
example with its script and commands, see the [truck](../truck/README.md).

- The vehicles and aircraft have 16 directions, the buildings 4.
- What turns on its own (a turret, a radar dish) is a second sheet, drawn over the first at the
  same place.
- The shadow of an aircraft is a sheet of its own, so that the scene can raise the machine above
  the ground.
- The buildings are drawn smaller than the scale of the vehicles, as strategy games do.
