# Layout sketch

A quick floor plan for trying out layout changes fast. It's simpler than the full option drawings: rooms are boxes, sizes and square feet are worked out automatically, and the existing equipment comes straight from the frozen baseline ([house/basement/basement.toml](../../../../house/basement/basement.toml)).

![Sketch](./sketch.png)

## Change it

1. Edit [sketch.toml](./sketch.toml): move a room's `rect`, add a door, shift the egress window. The comments at the top explain the coordinates.
2. Redraw from the top of the repo:

   ```
   python3 projects/basement-finish/design/sketch/sketch.py --png
   ```

   Leave out `--png` to write only the SVG (the PNG needs Chrome).

To try a variant without losing the current one, copy `sketch.toml` to a new name (say `try-2.toml`) and run `sketch.py try-2.toml --png`.

When a layout settles, turn it into a full option drawing under `design/option-x/`.

## Files

| File | What it is |
|---|---|
| [sketch.toml](./sketch.toml) | The layout: rooms, doors, windows, fixtures. **Edit this one.** |
| [sketch.py](./sketch.py) | Draws it |
| [sketch.svg](./sketch.svg) / [sketch.png](./sketch.png) | The drawing |
