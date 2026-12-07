# Option B: Bedroom 5 + bathroom + office

**Status:** First sketch, for discussion. A concept, not for construction.

![Option B](./basement.png)

Built on the existing-conditions baseline (git tag `basement-existing-2026-12-06`). Green is new; everything else is the basement as it is.

## The idea

Keep the **west half** as unfinished utility space: the furnace, water heater, and the low ducts (74½") are all there. Finish the **east half**, which has full ceiling height (86" to the joists), with a new wall along the beam that hides both posts.

| Room | Size (about) | Notes |
|---|---|---|
| **Bedroom 5** | 10'-2" × 7'-10", plus the bump-out | **New egress window** in the east wall with a window well outside. The bump-out is split into a closet (east) and a nook or desk spot (west). |
| **Bathroom** | 6'-10" × 5' | Next to sewer pipe 2 and the floor drain. Toilet on the east wall by the stack, 60 × 30 tub/shower, small vanity. |
| **Office / flex** | 10'-2" × 11' | Uses the existing south window. The electrical panel stays reachable with its 30" × 36" clear space. The water softener gets its own closet. |
| **Hall** | 3' wide | Entered through an opening in the beam wall. Doors to all three rooms. |
| **West half** | — | Unfinished: utility, storage, laundry. |

## How it meets the house requirements

From [the expansion requirements](../../../expansion/requirements.md):

- **Bedroom (Must):** adds a 5th bedroom, provided the egress window goes in.
- **Office with a window (Must):** the office uses the existing south window.
- **Bathrooms:** adds a bathroom.

## Cost

Roughly **$18,000–36,000** doing the finishing work yourself, or **$32,000–63,000** fully hired out. These are rough typical ranges, not quotes. The egress window and the bathroom plumbing together are about $7,000–14,000 of that whatever happens. See [budget.csv](../../budget.csv).

**To stay near $20,000:** do the bedroom, egress window, and office now. For the bathroom, rough in only the drains under the slab, and finish it later.

## Open questions

1. **Path from the stairs.** You walk in under duct 1 (74½"), which is too low for a finished hallway. Either leave that part unfinished, raise or reshape that section of duct, or ask the city.
2. **Egress window position.** It's drawn at the north end of the east wall, under the bedroom. Check what's outside (the yard, the driveway, utilities) before choosing the spot.
3. **Bathroom layout.** The toilet sits next to sewer pipe 2. A plumber needs to confirm the stack can take the toilet and shower drains, and whether the floor drain can stay.
4. **Laundry.** Where are the washer and dryer now? The west half has room for them.
5. **Softener closet.** Is the closet big enough for salt refills and service?
6. **Bedroom size.** Sizes are to the wall centerlines. Measure the finished size once the walls are placed.

## Files

| File | What it is |
|---|---|
| [basement.toml](./basement.toml) | A copy of the baseline measurements, plus a `[proposed]` section for the new walls, doors and fixtures. **Edit this one.** |
| [basement_draw.py](./basement_draw.py) | Draws the proposal. Run `python3 projects/basement-finish/design/option-b/basement_draw.py` from the top of the repo. |
| [basement.svg](./basement.svg) / [basement.png](./basement.png) | The drawing |
