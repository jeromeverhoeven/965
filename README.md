# 965 Pilgrim

Everything about the house at 965 Pilgrim: how it is now, and every project that changes it.

## Projects

| Project | What it is | Status |
|---|---|---|
| [Basement finish](./projects/basement-finish/README.md) | Finish and improve the basement | Designing: existing conditions measured and frozen as the baseline |
| [Expansion](./projects/expansion/README.md) | Add a 5th bedroom and an office: new garage vs. addition | On hold |

Status steps: **Idea → Designing → Permitted → Building → Done**

## The house as it is now

| What | Where |
|---|---|
| Upper and lower floor plans | [house/floor-plans](./house/floor-plans/) |
| Basement plan: existing conditions (the baseline for design) | [house/basement](./house/basement/README.md) |

![Basement](./house/basement/basement.png)

## How this repo is organized

```
house/        the house as it is today (shared by every project)
projects/     one folder per project, all laid out the same way
reference/    codes, zoning, manuals, warranties
templates/    a blank project folder to copy when starting a new one
archive/      old files that aren't about the house
```

**Starting a new project:** copy `templates/project/` to `projects/<project-name>/`, fill in its README, and add a row to the table above.

**Finishing a project:** update the drawings in `house/` so they show the house as it is now, and set the project's status to Done.

**File formats:** notes in Markdown (`.md`), lists and money in CSV (`.csv`, which opens in Excel or Google Sheets), measurements in TOML (`.toml`). They're all plain text, so git shows exactly what changed.

## Reference

- [Sun Prairie ETZ Chapter 6: Bulk Regulations](./reference/ETZ%20Chapter%206%20Bulk%20Regulations%20%28PDF%29_201411181342505009.pdf) (setbacks and lot rules)
