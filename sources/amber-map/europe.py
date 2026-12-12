"""Amber map of Europe wallpapers: five styles from the same data.

python3 -I europe.py COUNTRIES.geojson OUTDIR
Writes OUTDIR/<style>.svg (and land-mask.svg for the dot/hex styles).
"""
import json, math, sys, os, subprocess

W, H = 3840, 2160
LAT0, LON0 = math.radians(52.0), math.radians(15.0)
SCALE = 3600.0          # px per unit of the unit-sphere LAEA
CX, CY = 2060.0, 900.0  # where (LON0, LAT0) lands; a little right, room for desktop icons

def proj(lon, lat):
    l, p = math.radians(lon) - LON0, math.radians(lat)
    k = math.sqrt(2.0 / (1.0 + math.sin(LAT0) * math.sin(p) + math.cos(LAT0) * math.cos(p) * math.cos(l)))
    x = k * math.cos(p) * math.sin(l)
    y = k * (math.cos(LAT0) * math.sin(p) - math.sin(LAT0) * math.cos(p) * math.cos(l))
    return CX + x * SCALE, CY - y * SCALE

KM = SCALE / 6371.0  # px per km near the centre

# Where amber is found: (lon, lat, radius km, strength 0..1).
AMBER = [
    (20.05, 54.90, 85, 1.00),   # Sambia peninsula, the largest deposit
    (18.75, 54.45, 75, 0.90),   # Gulf of Gdansk
    (17.30, 54.75, 55, 0.60),   # Polish coast, Leba
    (15.20, 54.20, 45, 0.45),   # Pomerania
    (21.60, 53.25, 60, 0.55),   # Kurpie
    (21.10, 55.70, 65, 0.75),   # Lithuanian coast, Curonian Spit
    (21.05, 56.70, 45, 0.45),   # Latvian coast
    (26.80, 51.40, 100, 0.72),  # Polesia (Rivne, Klesiv) and southern Belarus
    (8.20, 56.00, 65, 0.60),    # west Jutland
    (8.60, 54.60, 45, 0.45),    # North Frisia
    (5.80, 53.40, 35, 0.30),    # Frisian coast
    (12.30, 51.60, 40, 0.55),   # Bitterfeld
    (13.40, 55.40, 35, 0.35),   # Scania
    (1.40, 52.90, 35, 0.35),    # Norfolk coast
    (2.40, 49.30, 30, 0.35),    # Oise
    (26.70, 45.30, 40, 0.50),   # Buzau (rumanite)
    (14.90, 37.50, 35, 0.50),   # Simeto, Sicily (simetite)
    (-2.70, 42.65, 30, 0.45),   # Alava
    (-4.45, 43.30, 30, 0.40),   # El Soplao, Cantabria
    (-0.80, 40.90, 25, 0.30),   # Teruel
]

# The Amber Road, Sambia to Aquileia.
ROAD = [(20.20, 54.85), (18.65, 54.35), (18.08, 51.76), (17.03, 51.11), (16.60, 49.20),
        (16.86, 48.11), (16.59, 47.68), (16.62, 47.23), (15.87, 46.42), (14.50, 46.05), (13.37, 45.77)]

def load(path):
    out = []
    for f in json.load(open(path))["features"]:
        props = f["properties"]
        # Europe only; of Russia only the Kaliningrad oblast (the Sambia deposit).
        if props.get("CONTINENT") != "Europe":
            continue
        russia = props.get("ADM0_A3") == "RUS"
        eu = True
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            rings = []
            if russia and not all(19 < lo < 23 and 54 < la < 56 for lo, la in poly[0]):
                continue
            # Atlantic islands (Azores, Madeira, Canaries) would sit under the left card.
            if all(lo < -20 or la < 34 for lo, la in poly[0]):
                continue
            for ring in poly:
                if not any(-35 < lo < 75 and 25 < la < 82 for lo, la in ring):
                    continue
                pts, last = [], None
                for lo, la in ring:
                    p = proj(lo, la)
                    if last is None or abs(p[0] - last[0]) + abs(p[1] - last[1]) > 1.6:
                        pts.append(p)
                        last = p
                if len(pts) > 2:
                    rings.append(pts)
            if rings:
                out.append((rings, eu))
    return out

