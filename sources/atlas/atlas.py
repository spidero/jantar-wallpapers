"""Atlas wallpaper set: maps of Europe drawn from Natural Earth data.

python3 -I atlas.py NE_DIR OUTDIR
NE_DIR holds the Natural Earth 1:10m GeoJSON files (see README); writes OUTDIR/atlas-<n>.svg.
Language-neutral: Latin names, numbers and pictures only.
"""
import json, math, os, sys

W, H = 3840, 2160
LAT0, LON0 = math.radians(52.0), math.radians(15.0)
SCALE = 3600.0
CX, CY = 2060.0, 900.0
KM = SCALE / 6371.0
BOX = (-32.0, 25.0, 60.0, 74.0)
WIDE = (-75.0, 10.0, 80.0, 86.0)  # for layers that must reach the frame corners


def set_view(lat0, lon0, scale, cx, cy):
    global LAT0, LON0, SCALE, CX, CY, KM
    LAT0, LON0, SCALE, CX, CY = math.radians(lat0), math.radians(lon0), scale, cx, cy
    KM = SCALE / 6371.0


def proj(lon, lat):
    """Lambert azimuthal equal-area, unit sphere, scaled to the canvas."""
    l, p = math.radians(lon) - LON0, math.radians(lat)
    k = math.sqrt(2 / (1 + math.sin(LAT0) * math.sin(p) + math.cos(LAT0) * math.cos(p) * math.cos(l)))
    x = k * math.cos(p) * math.sin(l)
    y = k * (math.cos(LAT0) * math.sin(p) - math.sin(LAT0) * math.cos(p) * math.cos(l))
    return CX + x * SCALE, CY - y * SCALE


def clip_ring(ring, box=BOX):
    """Sutherland-Hodgman clip of a lon/lat ring to the box."""
    x0, y0, x1, y1 = box
    edges = [(lambda p: p[0] >= x0, lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]))),
             (lambda p: p[0] <= x1, lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]))),
             (lambda p: p[1] >= y0, lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0)),
             (lambda p: p[1] <= y1, lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1))]
    pts = [tuple(p[:2]) for p in ring]
    for inside, cut in edges:
        if not pts:
            break
        out = []
        prev = pts[-1]
        for cur in pts:
            if inside(cur):
                if not inside(prev):
                    out.append(cut(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cut(prev, cur))
            prev = cur
        pts = out
    return pts


def ring_d(ring, close=True, minstep=1.6):
    pts, last = [], None
    for lo, la in ring:
        p = proj(lo, la)
        if last is None or abs(p[0] - last[0]) + abs(p[1] - last[1]) > minstep:
            pts.append(p)
            last = p
    if len(pts) < (3 if close else 2):
        return ""
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ("Z" if close else "")


def polygons(geom):
    if geom is None:
        return []
    return geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]


def lines(geom):
    if geom is None:
        return []
    return geom["coordinates"] if geom["type"] == "MultiLineString" else [geom["coordinates"]]


def area_d(polys, box=BOX):
    d = ""
    for poly in polys:
        for ring in poly:
            d += ring_d(clip_ring(ring, box))
    return d


# Borders as Poland sees them (Natural Earth's point-of-view file): Crimea is Ukraine. The default
# file draws de facto control and puts Crimea in Russia, which these maps leave out.
COUNTRIES = "ne_10m_admin_0_countries_pol"


def in_crimea(lon, lat):
    """Crimea (to the Kerch Strait), for data that still files it under Russia."""
    return 32.4 < lon < 36.65 and 44.3 < lat < 46.3


def read(ne, name):
    return json.load(open(os.path.join(ne, name + ".geojson")))["features"]


def europe(ne, russia_west=None):
    """Path of Europe's countries (Russia: only Kaliningrad, or everything west of russia_west° E),
    without the Atlantic islands; also the set of country codes."""
    eu, borders, codes = [], "", set()
    for f in read(ne, COUNTRIES):
        p = f["properties"]
        if p["CONTINENT"] != "Europe":
            continue
        codes.add(p["ADM0_A3"])
        keep = []
        for poly in polygons(f["geometry"]):
            outer = poly[0]
            if all(lo < -20 or la < 34 for lo, la in outer):
                continue
            if p["ADM0_A3"] == "RUS":
                if russia_west is None:
                    if not all(19 < lo < 23 and 54 < la < 56 for lo, la in outer):
                        continue
                else:
                    poly = [clip_ring(r, (BOX[0], BOX[1], russia_west, BOX[3])) for r in poly]
            keep.append(poly)
        d = area_d(keep)
        eu.append(d)
        borders += d
    return "".join(eu), codes


