#!/usr/bin/env python3
"""Quick basement floor-plan sketch for trying out layouts fast.

    python3 projects/basement-finish/design/sketch/sketch.py            # writes sketch.svg
    python3 projects/basement-finish/design/sketch/sketch.py --png      # also sketch.png (needs Chrome)
    python3 projects/basement-finish/design/sketch/sketch.py other.toml # a different layout file

Existing things (outline, beam, posts, ducts, furnace, water heater, panel,
softener, drains, window, stairs) come from the frozen baseline,
house/basement/basement.toml. Only the layout lives in sketch.toml: rooms,
doors and new windows. Room sizes and square feet are worked out for you.

Coordinates are inches: x = east of the west wall, y = south of the back
(north) wall of the bump-out. The main north wall is y = 50, the south wall
y = 345, the east wall x = 254.
"""
import math
import shutil
import subprocess
import sys
import tomllib
from html import escape
from pathlib import Path

S = 2.4                  # pixels per inch
ML, MT, MR, MB = 150, 92, 60, 80
GREEN = "#2e7d32"
PALETTE = ["#e3f2e5", "#e3edf8", "#fdf1dc", "#f3e5f5", "#e0f2f1", "#fbe9e7", "#f1f8e9", "#ede7f6"]


def ftin(inches):
    n = round(inches)
    f, i = divmod(n, 12)
    return f"{f}'" if i == 0 else f"{f}'-{i}\""


def poly_area(pts):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))) / 2


def centroid(pts):
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        c = x1 * y2 - x2 * y1
        a += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    if abs(a) < 1e-9:
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return cx / (3 * a), cy / (3 * a)