def path_d(polys):
    d = []
    for rings, _ in polys:
        for r in rings:
            d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in r) + "Z")
    return "".join(d)

def smooth(points):
    """A Catmull-Rom curve through the points as SVG cubic segments."""
    p = [proj(*q) for q in points]
    d = f"M{p[0][0]:.1f},{p[0][1]:.1f}"
    for i in range(len(p) - 1):
        p0, p1, p2 = p[max(i - 1, 0)], p[i], p[i + 1]
        p3 = p[min(i + 2, len(p) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d

def glows(color, alpha, grow=1.0, core=None, core_r=5.0):
    defs = f'<radialGradient id="glow"><stop offset="0" stop-color="{color}" stop-opacity="1"/>' \
           f'<stop offset="0.45" stop-color="{color}" stop-opacity="0.55"/>' \
           f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
    body = ""
    for lo, la, r, s in AMBER:
        x, y = proj(lo, la)
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * KM * 1.6 * grow:.1f}" fill="url(#glow)" opacity="{alpha * (0.35 + 0.65 * s):.2f}"/>'
    if core:
        for lo, la, r, s in AMBER:
            x, y = proj(lo, la)
            body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{core_r * (0.6 + 0.8 * s):.1f}" fill="{core}"/>'
    return defs, body

def road(color, width, dash, node_fill, node_stroke, node_r):
    s = f'<path d="{smooth(ROAD)}" fill="none" stroke="{color}" stroke-width="{width}" ' \
        f'stroke-linecap="round" stroke-dasharray="{dash}"/>'
    for lo, la in ROAD[1:]:
        x, y = proj(lo, la)
        s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node_r}" fill="{node_fill}" stroke="{node_stroke}" stroke-width="{width * 0.8:.1f}"/>'
    return s

def svg(defs, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">' \
           f'<defs>{defs}</defs>{body}</svg>'

def vignette(color, id_="vig", inner=0.55):
    return (f'<radialGradient id="{id_}" cx="0.54" cy="0.47" r="0.75"><stop offset="{inner}" stop-color="{color}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="1"/></radialGradient>',
            f'<rect width="{W}" height="{H}" fill="url(#{id_})"/>')

def graticule(color, width, opacity):
    s = ""
    for lon in range(-40, 71, 10):
        pts = [proj(lon, la / 2) for la in range(40, 166)]
        s += '<path d="M' + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>'
    for lat in range(30, 81, 10):
        pts = [proj(lo / 2, lat) for lo in range(-90, 151)]
        s += '<path d="M' + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>'
    return f'<g fill="none" stroke="{color}" stroke-width="{width}" opacity="{opacity}">{s}</g>'

def amber_level(x, y, spread=1.25):
    """0..1: how strongly a point lies in an amber area."""
    best = 0.0
    for lo, la, r, s in AMBER:
        ax, ay = proj(lo, la)
        d = math.hypot(x - ax, y - ay) / (r * KM * spread)
        if d < 1:
            best = max(best, s * (1 - d * d))
    return best

def mix(a, b, t):
    a, b = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))

# Legend card, bottom right over the Black Sea side: language-neutral (pictures, Latin, Greek, numbers)
# plus the word for amber in many European languages.
NAMES = [["bursztyn", "gintaras", "dzintars", "merevaik"],
         ["meripihka", "Bernstein", "rav", "bärnsten"],
         ["barnsteen", "jantar", "ambra", "ámbar"],
         ["ambre", "amber", "borostyán", "бурштин"]]

