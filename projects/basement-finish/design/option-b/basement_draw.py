#!/usr/bin/env python3
"""Draw a PROPOSED basement layout: the existing plan plus the changes in basement.toml.

This is a copy of house/basement/basement_draw.py with a [proposed] overlay.

    python3 projects/basement-finish/design/option-b/basement_draw.py

Reads basement.toml next to it and writes basement.svg next to it.
Only the Python standard library is needed (3.11+ for tomllib).
Drawing units are inches; x runs east from the west wall, y runs south
from the back (north) wall of the bump-out.
"""
import pathlib
import tomllib

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "basement.toml"
OUT = HERE / "basement.svg"


def fmt(v):
    """345 -> 345", 31.5 -> 31½" """
    whole = int(v)
    frac = v - whole
    if abs(frac) < 1e-9:
        return f'{whole}"'
    if abs(frac - 0.5) < 1e-9:
        return f'{whole}½"'
    if abs(frac - 0.25) < 1e-9:
        return f'{whole}¼"'
    if abs(frac - 0.75) < 1e-9:
        return f'{whole}¾"'
    return f'{v:g}"'


def ftin(v):
    ft, inch = divmod(round(v), 12)
    return f"{ft}'-{inch}\""


class Svg:
    def __init__(self, quiet=False):
        self.parts = []
        self.quiet = quiet   # proposed mode: hide small labels/dims of existing items

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=6, anchor="start", fill="#444", rotate=None, extra="", force=False):
        if self.quiet and size <= 6 and not force:
            return
        rot = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
        self.add(f'<text x="{x:g}" y="{y:g}" font-size="{size}" text-anchor="{anchor}" '
                 f'fill="{fill}"{rot}{extra}>{s}</text>')

    def line(self, x1, y1, x2, y2, stroke="#777", width=0.5, dash=None, force=False):
        if self.quiet and dash and not force:
            return
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" '
                 f'stroke="{stroke}" stroke-width="{width}"{d}/>')

    def hdim(self, x1, x2, y, label, size=6, tick=3, above=True, color="#777", force=False):
        """Horizontal dimension line with end ticks and a centred label."""
        if self.quiet and not force:
            return
        self.line(x1, y, x2, y, color)
        self.line(x1, y - tick, x1, y + tick, color)
        self.line(x2, y - tick, x2, y + tick, color)
        ty = y - 3 if above else y + size + 1
        self.text((x1 + x2) / 2, ty, label, size, "middle")

    def vdim(self, x, y1, y2, label, size=6, tick=3, left=True, color="#777", force=False):
        """Vertical dimension line with end ticks and a rotated label."""
        if self.quiet and not force:
            return
        self.line(x, y1, x, y2, color)
        self.line(x - tick, y1, x + tick, y1, color)
        self.line(x - tick, y2, x + tick, y2, color)
        my = (y1 + y2) / 2
        if left:
            self.text(x - 3, my, label, size, "middle", rotate=-90)
        else:
            self.text(x + size * 0.4 + 1, my, label, size, "middle", rotate=90)


def _arc(s, cx, cy, x1, y1, x2, y2, r, color):
    """Quarter-circle door swing from (x1, y1) to (x2, y2) around (cx, cy)."""
    cross = (x1 - cx) * (y2 - cy) - (y1 - cy) * (x2 - cx)
    sweep = 1 if cross > 0 else 0
    s.add(f'<path d="M {x1:g} {y1:g} A {r:g} {r:g} 0 0 {sweep} {x2:g} {y2:g}" '
          f'fill="none" stroke="{color}" stroke-width="0.4"/>')


