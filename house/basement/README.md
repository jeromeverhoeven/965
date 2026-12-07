# Basement: existing conditions

> **This is the baseline.** It shows the basement exactly as it is, as measured in December 2026. Proposed changes never go here; they go in [projects/basement-finish/design](../../projects/basement-finish/design/README.md).
>
> Edit these files only to fix a measurement or add something that was already there. Once a project is built, update them to match what was built.
>
> The version every design starts from is saved in git as the tag **`basement-existing-2026-12-06`**.

![Basement plan](./basement.png)

| File | What it is |
|---|---|
| [basement.toml](./basement.toml) | The measurements, in inches. **Edit this one.** |
| [basement_draw.py](./basement_draw.py) | Draws the plan from the measurements |
| [basement.svg](./basement.svg) | The drawing (made by the script; don't edit by hand) |
| [basement.png](./basement.png) | An image of the drawing, for viewers that don't show SVG |

## Changing the drawing

1. Edit the numbers in `basement.toml`.
2. From the top of the repo, run `python3 house/basement/basement_draw.py` (Python 3.11 or newer).
3. To update the PNG, from the top of the repo run:
   `google-chrome --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=868,900 --screenshot=house/basement/basement.png house/basement/basement.svg`

## Summary

- Main room 254" × 295" (21'-2" × 24'-7"), plus a 116" × 50" bump-out under the kitchen (345" / 28'-9" total N-S)
- Stairs: 36" opening in the west wall, at the north end
- Ceiling: 86" (7'-2") from the floor to the bottom of the joists
- Main beam (4¾" wide, bottom 77" / 6'-5" above the floor) runs north to south down the middle, 6" west of the bump-out's west wall; it sits in a pocket in the north wall
- Two steel posts under the beam, both 3" across: post 1 centered 103½" from the south wall, post 2 centered 91" from the main north wall (about 100" apart)
- Furnace and water heater in the SW corner; electrical panel on the south wall
- Window on the south wall: 34" wide, 37½" from the east wall (about 5" east of the electrical panel), sill 70" above the floor
- Duct 1 (13½" wide, bottom 74½" above the floor) runs from the top of the furnace north to the north wall, 49" from the west wall
- Duct 2 (25" wide, bottom 74½" above the floor) runs north from the top of the furnace beside duct 1, 63½" from the west wall, and stops 74½" short of the north wall
- Water softener against the east wall: brine tank (18½" across) 101" from the south wall, and resin tank (8" across) just north of it, 121" from the south wall
- Sewer pipe 1 comes out of the west wall; sewer pipe 2 comes up through the floor near the east wall; floor drain between them

Not measured yet: the stair run (drawn as 80") and how far the panel sticks out (drawn as 4").
