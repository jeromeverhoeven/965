#!/usr/bin/env python3
"""Build the permit drawing set for the basement finish (11x17 sheets).

    python3 projects/basement-finish/permits/plans/permit_set.py          # SVG sheets + permit-set.html
    python3 projects/basement-finish/permits/plans/permit_set.py --pdf    # also permit-set.pdf (needs Chrome)

The layout comes from the quick sketch (design/sketch/sketch.toml) and the
existing conditions from the frozen baseline (house/basement/basement.toml),
so a change to the sketch flows into these sheets. Project details (owner,
address, dates) live in permit_set.toml next to this script.
"""
import copy
import shutil
import subprocess
import sys
import tomllib
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKETCH_DIR = HERE.parent.parent / "design" / "sketch"
sys.path.insert(0, str(SKETCH_DIR))
import sketch as sk  # noqa: E402

W_PX, H_PX = 1632, 1056          # 17 x 11 in. at 96 px/in.
PLAN_S = 2.0                     # 1/4" = 1'-0" at 96 px/in. (2 px per real inch)
PLAN_OX, PLAN_OY = 170, 150      # where the plan's (0, 0) lands on the sheet
GREEN = sk.GREEN
RED = "#c62828"
BLUE = "#1565c0"
ORANGE = "#e65100"


def ftin(v):
    return sk.ftin(v)


class Sheet:
    """One 11x17 sheet: a list of SVG elements plus helpers in sheet pixels."""

    def __init__(self, number, title, proj):
        self.number, self.title, self.proj = number, title, proj
        self.out = []

    def add(self, s):
        self.out.append(s)

    def text(self, x, y, s, size=11, color="#222", weight="normal", anchor="start", rotate=None, halo=False, italic=False):
        rot = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate else ""
        h = ' stroke="#fff" stroke-width="3" paint-order="stroke"' if halo else ""
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                 f'text-anchor="{anchor}"{rot}{h}{st}>{escape(s)}</text>')

    def para(self, x, y, lines, size=10.5, lh=None, color="#222", width_chars=None, bullet=None):
        """Write lines (wrapping long ones). Returns the y after the last line."""
        lh = lh or size * 1.35
        for line in lines:
            bold = line.startswith("**")
            line = line.strip("*") if bold else line
            chunks = wrap(line, width_chars) if width_chars else [line]
            for i, c in enumerate(chunks):
                pre = (bullet + " " if bullet and i == 0 else ("   " if bullet else ""))
                self.text(x, y, pre + c, size, color, "bold" if bold else "normal")
                y += lh
        return y

    def heading(self, x, y, s, size=13):
        self.text(x, y, s, size, "#111", "bold")
        self.add(f'<line x1="{x}" y1="{y + 5}" x2="{x + 380}" y2="{y + 5}" stroke="#111" stroke-width="1"/>')
        return y + size + 10

    def frame_and_title_block(self, total):
        p = self.proj
        self.add(f'<rect x="18" y="18" width="{W_PX - 36}" height="{H_PX - 36}" fill="none" stroke="#111" stroke-width="2"/>')
        # title block, bottom right
        x, y, w, h = W_PX - 18 - 430, H_PX - 18 - 190, 430, 190
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#111" stroke-width="1.5"/>')
        self.text(x + 12, y + 24, p["project"], 15, "#111", "bold")
        self.text(x + 12, y + 44, p["address"], 12)
        self.add(f'<line x1="{x}" y1="{y + 56}" x2="{x + w}" y2="{y + 56}" stroke="#111"/>')
        rows = [("Owner", p.get("owner", "")), ("Phone / email", p.get("contact", "")),
                ("Prepared by", p.get("prepared_by", "")), ("Date", p["date"])]
        yy = y + 74
        for k, v in rows:
            self.text(x + 12, yy, k, 9.5, "#555")
            if v:
                self.text(x + 110, yy, v, 11)
            else:
                self.add(f'<line x1="{x + 110}" y1="{yy + 2}" x2="{x + 300}" y2="{yy + 2}" stroke="#999"/>')
            yy += 18
        self.add(f'<line x1="{x + 310}" y1="{y + 56}" x2="{x + 310}" y2="{y + h}" stroke="#111"/>')
        self.text(x + 370, y + 88, "SHEET", 9.5, "#555", anchor="middle")
        self.text(x + 370, y + 128, self.number, 34, "#111", "bold", anchor="middle")
        self.text(x + 370, y + 150, f"{self.idx} of {total}", 10, "#555", anchor="middle")
        self.add(f'<line x1="{x}" y1="{y + 158}" x2="{x + 310}" y2="{y + 158}" stroke="#111"/>')
        self.text(x + 12, y + 179, self.title, 13, "#111", "bold")
        self.text(x + 12, y + h + 13, p.get("disclaimer", ""), 8.5, "#666")

    def svg(self, total):
        self.frame_and_title_block(total)
        body = "\n".join(self.out)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="17in" height="11in" viewBox="0 0 {W_PX} {H_PX}" '
                f'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#fff"/>\n{body}\n</svg>\n')


def wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines or [""]


# ---------------------------------------------------------------------------
# Plan drawing (reuses the sketch renderer at 1/4" scale, no grid)
# ---------------------------------------------------------------------------
def plan_elements(base, lay, ox=PLAN_OX, oy=PLAN_OY, s=PLAN_S, rooms=True, items=True, labels=True, room_fill=True):
    sk.S, sk.ML, sk.MT = s, ox, oy
    lay = copy.deepcopy(lay)
    if not items:
        lay["items"] = [it for it in lay.get("items", []) if it.get("keep_on_all")]
    if not rooms:
        lay["rooms"], lay["doors"] = [], []
    if not room_fill:
        for r in lay.get("rooms", []):
            r["color"] = "#ffffff"
    if not labels:
        lay["labels"] = []
    p = sk.Sketch(base, lay)
    p.existing()
    p.layout()
    p.beam()
    p.shell()
    p.equipment()
    p.items()
    p.openings()
    p.labels()
    # drop the 1-ft grid: permit plans carry dimensions instead
    # also drop small notes that collide with the dimension strings
    drop = ('stroke="#eef0f2"', 'window · sill', '>garage side<')
    return [e for e in p.out if not any(d in e for d in drop)]