def smooth(points):
    """Catmull-Rom through projected points, as an SVG path."""
    pts = [proj(*p) for p in points]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def svg(defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{defs}</defs>{body}</svg>')


def vignette(color, inner=0.55, id_="vig"):
    return (f'<radialGradient id="{id_}" cx="0.54" cy="0.47" r="0.75"><stop offset="{inner}" stop-color="{color}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="1"/></radialGradient>',
            f'<rect width="{W}" height="{H}" fill="url(#{id_})"/>')


SANS = 'font-family="Noto Sans"'
SERIF = 'font-family="Noto Serif" font-style="italic"'


class Card:
    """The right-hand card: a Latin title, then rows added top to bottom."""

    def __init__(self, t, title, h, x0=3130, w=600, bottom=1960):
        self.t, self.x0, self.w = t, x0, w
        self.y0 = bottom - h
        self.y = self.y0 + 110
        self.body = (f'<rect x="{x0}" y="{self.y0}" width="{w}" height="{h}" rx="28" fill="{t["card"]}" '
                     f'fill-opacity="{t["alpha"]}" stroke="{t["line"]}" stroke-width="2"/>'
                     f'<text x="{x0 + w / 2}" y="{self.y}" {SANS} font-size="44" letter-spacing="10" '
                     f'fill="{t["text"]}" text-anchor="middle">{title}</text>')
        self.y += 50

    def rule(self):
        self.y += 10
        self.body += (f'<line x1="{self.x0 + 50}" y1="{self.y}" x2="{self.x0 + self.w - 50}" y2="{self.y}" '
                      f'stroke="{self.t["line"]}" stroke-width="2"/>')
        self.y += 40

    def add(self, svg_, height):
        self.body += svg_
        self.y += height

    def bars(self, rows, unit_fmt, bar_color):
        """rows: (latin name, value); a bar chart with values."""
        t, x0 = self.t, self.x0
        top = max(v for _, v in rows)
        lx, bx, bw = x0 + 60, x0 + 255, 165
        for name, v in rows:
            y = self.y
            self.body += (f'<text x="{lx}" y="{y + 10}" {SERIF} font-size="29" fill="{t["text"]}">{name}</text>'
                          f'<rect x="{bx}" y="{y - 9}" width="{bw * v / top:.1f}" height="16" rx="8" fill="{bar_color}"/>'
                          f'<text x="{x0 + self.w - 55}" y="{y + 10}" {SANS} font-size="25" fill="{t["muted"]}" '
                          f'text-anchor="end">{unit_fmt(v)}</text>')
            self.y += 50
        self.y -= 10


def thousands(n):
    s = f"{n:,}".replace(",", " ")
    return s


def label(lon, lat, text, color, size=30, spacing=6, opacity=1.0, rotate=0, anchor="middle"):
    x, y = proj(lon, lat)
    return (f'<text x="{x:.0f}" y="{y:.0f}" {SERIF} font-size="{size}" letter-spacing="{spacing}" fill="{color}" '
            f'opacity="{opacity}" text-anchor="{anchor}" transform="rotate({rotate} {x:.0f} {y:.0f})">{text}</text>')


# ---------------------------------------------------------------- 1. Rivers

def rivers(ne):
    eu, _ = europe(ne)
    t = dict(card="#07131d", alpha=0.78, line="#1f3a4c", text="#dcefff", muted="#86a6bd", accent="#6fd3ff")
    strokes = {}
    for name in ("ne_10m_rivers_lake_centerlines_scale_rank", "ne_10m_rivers_europe"):
        for f in read(ne, name):
            p = f["properties"]
            if p.get("featurecla") not in ("River", "Lake Centerline"):
                continue
            rank = p.get("scalerank") or 12
            wdt = max(0.9, 5.2 - 0.38 * rank)
            key = round(wdt, 1)
            for ln in lines(f["geometry"]):
                if not any(BOX[0] < lo < BOX[2] and BOX[1] < la < BOX[3] for lo, la, *_ in ln):
                    continue
                d = ring_d([tuple(q[:2]) for q in ln], close=False, minstep=2.0)
                if d:
                    strokes.setdefault(key, []).append(d)
    lakes = ""
    for name in ("ne_10m_lakes", "ne_10m_lakes_europe"):
        for f in read(ne, name):
            lakes += area_d(polygons(f["geometry"]))
    river_svg = ""
    for wdt in sorted(strokes):
        op = min(1.0, 0.45 + wdt / 6)
        river_svg += (f'<path d="{"".join(strokes[wdt])}" fill="none" stroke="#6fd3ff" stroke-width="{wdt}" '
                      f'stroke-linecap="round" stroke-linejoin="round" opacity="{op:.2f}"/>')
    defs = (f'<clipPath id="eu"><path d="{eu}"/></clipPath>'
            '<filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="6"/></filter>')
    vd, vb = vignette("#03080d")
    card = Card(t, "FLUMINA", 650)
    card.add(f'<text x="{card.x0 + card.w / 2}" y="{card.y}" {SERIF} font-size="30" fill="{t["muted"]}" '
             f'text-anchor="middle">Europae</text>', 40)
    card.rule()
    card.bars([("Danubius", 2850), ("Borysthenes", 2201), ("Rhenus", 1233), ("Albis", 1094),
               ("Vistula", 1047), ("Tagus", 1007), ("Liger", 1006), ("Viadrus", 840)],
              lambda v: f"{thousands(v)} km", t["accent"])
    names = (label(20.5, 44.9, "Danubius", "#a9e6ff", 30, 6, 0.9, -8)
             + label(31.5, 49.6, "Borysthenes", "#a9e6ff", 30, 6, 0.9, 30)
             + label(7.0, 50.3, "Rhenus", "#a9e6ff", 26, 5, 0.85, -60)
             + label(19.6, 52.5, "Vistula", "#a9e6ff", 26, 5, 0.85, -70)
             + label(11.2, 52.9, "Albis", "#a9e6ff", 26, 5, 0.85, -40)
             + label(-5.0, 39.4, "Tagus", "#a9e6ff", 26, 5, 0.85, 0)
             + label(0.6, 47.0, "Liger", "#a9e6ff", 26, 5, 0.85, 0))
    body = (f'<rect width="{W}" height="{H}" fill="#050c14"/>'
            f'<path d="{eu}" fill="#0a1824" stroke="#1d3446" stroke-width="1.4" stroke-linejoin="round"/>'
            f'<g clip-path="url(#eu)"><g filter="url(#glow)" opacity="0.7">{river_svg}</g>{river_svg}'
            f'<path d="{lakes}" fill="#6fd3ff" opacity="0.8"/></g>' + names + vb + card.body)
    return svg(defs + vd, body)


# ---------------------------------------------------------------- 2. Night

LATIN_CITIES = {"Paris": "Lutetia", "London": "Londinium", "Madrid": "Matritum", "Barcelona": "Barcino",
                "Berlin": "Berolinum", "Rome": "Roma", "Athens": "Athenae", "Milan": "Mediolanum"}


def night(ne):
    eu, codes = europe(ne)
    t = dict(card="#0b0a0c", alpha=0.8, line="#2e2a26", text="#f3e6d0", muted="#a89a86", accent="#ffbe5c")
    places = []
    for f in read(ne, "ne_10m_populated_places_simple"):
        p = f["properties"]
        lo, la = p["longitude"], p["latitude"]
        country = "UKR" if in_crimea(lo, la) else p["adm0_a3"]
        if country not in codes:
            continue
        if country == "RUS" and not (19 < lo < 23 and 54 < la < 56):
            continue
        if lo < -20 or la < 34:
            continue
        places.append((max(p["pop_max"], 1), lo, la, p["name"]))
    places.sort()
    lights = ""
    for pop, lo, la, _ in places:
        x, y = proj(lo, la)
        r = 2.2 + math.sqrt(pop) / 95
        lights += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 4.2:.1f}" fill="url(#halo)" opacity="{min(1, 0.35 + pop / 4e6):.2f}"/>')
    cores = ""
    for pop, lo, la, _ in places:
        x, y = proj(lo, la)
        r = 1.6 + math.sqrt(pop) / 330
        cores += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#fff1d2"/>'
    defs = ('<radialGradient id="halo"><stop offset="0" stop-color="#ffd58a" stop-opacity="0.95"/>'
            '<stop offset="0.25" stop-color="#ffab3d" stop-opacity="0.5"/><stop offset="1" stop-color="#ff8a1a" stop-opacity="0"/></radialGradient>')
    vd, vb = vignette("#000000")
    top = [(LATIN_CITIES[n], pop) for pop, _, _, n in sorted(places, reverse=True) if n in LATIN_CITIES][:8]
    card = Card(t, "NOCTU", 820)
    card.add(f'<text x="{card.x0 + card.w / 2}" y="{card.y}" {SERIF} font-size="30" fill="{t["muted"]}" '
             f'text-anchor="middle">Europa</text>', 40)
    card.rule()
    card.bars(top, lambda v: f"{v / 1e6:.1f} M".replace(".", ","), t["accent"])
    card.rule()
    # Size legend: 10^5, 10^6, 10^7 inhabitants.
    lx = card.x0 + 100
    for i, pop in enumerate((1e5, 1e6, 1e7)):
        x = lx + i * 190
        r = 2.2 + math.sqrt(pop) / 95
        card.body += (f'<circle cx="{x}" cy="{card.y + 20}" r="{r * 4.2 * 0.5:.1f}" fill="url(#halo)"/>'
                      f'<circle cx="{x}" cy="{card.y + 20}" r="{1.6 + math.sqrt(pop) / 330:.1f}" fill="#fff1d2"/>'
                      f'<text x="{x + 34}" y="{card.y + 31}" {SANS} font-size="30" fill="{t["muted"]}">10'
                      f'<tspan dy="-12" font-size="20">{5 + i}</tspan></text>')
    body = (f'<rect width="{W}" height="{H}" fill="#060608"/>'
            f'<path d="{eu}" fill="#0f0f13" stroke="#24232a" stroke-width="1.4" stroke-linejoin="round"/>'
            + lights + cores + vb + card.body)
    return svg(defs + vd, body)


# ---------------------------------------------------------------- 3. Hansa

# Kontors (the four foreign offices) and member towns, Latin names.
KONTORS = [("Londinium", -0.09, 51.51, "n"), ("Brugae", 3.22, 51.21, "s"), ("Bergae", 5.32, 60.39, "w"),
           ("Novogardia", 31.27, 58.52, "s")]
TOWNS = [("Lubeca", 10.69, 53.87, "e", True), ("Hamburgum", 9.99, 53.55, "w", False), ("Brema", 8.80, 53.08, "w", False),
         ("Colonia", 6.96, 50.94, "w", False), ("Gedanum", 18.65, 54.35, "s", False), ("Riga", 24.11, 56.95, "e", False),
         ("Revalia", 24.75, 59.44, "n", False), ("Visbia", 18.29, 57.64, "w", False), ("Holmia", 18.07, 59.33, "w", False),
         ("Regiomontium", 20.51, 54.71, "e", False), ("Stralesunda", 13.09, 54.31, "n", False), ("Thorunium", 18.60, 53.01, "e", False),
         ("Cracovia", 19.94, 50.06, "e", False), ("Tremonia", 7.47, 51.51, "w", False), ("Luneburgum", 10.41, 53.25, "s", False),
         ("Sedinum", 14.55, 53.43, "s", False),          ("Dorpatum", 26.72, 58.38, "e", False)]
SEA = [
    [(-0.09, 51.51), (1.3, 51.45), (2.6, 51.55), (3.22, 51.30)],
    [(3.22, 51.30), (4.2, 52.4), (6.5, 53.9), (8.3, 54.1), (9.99, 53.55)],
    [(10.69, 53.87), (11.6, 54.45), (12.7, 55.4), (12.6, 56.1), (12.0, 56.6), (11.3, 57.3), (10.4, 57.9), (9.4, 58.0), (7.0, 57.75), (5.0, 58.7), (4.7, 59.8), (5.32, 60.39)],
    [(10.69, 53.87), (12.6, 54.6), (15.5, 55.2), (17.5, 56.6), (18.29, 57.64)],
    [(18.29, 57.64), (19.6, 58.4), (18.07, 59.33)],
    [(18.29, 57.64), (20.6, 57.75), (21.9, 57.9), (23.2, 57.6), (24.0, 57.15), (24.11, 56.95)],
    [(18.29, 57.64), (20.8, 58.9), (22.8, 59.6), (24.75, 59.44), (27.5, 60.0), (30.2, 59.95)],
    [(15.5, 55.2), (17.5, 55.0), (18.65, 54.35)],
]
LAND = [
    [(30.2, 59.95), (31.2, 59.95), (32.3, 60.05), (32.25, 59.6), (31.8, 59.0), (31.27, 58.52)],
    [(10.69, 53.87), (10.41, 53.25), (9.99, 53.55)],
    [(9.99, 53.55), (8.80, 53.08), (7.47, 51.51), (6.96, 50.94), (4.9, 50.85), (3.22, 51.21)],
    [(18.65, 54.35), (18.60, 53.01), (19.0, 51.6), (19.94, 50.06)],
    [(24.75, 59.44), (26.72, 58.38), (28.3, 58.0), (31.27, 58.52)],
]


def cog(x, y, k, color):
    """A cog, the Hanseatic ship."""
    return (f'<g transform="translate({x},{y}) scale({k})" fill="{color}">'
            '<path d="M-46,6 H46 L36,26 H-34Z"/><rect x="-2" y="-58" width="4" height="64"/>'
            '<path d="M-26,-52 Q0,-46 26,-52 L24,-6 Q0,-12 -24,-6Z" opacity="0.85"/>'
            '<path d="M-46,6 L-46,-8 H-30 V6Z M46,6 L46,-6 H32 V6Z"/>'
            '<path d="M2,-58 L18,-64 L2,-68Z"/></g>')


def hansa(ne):
    # Closer: the Baltic and the North Sea.
    set_view(56.0, 14.0, 8200.0, 1720.0, 1000.0)
    eu, _ = europe(ne, russia_west=50.0)
    t = dict(card="#fbf5e8", alpha=0.9, line="#d8c9ac", text="#4b3620", muted="#8a7458", accent="#a3471b")
    ink = "#6b4a2a"
    sea = "".join(f'<path d="{smooth(r)}" fill="none" stroke="{t["accent"]}" stroke-width="4" stroke-dasharray="14 10" stroke-linecap="round"/>' for r in SEA)
    land = "".join(f'<path d="{smooth(r)}" fill="none" stroke="{ink}" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round" opacity="0.8"/>' for r in LAND)
    marks = ""
    off = {"n": (0, -26, "middle"), "s": (0, 46, "middle"), "e": (24, 10, "start"), "w": (-24, 10, "end")}
    for name, lo, la, side, capital in TOWNS:
        x, y = proj(lo, la)
        dx, dy, anc = off[side]
        r = 13 if capital else 8
        marks += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fbf5e8" stroke="{ink}" stroke-width="3.5"/>'
        if capital:
            marks += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{t["accent"]}"/>'
        size = 40 if capital else 30
        bold = ' font-weight="bold"' if capital else ""
        marks += (f'<text x="{x + dx * (1.3 if capital else 1):.0f}" y="{y + dy:.0f}" {SERIF} font-size="{size}" '
                  f'fill="{ink}" text-anchor="{anc}"{bold}>{name}</text>')
    for name, lo, la, side in KONTORS:
        x, y = proj(lo, la)
        dx, dy, anc = off[side]
        marks += (f'<rect x="{x - 15:.1f}" y="{y - 15:.1f}" width="30" height="30" fill="{t["accent"]}" '
                  f'stroke="#fbf5e8" stroke-width="3" transform="rotate(45 {x:.1f} {y:.1f})"/>'
                  f'<text x="{x + dx * 1.4:.0f}" y="{y + dy + (8 if side == "s" else 0):.0f}" {SANS} font-size="27" letter-spacing="4" '
                  f'fill="{t["accent"]}" text-anchor="{anc}">{name.upper()}</text>')
    seas = (label(19.2, 55.75, "Mare Balticum", "#7f8f96", 52, 16, 0.9, -18)
            + label(3.6, 56.2, "Mare Germanicum", "#7f8f96", 52, 16, 0.9, -10))
    card = Card(t, "HANSA", 650)
    card.add(cog(card.x0 + card.w / 2, card.y + 70, 1.5, ink), 150)
    card.add(f'<text x="{card.x0 + card.w / 2}" y="{card.y}" {SERIF} font-size="38" fill="{t["text"]}" '
             f'text-anchor="middle">MCCCLVI – MDCLXIX</text>', 30)
    card.rule()
    lx = card.x0 + 70
    rows = [(f'<rect x="{lx + 15}" y="{card.y - 15}" width="30" height="30" fill="{t["accent"]}" transform="rotate(45 {lx + 30} {card.y})"/>', "KONTOR"),
            (f'<circle cx="{lx + 30}" cy="{card.y + 65}" r="9" fill="#fbf5e8" stroke="{ink}" stroke-width="3.5"/>', "CIVITAS"),
            (f'<line x1="{lx}" y1="{card.y + 130}" x2="{lx + 60}" y2="{card.y + 130}" stroke="{t["accent"]}" stroke-width="4" stroke-dasharray="14 10"/>', "MARE"),
            (f'<line x1="{lx}" y1="{card.y + 195}" x2="{lx + 60}" y2="{card.y + 195}" stroke="{ink}" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round"/>', "TERRA")]
    for i, (sym, word) in enumerate(rows):
        card.body += sym + (f'<text x="{lx + 110}" y="{card.y + 11 + 65 * i}" {SANS} font-size="29" letter-spacing="5" '
                            f'fill="{t["text"]}">{word}</text>')
    vd, vb = vignette("#e8dcc4", inner=0.6)
    defs = ('<filter id="sh" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="12"/></filter>'
            '<pattern id="hatch" width="18" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">'
            '<line x1="0" y1="0" x2="0" y2="18" stroke="#9fb3b8" stroke-width="1.4" opacity="0.35"/></pattern>')
    body = (f'<rect width="{W}" height="{H}" fill="#eef0ea"/><rect width="{W}" height="{H}" fill="url(#hatch)"/>'
            f'<path d="{eu}" fill="#7d6644" opacity="0.25" transform="translate(5,10)" filter="url(#sh)"/>'
            f'<path d="{eu}" fill="#f7efdc" stroke="#b9a27c" stroke-width="1.6" stroke-linejoin="round"/>'
            + seas + land + sea + marks + vb + card.body)
    set_view(52.0, 15.0, 3600.0, 2060.0, 900.0)
    return svg(defs + vd, body)


# ---------------------------------------------------------------- 4. Seas

DEPTHS = [(0, "L_0", "#1d6f8f"), (200, "K_200", "#185f7e"), (1000, "J_1000", "#134f6d"), (2000, "I_2000", "#0f405d"),
          (3000, "H_3000", "#0c344f"), (4000, "G_4000", "#092942"), (5000, "F_5000", "#061f36")]


def seas(ne):
    eu, _ = europe(ne)
    t = dict(card="#061626", alpha=0.82, line="#1d3d55", text="#e2f1f6", muted="#8db3c4", accent="#e6c27a")
    layers = ""
    for depth, name, color in DEPTHS:
        d = ""
        for f in read(ne, "ne_10m_bathymetry_" + name):
            d += area_d(polygons(f["geometry"]), WIDE)
        layers += f'<path d="{d}" fill="{color}" fill-rule="evenodd"/>'
    # Land outside Europe, dim, so Africa and Asia do not read as sea.
    other = ""
    for f in read(ne, COUNTRIES):
        if f["properties"].get("CONTINENT") != "Europe" or f["properties"].get("ADM0_A3") == "RUS":
            other += area_d(polygons(f["geometry"]), WIDE)
    lab = "#9fd0de"
    names = (label(-17.5, 47.0, "Oceanus Atlanticus", lab, 46, 16, 0.75, -8)
             + label(4.0, 56.3, "Mare Germanicum", lab, 34, 10, 0.8, -10)
             + label(19.6, 56.2, "Mare Balticum", lab, 34, 10, 0.8, -25)
             + label(3.6, 37.4, "Mare Internum", lab, 40, 14, 0.8, -3)
             + label(16.7, 36.2, "Mare Ionium", lab, 30, 8, 0.75, 0)
             + label(14.0, 43.4, "Mare Hadriaticum", lab, 26, 6, 0.75, -38)
             + label(12.3, 39.6, "Mare Tyrrhenum", lab, 26, 6, 0.75, -30)
             + label(25.0, 38.8, "Mare Aegaeum", lab, 26, 6, 0.75, -70)
             + label(34.5, 43.3, "Pontus Euxinus", lab, 34, 10, 0.8, -6)
             + label(-6.5, 45.6, "Sinus Cantabricus", lab, 26, 6, 0.75, -6))
    pins = ""
    for lo, la, txt in ((21.13, 36.57, "−5 267 m"), (18.27, 58.63, "−459 m")):
        x, y = proj(lo, la)
        pins += (f'<path transform="translate({x:.1f},{y:.1f})" d="M-11,-16 H11 L0,4Z" fill="{t["accent"]}"/>'
                 f'<text x="{x + 20:.0f}" y="{y - 2:.0f}" {SANS} font-size="27" fill="{t["accent"]}">{txt}</text>')
    card = Card(t, "MARIA", 610)
    card.add(f'<text x="{card.x0 + card.w / 2}" y="{card.y}" {SERIF} font-size="30" fill="{t["muted"]}" '
             f'text-anchor="middle">Europae</text>', 40)
    card.rule()
    # Depth scale.
    sx, sw = card.x0 + 60, (card.w - 120) / len(DEPTHS)
    for i, (depth, _, color) in enumerate(DEPTHS):
        card.body += (f'<rect x="{sx + i * sw:.1f}" y="{card.y}" width="{sw:.1f}" height="44" fill="{color}" stroke="{t["line"]}" stroke-width="1"/>'
                      f'<text x="{sx + i * sw:.1f}" y="{card.y + 84}" {SANS} font-size="22" fill="{t["muted"]}" '
                      f'text-anchor="middle">{depth}</text>')
    card.body += f'<text x="{sx + len(DEPTHS) * sw:.1f}" y="{card.y + 84}" {SANS} font-size="22" fill="{t["muted"]}" text-anchor="end">m</text>'
    card.y += 130
    card.rule()
    for (txt, val) in (("Mare Internum", "−5 267 m"), ("Mare Balticum", "−459 m")):
        card.body += (f'<path transform="translate({card.x0 + 80},{card.y - 8})" d="M-11,-16 H11 L0,4Z" fill="{t["accent"]}"/>'
                      f'<text x="{card.x0 + 120}" y="{card.y}" {SERIF} font-size="30" fill="{t["text"]}">{txt}</text>'
                      f'<text x="{card.x0 + card.w - 55}" y="{card.y}" {SANS} font-size="30" fill="{t["accent"]}" text-anchor="end">{val}</text>')
        card.y += 60
    # The Baltic is shallow: average depth.
    card.body += (f'<text x="{card.x0 + card.w - 55}" y="{card.y}" {SANS} font-size="30" fill="{t["muted"]}" text-anchor="end">Ø 55 m</text>')
    vd, vb = vignette("#020a12", inner=0.6)
    body = (f'<rect width="{W}" height="{H}" fill="#0b1219"/>' + layers
            + f'<path d="{other}" fill="#12171d"/>'
            + f'<path d="{eu}" fill="#1b2026" stroke="#3f5562" stroke-width="1.4" stroke-linejoin="round"/>'
            + names + pins + vb + card.body)
    return svg(vd, body)


def main():
    ne, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for i, f in enumerate((rivers, night, hansa, seas), 1):
        open(os.path.join(out, f"atlas-{i}.svg"), "w").write(f(ne))


if __name__ == "__main__":
    main()