def draw_proposed(s, d, W, S, bd, bx):
    pr = d.get("proposed")
    if not pr:
        return
    g = pr.get("color", "#2e7d32")
    t = pr.get("wall_thickness", 4.5)

    def label(x, y, txt, size, anchor="middle", fill=g, bold=False, rotate=None):
        s.text(x, y, txt, size, anchor, fill, rotate=rotate, force=True,
               extra=' font-weight="bold"' if bold else "")

    # fixtures and furniture first, so walls and doors sit on top
    for f in pr.get("fixtures", []):
        k = f["kind"]
        if k == "bed":
            x, y, w, h = f["rect"]
            s.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="#f4f4f4" stroke="#999" stroke-width="0.5"/>')
            hx = x + w - 10 if f.get("head") == "east" else x + 2
            for py in (y + 3, y + h / 2 + 2):
                s.add(f'<rect x="{hx:g}" y="{py:g}" width="8" height="{h / 2 - 5:g}" fill="white" stroke="#999" stroke-width="0.4"/>')
            label(x + w / 2 + 4, y + h / 2 + 2, f.get("label", "Bed"), 5, fill="#777")
        elif k == "shower":
            x, y, w, h = f["rect"]
            s.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="white" stroke="{g}" stroke-width="0.6"/>')
            s.line(x, y, x + w, y + h, g, 0.3)
            label(x + w / 2, y + h / 2 - 2, f.get("label", "Shower"), 4.5)
        elif k == "toilet":
            x, y, w, h = f["tank"]
            s.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="white" stroke="{g}" stroke-width="0.6"/>')
            cx, cy, rx, ry = f["bowl"]
            s.add(f'<ellipse cx="{cx:g}" cy="{cy:g}" rx="{rx:g}" ry="{ry:g}" fill="white" stroke="{g}" stroke-width="0.6"/>')
        elif k == "vanity":
            x, y, w, h = f["rect"]
            s.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="white" stroke="{g}" stroke-width="0.6"/>')
            s.add(f'<ellipse cx="{x + w / 2:g}" cy="{y + h / 2:g}" rx="{w / 3.5:g}" ry="{h / 3.5:g}" fill="none" stroke="{g}" stroke-width="0.4"/>')
        elif k == "clear_zone":
            x, y, w, h = f["rect"]
            s.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="none" stroke="#c62828" stroke-width="0.5" stroke-dasharray="2 2"/>')
            label(x + w / 2, y + h / 2 + 2, f.get("label", "keep clear"), 4.5, fill="#c62828")
            if "label_above" in f:
                label(x + w / 2, y - 3, f["label_above"], 5, fill="#000")
        elif k == "egress":
            a, b = f["from"], f["to"]
            dep = f.get("well_depth", 30)
            s.add(f'<rect x="{W + 3:g}" y="{a - 6:g}" width="{dep:g}" height="{b - a + 12:g}" fill="none" stroke="{g}" stroke-width="0.6" stroke-dasharray="3 2"/>')
            s.add(f'<rect x="{W - 3:g}" y="{a:g}" width="6" height="{b - a:g}" fill="white" stroke="{g}" stroke-width="0.8"/>')
            s.line(W, a, W, b, g, 0.8)
            label(W + 3 + dep / 2, b + 13, "NEW egress", 5)
            label(W + 3 + dep / 2, b + 19, "window + well", 5)
        elif k == "egress_north":    # in a north wall at y = f["y"], from x a to b
            a, b, yw = f["from"], f["to"], f.get("y", 0)
            dep = f.get("well_depth", 24)
            s.add(f'<rect x="{a - 6:g}" y="{yw - 3 - dep:g}" width="{b - a + 12:g}" height="{dep:g}" fill="none" stroke="{g}" stroke-width="0.6" stroke-dasharray="3 2"/>')
            s.add(f'<rect x="{a:g}" y="{yw - 3:g}" width="{b - a:g}" height="6" fill="white" stroke="{g}" stroke-width="0.8"/>')
            s.line(a, yw, b, yw, g, 0.8)
            label(a - 10, yw - 3 - dep / 2, "NEW egress", 5, anchor="end")
            label(a - 10, yw - 3 - dep / 2 + 6, "window + well", 5, anchor="end")
        elif k == "shelves":
            x, y, w, h = f["rect"]
            s.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="#eef5ee" stroke="{g}" stroke-width="0.4"/>')
            if w >= h:
                s.line(x, y + h / 2, x + w, y + h / 2, g, 0.3)
            else:
                s.line(x + w / 2, y, x + w / 2, y + h, g, 0.3)
            if "label" in f:
                label(x + w / 2, y + h / 2 + 1.8, f["label"], 4.5, fill="#555",
                      rotate=None if w >= h else -90)
        elif k == "closet_doors":
            x1, x2, y = f["x1"], f["x2"], f["y"]
            s.line(x1, y - 1, (x1 + x2) / 2 + 2, y - 1, g, 0.8)
            s.line((x1 + x2) / 2 - 2, y + 1, x2, y + 1, g, 0.8)
        elif k == "path":
            pts = " ".join(f"{x:g},{y:g}" for x, y in f["points"])
            s.add(f'<polyline points="{pts}" fill="none" stroke="{g}" stroke-width="0.8" stroke-dasharray="1.5 2"/>')
            ex, ey = f["points"][-1]
            s.add(f'<polygon points="{ex:g},{ey:g} {ex - 5:g},{ey - 2.5:g} {ex - 5:g},{ey + 2.5:g}" fill="{g}"/>')
            if "label" in f:
                lx, ly = f["label_at"]
                label(lx, ly, f["label"], 4.5,
                      )

    # new walls
    for w in pr.get("walls", []):
        s.add(f'<line x1="{w["x1"]:g}" y1="{w["y1"]:g}" x2="{w["x2"]:g}" y2="{w["y2"]:g}" '
              f'stroke="{g}" stroke-width="{t:g}" stroke-linecap="square"/>')

    # posts end up inside the beam wall: draw them on top
    bm = d.get("beam")
    if bm:
        be = bx - bm["gap_west_of_bumpout"]
        for post in bm.get("posts", []):
            pcx = be - bm["width"] / 2
            pcy = bd + post["center_north"] if "center_north" in post else S - post["center_south"]
            s.add(f'<circle cx="{pcx:g}" cy="{pcy:g}" r="{post["diameter"] / 2:g}" fill="#333"/>')

    # doors: cut the wall, then draw the leaf and swing
    for dd in pr.get("doors", []):
        a, b, at = dd["from"], dd["to"], dd["at"]
        w = b - a
        if dd["wall"] == "v":       # wall runs north-south at x = at
            s.add(f'<rect x="{at - t / 2 - 0.5:g}" y="{a:g}" width="{t + 1:g}" height="{w:g}" fill="white"/>')
            for yy in (a, b):
                s.line(at - t / 2, yy, at + t / 2, yy, g, 0.8)
            if dd.get("kind") != "opening":
                hy, oy = (a, b) if dd.get("hinge", "start") == "start" else (b, a)
                lx = at + dd["swing"] * w
                s.line(at, hy, lx, hy, g, 0.8)
                _arc(s, at, hy, lx, hy, at, oy, w, g)
        else:                       # wall runs east-west at y = at
            s.add(f'<rect x="{a:g}" y="{at - t / 2 - 0.5:g}" width="{w:g}" height="{t + 1:g}" fill="white"/>')
            for xx in (a, b):
                s.line(xx, at - t / 2, xx, at + t / 2, g, 0.8)
            if dd.get("kind") != "opening":
                hx, ox = (a, b) if dd.get("hinge", "start") == "start" else (b, a)
                ly = at + dd["swing"] * w
                s.line(hx, at, hx, ly, g, 0.8)
                _arc(s, hx, at, hx, ly, ox, at, w, g)

    # room names
    for r in pr.get("rooms", []):
        label(r["x"], r["y"], r["name"], r.get("size", 8), bold=r.get("bold", True), rotate=r.get("rotate"),
              fill=r.get("color", g))
        if "sub" in r:
            label(r["x"], r["y"] + 7, r["sub"], 5, fill=r.get("color", g))

    # legend
    ly = S + 48
    items = []
    items.append(("wall", "New wall / door"))
    if bm and "bottom_height" in bm:
        items.append(("beam", f'Beam overhead, {fmt(bm["bottom_height"])} to floor'))
    ducts = d.get("ducts", [])
    if ducts and "bottom_height" in ducts[0]:
        items.append(("duct", f'Ducts overhead, {fmt(ducts[0]["bottom_height"])} to floor'))
    if "ceiling" in d:
        items.append(("ceil", f'Ceiling {fmt(d["ceiling"]["joist_height"])} to joists'))
    x = -80
    for kind, txt in items:
        if kind == "wall":
            s.add(f'<line x1="{x:g}" y1="{ly - 2:g}" x2="{x + 12:g}" y2="{ly - 2:g}" stroke="{g}" stroke-width="{t:g}"/>')
        elif kind == "beam":
            s.add(f'<rect x="{x:g}" y="{ly - 5:g}" width="12" height="5" fill="#f6efe4" stroke="#8a6d3b" stroke-width="0.6" stroke-dasharray="2 1"/>')
        elif kind == "duct":
            s.add(f'<rect x="{x:g}" y="{ly - 5:g}" width="12" height="5" fill="#e8f1f8" stroke="#4a7ba6" stroke-width="0.6" stroke-dasharray="2 1"/>')
        s.text(x + (15 if kind != "ceil" else 0), ly, txt, 5.5, "start", "#333", force=True)
        x += 100