class PlanSheet(Sheet):
    def X(self, x): return PLAN_OX + x * PLAN_S
    def Y(self, y): return PLAN_OY + y * PLAN_S

    def dim_h(self, x1, x2, y, label=None, ext_from=None, color="#333"):
        """Horizontal dimension at plan y (inches). ext_from: plan y the extension lines start from."""
        X1, X2, Y = self.X(x1), self.X(x2), self.Y(y)
        if ext_from is not None:
            for X in (X1, X2):
                Ye = self.Y(ext_from)
                self.add(f'<line x1="{X:.1f}" y1="{Ye + (3 if Y > Ye else -3):.1f}" x2="{X:.1f}" y2="{Y + (5 if Y > Ye else -5):.1f}" stroke="{color}" stroke-width="0.6"/>')
        self.add(f'<line x1="{X1:.1f}" y1="{Y:.1f}" x2="{X2:.1f}" y2="{Y:.1f}" stroke="{color}" stroke-width="0.8"/>')
        for X in (X1, X2):
            self.add(f'<line x1="{X - 4:.1f}" y1="{Y + 4:.1f}" x2="{X + 4:.1f}" y2="{Y - 4:.1f}" stroke="{color}" stroke-width="1.2"/>')
        self.text((X1 + X2) / 2, Y - 4, label or ftin(abs(x2 - x1)), 10, color, anchor="middle", halo=True)

    def dim_v(self, y1, y2, x, label=None, ext_from=None, color="#333"):
        Y1, Y2, X = self.Y(y1), self.Y(y2), self.X(x)
        if ext_from is not None:
            for Y in (Y1, Y2):
                Xe = self.X(ext_from)
                self.add(f'<line x1="{Xe + (3 if X > Xe else -3):.1f}" y1="{Y:.1f}" x2="{X + (5 if X > Xe else -5):.1f}" y2="{Y:.1f}" stroke="{color}" stroke-width="0.6"/>')
        self.add(f'<line x1="{X:.1f}" y1="{Y1:.1f}" x2="{X:.1f}" y2="{Y2:.1f}" stroke="{color}" stroke-width="0.8"/>')
        for Y in (Y1, Y2):
            self.add(f'<line x1="{X - 4:.1f}" y1="{Y + 4:.1f}" x2="{X + 4:.1f}" y2="{Y - 4:.1f}" stroke="{color}" stroke-width="1.2"/>')
        mid = (Y1 + Y2) / 2
        self.text(X - 4, mid, label or ftin(abs(y2 - y1)), 10, color, anchor="middle", rotate=-90, halo=True)

    def tag(self, x, y, s, color="#111", r=9, shape="circle", size=9):
        X, Y = self.X(x), self.Y(y)
        if shape == "circle":
            self.add(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="{r}" fill="#fff" stroke="{color}" stroke-width="1.2"/>')
        elif shape == "hex":
            pts = " ".join(f"{X + r * c:.1f},{Y + r * s_:.1f}" for c, s_ in
                           ((1, 0), (.5, .87), (-.5, .87), (-1, 0), (-.5, -.87), (.5, -.87)))
            self.add(f'<polygon points="{pts}" fill="#fff" stroke="{color}" stroke-width="1.2"/>')
        else:
            self.add(f'<rect x="{X - r:.1f}" y="{Y - r:.1f}" width="{2 * r}" height="{2 * r}" fill="#fff" stroke="{color}" stroke-width="1.2"/>')
        self.text(X, Y + size * 0.36, s, size, color, "bold", anchor="middle")

    def leader(self, x1, y1, x2, y2, s, color="#333", size=9.5, anchor="start"):
        X1, Y1, X2, Y2 = self.X(x1), self.Y(y1), self.X(x2), self.Y(y2)
        self.add(f'<line x1="{X1:.1f}" y1="{Y1:.1f}" x2="{X2:.1f}" y2="{Y2:.1f}" stroke="{color}" stroke-width="0.7"/>')
        self.add(f'<circle cx="{X1:.1f}" cy="{Y1:.1f}" r="1.8" fill="{color}"/>')
        self.text(X2 + (3 if anchor == "start" else -3), Y2 + 3.5, s, size, color, anchor=anchor, halo=True)

    def north_and_scale(self):
        x, y = self.X(254) + 40, self.Y(-30)
        self.add(f'<path d="M{x:.1f},{y - 22:.1f} l-8,20 h16 z" fill="#111"/>')
        self.text(x, y + 12, "N", 12, "#111", "bold", anchor="middle")
        sy = self.Y(345) + 104
        sx = self.X(0)
        self.add(f'<line x1="{sx}" y1="{sy}" x2="{sx + 48 * PLAN_S * 2}" y2="{sy}" stroke="#111" stroke-width="2"/>')
        for i in range(0, 9):
            X = sx + i * 12 * PLAN_S
            self.add(f'<line x1="{X}" y1="{sy - (5 if i % 4 == 0 else 3)}" x2="{X}" y2="{sy + (5 if i % 4 == 0 else 3)}" stroke="#111"/>')
        self.text(sx, sy + 18, "0", 9, "#111", anchor="middle")
        self.text(sx + 48 * PLAN_S, sy + 18, "4'", 9, "#111", anchor="middle")
        self.text(sx + 96 * PLAN_S, sy + 18, "8'", 9, "#111", anchor="middle")
        self.text(sx + 96 * PLAN_S + 16, sy + 4, 'SCALE: 1/4" = 1\'-0" (on 11x17 paper)', 10, "#111", "bold")

    def plan_title(self, s, sub=None):
        x, y = self.X(0), self.Y(345) + 82
        self.text(x, y, s, 15, "#111", "bold")
        if sub:
            self.text(x, y + 0, "", 1)


# ---------------------------------------------------------------------------
# Content helpers
# ---------------------------------------------------------------------------
def rooms_by_name(lay):
    out = {}
    for r in lay.get("rooms", []):
        pts = [tuple(p) for p in r["poly"]] if "poly" in r else \
            [(r["rect"][0], r["rect"][1]), (r["rect"][2], r["rect"][1]), (r["rect"][2], r["rect"][3]), (r["rect"][0], r["rect"][3])]
        out[r["name"]] = sk.poly_area(pts) / 144
    return out


def bullet_block(sh, x, y, title, lines, width=74, size=10.5):
    y = sh.heading(x, y, title)
    for ln in lines:
        y = sh.para(x, y, [ln], size=size, width_chars=width, bullet="•")
    return y + 8


# ---------------------------------------------------------------------------
# Sheets
# ---------------------------------------------------------------------------
def sheet_cover(base, lay, proj):
    sh = Sheet("T1", "COVER · SCOPE · CODE NOTES", proj)
    sh.text(40, 70, proj["project"].upper(), 28, "#111", "bold")
    sh.text(40, 100, proj["address"], 16)
    sh.text(40, 124, "Alteration to an existing one-family dwelling: finish part of the basement", 13, "#333")

    areas = rooms_by_name(lay)
    fin = sum(v for k, v in areas.items() if not k.upper().startswith("STORAGE"))
    y = 170
    y = bullet_block(sh, 40, y, "SCOPE OF WORK", [
        "Finish the east half of the existing basement: new bedroom (bedroom 5) with a new egress window, "
        "a combined bathroom + walk-in closet, a linen closet, and a storage / mechanical room.",
        "New 2x4 interior partitions; insulate and frame the exterior foundation walls of the finished rooms.",
        "New bathroom: toilet, 36 x 60 shower (on the existing floor drain), vanity. Under-slab drains to the existing sewer stack.",
        "Laundry and utility sink in the unfinished area on the west wall; relocate the water softener next to the water main.",
        "New egress window and window well (areaway) in the north wall of the bump-out.",
        "Electrical, smoke / CO alarms, bath exhaust fan, and HVAC supply / return to the new rooms.",
        "No structural changes. The existing beam and steel posts stay; the beam and ducts are boxed in where they cross finished rooms.",
    ], width=78)
    y = bullet_block(sh, 40, y, "PROJECT DATA", [
        f"Newly finished area (bedroom, bath + closet, linen): about {fin:.0f} sq ft. "
        f"Storage / mechanical: about {areas.get('STORAGE / MECH.', 0):.0f} sq ft.",
        "Existing basement: about 21'-2\" x 28'-9\" plus a 9'-8\" x 4'-2\" bump-out. Bare concrete floor.",
        "Floor to bottom of floor joists: 86\" (7'-2\"). Bottom of main beam: 77\". Bottom of ducts: 74 1/2\".",
        "Occupancy: one-family dwelling, owner-occupied.",
    ], width=78)
    y = bullet_block(sh, 40, y, "CODE BASIS", [
        "Wisconsin Uniform Dwelling Code (UDC), SPS 320-325, current edition, as adopted by the local building authority.",
        "Electrical: Wisconsin Electrical Code (SPS 316). Plumbing: SPS 381-387.",
        "Basement bedroom exits: SPS 321.03(5); egress window and areaway: SPS 321.03(6).",
        "Smoke alarms: SPS 321.09. Carbon monoxide alarms: SPS 321.097.",
        "Energy (insulation): SPS 322.",
    ], width=78)

    x2 = 680
    y2 = bullet_block(sh, x2, 170, "PHASING (PERMIT COVERS THE WHOLE PROJECT)", [
        "Phase 1 (winter): under-slab plumbing, framing, rough-ins, insulation and drywall everywhere except the bump-out north wall.",
        "Phase 2 (spring): cut the north wall of the bump-out, install the egress window and areaway, then finish that wall.",
        "The bedroom will not be used for sleeping until the egress window passes inspection.",
        "Inspections requested in order: under-slab plumbing (before patching the slab) → rough framing / electrical / "
        "plumbing / HVAC → insulation → final.",
    ], width=60)
    y2 = bullet_block(sh, x2, y2, "SHEET INDEX", [
        "T1  Cover, scope, code notes",
        "A1  Floor plan (dimensioned), door and window schedule",
        "E1  Electrical, smoke / CO alarms, HVAC",
        "P1  Plumbing plan",
        "D1  Details: wall sections, egress window and areaway",
    ], width=60)
    y2 = bullet_block(sh, x2, y2, "TO CONFIRM WITH THE BUILDING INSPECTOR", [
        "Which office issues the permit: City of Sun Prairie or the Town of Sun Prairie (the lot uses the Sun Prairie ETZ zoning rules).",
        "That the beam (77\") and the ducts (74 1/2\") are acceptable where they cross finished rooms.",
        "Required basement-wall insulation value for this alteration (SPS 322).",
        "Homeowner electrical and plumbing work under this permit (owner-occupied).",
    ], width=60)

    # existing conditions key plan, small
    s = 1.0
    ox, oy = 1150, 210
    els = plan_elements(base, {"rooms": [], "doors": [], "items": [], "labels": [], "windows": []}, ox=ox, oy=oy, s=s)
    sh.out.extend(els)
    sh.text(ox, oy - 40, "EXISTING CONDITIONS (KEY PLAN)", 12, "#111", "bold")
    sh.text(ox, oy - 24, "Not to scale. Owner field measurements.", 9.5, "#555")
    return sh


def sheet_floor(base, lay, proj):
    sh = PlanSheet("A1", "FLOOR PLAN", proj)
    lay = copy.deepcopy(lay)
    for r in lay.get("rooms", []):
        if r["name"].upper().startswith("BEDROOM"):
            r["label_at"] = [135, 80]   # clear of the bed and the sewer-stack note
    sh.out.extend(plan_elements(base, lay))
    # overall dimensions
    sh.dim_h(0, 254, 345 + 26, ext_from=345)
    sh.dim_v(50, 345, -66, ext_from=0)
    sh.dim_h(138, 254, -56, ext_from=0)
    sh.dim_v(0, 50, 254 + 22, ext_from=254)
    # key wall locations, from the west wall (x) and the bump-out back wall (y)
    sh.dim_h(0, 91, 345 + 12, ext_from=345)
    sh.dim_h(91, 115, 345 + 12, ext_from=345)
    sh.dim_h(115, 254, 345 + 12, ext_from=345)
    sh.dim_v(146, 292, 254 + 12, ext_from=254)
    sh.dim_v(50, 146, 254 + 12, ext_from=254)
    sh.dim_v(292, 345, 254 + 12, ext_from=254)
    sh.dim_h(91, 224, 141, label=ftin(133))
    sh.dim_h(196, 232, -6, label="3'-0\" EW-1")
    # door and window tags
    for (x, y, t) in ((97, 116, "1"), (110, 152, "2"), (239, 246, "3"), (121, 321, "4")):
        sh.tag(x, y, t, shape="hex")
    sh.tag(214, -24, "EW-1", BLUE, r=14, shape="rect", size=8)
    # notes on the plan
    sh.leader(129.6, 300, 160, 333, "Existing beam + steel post (typ.)", "#5d4037")
    sh.leader(56, 110, 70, 60, "Ducts 74 1/2\" AFF – unfinished", "#455a64")
    sh.leader(243, 179, 236, 128, "Existing sewer stack", "#5d4037", anchor="end")
    sh.north_and_scale()
    sh.plan_title("FLOOR PLAN – BASEMENT")

    # right column
    x, y = 760, 60
    y = sh.heading(x, y, "LEGEND")
    sh.add(f'<rect x="{x}" y="{y - 9}" width="34" height="9" fill="#424242"/>')
    sh.text(x + 44, y, "Existing concrete foundation wall", 10.5)
    y += 18
    sh.add(f'<rect x="{x}" y="{y - 7}" width="34" height="5" fill="{GREEN}"/>')
    sh.text(x + 44, y, "New 2x4 wall, 1/2\" gypsum board both sides (see D1)", 10.5)
    y += 18
    sh.add(f'<rect x="{x}" y="{y - 9}" width="34" height="9" fill="#cfd8dc"/>')
    sh.text(x + 44, y, "Ducts overhead, 74 1/2\" above floor (stays unfinished)", 10.5)
    y += 18
    sh.add(f'<line x1="{x}" y1="{y - 4}" x2="{x + 34}" y2="{y - 4}" stroke="#8d6e63" stroke-width="5" stroke-dasharray="6 4" opacity=".6"/>')
    sh.text(x + 44, y, "Existing beam overhead, bottom at 77\"; boxed in where in finished rooms", 10.5)
    y += 18
    sh.text(x, y, "Dimensions are to the centerline of new walls and to the inside face of foundation walls.", 10, "#444")
    y += 30

    y = sh.heading(x, y, "DOOR SCHEDULE")
    rows = [("#", "Location", "Size", "Type"),
            ("1", "Bedroom, from laundry / unfinished", "2'-8\" x 6'-8\"", "Hinged, privacy lock"),
            ("2", "Bedroom → bath + closet", "2'-6\" opening", "Cased opening, no door"),
            ("3", "Linen closet", "2'-0\" x 6'-8\"", "Hinged"),
            ("4", "Storage / mechanical", "2'-8\" x 6'-8\"", "Hinged")]
    y = table(sh, x, y, rows, (24, 250, 110, 160))
    y += 16
    y = sh.heading(x, y, "WINDOW SCHEDULE")
    rows = [("Tag", "Location", "Size", "Notes"),
            ("EW-1", "Bedroom, bump-out north wall", "36\" wide (rough)", "Egress. See D1 for opening, sill and areaway"),
            ("—", "South wall (existing)", "34\" wide", "Existing, sill 70\"; not an egress window")]
    y = table(sh, x, y, rows, (40, 200, 110, 260))
    y += 16
    areas = rooms_by_name(lay)
    y = sh.heading(x, y, "ROOMS")
    rows = [("Room", "Use", "Area", "Ceiling")]
    use = {"BEDROOM 5": "Sleeping", "BATH + WALK-IN CLOSET": "Bathroom + closet", "Linen": "Closet / pipe access",
           "STORAGE / MECH.": "Storage, electrical panel"}
    for name, a in areas.items():
        rows.append((name.title() if name.isupper() else name, use.get(name, ""), f"{a:.0f} sq ft",
                     "≈85\" (drywall on joists)"))
    y = table(sh, x, y, rows, (190, 170, 70, 170))
    y += 16
    y = bullet_block(sh, x, y, "GENERAL NOTES", [
        "Ceilings: 1/2\" gypsum board fastened directly to the floor joists (about 85\" finished). No dropped ceiling.",
        "Beam (77\") and duct crossings in finished rooms boxed in with 1/2\" gypsum board.",
        "Bathroom: moisture-resistant gypsum board; cement board behind the shower surround.",
        "Furnace keeps about 36\" clear working space on its east side; the panel keeps a 30\" x 36\" clear space.",
        "Bedroom has 2 exits: door 1 to the stairs and egress window EW-1 (SPS 321.03(5)).",
    ], width=76, size=10)
    return sh


def table(sh, x, y, rows, widths):
    lh = 17
    for i, row in enumerate(rows):
        xx = x
        for c, w in zip(row, widths):
            sh.text(xx + 4, y, c, 10, "#111", "bold" if i == 0 else "normal")
            xx += w
        if i == 0:
            sh.add(f'<line x1="{x}" y1="{y + 5}" x2="{x + sum(widths)}" y2="{y + 5}" stroke="#111"/>')
        y += lh
    sh.add(f'<line x1="{x}" y1="{y - lh + 5}" x2="{x + sum(widths)}" y2="{y - lh + 5}" stroke="#bbb"/>')
    return y


def keep_items(lay, labels):
    lay = copy.deepcopy(lay)
    lay["items"] = [it for it in lay.get("items", []) if any(l in it.get("label", "Softener") for l in labels) or "center" in it]
    for it in lay["items"]:
        it["keep_on_all"] = True
    return lay


def sheet_electrical(base, lay, proj):
    sh = PlanSheet("E1", "ELECTRICAL · SMOKE / CO · HVAC", proj)
    lay2 = keep_items(lay, ["Toilet", "Vanity", "Shower", "Dryer", "Washer", "Sink"])
    for r in lay2.get("rooms", []):
        r["show_size"] = False
    sh.out.extend(plan_elements(base, lay2, items=False, room_fill=False))

    def rcpt(x, y, kind="", left=False):
        X, Y = sh.X(x), sh.Y(y)
        sh.add(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="6" fill="#fff" stroke="{RED}" stroke-width="1.4"/>')
        sh.add(f'<line x1="{X - 3:.1f}" y1="{Y - 3:.1f}" x2="{X - 3:.1f}" y2="{Y + 3:.1f}" stroke="{RED}" stroke-width="1.2"/>')
        sh.add(f'<line x1="{X + 3:.1f}" y1="{Y - 3:.1f}" x2="{X + 3:.1f}" y2="{Y + 3:.1f}" stroke="{RED}" stroke-width="1.2"/>')
        if kind:
            if left:
                sh.text(X - 9, Y + 3.5, kind, 8.5, RED, "bold", anchor="end", halo=True)
            else:
                sh.text(X + 9, Y + 3.5, kind, 8.5, RED, "bold", halo=True)

    def light(x, y):
        X, Y = sh.X(x), sh.Y(y)
        sh.add(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="7" fill="#fff" stroke="{RED}" stroke-width="1.4"/>')
        sh.add(f'<path d="M{X - 5:.1f},{Y - 5:.1f} L{X + 5:.1f},{Y + 5:.1f} M{X + 5:.1f},{Y - 5:.1f} L{X - 5:.1f},{Y + 5:.1f}" stroke="{RED}" stroke-width="1.2"/>')

    def switch(x, y, lbl="S"):
        sh.text(sh.X(x), sh.Y(y) + 4, lbl, 11, RED, "bold", anchor="middle", halo=True)

    def alarm(x, y, lbl):
        sh.tag(x, y, lbl, ORANGE, r=10, size=7.5)

    def hvac(x, y, lbl):
        sh.tag(x, y, lbl, BLUE, r=10, shape="rect", size=7.5)

    # bedroom
    for p in ((93, 70), (140, 25), (252, 34), (252, 122), (170, 144), (160, 2)):
        rcpt(*p)
    light(172, 92)
    switch(96, 140)
    # bath + closet
    rcpt(177, 149, "GFCI")
    light(152, 178)
    light(140, 230)
    light(175, 230)
    switch(130, 150, "S")
    X, Y = sh.X(180), sh.Y(196)
    sh.add(f'<rect x="{X - 8:.1f}" y="{Y - 8:.1f}" width="16" height="16" fill="#fff" stroke="{RED}" stroke-width="1.4"/>')
    sh.text(X, Y + 4, "F", 10, RED, "bold", anchor="middle")
    rcpt(93, 200)
    # linen + storage
    light(239, 168)
    light(150, 322)
    switch(119, 298)
    rcpt(232, 343, "GFCI")
    # laundry / unfinished
    rcpt(2, 123, "240V", left=True)
    rcpt(2, 152, "20A", left=True)
    rcpt(2, 176, "GFCI", left=True)
    rcpt(2, 238, "GFCI", left=True)
    light(40, 150)
    light(40, 250)
    # alarms
    alarm(155, 60, "SD")
    alarm(70, 118, "SD/CO")
    # hvac
    hvac(240, 14, "SR")
    hvac(150, 120, "SR")
    hvac(200, 270, "SR")
    hvac(98, 60, "RA")

    sh.north_and_scale()
    sh.plan_title("ELECTRICAL, ALARM AND HVAC PLAN")

    x, y = 760, 60
    y = sh.heading(x, y, "SYMBOLS")
    syms = [("rcpt", "Duplex receptacle, 15/20 A (label = GFCI / dedicated / 240 V)"),
            ("light", "Ceiling light (LED, surface or recessed)"),
            ("S", "Switch"),
            ("F", "Bath exhaust fan with light, ducted to the outside"),
            ("SD", "Smoke alarm, hard-wired with battery backup, interconnected"),
            ("SD/CO", "Combination smoke + carbon monoxide alarm, interconnected"),
            ("SR", "HVAC supply register"),
            ("RA", "HVAC return air grille")]
    for k, d in syms:
        if k == "rcpt":
            X, Y = x + 12, y - 4
            sh.add(f'<circle cx="{X}" cy="{Y}" r="6" fill="#fff" stroke="{RED}" stroke-width="1.4"/>')
            sh.add(f'<line x1="{X - 3}" y1="{Y - 3}" x2="{X - 3}" y2="{Y + 3}" stroke="{RED}"/><line x1="{X + 3}" y1="{Y - 3}" x2="{X + 3}" y2="{Y + 3}" stroke="{RED}"/>')
        elif k == "light":
            X, Y = x + 12, y - 4
            sh.add(f'<circle cx="{X}" cy="{Y}" r="7" fill="#fff" stroke="{RED}" stroke-width="1.4"/>')
            sh.add(f'<path d="M{X - 5},{Y - 5} L{X + 5},{Y + 5} M{X + 5},{Y - 5} L{X - 5},{Y + 5}" stroke="{RED}"/>')
        elif k in ("S", "F"):
            sh.text(x + 12, y, k, 11, RED, "bold", anchor="middle")
        elif k in ("SD", "SD/CO"):
            sh.add(f'<circle cx="{x + 12}" cy="{y - 4}" r="10" fill="#fff" stroke="{ORANGE}" stroke-width="1.2"/>')
            sh.text(x + 12, y - 1, k, 7, ORANGE, "bold", anchor="middle")
        else:
            sh.add(f'<rect x="{x + 2}" y="{y - 14}" width="20" height="20" fill="#fff" stroke="{BLUE}" stroke-width="1.2"/>')
            sh.text(x + 12, y - 1, k, 7.5, BLUE, "bold", anchor="middle")
        sh.text(x + 34, y, d, 10.5)
        y += 24
    y += 6
    y = bullet_block(sh, x, y, "ELECTRICAL NOTES", [
        "All work per the Wisconsin Electrical Code (SPS 316). New circuits from the existing panel on the south wall.",
        "Bedroom receptacles spaced so no point along a wall is more than 6 ft from a receptacle; AFCI protection for bedroom, closet and other habitable-room circuits.",
        "GFCI protection: bathroom, unfinished basement, laundry, utility sink, storage room.",
        "Bathroom: dedicated 20 A receptacle circuit at the vanity.",
        "Laundry: dedicated 20 A washer circuit; 240 V / 30 A dryer circuit (or gas dryer, see P1). Softener on a GFCI receptacle.",
        "Keep the 30\" wide x 36\" deep clear space in front of the electrical panel; no storage in it.",
        "Final receptacle and light positions may shift slightly in the field to suit framing.",
    ], width=76, size=10)
    y = bullet_block(sh, x, y, "SMOKE / CO ALARMS", [
        "Smoke alarm in the bedroom; combination smoke + CO alarm outside the bedroom door, which also serves the basement level.",
        "Hard-wired with battery backup and interconnected with the existing alarms in the house (SPS 321.09, 321.097).",
    ], width=76, size=10)
    y = bullet_block(sh, x, y, "HVAC NOTES", [
        "Supplies tapped from the existing trunk ducts: 2 in the bedroom, 1 in the bath + closet. Return air in the bedroom.",
        "Bath exhaust fan (at least 50 cfm) ducted to the outside, not into the joist space.",
        "Furnace keeps about 36\" clear working space; the gas water heater and furnace keep their combustion-air supply.",
    ], width=76, size=10)
    return sh


def sheet_plumbing(base, lay, proj):
    sh = PlanSheet("P1", "PLUMBING PLAN", proj)
    lay2 = keep_items(lay, ["Toilet", "Vanity", "Shower", "Dryer", "Washer", "Sink"])
    for r in lay2.get("rooms", []):
        r["show_size"] = False
    sh.out.extend(plan_elements(base, lay2, items=False, room_fill=False))

    def pipe(points, label=None, at=None, color=GREEN, dash="7 4", w=2.2):
        d = "M" + " L".join(f"{sh.X(x):.1f},{sh.Y(y):.1f}" for x, y in points)
        sh.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
        if label and at:
            sh.text(sh.X(at[0]), sh.Y(at[1]), label, 9, color, "bold", halo=True)

    # under-slab drains to the existing east stack (sewer pipe 2, about x 243, y 179)
    pipe([(195, 167), (243, 179)], '2" shower (existing floor drain)', (150, 186))
    pipe([(152, 158), (152, 172), (195, 172)], '1 1/2" vanity', (118, 179))
    pipe([(212, 224), (243, 224), (243, 181)], '3" toilet', (226, 232))
    sh.tag(243, 179, "CO", "#5d4037", r=8, size=7)
    # laundry to the existing west line (sewer pipe 1, about x 8, y 215)
    pipe([(16, 152), (16, 205), (8, 213)], None)
    sh.text(sh.X(-4), sh.Y(155), '2" washer standpipe', 9, GREEN, "bold", anchor="end", halo=True)
    pipe([(11, 192), (11, 205)], None)
    sh.text(sh.X(-4), sh.Y(195), '1 1/2" utility sink', 9, GREEN, "bold", anchor="end", halo=True)
    sh.leader(10, 236, -6, 248, "Softener drain, air gap", "#1565c0", anchor="end")
    # vent
    X, Y = sh.X(238), sh.Y(196)
    sh.add(f'<circle cx="{X}" cy="{Y}" r="5" fill="none" stroke="{BLUE}" stroke-width="1.6"/>')
    sh.leader(238, 196, 236, 150, "Vents up in the wet wall to the existing vent", BLUE, anchor="end")
    # water
    sh.leader(4, 270, -6, 276, "Water main + shutoff", "#5d4037", anchor="end")

    sh.north_and_scale()
    sh.plan_title("PLUMBING PLAN")

    x, y = 760, 60
    y = sh.heading(x, y, "FIXTURES")
    rows = [("Fixture", "Drain", "Connects to", "Notes"),
            ("Shower 36 x 60", '2"', "East stack", "Replaces the floor drain; new trap"),
            ("Toilet", '3"', "East stack", "Floor flange; 15\" min. to side walls"),
            ("Vanity", '1 1/2"', "Shower branch", "Trap arm to the 2\" branch"),
            ("Washer", '2" standpipe', "West line", "Trap below the standpipe"),
            ("Utility sink", '1 1/2"', "West line", "Laundry tub"),
            ("Water softener", "Air gap", "Sink / standpipe", "Relocated next to the water main")]
    y = table(sh, x, y, rows, (120, 90, 120, 260))
    y += 16
    y = sh.heading(x, y, "LEGEND")
    sh.add(f'<line x1="{x}" y1="{y - 4}" x2="{x + 34}" y2="{y - 4}" stroke="{GREEN}" stroke-width="2.2" stroke-dasharray="7 4"/>')
    sh.text(x + 44, y, "New drain under the slab (approximate route)", 10.5)
    y += 18
    sh.add(f'<circle cx="{x + 17}" cy="{y - 4}" r="8" fill="#fff" stroke="#5d4037" stroke-width="1.2"/>')
    sh.text(x + 17, y - 1, "CO", 7, "#5d4037", "bold", anchor="middle")
    sh.text(x + 44, y, "Cleanout at the stack connection (access from the linen closet)", 10.5)
    y += 18
    sh.add(f'<circle cx="{x + 17}" cy="{y - 4}" r="5" fill="none" stroke="{BLUE}" stroke-width="1.6"/>')
    sh.text(x + 44, y, "Vent riser in the wet wall", 10.5)
    y += 26
    y = bullet_block(sh, x, y, "PLUMBING NOTES", [
        "All work per Wisconsin plumbing code (SPS 381-387). Drain sizes shown are typical minimums; final sizing and routes by the plumber.",
        "Saw-cut and remove the slab along the drain routes; new PVC DWV drains on compacted bedding; slope 1/4\" per foot.",
        "Under-slab drains get a water or air test and inspection BEFORE the slab is patched.",
        "The existing floor drain is reused as the shower drain: replace the grate and trap as needed for a shower.",
        "Each fixture is vented; vents run up in the wet wall behind the shower and toilet and tie into the existing vent.",
        "Water supply: PEX from the existing lines near the water main and water heater. Shower valve thermostatic or pressure-balancing.",
        "Water softener moves next to the water main on the west wall, with a bypass valve; hose bibs stay on hard water.",
        "Gas dryer option: new gas branch with shutoff valve, sized by the installer.",
    ], width=76, size=10)
    return sh


def sheet_details(base, lay, proj):
    sh = Sheet("D1", "DETAILS", proj)

    # 1. exterior foundation wall section
    def detail_title(x, y, n, s, scale="NTS"):
        sh.add(f'<circle cx="{x + 14}" cy="{y - 5}" r="13" fill="#fff" stroke="#111" stroke-width="1.3"/>')
        sh.text(x + 14, y, str(n), 13, "#111", "bold", anchor="middle")
        sh.text(x + 34, y, s, 13, "#111", "bold")
        sh.text(x + 34, y + 15, scale, 9.5, "#555")

    # --- Detail 1: foundation wall section
    x0, y0 = 60, 70
    detail_title(x0, y0, 1, "TYPICAL INSULATED FOUNDATION WALL")
    gx, gy, H = x0 + 60, y0 + 50, 380        # top-left of concrete wall, height
    sh.add(f'<rect x="{gx}" y="{gy}" width="40" height="{H}" fill="#d7d7d7" stroke="#111"/>')
    sh.add(f'<rect x="{gx - 20}" y="{gy + H}" width="300" height="20" fill="#d7d7d7" stroke="#111"/>')  # slab
    sh.add(f'<rect x="{gx + 40}" y="{gy}" width="14" height="{H}" fill="#fce4ec" stroke="#111"/>')   # rigid foam
    sh.add(f'<rect x="{gx + 54}" y="{gy}" width="24" height="{H}" fill="none" stroke="#111"/>')        # stud
    sh.add(f'<rect x="{gx + 78}" y="{gy}" width="5" height="{H}" fill="#eeeeee" stroke="#111"/>')      # drywall
    sh.add(f'<rect x="{gx + 54}" y="{gy + H - 10}" width="24" height="10" fill="#c8e6c9" stroke="#111"/>')  # PT plate
    sh.add(f'<rect x="{gx}" y="{gy - 30}" width="200" height="30" fill="#fff8e1" stroke="#111"/>')      # joists
    sh.text(gx + 100, gy - 11, "existing floor joists", 9, "#555", anchor="middle")
    notes = [(gy + 40, "1/2\" gypsum board"),
             (gy + 80, "2x4 studs at 16\" o.c."),
             (gy + 120, "Rigid foam board, taped joints, against the foundation;"),
             (gy + 134, "   R-15 continuous (or R-19 in the stud cavity, SPS 322; confirm)"),
             (gy + 180, "Existing concrete foundation wall"),
             (gy + 220, "Fireblock at the top of the wall (rim area)"),
             (gy + H - 20, "Pressure-treated 2x4 bottom plate on a sill gasket,"),
             (gy + H - 6, "   fastened to the slab"),
             (gy + H + 34, "Existing concrete slab")]
    for yy, s in notes:
        sh.add(f'<line x1="{gx + 86}" y1="{yy - 4}" x2="{gx + 120}" y2="{yy - 4}" stroke="#555" stroke-width="0.7"/>')
        sh.text(gx + 124, yy, s, 10)

    # --- Detail 2: interior partition
    x1, y1 = 60, 560
    detail_title(x1, y1, 2, "TYPICAL INTERIOR PARTITION (PLAN VIEW)")
    py = y1 + 50
    sh.add(f'<rect x="{x1 + 40}" y="{py}" width="300" height="5" fill="#eeeeee" stroke="#111"/>')
    sh.add(f'<rect x="{x1 + 40}" y="{py + 5}" width="300" height="35" fill="none" stroke="#111"/>')
    for i in range(0, 300, 64):
        sh.add(f'<rect x="{x1 + 40 + i}" y="{py + 5}" width="15" height="35" fill="#fff8e1" stroke="#111"/>')
    sh.add(f'<rect x="{x1 + 40}" y="{py + 40}" width="300" height="5" fill="#eeeeee" stroke="#111"/>')
    sh.para(x1 + 40, py + 70, [
        "2x4 studs at 16\" o.c., single bottom plate (pressure-treated on concrete), double top plate",
        "fastened to the floor joists or to blocking between them.",
        "1/2\" gypsum board both sides. Bathroom walls: moisture-resistant board;",
        "cement board behind the shower surround.",
        "Walls along the beam / ducts stop at the soffit; soffits framed and covered with 1/2\" gypsum board.",
    ], size=10)

    # --- Detail 3: egress window and areaway
    x2, y2 = 620, 70
    detail_title(x2, y2, 3, "EGRESS WINDOW EW-1 AND AREAWAY (SECTION)")
    fx, fy = x2 + 120, y2 + 430          # floor line at the inside face
    sh.add(f'<line x1="{fx - 100}" y1="{fy}" x2="{fx + 40}" y2="{fy}" stroke="#111" stroke-width="2"/>')
    sh.text(fx - 98, fy - 6, "basement floor", 9.5, "#555")
    wall_x = fx + 40
    sh.add(f'<rect x="{wall_x}" y="{fy - 330}" width="30" height="330" fill="#d7d7d7" stroke="#111"/>')
    # window opening in wall
    sill = 40 * 3.0                       # 40 in. at 3 px/in
    head = sill + 48 * 3.0
    sh.add(f'<rect x="{wall_x}" y="{fy - head}" width="30" height="{head - sill}" fill="#e3f2fd" stroke="#1565c0" stroke-width="1.5"/>')
    # grade and areaway
    grade_y = fy - 300
    aw = 36 * 3.0
    sh.add(f'<line x1="{wall_x + 30}" y1="{grade_y}" x2="{wall_x + 30 + aw + 120}" y2="{grade_y}" stroke="#6d4c41" stroke-width="2"/>')
    sh.text(wall_x + 30 + aw + 10, grade_y - 6, "grade", 9.5, "#6d4c41")
    well_bot = fy - sill + 20
    sh.add(f'<path d="M{wall_x + 30},{well_bot} H{wall_x + 30 + aw} V{grade_y - 10}" fill="none" stroke="#1565c0" stroke-width="2"/>')
    sh.add(f'<rect x="{wall_x + 30}" y="{well_bot}" width="{aw}" height="24" fill="#efebe9" stroke="#8d6e63"/>')
    sh.text(wall_x + 36, well_bot + 16, "gravel, drained", 9, "#5d4037")

    def vdim(x, ya, yb, label):
        sh.add(f'<line x1="{x}" y1="{ya}" x2="{x}" y2="{yb}" stroke="#333"/>')
        for yy in (ya, yb):
            sh.add(f'<line x1="{x - 4}" y1="{yy + 4}" x2="{x + 4}" y2="{yy - 4}" stroke="#333" stroke-width="1.2"/>')
        sh.text(x - 6, (ya + yb) / 2, label, 9.5, "#111", anchor="end")

    vdim(fx - 20, fy, fy - sill, "≤ 46\" to lowest point of opening*")
    vdim(fx + 10, fy - sill, fy - head, "≥ 24\" net clear")
    sh.add(f'<line x1="{wall_x + 30}" y1="{well_bot + 40}" x2="{wall_x + 30 + aw}" y2="{well_bot + 40}" stroke="#333"/>')
    sh.text(wall_x + 30 + aw / 2, well_bot + 55, "≥ 36\" (areaway)", 9.5, "#111", anchor="middle")
    sh.para(x2, fy + 40, [
        "**EW-1 requirements (SPS 321.03(6)):",
        "• Net clear opening at least 20\" wide x 24\" high, openable from inside without tools or removing a sash.",
        "• Lowest point of the clear opening no more than 46\" above the floor; up to 60\" allowed only with a",
        "   permanent platform (20\" x 9\" min., top no more than 24\" above the floor, 200 lb rated).",
        "• Areaway (window well) at least as wide as the window and at least 36\" out from the wall.",
        "• Areaway deeper than 46\" below grade needs a permanent ladder or steps.",
        "• Areaway drained so water does not enter the house.",
        "• Opening cut in the bump-out north wall with a header / lintel per the window maker or a structural",
        "   engineer (concrete) or per UDC tables (framed wall). Window maker's spec sheet attached.",
        "* Target: 36\" wide window, sill about 40\" above the floor. Final size from the chosen window.",
    ], size=10, lh=14)

    # --- Detail 4 notes: soffit, bath, closet, alarms
    x3, y3 = 1180, 70
    detail_title(x3, y3, 4, "BEAM AND DUCT SOFFITS")
    sh.para(x3, y3 + 40, [
        "• Main beam: bottom at 77\" above the floor. Where it",
        "   crosses the bedroom and bath + closet, wrap it with",
        "   1/2\" gypsum board on light framing (about 76\" finished).",
        "• Ducts in the unfinished area (74 1/2\") stay exposed.",
        "• Steel posts: wrap or leave exposed; do not cut or move.",
        "• Ceilings: gypsum board directly on the joists, about 85\"",
        "   finished; no dropped ceilings in finished rooms.",
    ], size=10, lh=14)
    detail_title(x3, y3 + 190, 5, "BATHROOM")
    sh.para(x3, y3 + 230, [
        "• Shower 36\" x 60\": surround to at least 72\" above the",
        "   drain; cement board + waterproofing membrane or a",
        "   one-piece unit. Pressure-balancing / thermostatic valve.",
        "• Toilet: 15\" min. from its center to the wall or shower,",
        "   21\" min. clear in front.",
        "• Exhaust fan ducted outside; GFCI receptacle at the vanity.",
    ], size=10, lh=14)
    return sh


def main():
    proj = tomllib.loads((HERE / "permit_set.toml").read_text())
    lay = tomllib.loads((SKETCH_DIR / "sketch.toml").read_text())
    base_path = (SKETCH_DIR / lay.get("baseline", "../../../../house/basement/basement.toml")).resolve()
    base = tomllib.loads(base_path.read_text())

    sheets = [sheet_cover(base, lay, proj), sheet_floor(base, lay, proj), sheet_electrical(base, lay, proj),
              sheet_plumbing(base, lay, proj), sheet_details(base, lay, proj)]
    pages = []
    for i, s in enumerate(sheets, 1):
        s.idx = i
        svg = s.svg(len(sheets))
        name = f"{s.number}-{s.title.split(' ')[0].lower().strip(',')}.svg"
        (HERE / name).write_text(svg)
        pages.append(svg)
        print("wrote", HERE / name)
    html = ("<!DOCTYPE html><html><head><meta charset='utf-8'><title>Permit set</title><style>"
            "@page{size:17in 11in;margin:0}body{margin:0}svg{display:block;page-break-after:always}"
            "</style></head><body>\n" + "\n".join(pages) + "</body></html>\n")
    (HERE / "permit-set.html").write_text(html)
    print("wrote", HERE / "permit-set.html")
    if "--pdf" in sys.argv:
        chrome = sk.find_chrome()
        if not chrome:
            print("no Chrome found; open permit-set.html and print to PDF (11x17, no margins)")
            return
        pdf = HERE / "permit-set.pdf"
        subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf-no-header",
                        f"--print-to-pdf={pdf}", (HERE / "permit-set.html").as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("wrote", pdf)


if __name__ == "__main__":
    main()
