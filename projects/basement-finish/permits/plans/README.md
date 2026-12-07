# Permit drawing set

Owner-prepared plans for the City of Sun Prairie (or Town, see below) building permit. Five 11x17 sheets:

| Sheet | Content |
|---|---|
| T1 | Cover: scope, project data, code basis, phasing, sheet index, items to confirm, key plan |
| A1 | Floor plan, 1/4" = 1'-0", dimensions, door / window / room schedules, general notes |
| E1 | Electrical, smoke / CO alarms, HVAC supply and return |
| P1 | Plumbing: under-slab drains, vent, fixtures, water softener |
| D1 | Details: foundation wall, partition, egress window + areaway, soffits, bathroom |

The plan geometry comes from `../../design/sketch/sketch.toml`, so a layout change there shows up in the prints too.
Project info (owner, phone, date) is in `permit_set.toml`.

## Redraw

```
python3 permit_set.py          # SVG sheets + permit-set.html
python3 permit_set.py --pdf    # also permit-set.pdf (needs Chrome)
```

Print `permit-set.pdf` on 11x17 (tabloid, landscape) at 100% so the 1/4" scale holds.

## Before you submit

- Fill in owner and phone / email in `permit_set.toml` and redraw (or write them on the title blocks).
- Confirm who issues the permit: City of Sun Prairie Building Inspection (608-825-1184) or, if the lot is in the Town / ETZ, the Town's inspector (General Engineering Co., 608-837-6688).
- Attach the egress window maker's spec sheet showing net clear opening (at least 20" W x 24" H) and the window well spec.
- Check every dimension in the field. These are not structural drawings.