def stone(cx, cy, k=1.0):
    """A polished piece of amber with an insect inside."""
    d = ('<radialGradient id="stone" cx="0.42" cy="0.38" r="0.7"><stop offset="0" stop-color="#ffe6a3"/>'
         '<stop offset="0.35" stop-color="#ffb43c"/><stop offset="0.75" stop-color="#d9750f"/>'
         '<stop offset="1" stop-color="#8f3f06"/></radialGradient>'
         '<radialGradient id="stoneglow"><stop offset="0" stop-color="#ffb43c" stop-opacity="0.45"/>'
         '<stop offset="1" stop-color="#ffb43c" stop-opacity="0"/></radialGradient>')
    shape = "M-96,-18 C-92,-62 -40,-78 8,-74 C58,-70 100,-48 104,-6 C108,40 70,70 16,74 C-36,78 -100,54 -96,-18Z"
    bug = ('<g fill="#5a2603" stroke="#5a2603" opacity="0.62" transform="translate(-4,6) rotate(-18)">'
           '<ellipse rx="22" ry="6"/><circle cx="-25" cy="0" r="5.5"/>'
           '<ellipse cx="4" cy="-14" rx="20" ry="7" transform="rotate(-24 4 -14)" opacity="0.45" stroke="none"/>'
           '<ellipse cx="4" cy="14" rx="20" ry="7" transform="rotate(24 4 14)" opacity="0.45" stroke="none"/>'
           '<path d="M-8,4 l-10,16 M2,5 l2,18 M12,4 l14,14 M-8,-4 l-10,-16 M2,-5 l2,-18 M12,-4 l14,-14 M-30,-2 l-14,-10 M-30,2 l-14,10" fill="none" stroke-width="1.8"/></g>')
    b = (f'<g transform="translate({cx},{cy}) scale({k})">'
         f'<ellipse rx="170" ry="120" fill="url(#stoneglow)"/>'
         f'<path d="{shape}" fill="url(#stone)"/>' + bug +
         '<circle cx="46" cy="-30" r="4" fill="#fff3d0" opacity="0.6"/><circle cx="60" cy="22" r="2.5" fill="#fff3d0" opacity="0.5"/>'
         '<circle cx="-52" cy="30" r="3" fill="#fff3d0" opacity="0.45"/>'
         '<path d="M-70,-30 C-60,-56 -20,-64 14,-62" fill="none" stroke="#fffbe8" stroke-width="7" stroke-linecap="round" opacity="0.55"/>'
         f'<path d="{shape}" fill="none" stroke="#6e2e03" stroke-width="2" opacity="0.5"/></g>')
    return d, b

def legend(t, marker, road_sample):
    """t: card, line, text, muted, accent. marker(x, y) and road_sample(x, y) draw the style's own signs."""
    x0, y0, w, h = 3130, 1010, 600, 950
    cx = x0 + w / 2
    sd, sb = stone(cx, y0 + 150)
    font = 'font-family="Noto Sans"'
    serif = 'font-family="Noto Serif" font-style="italic"'
    b = (f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="28" fill="{t["card"]}" fill-opacity="{t["alpha"]}" '
         f'stroke="{t["line"]}" stroke-width="2"/>' + sb)
    # The word "amber" across Europe; the Czech one is this desktop's name.
    y = y0 + 320
    for row in NAMES:
        spans = " · ".join(f'<tspan fill="{t["accent"]}" font-weight="bold">{n}</tspan>' if n == "jantar" else n for n in row)
        b += f'<text x="{cx}" y="{y}" {serif} font-size="27" fill="{t["muted"]}" text-anchor="middle">{spans}</text>'
        y += 42
    y0 += 50  # everything below the four rows of names
    def rule(y):
        return f'<line x1="{x0 + 50}" y1="{y}" x2="{x0 + w - 50}" y2="{y}" stroke="{t["line"]}" stroke-width="2"/>'
    b += rule(y0 + 470)
    # Legend.
    lx = x0 + 70
    b += marker(lx + 30, y0 + 540)
    b += f'<text x="{lx + 110}" y="{y0 + 551}" {font} font-size="32" letter-spacing="5" fill="{t["text"]}">SUCCINUM</text>'
    b += road_sample(lx, y0 + 625, 60)
    b += f'<text x="{lx + 110}" y="{y0 + 636}" {font} font-size="32" letter-spacing="5" fill="{t["text"]}">VIA SUCINARIA</text>'
    b += rule(y0 + 690)
    # Facts: age of Baltic amber, and the Greek word for amber behind "electricity".
    hx, hy = lx + 30, y0 + 760
    b += (f'<g transform="translate({hx},{hy})" fill="none" stroke="{t["accent"]}" stroke-width="3.5" stroke-linejoin="round">'
          '<path d="M-16,-26 H16 M-16,26 H16 M-12,-26 C-12,-6 12,-6 12,0 C12,6 -12,6 -12,26 M12,-26 C12,-6 -12,-6 -12,0 C-12,6 12,6 12,26"/>'
          f'<path d="M-7,20 L7,20 L0,6Z" fill="{t["accent"]}" stroke="none"/></g>')
    b += f'<text x="{lx + 110}" y="{hy + 12}" {font} font-size="36" fill="{t["text"]}">≈ 44 000 000</text>'
    ey = y0 + 850
    b += f'<text x="{lx + 110}" y="{ey + 12}" {serif} font-size="36" fill="{t["text"]}">ἤλεκτρον →</text>'
    b += (f'<path transform="translate({lx + 352},{ey - 2}) scale(1.25)" d="M4,-24 L-12,4 H0 L-4,24 L12,-6 H0Z" '
          f'fill="{t["accent"]}"/>')
    b += f'<circle cx="{hx}" cy="{ey}" r="21" fill="none" stroke="{t["accent"]}" stroke-width="3"/>'
    b += f'<text x="{hx}" y="{ey + 10}" {serif} font-size="28" fill="{t["accent"]}" text-anchor="middle">ε</text>'
    return sd, b