class Sketch:
    def __init__(self, base, lay):
        o = base["outline"]
        self.L, self.W = o["length_total"], o["width"]
        self.BD, self.BW = o["bumpout_depth"], o["bumpout_width"]
        self.base, self.lay = base, lay
        self.out = []

    # inches -> pixels
    def X(self, x): return ML + x * S
    def Y(self, y): return MT + y * S

    def add(self, s): self.out.append(s)

    def text(self, x, y, s, size=10, color="#333", weight="normal", anchor="middle", rotate=None, halo=False):
        rot = f' transform="rotate({rotate} {self.X(x):.1f} {self.Y(y):.1f})"' if rotate else ""
        h = ' stroke="#fff" stroke-width="3" paint-order="stroke"' if halo else ""
        self.add(f'<text x="{self.X(x):.1f}" y="{self.Y(y):.1f}" font-size="{size}" fill="{color}" '
                 f'font-weight="{weight}" text-anchor="{anchor}" dominant-baseline="middle"{rot}{h}>{escape(s)}</text>')

    def rect(self, x1, y1, x2, y2, fill="none", stroke="#888", sw=1, extra=""):
        self.add(f'<rect x="{self.X(min(x1, x2)):.1f}" y="{self.Y(min(y1, y2)):.1f}" width="{abs(x2 - x1) * S:.1f}" '
                 f'height="{abs(y2 - y1) * S:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def circle(self, cx, cy, d, fill="#eee", stroke="#777"):
        self.add(f'<circle cx="{self.X(cx):.1f}" cy="{self.Y(cy):.1f}" r="{d / 2 * S:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')

    def poly(self, pts, fill, stroke, sw, extra=""):
        p = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)
        self.add(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="miter" {extra}/>')

    # ---- existing conditions, from the baseline ----
    def existing(self):
        b, L, W, BD, BW = self.base, self.L, self.W, self.BD, self.BW
        # 1-ft grid
        g = []
        for x in range(0, int(W) + 1, 12):
            g.append(f'M{self.X(x):.1f},{self.Y(0):.1f}V{self.Y(L):.1f}')
        for y in range(0, int(L) + 1, 12):
            g.append(f'M{self.X(0):.1f},{self.Y(y):.1f}H{self.X(W):.1f}')
        self.add(f'<clipPath id="inside"><polygon points="{self.outline_pts_px()}"/></clipPath>')
        self.add(f'<path d="{"".join(g)}" stroke="#eef0f2" stroke-width="1" clip-path="url(#inside)"/>')

        # ducts (shaded band = low headroom)
        furnace = b["furnace"]
        fy = L - furnace["gap_south"] - furnace["depth_ns"]
        for d in b.get("ducts", []):
            x1 = d["gap_west"]
            y1 = BD + d.get("stop_north", 0)
            self.rect(x1, y1, x1 + d["width"], fy, fill="#cfd8dc", stroke="#b0bec5", extra='opacity="0.6"')
        if b.get("ducts"):
            d0 = b["ducts"][0]
            self.text(d0["gap_west"] + d0["width"] / 2 + 13, BD + 40, f'ducts · {d0["bottom_height"]}" up', 9, "#607d8b",
                      rotate=-90, halo=True)

    def equipment(self):
        b, L, W, BD, BW = self.base, self.L, self.W, self.BD, self.BW
        furnace = b["furnace"]
        fy = L - furnace["gap_south"] - furnace["depth_ns"]
        bm = b["beam"]
        bx2 = W - BW - bm["gap_west_of_bumpout"]
        bcx = bx2 - bm["width"] / 2
        for p in bm.get("posts", []):
            cy = L - p["center_south"] if "center_south" in p else BD + p["center_north"]
            self.circle(bcx, cy, p["diameter"] + 2, fill="#555", stroke="#333")

        # equipment
        self.rect(furnace["gap_west"], fy, furnace["gap_west"] + furnace["width_ew"], fy + furnace["depth_ns"], fill="#eceff1", stroke="#777")
        self.text(furnace["gap_west"] + furnace["width_ew"] / 2, fy + furnace["depth_ns"] / 2, "Furnace", 9, "#444")
        wh = b["water_heater"]
        whc = (wh["gap_west"] + wh["diameter"] / 2, L - wh["gap_south"] - wh["diameter"] / 2)
        self.circle(*whc, wh["diameter"])
        self.text(*whc, "WH", 8, "#444")
        ep = b["electrical_panel"]
        px1 = W - ep["gap_east"] - ep["width"]
        self.rect(px1, L - ep.get("depth", 4), px1 + ep["width"], L, fill="#ffcc80", stroke="#e65100")
        self.text(px1 + ep["width"] / 2, L - 12, "Panel", 8, "#bf360c", halo=True)
        hidden = set(self.lay.get("hide_existing", []))
        for key, lbl in (("brine_tank", ""), ("softener_tank", "")):
            t = None if key in hidden else b.get(key)
            if t:
                self.circle(W - t["gap_east"] - t["diameter"] / 2, L - t["gap_south"] - t["diameter"] / 2, t["diameter"], fill="#e3f2fd")
        if "brine_tank" in b and "brine_tank" not in hidden:
            t = b["brine_tank"]
            self.text(W - t["gap_east"] - t["diameter"] / 2, L - t["gap_south"] + 6, "Softener", 8, "#1565c0", halo=True)
        for key in ("sewer_pipe_1", "sewer_pipe_2"):
            t = b.get(key)
            if t:
                cx = t["gap_west"] + t["diameter"] / 2 if "gap_west" in t else W - t["gap_east"] - t["diameter"] / 2
                self.circle(cx, L - t["gap_south"] - t["diameter"] / 2, t["diameter"] + 1, fill="#6d4c41", stroke="#3e2723")
        fd = b.get("floor_drain")
        if fd:
            self.circle(W - fd["gap_east"] - fd["diameter"] / 2, fd["gap_north"] + fd["diameter"] / 2, fd["diameter"], fill="#fff", stroke="#333")

    def shell(self):
        b, L, W, BD, BW = self.base, self.L, self.W, self.BD, self.BW
        # stairs, outside the west wall
        st = b["stairs"]
        sy1 = BD + st.get("gap_north", 0)
        sy2 = sy1 + st["opening_width"]
        run = 48
        self.rect(-run, sy1, 0, sy2, fill="#f5f5f5", stroke="#999")
        for i in range(1, 6):
            xx = -run + i * run / 6
            self.add(f'<line x1="{self.X(xx):.1f}" y1="{self.Y(sy1):.1f}" x2="{self.X(xx):.1f}" y2="{self.Y(sy2):.1f}" stroke="#bbb"/>')
        self.text(-run / 2, sy2 + 8, "Stairs", 9, "#555")

        # outline walls
        self.add(f'<polygon points="{self.outline_pts_px()}" fill="none" stroke="#424242" stroke-width="7" stroke-linejoin="miter"/>')
        # stair opening
        self.wall_gap("v", 0, sy1, sy2, 9)
        self.text(W + 4, L / 2 + 50, "garage side", 9, "#999", rotate=90)

        for w in b.get("windows", []):
            self.window(w["wall"], w, existing=True)

    def beam(self):
        b, L, W, BD, BW = self.base, self.L, self.W, self.BD, self.BW
        bm = b["beam"]
        bx = W - BW - bm["gap_west_of_bumpout"] - bm["width"] / 2
        self.add(f'<line x1="{self.X(bx):.1f}" y1="{self.Y(BD):.1f}" x2="{self.X(bx):.1f}" '
                 f'y2="{self.Y(L):.1f}" stroke="#8d6e63" stroke-width="{bm["width"] * S:.1f}" stroke-dasharray="10 6" opacity="0.45"/>')

    def items(self):
        for it in self.lay.get("items", []):
            if "rect" in it:
                x1, y1, x2, y2 = it["rect"]
                self.rect(x1, y1, x2, y2, fill=it.get("fill", "#fff"), stroke="#666", sw=1.2)
                cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            else:
                cx, cy = it["center"]
                self.circle(cx, cy, it["diameter"], fill=it.get("fill", "#fff"), stroke="#666")
            if it.get("label"):
                rot = -90 if "rect" in it and (it["rect"][3] - it["rect"][1]) > 1.6 * (it["rect"][2] - it["rect"][0]) else None
                self.text(cx, cy, it["label"], it.get("size", 8), "#444", rotate=rot)

    def outline_pts_px(self):
        L, W, BD, BW = self.L, self.W, self.BD, self.BW
        pts = [(0, BD), (W - BW, BD), (W - BW, 0), (W, 0), (W, L), (0, L)]
        return " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)

    def wall_gap(self, wall, at, a, b, thick_px):
        h = thick_px / 2 / S
        if wall == "v":
            self.rect(at - h, a, at + h, b, fill="#fff", stroke="none")
        else:
            self.rect(a, at - h, b, at + h, fill="#fff", stroke="none")

    def window(self, wall, w, existing=False):
        L, W = self.L, self.W
        if "from" in w:
            a, b = w["from"], w["to"]
        elif "gap_east" in w:
            a = W - w["gap_east"] - w["width"]
            b = a + w["width"]
        else:
            a = w["gap_west"]
            b = a + w["width"]
        at = {"south": L, "east": W, "west": 0}.get(wall, w.get("y", 0))
        color = "#90caf9" if existing else "#1e88e5"
        if wall in ("east", "west"):
            self.add(f'<rect x="{self.X(at) - 4:.1f}" y="{self.Y(a):.1f}" width="8" height="{(b - a) * S:.1f}" fill="{color}" stroke="#0d47a1"/>')
        else:
            self.add(f'<rect x="{self.X(a):.1f}" y="{self.Y(at) - 4:.1f}" width="{(b - a) * S:.1f}" height="8" fill="{color}" stroke="#0d47a1"/>')
        if not existing:
            well = w.get("well_depth", 0)
            if well:
                sign = -1 if wall == "north" else 1
                y2 = at + sign * well
                self.add(f'<rect x="{self.X(a - 6):.1f}" y="{self.Y(min(at, y2)):.1f}" width="{(b - a + 12) * S:.1f}" '
                         f'height="{well * S:.1f}" fill="none" stroke="#1e88e5" stroke-dasharray="4 3"/>')
            lbl = w.get("label", "Egress window")
            ly = at - (w.get("well_depth", 0) + 6 if wall == "north" else -14)
            self.text((a + b) / 2, ly, lbl, 9, "#1565c0", weight="bold", halo=True)
        elif w.get("sill_height"):
            self.text((a + b) / 2, at + 12, f'window · sill {w["sill_height"]}"', 8, "#1565c0")

    # ---- the layout ----
    def layout(self):
        lay = self.lay
        rooms = lay.get("rooms", [])
        info = []
        for i, r in enumerate(rooms):
            if "rect" in r:
                x1, y1, x2, y2 = r["rect"]
                pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
                size = f"{ftin(abs(x2 - x1))} × {ftin(abs(y2 - y1))}"
            else:
                pts = [tuple(p) for p in r["poly"]]
                size = ""
            area = poly_area(pts) / 144
            fill = r.get("color", PALETTE[i % len(PALETTE)])
            self.poly(pts, fill, GREEN, 4, 'fill-opacity="0.8"')
            info.append((r, pts, size, area))
        self.info = info

    def openings(self):
        lay = self.lay
        for d in lay.get("doors", []):
            self.door(d)
        for w in lay.get("windows", []):
            self.window(w.get("wall", "north"), w)

    def labels(self):
        lay = self.lay
        for r, pts, size, area in self.info:
            cx, cy = r.get("label_at", centroid(pts))
            fs = r.get("size", 12)
            self.text(cx, cy - 7 / S, r["name"], fs, "#1b5e20", "bold", halo=True)
            sub = " · ".join(s for s in (size if r.get("show_dims", True) else "", f"{area:.0f} sq ft") if s) if r.get("show_size", True) else ""
            if sub:
                self.text(cx, cy + 8 / S, sub, 9, "#33691e", halo=True)
            if r.get("note"):
                self.text(cx, cy + 20 / S, r["note"], 8, "#555", halo=True)
        for n in lay.get("labels", []):
            self.text(n["at"][0], n["at"][1], n["text"], n.get("size", 10), n.get("color", "#555"),
                      rotate=n.get("rotate"), halo=True)

    def door(self, d):
        """A gap in a wall with a thin swing arc. wall 'v' runs N-S at x=at; 'h' runs E-W at y=at.
        swing: 'n', 's', 'e' or 'w' (which side it opens into); hinge: 'start' or 'end'; or kind='opening'."""
        a, b = d["from"], d["to"]
        at, w = d["at"], b - a
        t = 3
        if d["wall"] == "v":
            self.rect(at - t, a, at + t, b, fill="#fff", stroke="none")
        else:
            self.rect(a, at - t, b, at + t, fill="#fff", stroke="none")
        if d.get("kind") == "opening":
            return
        if d.get("kind") == "bifold":
            n, dep = 4, 5
            pts = []
            for i in range(n + 1):
                s = a + w * i / n
                off = (dep if i % 2 else 0) * (1 if d.get("swing", "s") in ("s", "e") else -1)
                pts.append((at + off, s) if d["wall"] == "v" else (s, at + off))
            p = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)
            self.add(f'<polyline points="{p}" fill="none" stroke="{GREEN}" stroke-width="1.5"/>')
            return
        sw = d.get("swing")
        if not sw:
            return
        hinge = a if d.get("hinge", "start") == "start" else b
        free = b if hinge == a else a
        sgn = 1 if sw in ("s", "e") else -1
        if d["wall"] == "v":
            hx, hy = at, hinge
            ox, oy = at + sgn * w, hinge          # door leaf open, perpendicular
            fx, fy = at, free
        else:
            hx, hy = hinge, at
            ox, oy = hinge, at + sgn * w
            fx, fy = free, at
        r = w * S
        # sweep direction: pick so the arc bulges away from the hinge
        cross = (ox - hx) * (fy - hy) - (oy - hy) * (fx - hx)
        sweep = 1 if cross > 0 else 0
        self.add(f'<path d="M{self.X(ox):.1f},{self.Y(oy):.1f} A{r:.1f},{r:.1f} 0 0 {sweep} {self.X(fx):.1f},{self.Y(fy):.1f}" '
                 f'fill="none" stroke="{GREEN}" stroke-width="0.8" stroke-dasharray="3 2"/>')
        self.add(f'<line x1="{self.X(hx):.1f}" y1="{self.Y(hy):.1f}" x2="{self.X(ox):.1f}" y2="{self.Y(oy):.1f}" stroke="{GREEN}" stroke-width="2"/>')

    def frame(self):
        lay = self.lay
        self.text(0, -MT / S + 18 / S, lay.get("title", "SKETCH"), 18, "#222", "bold", anchor="start")
        if lay.get("subtitle"):
            self.text(0, -MT / S + 40 / S, lay["subtitle"], 11, "#555", anchor="start")
        # scale bar: 4 ft
        y = self.L + 24
        self.add(f'<line x1="{self.X(0):.1f}" y1="{self.Y(y):.1f}" x2="{self.X(48):.1f}" y2="{self.Y(y):.1f}" stroke="#333" stroke-width="2"/>')
        for x in (0, 12, 24, 36, 48):
            self.add(f'<line x1="{self.X(x):.1f}" y1="{self.Y(y) - 4:.1f}" x2="{self.X(x):.1f}" y2="{self.Y(y) + 4:.1f}" stroke="#333"/>')
        self.text(52, y, "4 ft · grid is 1 ft", 9, "#555", anchor="start")
        # north arrow
        nx, ny = self.W + 8, -8
        self.add(f'<path d="M{self.X(nx):.1f},{self.Y(ny) - 16:.1f} l-6,14 h12 z" fill="#333"/>')
        self.text(nx, ny + 6, "N", 10, "#333", "bold")
        self.text(self.W, y, "sketch · not for construction", 9, "#999", anchor="end")

    def svg(self):
        self.existing()      # grid, ducts
        self.layout()        # room fills and their walls
        self.beam()
        self.shell()         # stairs, outside walls, existing window
        self.equipment()     # furnace, water heater, panel, softener, drains, posts
        self.items()         # new fixtures and furniture
        self.openings()      # doors and new windows
        self.labels()
        self.frame()
        w = ML + self.W * S + MR
        h = MT + self.L * S + MB
        body = "\n".join(self.out)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}" '
                f'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#fff"/>\n{body}\n</svg>\n')


def find_chrome():
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    here = Path(__file__).resolve().parent
    lay_path = Path(args[0]).resolve() if args else here / "sketch.toml"
    lay = tomllib.loads(lay_path.read_text())
    base_path = (lay_path.parent / lay.get("baseline", "../../../../house/basement/basement.toml")).resolve()
    base = tomllib.loads(base_path.read_text())
    sk = Sketch(base, lay)
    svg = sk.svg()
    out = lay_path.with_suffix(".svg")
    out.write_text(svg)
    print("wrote", out)
    if "--png" in sys.argv:
        chrome = find_chrome()
        if not chrome:
            print("no Chrome found; skipped the PNG")
            return
        w = int(ML + sk.W * S + MR)
        h = int(MT + sk.L * S + MB)
        png = out.with_suffix(".png")
        subprocess.run([chrome, "--headless", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}",
                        f"--window-size={w},{h}", "--force-device-scale-factor=2", out.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("wrote", png)


if __name__ == "__main__":
    main()