def main():
    d = tomllib.loads(SRC.read_text())
    o = d["outline"]
    L, W, bd, bw = o["length_total"], o["width"], o["bumpout_depth"], o["bumpout_width"]
    S = L                      # y of south wall
    bx = W - bw                # x where the bump-out starts (flush with NE corner)

    s = Svg(quiet=d.get("drawing", {}).get("mode") == "proposed")

    # --- walls (with stair gap in the west wall) ---
    st = d["stairs"]
    gap_top = bd + st["gap_north"]
    gap_bot = gap_top + st["opening_width"]
    pts = [(0, gap_bot), (0, S), (W, S), (W, 0), (bx, 0), (bx, bd), (0, bd)]
    if st["gap_north"] > 0:
        pts.append((0, gap_top))
    s.add('<polyline id="walls" points="' + " ".join(f"{x:g},{y:g}" for x, y in pts) +
          '" fill="none" stroke="#888" stroke-width="6" stroke-linejoin="miter"/>')

    # --- main beam (overhead, runs N-S) ---
    bm = d.get("beam")
    if bm:
        be = bx - bm["gap_west_of_bumpout"]   # east face of the beam
        bmw = bm["width"]
        s.add(f'<rect x="{be - bmw:g}" y="{bd:g}" width="{bmw:g}" height="{S - bd:g}" '
              'fill="#f6efe4" stroke="#8a6d3b" stroke-width="0.6" stroke-dasharray="4 2"/>')
        s.hdim(be, bx, bd + 12, fmt(bm["gap_west_of_bumpout"]), size=5, tick=2)
        label = f'Beam overhead, {fmt(bmw)} wide'
        if "bottom_height" in bm:
            label += f', bottom {fmt(bm["bottom_height"])} ({ftin(bm["bottom_height"])}) above floor'
        s.text(be + 2.6, bd + 95, label, 6, "middle", "#8a6d3b", rotate=90)
        # support posts under the beam, measured to the post center from either
        # the south wall (center_south) or the main north wall (center_north)
        for i, post in enumerate(bm.get("posts", []), 1):
            pr = post["diameter"] / 2
            pcx = be - bmw / 2
            pcy = bd + post["center_north"] if "center_north" in post else S - post["center_south"]
            s.add(f'<circle cx="{pcx:g}" cy="{pcy:g}" r="{pr:g}" fill="#333" stroke="#000" stroke-width="0.5"/>')
            s.text(pcx - pr - 8, pcy + 2, f'Post {i} ⌀{fmt(post["diameter"])}', 6, "end", "#000")
            if "center_north" in post:
                s.vdim(pcx - pr - 4, bd, pcy, fmt(post["center_north"]), size=5, tick=2)
            else:
                s.vdim(pcx - pr - 4, pcy, S, fmt(post["center_south"]), size=5, tick=2)

    # --- stairs (outside the west wall) ---
    run = st["run"]
    dash = "" if st.get("measured") and False else ' stroke-dasharray="4 3"'
    s.add(f'<rect x="{-run:g}" y="{gap_top:g}" width="{run:g}" height="{st["opening_width"]:g}" '
          f'fill="none" stroke="#555" stroke-width="1"{dash}/>')
    for i in range(1, 8):
        x = -run + i * run / 8
        s.line(x, gap_top, x, gap_bot, "#555", 0.6)
    s.text(-run / 2, gap_bot + 14, "Stairs UP (to 1st floor)", 7, "middle", "#333")
    s.text(-run / 2, gap_bot + 22, f'opening {fmt(st["opening_width"])}', 6, "middle")

    # --- room labels ---
    if not s.quiet:
        s.text(183, 110, "Basement", 16, "middle", "#000")
    ceil = d.get("ceiling")
    if ceil:
        jh = ceil["joist_height"]
        s.text(183, 120, f'Ceiling to joists: {fmt(jh)} ({ftin(jh)})', 5.5, "middle", "#444")
    if not s.quiet:
        s.text(bx + bw / 2, 30, "Bump-out", 9, "middle", "#000")
    s.text(bx + bw / 2, 40, "(under kitchen)", 6, "middle", "#666")
    s.text(bx / 2, bd - 10, "solid wall (under porch)", 8, "middle", "#666")

    # --- furnace ---
    f = d["furnace"]
    fx, fy = f["gap_west"], S - f["gap_south"] - f["depth_ns"]
    s.add(f'<rect x="{fx:g}" y="{fy:g}" width="{f["width_ew"]:g}" height="{f["depth_ns"]:g}" '
          'fill="#f2f2f2" stroke="#333" stroke-width="1"/>')
    s.text(fx + f["width_ew"] / 2, fy + f["depth_ns"] / 2 + 2.5, "Furnace", 7, "middle", "#000")
    s.text(fx + f["width_ew"] / 2, fy + f["depth_ns"] / 2 + 9, f'{fmt(f["width_ew"])} × {fmt(f["depth_ns"])}', 5, "middle")
    s.hdim(0, fx, fy + 1, fmt(f["gap_west"]))
    s.vdim(fx + f["width_ew"] / 2, fy + f["depth_ns"], S, fmt(f["gap_south"]), left=False)

    # --- ducts (overhead) ---
    for i, du in enumerate(d.get("ducts", []), 1):
        if du.get("direction", "N-S") != "N-S":
            continue
        dx, dw = du["gap_west"], du["width"]
        y1 = bd + du.get("stop_north", 0)          # north end (main north wall unless it stops short)
        y2 = fy if du.get("from_furnace") else S   # south end
        s.add(f'<rect x="{dx:g}" y="{y1:g}" width="{dw:g}" height="{y2 - y1:g}" '
              'fill="#e8f1f8" stroke="#4a7ba6" stroke-width="0.6" stroke-dasharray="4 2"/>')
        if "bottom_height" in du:
            label = f'Duct {i}, {fmt(dw)} wide, bottom {fmt(du["bottom_height"])}'
        else:
            label = f'Duct {i} overhead, {fmt(dw)} wide'
        half = 0.52 * 5 * len(label) / 2           # rough half-length of the label
        s.text(dx + dw / 2 + 2, y1 + 8 + half, label, 5, "middle", "#4a7ba6", rotate=-90)
        if "stop_north" in du:
            s.vdim(dx + dw - 4, bd, y1, fmt(du["stop_north"]), size=5, tick=2)
            s.hdim(0, dx, y1 + 25, fmt(dx))
        else:
            s.hdim(0, dx, bd + 25, fmt(dx))

    # --- water heater ---
    wh = d["water_heater"]
    r = wh["diameter"] / 2
    cx, cy = wh["gap_west"] + r, S - wh["gap_south"] - r
    s.add(f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="#f2f2f2" stroke="#333" stroke-width="1"/>')
    s.text(cx, cy + 2, "WH", 5, "middle", "#000")
    s.text(cx, cy + 7, f'⌀{fmt(wh["diameter"])}', 4, "middle")
    s.line(0, cy, wh["gap_west"], cy)
    s.text(wh["gap_west"] / 2, cy - 3, fmt(wh["gap_west"]), 4.5, "middle")
    s.vdim(cx, cy + r, S, fmt(wh["gap_south"]), left=False)

    # --- electrical panel (south wall) ---
    ep = d["electrical_panel"]
    ex2 = W - ep["gap_east"]
    ex1 = ex2 - ep["width"]
    s.add(f'<rect x="{ex1:g}" y="{S - 3 - ep["depth"]:g}" width="{ep["width"]:g}" height="{ep["depth"]:g}" '
          'fill="#333" stroke="#333" stroke-width="0.5"/>')
    s.text((ex1 + ex2) / 2, S - 12, f'Elec. panel ({fmt(ep["width"])})', 6, "middle", "#000")
    s.hdim(ex2, W, S - 24, fmt(ep["gap_east"]))

    # --- sewer pipes ---
    p1 = d["sewer_pipe_1"]
    r1 = p1["diameter"] / 2
    c1x, c1y = p1["gap_west"] + r1, S - p1["gap_south"] - r1
    s.add(f'<circle cx="{c1x:g}" cy="{c1y:g}" r="{r1:g}" fill="#666" stroke="#000" stroke-width="0.6"/>')
    s.text(c1x + 5, c1y - 1.5, f'Sewer pipe 1 ({fmt(p1["diameter"])}, from wall)', 6,
           extra=' paint-order="stroke" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"')
    s.hdim(0, p1["gap_west"], c1y + 6, fmt(p1["gap_west"]), size=5, tick=2, above=False)
    s.vdim(-10, c1y + r1, S, fmt(p1["gap_south"]))

    p2 = d["sewer_pipe_2"]
    r2 = p2["diameter"] / 2
    c2x, c2y = W - p2["gap_east"] - r2, S - p2["gap_south"] - r2
    s.add(f'<circle cx="{c2x:g}" cy="{c2y:g}" r="{r2:g}" fill="#666" stroke="#000" stroke-width="0.6"/>')
    s.text(c2x - 4, c2y + 11, f'Sewer pipe 2 ({fmt(p2["diameter"])}, floor)', 6, "end")
    s.hdim(W - p2["gap_east"], W, c2y + 7, fmt(p2["gap_east"]), size=5, tick=2, above=False)
    s.vdim(263, c2y + r2, S, fmt(p2["gap_south"]), left=False)

    # --- floor drain ---
    fd = d["floor_drain"]
    rd = fd["diameter"] / 2
    dcx, dcy = W - fd["gap_east"] - rd, fd["gap_north"] + rd
    s.add(f'<circle cx="{dcx:g}" cy="{dcy:g}" r="{rd:g}" fill="white" stroke="#000" stroke-width="0.6"/>')
    k = rd * 0.7
    s.line(dcx - k, dcy - k, dcx + k, dcy + k, "#000", 0.4)
    s.line(dcx + k, dcy - k, dcx - k, dcy + k, "#000", 0.4)
    s.text(dcx - rd - 2, dcy + 2, f'Floor drain ({fmt(fd["diameter"])})', 6, "end")
    s.hdim(W - fd["gap_east"], W, fd["gap_north"] - 4, fmt(fd["gap_east"]))
    vx = 232
    s.vdim(vx, 0, fd["gap_north"], fmt(fd["gap_north"]))
    s.line(dcx + rd, fd["gap_north"], vx - 3, fd["gap_north"], "#999", 0.3, "2 2")

    # --- water softener: resin tank + brine tank ---
    bt, rt = d.get("brine_tank"), d.get("softener_tank")
    lx = None
    if rt:
        rr = rt["diameter"] / 2
        rcx, rcy = W - rt["gap_east"] - rr, S - rt["gap_south"] - rr
        s.add(f'<circle cx="{rcx:g}" cy="{rcy:g}" r="{rr:g}" fill="#eef4fb" stroke="#333" stroke-width="1"/>')
        lx = rcx - rr
    if bt:
        rb = bt["diameter"] / 2
        bcx, bcy = W - bt["gap_east"] - rb, S - bt["gap_south"] - rb
        s.add(f'<circle cx="{bcx:g}" cy="{bcy:g}" r="{rb:g}" fill="#eef4fb" stroke="#333" stroke-width="1"/>')
        s.text(bcx, bcy + 2, "Brine", 5, "middle", "#000")
        lx = min(lx, bcx - rb) if lx is not None else bcx - rb
    if rt or bt:
        tx = lx - 12                      # right edge of the labels
        top = (rcy if rt else bcy) - 1
        s.text(tx, top, "Water softener", 6, "end", "#000")
        if rt:
            s.text(tx, rcy + 6, f'resin tank ⌀{fmt(rt["diameter"])}, {fmt(rt["gap_east"])} from E wall', 5, "end")
            s.line(tx + 1, rcy + 4, rcx - rr, rcy, "#999", 0.3)
            s.vdim(lx - 5, rcy + rr, S, fmt(rt["gap_south"]))
        if bt:
            s.text(tx, bcy + 6, f'brine tank ⌀{fmt(bt["diameter"])}, {fmt(bt["gap_east"])} from E wall', 5, "end")
            s.vdim(bcx, bcy + rb, S, fmt(bt["gap_south"]))

    # --- windows (south wall) ---
    for wi in d.get("windows", []):
        if wi["wall"] != "south":
            continue
        wx2 = W - wi["gap_east"]
        wx1 = wx2 - wi["width"]
        s.add(f'<rect x="{wx1:g}" y="{S - 3:g}" width="{wi["width"]:g}" height="6" fill="white" stroke="#333" stroke-width="0.6"/>')
        s.line(wx1, S, wx2, S, "#333", 0.6)
        label = f'Window {fmt(wi["width"])} wide'
        if "sill_height" in wi:
            label += f', sill {fmt(wi["sill_height"])} above floor'
        s.text(wx2 - 2, S + 14, label, 5, "end", "#000")
        s.hdim(wx2, W, S + 8, fmt(wi["gap_east"]), size=5, tick=2, above=False)

    # --- overall dimensions ---
    c = "#444"
    s.hdim(0, W, S + 20, f"{fmt(W)} ({ftin(W)})", size=8, tick=5, above=False, color=c, force=True)
    s.vdim(W + (45 if s.quiet else 21), 0, S, f"{fmt(L)} ({ftin(L)})", size=8, tick=5, left=False, color=c, force=True)
    s.vdim(-run - 15, bd, S, f"{fmt(L - bd)} ({ftin(L - bd)})", size=8, tick=5, color=c, force=True)
    s.line(-run - 10, bd, -run, bd, "#999", 0.4, "2 2", force=True)
    s.line(-run - 10, S, -3, S, "#999", 0.4, "2 2", force=True)
    s.hdim(bx, W, -45 if s.quiet else -20, f"{fmt(bw)} ({ftin(bw)})", size=8, tick=5, color=c, force=True)
    s.vdim(bx - 13, 0, bd, fmt(bd), size=8, tick=5, color=c, force=True)

    draw_proposed(s, d, W, S, bd, bx)

    # --- title ---
    dr = d.get("drawing")
    if dr:
        s.text(-80, -36, dr["title"], 9, "start", "#000", extra=' font-weight="bold"')
        if "subtitle" in dr:
            s.text(-80, -27, dr["subtitle"], 5.5, "start", "#444", force=True)

    # --- north arrow ---
    s.add(f'<g transform="translate({-run - 20:g},-30)"><polygon points="0,-12 5,2 0,-2 -5,2" fill="#222"/>'
          '<text x="0" y="14" font-size="9" text-anchor="middle">N</text></g>')

    # --- write ---
    x0, y0 = -run - 50, (-62 if s.quiet else -50)
    vw, vh = W + (75 if s.quiet else 50) - x0, S + (85 if s.quiet else 55) - y0
    header = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!-- GENERATED by basement_draw.py from basement.toml. Edit the .toml, not this file. -->\n"
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:g} {y0:g} {vw:g} {vh:g}" '
        f'width="{vw * 2:g}" height="{vh * 2:g}" font-family="Arial, sans-serif">\n'
        f'<rect x="{x0:g}" y="{y0:g}" width="{vw:g}" height="{vh:g}" fill="white"/>\n'
    )
    OUT.write_text(header + "\n".join(s.parts) + "\n</svg>\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