def road_sampler(color, width, dash, node_fill, node_stroke, node_r):
    def f(x, y, l):
        return (f'<line x1="{x}" y1="{y}" x2="{x + l}" y2="{y}" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-dasharray="{dash}"/>'
                f'<circle cx="{x}" cy="{y}" r="{node_r}" fill="{node_fill}" stroke="{node_stroke}" stroke-width="{width * 0.8:.1f}"/>'
                f'<circle cx="{x + l}" cy="{y}" r="{node_r}" fill="{node_fill}" stroke="{node_stroke}" stroke-width="{width * 0.8:.1f}"/>')
    return f

def info(t):
    """Left card, infographic: how amber forms, where most of it is, how to tell it from plastic."""
    x0, y0, w, h = 250, 590, 620, 1370
    cx = x0 + w / 2
    font = 'font-family="Noto Sans"'
    serif = 'font-family="Noto Serif" font-style="italic"'
    a, tx, mu, ln = t["accent"], t["text"], t["muted"], t["line"]
    b = (f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="28" fill="{t["card"]}" fill-opacity="{t["alpha"]}" '
         f'stroke="{ln}" stroke-width="2"/>')
    def rule(y):
        return f'<line x1="{x0 + 50}" y1="{y}" x2="{x0 + w - 50}" y2="{y}" stroke="{ln}" stroke-width="2"/>'
    def arrow(x, y):
        return f'<path d="M{x - 18},{y} H{x + 14} M{x + 4},{y - 9} L{x + 15},{y} L{x + 4},{y + 9}" fill="none" stroke="{mu}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    # 1. From a conifer to a stone: tree, resin drop, sea, amber.
    y = y0 + 150
    xs = [x0 + 85, x0 + 235, x0 + 385, x0 + 535]
    tree = (f'<g transform="translate({xs[0]},{y})" fill="{mu}">'
            '<path d="M0,-70 L30,-30 H16 L40,4 H22 L48,40 H-48 L-22,4 H-40 L-16,-30 H-30Z"/>'
            f'<rect x="-6" y="40" width="12" height="22"/></g>'
            f'<path d="M{xs[0] + 9},{y + 46} c0,8 7,10 7,16 a7,7 0 0 1 -14,0 c0,-6 7,-8 7,-16z" fill="{a}"/>')
    drop = (f'<path transform="translate({xs[1]},{y}) scale(2.2)" d="M0,-17 C6,-8 11,-2 11,5 A11,11 0 0 1 -11,5 C-11,-2 -6,-8 0,-17Z" '
            f'fill="{a}" opacity="0.9"/>')
    waves = "".join(f'<path d="M{xs[2] - 44},{y - 20 + 20 * i} q11,-12 22,0 t22,0 t22,0 t22,0" fill="none" stroke="{mu}" stroke-width="4" stroke-linecap="round" opacity="{1 - 0.25 * i}"/>' for i in range(3))
    gem = (f'<g transform="translate({xs[3]},{y}) scale(0.5)"><path d="M-96,-18 C-92,-62 -40,-78 8,-74 C58,-70 100,-48 104,-6 C108,40 70,70 16,74 C-36,78 -100,54 -96,-18Z" fill="url(#stone)"/>'
           '<path d="M-70,-30 C-60,-56 -20,-64 14,-62" fill="none" stroke="#fffbe8" stroke-width="9" stroke-linecap="round" opacity="0.55"/></g>')
    b += tree + drop + waves + gem + "".join(arrow((xs[i] + xs[i + 1]) / 2, y) for i in range(3))
    b += f'<text x="{cx}" y="{y + 125}" {serif} font-size="30" fill="{tx}" text-anchor="middle">Pinus succinifera</text>'
    b += rule(y0 + 330)
    # 2. About nine tenths of the world's amber lies in Sambia.
    dy = y0 + 520
    dx = x0 + 175
    rr, sw = 105, 30
    circ = 2 * math.pi * rr
    b += (f'<circle cx="{dx}" cy="{dy}" r="{rr}" fill="none" stroke="{ln}" stroke-width="{sw}"/>'
          f'<circle cx="{dx}" cy="{dy}" r="{rr}" fill="none" stroke="{a}" stroke-width="{sw}" '
          f'stroke-dasharray="{circ * 0.9:.1f} {circ:.1f}" transform="rotate(-90 {dx} {dy})"/>'
          f'<text x="{dx}" y="{dy + 18}" {font} font-size="50" font-weight="bold" fill="{tx}" text-anchor="middle">90%</text>')
    px = x0 + 330
    b += (f'<g transform="translate({px + 22},{dy - 40})"><path d="M0,26 C-14,8 -20,0 -20,-8 A20,20 0 0 1 20,-8 C20,0 14,8 0,26Z" fill="{a}"/>'
          f'<circle cy="-8" r="7" fill="{t["card"]}"/></g>'
          f'<text x="{px + 60}" y="{dy - 30}" {font} font-size="34" letter-spacing="4" fill="{tx}">SAMBIA</text>'
          f'<text x="{px}" y="{dy + 40}" {font} font-size="30" fill="{mu}">54.9° N</text>'
          f'<text x="{px}" y="{dy + 80}" {font} font-size="30" fill="{mu}">20.0° E</text>')
    b += rule(y0 + 710)
    # 3. The Amber Road: from the Baltic to the Adriatic, Roman times.
    ty = y0 + 800
    l, rgt = x0 + 80, x0 + w - 80
    b += (f'<line x1="{l}" y1="{ty}" x2="{rgt}" y2="{ty}" stroke="{a}" stroke-width="4" stroke-linecap="round" stroke-dasharray="2 14"/>'
          f'<circle cx="{l}" cy="{ty}" r="13" fill="{a}"/><circle cx="{rgt}" cy="{ty}" r="13" fill="{t["card"]}" stroke="{a}" stroke-width="4"/>')
    b += f'<text x="{l}" y="{ty - 34}" {font} font-size="26" letter-spacing="3" fill="{mu}">SAMBIA</text>'
    b += f'<text x="{rgt}" y="{ty - 34}" {font} font-size="26" letter-spacing="3" fill="{mu}" text-anchor="end">AQUILEIA</text>'
    b += f'<text x="{cx}" y="{ty + 70}" {font} font-size="44" font-weight="bold" fill="{tx}" text-anchor="middle">&gt; 1 200 km</text>'
    # A Roman coin next to the centuries.
    hx, hy = cx - 130, ty + 150
    b += (f'<circle cx="{hx}" cy="{hy}" r="40" fill="{a}"/><circle cx="{hx}" cy="{hy}" r="33" fill="none" stroke="{t["card"]}" stroke-width="2" stroke-dasharray="3 4"/>'
          f'<text x="{hx}" y="{hy + 8}" font-family="Noto Serif" font-size="21" font-weight="bold" letter-spacing="1" fill="{t["card"]}" text-anchor="middle">SPQR</text>')
    b += f'<text x="{hx + 68}" y="{hy + 12}" {serif} font-size="34" fill="{tx}">saec. I – II</text>'
    b += rule(y0 + 1020)
    # 4. Amber sinks in fresh water and floats in salt water.
    by = y0 + 1200
    def beaker(x, label, floats):
        g = f'<g transform="translate({x},{by})">'
        g += f'<path d="M-62,-104 V70 Q-62,92 -40,92 H40 Q62,92 62,70 V-104" fill="none" stroke="{mu}" stroke-width="4" stroke-linejoin="round"/>'
        g += f'<path d="M-58,-62 H58 V70 Q58,88 40,88 H-40 Q-58,88 -58,70Z" fill="{mu}" opacity="0.16"/>'
        g += f'<path d="M-58,-62 H58" stroke="{mu}" stroke-width="2.5" opacity="0.7"/>'
        sy = -48 if floats else 64
        g += (f'<g transform="translate(0,{sy}) scale(0.26)"><path d="M-96,-18 C-92,-62 -40,-78 8,-74 C58,-70 100,-48 104,-6 C108,40 70,70 16,74 C-36,78 -100,54 -96,-18Z" fill="url(#stone)"/></g>')
        if floats:
            g += f'<path d="M0,-118 V-136 M-10,-126 L0,-138 L10,-126" fill="none" stroke="{a}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
        else:
            g += f'<path d="M0,-136 V-118 M-10,-128 L0,-116 L10,-128" fill="none" stroke="{mu}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
        g += f'<text y="{142}" {font} font-size="30" fill="{tx}" text-anchor="middle">{label}</text></g>'
        return g
    sub = "H<tspan font-size='21' dy='6'>2</tspan><tspan dy='-6'>O</tspan>"
    b += beaker(x0 + 170, sub, False)
    b += beaker(x0 + 450, sub + " + NaCl", True)
    return b

