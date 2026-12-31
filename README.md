# office-3d

A 3D model of an office, made in Blender from Python code.

- [The flat as found](docs/as-found.md): rooms, sizes, decisions, and where the plan and the photos disagree. Read this first.
- [What we bought](docs/what-we-bought.md): everything that goes into the office, with sizes and where each size comes from, and the checks that it fits.
- [The tape measure against the drawing](docs/measured-against-drawing.md): the measured sizes, every difference from the first plan, and our own floor plan.

All sizes of the flat are in `office/sizes.py`. The floor plan is drawn from it with `python3 -m office.floor_plan`.

## The model

| File | What it makes |
|---|---|
| `office/sizes.py` | all sizes, the doors, and the places of fixtures and lamps |
| `office/flat.py` | walls, doors, windows, floors, bathrooms, radiators, air conditioners, ceilings, lamps |
| `office/outside.py` | street, green strip, boulevard, lawns, office blocks, courtyard, the other wing |
| `office/looks.py` | all materials and the sky, from formulas |
| `office/show.py` | the build in steps, and the walk |

- In the open Blender window: `office/send.sh flat_build` (about 38 seconds), then `office/send.sh flat_walk` (about 25 seconds).
- Small pictures without a window: `Blender -b --factory-startup -P office/preview.py -- FOLDER above terrace walk:9.5`
- Checks: `python3 -m unittest`, and `Blender -b --factory-startup -P tests/check_model.py`, which measures the finished model with rays and compares it with the tape.

### Not measured, chosen for the model

- Room doors 210 high. Radiators: only the 55 is measured. Air conditioners 218 to 246 high.
- Terrace edge: wall 45, railing 110. Our floor is 6 m above the street.
- Lamps: the six in the offices and the meeting room are on the measured plan. The ones in the hallway, wet rooms and on the terrace are ours.
- Kitchen tiles: 80 deep along the kitchen wall, as on the measured plan. The niche is tiled too, as in the photo; the plan does not show that.
- Cabinets, basins and mirrors in the WC and the bathrooms: places from the first plan, look is ours.
