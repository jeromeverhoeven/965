# Option B: Bedroom 5 + bathroom + closets

**Status:** Rev 2, for discussion. A concept, not for construction.

![Option B](./basement.png)

Built on the existing-conditions baseline (git tag `basement-existing-2026-12-06`). Green is new; everything else is the basement as it is.

## The idea

Keep the **west half** as unfinished utility space: the furnace, water heater, and the low ducts (74½") are all there. Finish the **east half**, which has full ceiling height (86" to the joists), with a new wall along the beam that hides both posts.

| Room | Size (about) | Notes |
|---|---|---|
| **Bedroom 5** | 10'-2" × 7'-10", plus the bump-out | **New egress window** in the bump-out's north wall (36" wide, with a window well outside). The west part of the bump-out is a reach-in closet with bifold doors. |
| **Bathroom** | 6'-10" × 5' | Next to sewer pipe 2 and the floor drain. Toilet on the east wall by the stack, 60 × 30 tub/shower, small vanity. |
| **Walk-in closet** | 7'-8" × 6'-6" | Hanging rods and shelves on two walls. Off the hall. |
| **Storage / mechanical** | 10' × 4'-5" | Holds the electrical panel (with its 30" × 36" clear space), the water softener and the existing south window. Its door opens to the unfinished side, so the panel and softener can be reached without going through a finished room. |
| **Hall** | 3' wide | Entered through an opening in the beam wall. Doors to the bedroom, bathroom and walk-in closet. |
| **West half** | — | Unfinished: utility, storage, laundry. |

### Changes from rev 1
- The egress window moved from the east wall to the **bump-out's north wall**. The east wall is against the garage, and the rest of the north wall is under the porch.
- **No office.** That space is now a walk-in closet and a storage/mechanical room.
- The bump-out is now a closet plus the bedroom's window wall, instead of a closet plus a desk nook.

## How it meets the house requirements

From [the expansion requirements](../../../expansion/requirements.md):

- **Bedroom (Must):** adds a 5th bedroom, provided the egress window goes in.
- **Bathrooms (Must, keep 3):** adds a bathroom, giving room to spare.
- **Closets:** not in the requirements list, but this option adds a walk-in closet, a bedroom closet and a storage room.
- **Office with a window (Must):** *not covered* by this option. It stays an open requirement for the rest of the house.

## Cost

About the same as rev 1: roughly **$18,000–36,000** doing the finishing work yourself, or **$32,000–63,000** fully hired out. These are rough typical ranges, not quotes. Closets cost a little less to finish than an office (no extra lights or outlets, simple shelving). The egress window and the bathroom plumbing together are about $7,000–14,000 of that whatever happens. See [budget.csv](../../budget.csv).

**To stay near $20,000:** do the bedroom, egress window and closets now. For the bathroom, rough in only the drains under the slab, and finish it later.

## Open questions

1. **What's outside the bump-out's north wall?** The window well goes there, under the kitchen and toward the front window. Check for the porch, steps, gas or electric meters, and buried utilities before choosing the exact spot.
2. **Path from the stairs.** You walk in under duct 1 (74½"), which is too low for a finished hallway. Either leave that part unfinished, raise or reshape that section of duct, or ask the city.
3. **Bathroom layout.** The toilet sits next to sewer pipe 2. A plumber needs to confirm the stack can take the toilet and shower drains, and whether the floor drain can stay.
4. **Laundry.** Where are the washer and dryer now? The west half has room for them.
5. **Storage room access.** Is a door from the unfinished side handy enough for salt refills and the panel?
6. **Room sizes.** Sizes are to the wall centerlines. Measure the finished size once the walls are placed.

## Files

| File | What it is |
|---|---|
| [basement.toml](./basement.toml) | A copy of the baseline measurements, plus a `[proposed]` section for the new walls, doors and fixtures. **Edit this one.** |
| [basement_draw.py](./basement_draw.py) | Draws the proposal. Run `python3 projects/basement-finish/design/option-b/basement_draw.py` from the top of the repo. |
| [basement.svg](./basement.svg) / [basement.png](./basement.png) | The drawing |