def main():
    polys = load(sys.argv[1])
    out = sys.argv[2]
    land = path_d(polys)
    eu = path_d([p for p in polys if p[1]])
    rest = path_d([p for p in polys if not p[1]])
    write = lambda name, s: open(os.path.join(out, name + ".svg"), "w").write(s)

    # 1. Night: dark navy, glowing amber, dashed golden road.
    gd, gb = glows("#ffae3d", 0.95, grow=1.3, core="#ffe2a8", core_r=5)
    vd, vb = vignette("#060912")
    L1 = legend(dict(card="#0b1122", alpha=0.72, line="#2c3756", text="#e9e2d2", muted="#a9a596", accent="#ffc766"),
                lambda x, y: f'<circle cx="{x}" cy="{y}" r="30" fill="url(#glow)"/><circle cx="{x}" cy="{y}" r="7" fill="#ffe2a8"/>',
                road_sampler("#ffc766", 4, "2 14", "#0b1122", "#ffc766", 7))
    write("1-noc", svg(L1[0] +
        '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0e1527"/><stop offset="1" stop-color="#090d18"/></linearGradient>' + gd + vd,
        f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'
        f'<path d="{rest}" fill="#0f1526" stroke="#232c44" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="{eu}" fill="#18223a" stroke="#45527a" stroke-width="1.6" stroke-linejoin="round"/>'
        + gb + road("#ffc766", 4, "2 14", "#0e1527", "#ffc766", 7) + vb + L1[1] + info(dict(card="#0b1122", alpha=0.72, line="#2c3756", text="#e9e2d2", muted="#a9a596", accent="#ffc766"))))

    # 2. Paper: light, soft shadowed land, amber rings.
    gd, gb = glows("#e8902a", 0.75, core="#b8610f", core_r=5)
    rings = ""
    for lo, la, r, s in AMBER:
        if s >= 0.5:
            x, y = proj(lo, la)
            for k in (1.0, 1.5):
                rings += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * KM * k:.1f}" fill="none" stroke="#c8741c" stroke-width="2" opacity="{0.5 / k:.2f}"/>'
    vd, vb = vignette("#e9e1d3", inner=0.6)
    L2 = legend(dict(card="#fffdf8", alpha=0.85, line="#e0d5c2", text="#4a3a28", muted="#8a7862", accent="#b8610f"),
                lambda x, y: f'<circle cx="{x}" cy="{y}" r="30" fill="url(#glow)" opacity="0.8"/><circle cx="{x}" cy="{y}" r="22" fill="none" stroke="#c8741c" stroke-width="2" opacity="0.5"/><circle cx="{x}" cy="{y}" r="6" fill="#b8610f"/>',
                road_sampler("#a55a16", 4, "10 10", "#fffdf8", "#a55a16", 7))
    write("2-papier", svg(L2[0] +
        '<filter id="sh" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="14"/></filter>' + gd + vd,
        f'<rect width="{W}" height="{H}" fill="#f3eee5"/>'
        f'<path d="{land}" fill="#8a7a62" opacity="0.28" transform="translate(6,12)" filter="url(#sh)"/>'
        f'<path d="{rest}" fill="#f8f4ec" stroke="#e2d9ca" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="{eu}" fill="#fffefa" stroke="#d3c7b4" stroke-width="1.6" stroke-linejoin="round"/>'
        + gb + rings + road("#a55a16", 4, "10 10", "#fffdf8", "#a55a16", 7) + vb + L2[1]))

    # Land mask for the dot and hex styles.
    write("land-mask", svg("", f'<rect width="{W}" height="{H}" fill="#000"/><path d="{rest}" fill="#808080"/><path d="{eu}" fill="#fff"/>'))
    svgr = os.environ["SVGR"]
    subprocess.run([svgr, os.path.join(out, "land-mask.svg"), os.path.join(out, "land-mask.png")], check=True)
    from PIL import Image
    mask = Image.open(os.path.join(out, "land-mask.png")).convert("L")
    # 0 sea, 1 other land, 2 Europe
    def on_land(x, y):
        if not (0 <= x < W and 0 <= y < H):
            return 0
        v = mask.getpixel((int(x), int(y)))
        return 2 if v > 200 else (1 if v > 60 else 0)

    # 3. Dots: the continent as a dot matrix, amber dots grow where amber is.
    step = 22
    dots = ""
    row = 0
    y = step / 2
    while y < H:
        x = step / 2 + (step / 2 if row % 2 else 0)
        while x < W:
            land_kind = on_land(x, y)
            if land_kind:
                a = amber_level(x, y, 1.9)
                if a > 0.04:
                    dots += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{4.5 + 4.5 * a:.1f}" fill="{mix("#b8691a", "#ffd683", a)}"/>'
                else:
                    dots += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="4" fill="{"#34405f" if land_kind == 2 else "#1c2336"}"/>'
            x += step
        y += step * 0.866
        row += 1
    vd, vb = vignette("#070a12")
    def dotmark(x, y):
        s = ""
        for i, (dx, dy) in enumerate([(0, 0), (-22, 0), (22, 0), (-11, -19), (11, -19), (-11, 19), (11, 19)]):
            a = 1.0 if i == 0 else 0.6
            s += f'<circle cx="{x + dx}" cy="{y + dy}" r="{4.5 + 4.5 * a:.1f}" fill="{mix("#b8691a", "#ffd683", a)}"/>'
        return s
    L3 = legend(dict(card="#0a0e18", alpha=0.8, line="#262f46", text="#e6e0d2", muted="#9b9789", accent="#ffd27a"),
                dotmark, road_sampler("#ffd27a", 3, "1 11", "#0a0e18", "#ffd27a", 8))
    write("3-kropki", svg(vd + L3[0], f'<rect width="{W}" height="{H}" fill="#0c111d"/>' + dots
                          + road("#ffd27a", 3, "1 11", "#0c111d", "#ffd27a", 8) + vb + L3[1]))

    # 4. Hexagons: warm light tiles, amber in three shades.
    size = 19.0
    hexes = ""
    hw = math.sqrt(3) * size
    row = 0
    y = size
    while y < H + size:
        x = hw / 2 + (hw / 2 if row % 2 else 0)
        while x < W + hw:
            land_kind = on_land(x, y)
            if land_kind:
                a = amber_level(x, y, 1.9)
                fill = ("#e2d8c8" if land_kind == 2 else "#eee8de") if a < 0.08 else ("#f2c27a" if a < 0.35 else ("#e8963a" if a < 0.65 else "#c76a12"))
                pts = " ".join(f"{x + (size - 2.5) * math.cos(math.radians(60 * i + 30)):.1f},{y + (size - 2.5) * math.sin(math.radians(60 * i + 30)):.1f}" for i in range(6))
                hexes += f'<polygon points="{pts}" fill="{fill}"/>'
            x += hw
        y += size * 1.5
        row += 1
    vd, vb = vignette("#efe9de", inner=0.62)
    def hexmark(x, y):
        s = ""
        for i, (dx, dy, c) in enumerate([(0, 0, "#c76a12"), (-33, 0, "#e8963a"), (33, 0, "#f2c27a"), (-16.5, -28.5, "#e8963a"), (16.5, -28.5, "#f2c27a"), (-16.5, 28.5, "#f2c27a"), (16.5, 28.5, "#e8963a")]):
            pts = " ".join(f"{x + dx + 16.5 * math.cos(math.radians(60 * k + 30)):.1f},{y + dy + 16.5 * math.sin(math.radians(60 * k + 30)):.1f}" for k in range(6))
            s += f'<polygon points="{pts}" fill="{c}"/>'
        return s
    L4 = legend(dict(card="#fffcf6", alpha=0.85, line="#e3d8c6", text="#4a3420", muted="#8c7a64", accent="#c76a12"),
                hexmark, road_sampler("#7a3d0a", 4, "12 10", "#fffcf6", "#7a3d0a", 7))
    write("4-heksy", svg(vd + L4[0], f'<rect width="{W}" height="{H}" fill="#f7f3ec"/>' + hexes
                         + road("#7a3d0a", 4, "12 10", "#f7f3ec", "#7a3d0a", 7) + vb + L4[1]))

    # 5. Chart: deep teal, graticule, outlined land, amber drops with ripples.
    gd, gb = glows("#ffb44a", 0.55, grow=0.8)
    marks = ""
    for lo, la, r, s in AMBER:
        x, y = proj(lo, la)
        k = 0.7 + 0.6 * s
        # A drop of amber: round bottom, pointed top.
        marks += (f'<g transform="translate({x:.1f},{y:.1f}) scale({k:.2f})">'
                  f'<circle r="26" fill="none" stroke="#ffb44a" stroke-width="2" opacity="0.45"/>'
                  f'<circle r="40" fill="none" stroke="#ffb44a" stroke-width="1.5" opacity="0.22"/>'
                  f'<path d="M0,-17 C6,-8 11,-2 11,5 A11,11 0 0 1 -11,5 C-11,-2 -6,-8 0,-17Z" fill="#ffb44a" stroke="#ffe3ad" stroke-width="1.5"/></g>')
    vd, vb = vignette("#061a20")
    drop = lambda x, y: (f'<g transform="translate({x},{y})"><circle r="30" fill="none" stroke="#ffb44a" stroke-width="2" opacity="0.45"/>'
                         '<path d="M0,-17 C6,-8 11,-2 11,5 A11,11 0 0 1 -11,5 C-11,-2 -6,-8 0,-17Z" fill="#ffb44a" stroke="#ffe3ad" stroke-width="1.5" transform="scale(1.2)"/></g>')
    L5 = legend(dict(card="#08212a", alpha=0.8, line="#2d5862", text="#e4efe9", muted="#9dbcbd", accent="#ffcf7f"),
                drop, road_sampler("#ffcf7f", 4, "14 10", "#08212a", "#ffcf7f", 6))
    write("5-mapa", svg(gd + vd + L5[0],
        f'<rect width="{W}" height="{H}" fill="#0b2730"/>' + graticule("#8fc1c9", 1.5, 0.18)
        + f'<path d="{rest}" fill="#0c2a33" stroke="#3f6f78" stroke-width="1.5" stroke-linejoin="round"/>'
        + f'<path d="{eu}" fill="#113844" stroke="#86bcc4" stroke-width="1.8" stroke-linejoin="round"/>'
        + gb + road("#ffcf7f", 4, "14 10", "#0b2730", "#ffcf7f", 6) + marks + vb + L5[1]))

main()
