"""Antiqua wallpaper set: Europe drawn as an old engraved, hand-coloured map.

python3 -I antiqua.py NE_DIR OUTDIR [numbers]
Uses ../atlas/atlas.py for the projection and Natural Earth helpers; writes OUTDIR/antiqua-<n>.svg.
No modern borders or state names: one land mass, Roman and Ptolemaic names of lands and peoples.
Fonts: P052 and Z003 (URW base35).
"""
import math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE if os.path.exists(os.path.join(HERE, "atlas.py")) else os.path.join(HERE, "..", "atlas"))
import atlas as A  # noqa: E402

W, H = A.W, A.H
CAPS = 'font-family="P052"'
HAND = 'font-family="Z003"'
INK = "#3a2715"
RED = "#9b3221"


# ---------------------------------------------------------------- data

def rivers_d(ne, maxrank):
    out = []
    for f in A.read(ne, "ne_10m_rivers_lake_centerlines_scale_rank"):
        p = f["properties"]
        rank = p.get("scalerank") or 12
        if rank > maxrank or p.get("featurecla") not in ("River", "Lake Centerline"):
            continue
        for ln in A.lines(f["geometry"]):
            d = A.ring_d([tuple(q[:2]) for q in ln], close=False, minstep=2.5)
            if d:
                out.append((rank, d))
    return out


def lakes_d(ne, box):
    d = ""
    for name in ("ne_10m_lakes", "ne_10m_lakes_europe"):
        for f in A.read(ne, name):
            if (f["properties"].get("scalerank") or 0) <= 6:
                d += A.area_d(A.polygons(f["geometry"]), box)
    return d


def islands(ne, box, min_px, max_px):
    """Small land polygons (for the portolan colours)."""
    out = []
    for f in A.read(ne, "ne_10m_land"):
        for poly in A.polygons(f["geometry"]):
            ring = A.clip_ring(poly[0], box)
            if len(ring) < 3:
                continue
            pts = [A.proj(*q) for q in ring]
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            size = max(max(xs) - min(xs), max(ys) - min(ys))
            if min_px < size < max_px and 0 < sum(xs) / len(xs) < W and 0 < sum(ys) / len(ys) < H:
                out.append(A.ring_d(ring))
    return out


# ---------------------------------------------------------------- paper and ink

def paper_defs(base_seed):
    return (
        # Large stains.
        f'<filter id="stain" x="0" y="0" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.0022" numOctaves="4" seed="{base_seed}"/>'
        '<feColorMatrix values="0 0 0 0 0.42  0 0 0 0 0.27  0 0 0 0 0.10  2.2 0 0 0 -1.05"/></filter>'
        # Fine grain.
        f'<filter id="grain" x="0" y="0" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves="2" seed="{base_seed + 1}"/>'
        '<feColorMatrix values="0 0 0 0 0.30  0 0 0 0 0.20  0 0 0 0 0.08  0.9 0 0 0 -0.35"/></filter>'
        # Wobble of hand-drawn lines.
        '<filter id="hand" x="-2%" y="-2%" width="104%" height="104%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="2" seed="7" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="5" xChannelSelector="R" yChannelSelector="G"/></filter>'
        '<filter id="soft" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="5"/></filter>'
        '<radialGradient id="burn" cx="0.5" cy="0.5" r="0.72"><stop offset="0.62" stop-color="#5b3a15" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#4a2c0e" stop-opacity="0.75"/></radialGradient>')


def paper(color):
    return (f'<rect width="{W}" height="{H}" fill="{color}"/>'
            f'<rect width="{W}" height="{H}" filter="url(#stain)" opacity="0.55"/>')


def age():
    """Over everything: grain, stains again (lightly) and burnt edges."""
    return (f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity="0.35"/>'
            f'<rect width="{W}" height="{H}" filter="url(#stain)" opacity="0.18"/>'
            f'<rect width="{W}" height="{H}" fill="url(#burn)"/>')


def water_lines(land, sea, n=7, gap=7.0, color="#56605a"):
    """Engraved coast: rings of thin lines around the land, drawn under it."""
    s = ""
    for i in range(n, 0, -1):
        w = 2 * i * gap
        op = 0.55 * (1 - (i - 1) / n) + 0.1
        s += (f'<path d="{land}" fill="none" stroke="{color}" stroke-opacity="{op:.2f}" stroke-width="{w + 2.4:.1f}" '
              f'stroke-linejoin="round"/>'
              f'<path d="{land}" fill="none" stroke="{sea}" stroke-width="{w:.1f}" stroke-linejoin="round"/>')
    return s


def frame(band=30, inset=44, cell=96):
    """Neatline: a band of alternating light and dark cells between two rules."""
    x0, y0, x1, y1 = inset, inset, W - inset, H - inset
    s = f'<rect x="{x0 - 14}" y="{y0 - 14}" width="{x1 - x0 + 28}" height="{y1 - y0 + 28}" fill="none" stroke="{INK}" stroke-width="5"/>'
    s += f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="{INK}" stroke-width="2.4"/>'
    s += f'<rect x="{x0 + band}" y="{y0 + band}" width="{x1 - x0 - 2 * band}" height="{y1 - y0 - 2 * band}" fill="none" stroke="{INK}" stroke-width="2.4"/>'
    cells = ""
    for i, x in enumerate(range(int(x0 + band), int(x1 - band), cell)):
        if i % 2 == 0:
            wdt = min(cell, x1 - band - x)
            cells += f'<rect x="{x}" y="{y0 + band / 2 - 4}" width="{wdt}" height="8"/><rect x="{x}" y="{y1 - band / 2 - 4}" width="{wdt}" height="8"/>'
    for i, y in enumerate(range(int(y0 + band), int(y1 - band), cell)):
        if i % 2 == 0:
            hgt = min(cell, y1 - band - y)
            cells += f'<rect x="{x0 + band / 2 - 4}" y="{y}" width="8" height="{hgt}"/><rect x="{x1 - band / 2 - 4}" y="{y}" width="8" height="{hgt}"/>'
    return s + f'<g fill="{INK}" opacity="0.85">{cells}</g>'


def outside_frame(color, inset=30):
    """Paper margin outside the neatline (covers the map there)."""
    return (f'<path d="M0,0H{W}V{H}H0Z M{inset},{inset}V{H - inset}H{W - inset}V{inset}Z" fill="{color}" fill-rule="evenodd"/>')


def graticule(step=10, lon=(-60, 80), lat=(20, 85), opacity=0.28):
    d = ""
    for lo in range(lon[0], lon[1] + 1, step):
        d += "M" + "L".join("%.1f,%.1f" % A.proj(lo, la / 2) for la in range(lat[0] * 2, lat[1] * 2 + 1))
    for la in range(lat[0] - lat[0] % step + step, lat[1], step):
        d += "M" + "L".join("%.1f,%.1f" % A.proj(lo / 2, la) for lo in range(lon[0] * 2, lon[1] * 2 + 1))
    return f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.6" opacity="{opacity}"/>'


# ---------------------------------------------------------------- ornaments

def rhumbs(cx, cy, length=5200, width=1.5, opacity=0.38):
    """32 wind lines from a point: black winds, green half winds, red quarter winds."""
    s = ""
    for k in range(32):
        a = math.radians(k * 11.25)
        col = INK if k % 4 == 0 else ("#4f7a3a" if k % 2 == 0 else RED)
        x, y = cx + length * math.sin(a), cy - length * math.cos(a)
        s += f'<line x1="{cx:.0f}" y1="{cy:.0f}" x2="{x:.0f}" y2="{y:.0f}" stroke="{col}" stroke-width="{width}"/>'
    return f'<g opacity="{opacity}">{s}</g>'


def fleur(x, y, s, col=INK):
    """A fleur-de-lis pointing up, (x, y) at its base."""
    p = ("M0,-1 C0.22,-0.75 0.2,-0.42 0,-0.2 C-0.2,-0.42 -0.22,-0.75 0,-1Z"
         "M-0.06,-0.24 C-0.42,-0.26 -0.62,-0.62 -0.42,-0.78 C-0.42,-0.58 -0.28,-0.42 -0.06,-0.34Z"
         "M0.06,-0.24 C0.42,-0.26 0.62,-0.62 0.42,-0.78 C0.42,-0.58 0.28,-0.42 0.06,-0.34Z"
         "M-0.3,-0.2 H0.3 V-0.1 H-0.3Z M-0.08,-0.1 L-0.2,0 H0.2 L0.08,-0.1Z")
    return f'<path transform="translate({x:.1f},{y:.1f}) scale({s})" d="{p}" fill="{col}"/>'


def rose(cx, cy, r, light="#f2e5c2"):
    s = (f'<circle cx="{cx}" cy="{cy}" r="{r * 0.78:.1f}" fill="{light}" fill-opacity="0.75" stroke="{INK}" stroke-width="2.5"/>'
         f'<circle cx="{cx}" cy="{cy}" r="{r * 0.7:.1f}" fill="none" stroke="{INK}" stroke-width="1.5"/>')
    for k in range(64):
        a = math.radians(k * 5.625)
        r0 = r * (0.7 if k % 2 == 0 else 0.73)
        s += (f'<line x1="{cx + r0 * math.sin(a):.1f}" y1="{cy - r0 * math.cos(a):.1f}" '
              f'x2="{cx + r * 0.78 * math.sin(a):.1f}" y2="{cy - r * 0.78 * math.cos(a):.1f}" stroke="{INK}" stroke-width="1.3"/>')
    # Points: 16, longest first so the shorter ones lie on top.
    pts = []
    for k in range(16):
        ln = r * (1.0 if k % 4 == 0 else 0.72 if k % 2 == 0 else 0.5)
        hw = r * (0.12 if k % 4 == 0 else 0.09 if k % 2 == 0 else 0.065)
        pts.append((ln, k, hw))
    for ln, k, hw in sorted(pts, reverse=True):
        a = math.radians(k * 22.5)
        tip = (cx + ln * math.sin(a), cy - ln * math.cos(a))
        l = (cx + hw * math.sin(a - math.pi / 2), cy - hw * math.cos(a - math.pi / 2))
        rr = (cx + hw * math.sin(a + math.pi / 2), cy - hw * math.cos(a + math.pi / 2))
        dark = INK if k % 4 == 0 else ("#4f6a3a" if k % 2 == 0 else RED)
        s += (f'<path d="M{cx},{cy} L{l[0]:.1f},{l[1]:.1f} L{tip[0]:.1f},{tip[1]:.1f}Z" fill="{dark}" stroke="{INK}" stroke-width="1.2"/>'
              f'<path d="M{cx},{cy} L{rr[0]:.1f},{rr[1]:.1f} L{tip[0]:.1f},{tip[1]:.1f}Z" fill="{light}" stroke="{INK}" stroke-width="1.2"/>')
    s += f'<circle cx="{cx}" cy="{cy}" r="{r * 0.06:.1f}" fill="{light}" stroke="{INK}" stroke-width="2"/>'
    s += fleur(cx, cy - r * 1.02, r * 0.3)
    return s


def ship(x, y, s, flip=False, sail="#f3e8cc"):
    """A three-masted ship, sails full, sailing right (or left)."""
    k = -1 if flip else 1
    hull = ("M-74,-20 L-60,-20 L-56,-6 L50,-6 L62,-16 L76,-14 Q66,18 34,24 L-44,24 Q-66,18 -74,-20Z")
    g = (f'<path d="{hull}" fill="#7a4e2a" stroke="{INK}" stroke-width="2"/>'
         f'<path d="M-62,4 Q0,10 66,2" fill="none" stroke="#e7d3a6" stroke-width="2"/>'
         f'<path d="M-66,-8 L-58,-8 M-50,10 Q0,16 58,8" fill="none" stroke="{INK}" stroke-width="1.4"/>'
         f'<line x1="62" y1="-16" x2="108" y2="-44" stroke="{INK}" stroke-width="2.4"/>')
    for mx, mh in ((-34, 96), (2, 140), (36, 112)):
        g += f'<line x1="{mx}" y1="-6" x2="{mx}" y2="{-mh}" stroke="{INK}" stroke-width="2.6"/>'
        for top, hgt, wdt in ((-mh * 0.86, mh * 0.3, mh * 0.2), (-mh * 0.52, mh * 0.36, mh * 0.26)):
            g += (f'<path d="M{mx - wdt:.1f},{top:.1f} Q{mx + 4:.1f},{top + 6:.1f} {mx + wdt:.1f},{top:.1f} '
                  f'Q{mx + wdt + 10:.1f},{top + hgt / 2:.1f} {mx + wdt * 0.92:.1f},{top + hgt:.1f} '
                  f'Q{mx + 6:.1f},{top + hgt + 12:.1f} {mx - wdt * 0.92:.1f},{top + hgt:.1f} '
                  f'Q{mx - wdt + 8:.1f},{top + hgt / 2:.1f} {mx - wdt:.1f},{top:.1f}Z" '
                  f'fill="{sail}" stroke="{INK}" stroke-width="1.8"/>'
                  f'<path d="M{mx + 2:.1f},{top + 6:.1f} Q{mx + 8:.1f},{top + hgt / 2:.1f} {mx + 2:.1f},{top + hgt:.1f}" '
                  f'fill="none" stroke="{INK}" stroke-width="1" opacity="0.6"/>')
        g += f'<path d="M{mx},{-mh} l18,5 l-18,5Z" fill="{RED}" stroke="{INK}" stroke-width="1"/>'
    g += (f'<path d="M108,-44 L76,-14 M108,-44 L36,-112 M2,-140 L-34,-96 M2,-140 L36,-112" fill="none" '
          f'stroke="{INK}" stroke-width="1" opacity="0.7"/>')
    waves = "".join(f'<path d="M{wx - 22},{30 + wy} q11,-9 22,0 q11,-9 22,0" fill="none" stroke="{INK}" stroke-width="1.8"/>'
                    for wx, wy in ((-80, 2), (-30, 8), (30, 6), (84, 0), (-4, 18)))
    return f'<g transform="translate({x},{y}) scale({k * s},{s})">{g}{waves}</g>'


def monster(x, y, s, flip=False, body="#5d7350"):
    """A sea serpent: head, three humps above the waves, a curled tail."""
    k = -1 if flip else 1
    spine = ("M-150,10 C-150,-40 -170,-90 -205,-100"  # neck
             " M-120,14 C-110,-60 -40,-60 -30,14"  # humps
             " M10,14 C20,-46 80,-46 90,14"
             " M130,14 C138,-30 182,-30 190,14"
             " M226,14 C236,-20 268,-34 278,-10 C286,10 262,18 256,4")  # tail
    g = (f'<path d="{spine}" fill="none" stroke="{INK}" stroke-width="30" stroke-linecap="round"/>'
         f'<path d="{spine}" fill="none" stroke="{body}" stroke-width="24" stroke-linecap="round"/>'
         f'<path d="{spine}" fill="none" stroke="#c9d2a5" stroke-width="5" stroke-dasharray="6 10" stroke-linecap="round" transform="translate(0,7)" opacity="0.8"/>')
    # Head with open jaws.
    g += (f'<path d="M-196,-112 C-222,-132 -262,-128 -282,-112 L-246,-104 L-284,-96 C-262,-80 -226,-80 -200,-88Z" '
          f'fill="{body}" stroke="{INK}" stroke-width="3"/>'
          f'<path d="M-282,-112 L-246,-104 L-284,-96" fill="#8a2b1f" stroke="{INK}" stroke-width="2"/>'
          f'<circle cx="-224" cy="-112" r="5" fill="{INK}"/>'
          f'<path d="M-206,-120 C-200,-146 -184,-150 -176,-140 C-188,-138 -194,-130 -196,-118Z" fill="{body}" stroke="{INK}" stroke-width="2"/>')
    # Fins along the humps.
    for fx in (-75, 50, 160):
        g += f'<path d="M{fx - 18},-30 L{fx - 6},-58 L{fx + 2},-36 L{fx + 12},-60 L{fx + 20},-30" fill="{body}" stroke="{INK}" stroke-width="2"/>'
    # Spout and waves.
    g += f'<path d="M-170,-150 q-10,-40 -30,-60 M-170,-150 q4,-44 24,-62 M-170,-150 q-2,-46 0,-70" fill="none" stroke="{INK}" stroke-width="2" opacity="0.7"/>'
    waves = "".join(f'<path d="M{wx},{wy} q14,-11 28,0 q14,-11 28,0 q14,-11 28,0" fill="none" stroke="{INK}" stroke-width="2"/>'
                    for wx, wy in ((-180, 20), (-60, 26), (60, 20), (170, 26), (-120, 44), (100, 44)))
    return f'<g transform="translate({x},{y}) scale({k * s},{s})">{g}{waves}</g>'


def whirlpool(x, y, r):
    d = ""
    for i in range(3):
        pts = []
        for t in range(0, 720, 12):
            a = math.radians(t + i * 120)
            rr = r * (1 - t / 760)
            pts.append((x + rr * math.cos(a), y + rr * 0.55 * math.sin(a)))
        d += "M" + "L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    return f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2.2" opacity="0.8"/>'


def molehills(points, size=1.0, light="#eadab0", seed=1):
    """Mountain pictograms along a range (lon/lat polyline), staggered, back row first."""
    rnd = random.Random(seed)
    pts = [A.proj(*p) for p in points]
    marks = []
    step = 30 * size
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            for row in (-1, 1):
                if rnd.random() < 0.25:
                    continue
                marks.append((y0 + (y1 - y0) * t + row * 9 * size + rnd.uniform(-3, 3),
                              x0 + (x1 - x0) * t + row * 8 * size + rnd.uniform(-4, 4),
                              size * rnd.uniform(0.8, 1.2)))
    s = ""
    for y, x, k in sorted(marks):
        s += (f'<g transform="translate({x:.1f},{y:.1f}) scale({k:.2f})">'
              f'<path d="M-18,0 C-11,-6 -6,-27 0,-27 C6,-27 11,-6 18,0Z" fill="{light}" stroke="{INK}" stroke-width="1.8"/>'
              f'<path d="M3,-22 L8,-5 M7,-16 L12,-3 M11,-9 L15,-2" stroke="{INK}" stroke-width="1.3"/></g>')
    return s


def forest(lon, lat, n, radius, seed=1, size=1.0):
    rnd = random.Random(seed)
    cx, cy = A.proj(lon, lat)
    trees = []
    for _ in range(n):
        a, r = rnd.uniform(0, 2 * math.pi), radius * math.sqrt(rnd.random())
        trees.append((cy + r * math.sin(a) * 0.6, cx + r * math.cos(a)))
    s = ""
    for y, x in sorted(trees):
        s += (f'<g transform="translate({x:.1f},{y:.1f}) scale({size})">'
              f'<path d="M0,-22 L7,-8 L3,-8 L10,3 L-10,3 L-3,-8 L-7,-8Z" fill="#7d8f55" stroke="{INK}" stroke-width="1.4"/>'
              f'<line x1="0" y1="3" x2="0" y2="8" stroke="{INK}" stroke-width="2"/></g>')
    return s


def town(lon, lat, name, where="e", big=False, size=30, col=INK):
    x, y = A.proj(lon, lat)
    if big:
        sym = (f'<g transform="translate({x:.1f},{y:.1f})" fill="{RED}" stroke="{INK}" stroke-width="1.4">'
               f'<path d="M-11,6 V-6 H-7 V-2 H-3 V-12 L0,-17 L3,-12 V-2 H7 V-6 H11 V6Z"/></g>')
        size += 6
    else:
        sym = (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="{INK}" stroke-width="2"/>'
               f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="{RED}"/>')
    dx, dy, anchor = {"e": (14, 9, "start"), "w": (-14, 9, "end"), "n": (0, -16, "middle"),
                      "s": (0, 32, "middle")}[where]
    return sym + (f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" {HAND} font-size="{size}" fill="{col}" '
                  f'text-anchor="{anchor}">{name}</text>')


def region(lon, lat, name, size=52, rot=0, spacing=None, col="#4b2f16", op=0.78):
    x, y = A.proj(lon, lat)
    sp = spacing if spacing is not None else size * 0.35
    return (f'<text x="{x:.0f}" y="{y:.0f}" {CAPS} font-size="{size}" letter-spacing="{sp:.0f}" fill="{col}" '
            f'opacity="{op}" text-anchor="middle" transform="rotate({rot} {x:.0f} {y:.0f})">{name}</text>')


def sea(lon, lat, name, size=50, rot=0, spacing=None, col="#3d4b4a", op=0.8):
    x, y = A.proj(lon, lat)
    sp = spacing if spacing is not None else size * 0.3
    return (f'<text x="{x:.0f}" y="{y:.0f}" {HAND} font-size="{size}" letter-spacing="{sp:.0f}" fill="{col}" '
            f'opacity="{op}" text-anchor="middle" transform="rotate({rot} {x:.0f} {y:.0f})">{name}</text>')


def cartouche(x, y, w, h, title, sub, year, light="#f4e8c8"):
    """Title in a framed panel with scrolls at the sides."""
    cx = x + w / 2
    ls = h * 0.07
    fs = min(h * 0.3, ((w - 110) / len(title) - ls) / 0.74)
    curl = lambda sx, k: (f'<path d="M{sx},{y + 20} c{k * 40},0 {k * 60},30 {k * 40},60 c{-k * 14},20 {-k * 40},8 {-k * 30},-12 '
                          f'c{k * 6},-12 {k * 22},-8 {k * 18},4" fill="none" stroke="{INK}" stroke-width="3"/>'
                          f'<path d="M{sx},{y + h - 20} c{k * 40},0 {k * 60},-30 {k * 40},-60 c{-k * 14},-20 {-k * 40},-8 {-k * 30},12 '
                          f'c{k * 6},12 {k * 22},8 {k * 18},-4" fill="none" stroke="{INK}" stroke-width="3"/>')
    s = (f'<rect x="{x + 10}" y="{y + 14}" width="{w}" height="{h}" fill="#3a2410" opacity="0.18" filter="url(#soft)"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{light}" stroke="{INK}" stroke-width="5"/>'
         f'<rect x="{x + 14}" y="{y + 14}" width="{w - 28}" height="{h - 28}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
         f'<rect x="{x + 22}" y="{y + 22}" width="{w - 44}" height="{h - 44}" fill="none" stroke="{RED}" stroke-width="1.2" opacity="0.7"/>'
         + curl(x, -1) + curl(x + w, 1)
         + f'<text x="{cx}" y="{y + h * 0.46}" {CAPS} font-size="{fs:.0f}" letter-spacing="{ls:.0f}" fill="{INK}" text-anchor="middle">{title}</text>'
         + f'<text x="{cx}" y="{y + h * 0.66}" {HAND} font-size="{h * 0.12:.0f}" fill="{INK}" text-anchor="middle">{sub}</text>'
         + f'<line x1="{cx - w * 0.22}" y1="{y + h * 0.74}" x2="{cx + w * 0.22}" y2="{y + h * 0.74}" stroke="{INK}" stroke-width="1.6"/>'
         + f'<text x="{cx}" y="{y + h * 0.86}" {HAND} font-size="{h * 0.085:.0f}" fill="{RED}" text-anchor="middle">{year}</text>')
    return s


def scale_bar(x, y, km_total=500, seg=4, label="Scala"):
    px = km_total * A.KM
    s = f'<text x="{x + px / 2:.0f}" y="{y - 26}" {HAND} font-size="34" fill="{INK}" text-anchor="middle">{label}</text>'
    for i in range(seg):
        fill = INK if i % 2 == 0 else "#f2e5c2"
        s += f'<rect x="{x + i * px / seg:.1f}" y="{y}" width="{px / seg:.1f}" height="14" fill="{fill}" stroke="{INK}" stroke-width="1.6"/>'
    for i in range(seg + 1):
        s += (f'<text x="{x + i * px / seg:.1f}" y="{y + 46}" {CAPS} font-size="24" fill="{INK}" text-anchor="middle">'
              f'{km_total * i // seg}</text>')
    s += f'<text x="{x + px + 22:.1f}" y="{y + 13}" {CAPS} font-size="24" fill="{INK}">km</text>'
    return s


# ---------------------------------------------------------------- common map body

def engraved(ne, box, paper_col="#e8d4a6", wash="#7f9e5a", river_rank=6, lines=7):
    """Old maps know nothing of today's borders: one land mass, coloured along the coast."""
    land = "".join(A.area_d(A.polygons(f["geometry"]), box) for f in A.read(ne, "ne_10m_land"))
    defs, washes = "", ""
    if wash:
        washes = (f'<g clip-path="url(#land)"><path d="{land}" fill="none" stroke="{wash}" stroke-width="34" '
                  f'stroke-opacity="0.55" stroke-linejoin="round" filter="url(#soft)"/></g>')
    rv = ""
    for rank, d in rivers_d(ne, river_rank):
        rv += f'<path d="{d}" fill="none" stroke="#4a5d5a" stroke-width="{max(1.2, 3.4 - 0.3 * rank):.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
    lk = lakes_d(ne, box)
    defs += f'<clipPath id="land"><path d="{land}"/></clipPath>'
    body = {
        "sea": water_lines(land, paper_col, n=lines),
        "land": (f'<path d="{land}" fill="{paper_col}"/><path d="{land}" fill="#f3e5c0" fill-opacity="0.45"/>'
                 f'<g clip-path="url(#land)"><rect width="{W}" height="{H}" filter="url(#stain)" opacity="0.5"/></g>' + washes),
        "detail": (f'<g clip-path="url(#land)" opacity="0.85">{rv}</g>'
                   f'<path d="{lk}" fill="{paper_col}" stroke="{INK}" stroke-width="1.8"/>'
                   ),
        "coast": f'<path d="{land}" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>',
    }
    return defs, body


def compose(seed, paper_col, layers_under, body, layers_over):
    defs = paper_defs(seed) + body.pop("_defs", "") + body.pop("_extra_defs", "")
    s = (paper(paper_col) + layers_under + body["sea"] + body["land"]
         + f'<g filter="url(#hand)">{body["detail"]}{body["coast"]}</g>' + layers_over
         + age() + outside_frame(paper_col) + frame())
    return A.svg(defs, s)


# ---------------------------------------------------------------- 1. Europa

RANGES = {
    "alpes": [(5.9, 44.2), (6.9, 45.2), (7.8, 45.9), (9.4, 46.4), (11.0, 46.8), (12.6, 46.8), (14.0, 46.6), (15.6, 47.3)],
    "pyrenaei": [(-1.7, 43.0), (0.0, 42.8), (1.5, 42.6), (2.9, 42.4)],
    "carpathes": [(17.6, 48.7), (19.6, 49.3), (21.6, 49.3), (23.4, 48.7), (24.8, 47.8), (25.7, 46.7), (25.6, 45.6),
                  (24.0, 45.4), (22.5, 45.1)],
    "apenninus": [(8.6, 44.4), (10.4, 44.2), (12.4, 43.5), (13.6, 42.3), (15.0, 41.0), (16.0, 39.8), (16.2, 38.7)],
    "haemus": [(22.6, 43.2), (24.0, 42.8), (25.6, 42.8), (27.2, 42.8)],
    "dinarici": [(15.6, 45.0), (16.8, 44.2), (18.2, 43.4), (19.4, 42.6), (20.6, 41.6)],
    "pindus": [(21.0, 40.6), (21.4, 39.6), (22.0, 38.8)],
    "scandes": [(7.0, 59.0), (8.0, 60.7), (9.4, 61.9), (12.2, 63.4), (14.2, 65.4), (16.6, 67.6), (19.2, 68.8), (22.0, 69.4)],
    "hispania": [(-7.0, 40.3), (-5.2, 40.5), (-3.6, 40.9), (-2.6, 41.2)],
    "baetici": [(-5.0, 37.0), (-3.4, 37.1), (-2.2, 37.3)],
    "cantabri": [(-7.0, 42.9), (-5.4, 43.0), (-4.0, 43.1)],
    "caledonia": [(-5.4, 56.7), (-4.4, 57.2), (-3.6, 57.1)],
    "atlas": [(-8.6, 31.0), (-6.0, 32.0), (-3.6, 33.2), (-0.6, 34.6), (2.4, 35.8), (5.6, 36.3), (8.0, 36.4)],
    "taurus": [(30.0, 37.0), (32.6, 36.8), (35.0, 37.4), (37.4, 38.0)],
    "caucasus": [(37.8, 44.6), (40.4, 43.6), (43.0, 42.8), (45.6, 42.0), (47.6, 41.2)],
}


def europa(ne):
    A.set_view(51.0, 14.0, 3150.0, 1980.0, 1010.0)
    box = (-40.0, 15.0, 95.0, 82.0)
    defs, body = engraved(ne, box)
    body["_defs"] = defs
    pap = "#e8d4a6"
    under = graticule() + rhumbs(760, 760) + rhumbs(3480, 560, opacity=0.25)
    mts = "".join(molehills(r, 0.75, seed=i) for i, (k, r) in enumerate(RANGES.items()) if k != "scandes")
    trees = (forest(11.4, 50.0, 16, 60, 1) + forest(27.4, 51.8, 18, 70, 2) + forest(31.0, 62.0, 22, 90, 3)
             + forest(13.6, 60.2, 16, 60, 4) + forest(36.0, 55.0, 34, 150, 5) + forest(1.6, 47.6, 10, 50, 6)
             + forest(42.0, 61.0, 40, 190, 7) + forest(45.0, 53.5, 26, 140, 8))
    regions = (region(2.4, 46.6, "GALLIA", 70) + region(-3.6, 39.6, "HISPANIA", 74) + region(-8.0, 39.8, "LVSITANIA", 34, -82)
               + region(10.6, 51.6, "GERMANIA MAGNA", 44) + region(12.8, 43.0, "ITALIA", 56, 48)
               + region(-1.6, 52.6, "BRITANNIA", 40) + region(-4.3, 56.9, "CALEDONIA", 30) + region(-8.0, 53.2, "HIBERNIA", 34)
               + region(9.2, 56.0, "CIMBRI", 26, -70) + region(16.6, 62.4, "SCANDIA", 50, -62) + region(26.6, 64.4, "FENNI", 36, -40)
               + region(23.6, 55.4, "AESTII", 30) + region(20.0, 52.2, "VENEDI", 40) + region(31.0, 49.4, "ROXOLANI", 44)
               + region(18.8, 46.8, "PANNONIA", 34) + region(14.4, 47.7, "NORICVM", 22) + region(9.8, 46.9, "RAETIA", 22)
               + region(24.8, 46.0, "DACIA", 40) + region(23.4, 43.5, "MOESIA", 28) + region(26.8, 41.9, "THRACIA", 28)
               + region(22.0, 40.9, "MACEDONIA", 22) + region(22.2, 38.6, "ACHAIA", 30, -60) + region(17.2, 44.2, "ILLYRICVM", 26, 28)
               + region(34.2, 45.2, "TAVRICA", 20) + region(4.0, 32.6, "AFRICA", 76, spacing=60)
               + region(33.4, 38.6, "ASIA MINOR", 54) + region(40.5, 55.8, "SARMATIA EVROPAEA", 60, -8)
               + region(52.0, 49.0, "SCYTHIA", 56, 12) + region(56.0, 60.5, "HYPERBOREI", 46, 10))
    seas = (sea(-17.0, 47.0, "Oceanus Occidentalis", 74, -12) + sea(3.0, 55.4, "Mare Germanicum", 40, -10)
            + sea(18.6, 55.8, "Mare Svevicum", 36, -26) + sea(4.0, 38.6, "Mare Mediterraneum", 56, -4)
            + sea(34.0, 43.4, "Pontus Euxinus", 44, -6) + sea(15.0, 42.8, "Mare Adriaticum", 28, -40)
            + sea(18.6, 36.4, "Mare Ionium", 32) + sea(25.2, 38.4, "Archipelagus", 28, -60)
            + sea(-6.6, 45.6, "Sinus Aquitanicus", 30, -8) + sea(3.0, 67.4, "Mare Septentrionale", 52, -20)
            + sea(20.6, 61.2, "Sinus Bothnicus", 28, -64) + sea(-3.4, 50.0, "Canalis", 24, -10))
    towns = "".join(town(*t) for t in (
        (12.48, 41.89, "Roma", "s", True), (2.35, 48.86, "Lutetia", "e", True), (-0.12, 51.5, "Londinium", "e", True),
        (16.37, 48.21, "Vienna", "s", True), (19.94, 50.06, "Cracovia", "s", True), (14.42, 50.09, "Praga", "n"),
        (21.01, 52.23, "Varsovia", "e"), (18.65, 54.35, "Gedanum", "s"), (13.4, 52.52, "Berolinum", "e"),
        (10.0, 53.55, "Hamburgum", "w"), (4.9, 52.37, "Amstelodamum", "n"), 
        (4.83, 45.76, "Lugdunum", "e"), (5.37, 43.3, "Massilia", "s"), (-0.58, 44.84, "Burdigala", "e"),
        (-3.7, 40.42, "Matritum", "s", True), (-5.98, 37.39, "Hispalis", "s"), (-9.14, 38.72, "Olisipo", "e"),
        (2.17, 41.39, "Barcino", "e"), (9.19, 45.46, "Mediolanum", "s"), (12.33, 45.44, "Venetiae", "e"),
        (11.25, 43.77, "Florentia", "w"), (14.25, 40.85, "Neapolis", "e"), (13.36, 38.12, "Panormus", "n"),
        (23.73, 37.98, "Athenae", "s"), (28.98, 41.01, "Constantinopolis", "s", True), (19.04, 47.5, "Buda", "e"),
        (20.46, 44.82, "Belgradum", "e"), (25.28, 54.69, "Vilna", "e"), (24.1, 56.95, "Riga", "e"),
        (18.07, 59.33, "Holmia", "w", True), (12.57, 55.68, "Hafnia", "e", True), (10.75, 59.91, "Asloia", "s"),
        (5.32, 60.39, "Bergae", "e"), (-3.19, 55.95, "Edinburgum", "e"), (-6.26, 53.35, "Dublinum", "w"),
        (30.52, 50.45, "Kiovia", "e"), (24.03, 49.84, "Leopolis", "e"), 
        (22.95, 40.64, "Thessalonica", "e"), (18.09, 42.65, "Ragusa", "e"), (20.48, 54.71, "Regiomontium", "e"),
        (22.27, 60.45, "Aboa", "w"), (24.75, 59.44, "Revalia", "e")))
    over = (mts + trees + regions + seas + towns
            + rose(760, 760, 150)
            + ship(660, 1300, 1.25) + ship(520, 1640, 1.0, flip=True)
            + monster(1300, 380, 0.9) + monster(2660, 1900, 0.55, flip=True)
            + rose(3480, 560, 110)
            + cartouche(150, 1650, 760, 330, "EVROPA", "nova et accurata descriptio", "Anno MMXXVI")
            + scale_bar(3060, 1960, 1000))
    return compose(11, pap, under, body, over)


# ---------------------------------------------------------------- 2. Mare Balticum

def amber_drops(points, seed=3):
    rnd = random.Random(seed)
    s = ""
    for lo, la in points:
        x, y = A.proj(lo, la)
        for _ in range(3):
            dx, dy, k = rnd.uniform(-18, 18), rnd.uniform(-12, 12), rnd.uniform(0.8, 1.3)
            s += (f'<g transform="translate({x + dx:.1f},{y + dy:.1f}) scale({k:.2f}) rotate({rnd.uniform(-40, 40):.0f})">'
                  f'<path d="M0,-11 C7,-6 8,6 0,9 C-8,6 -7,-6 0,-11Z" fill="#d9891c" stroke="{INK}" stroke-width="1.4"/>'
                  f'<path d="M-2,-6 C1,-4 2,-1 1,2" fill="none" stroke="#fbe3a2" stroke-width="1.6"/></g>')
    return s


def baltic(ne):
    A.set_view(57.2, 19.6, 7400.0, 1960.0, 1000.0)
    box = (-20.0, 40.0, 60.0, 75.0)
    defs, body = engraved(ne, box, river_rank=8, lines=8)
    body["_defs"] = defs
    pap = "#e6d1a2"
    under = graticule(step=5, lon=(-5, 45), lat=(45, 70)) + rhumbs(3380, 1240, opacity=0.3) + rhumbs(780, 700, opacity=0.22)
    mts = (molehills([(17.4, 49.4), (18.6, 49.4), (19.8, 49.25), (21.0, 49.3), (22.6, 49.1)], 0.9, seed=1)
           + molehills([(14.8, 50.9), (15.8, 50.7), (16.8, 50.3)], 0.8, seed=2)
           + molehills([(8.0, 59.6), (8.6, 60.8), (10.2, 62.0), (12.2, 63.4), (13.6, 64.6)], 0.9, seed=3))
    trees = (forest(23.8, 52.7, 22, 70, 1) + forest(21.6, 53.3, 16, 55, 2) + forest(25.0, 55.0, 18, 70, 3)
             + forest(14.2, 61.4, 18, 80, 4) + forest(33.6, 57.6, 22, 110, 10) + forest(37.0, 54.2, 18, 90, 11) 
             + forest(14.4, 57.4, 14, 60, 7) + forest(18.0, 51.6, 10, 45, 8) + forest(30.0, 54.0, 18, 80, 9))
    regions = (region(19.4, 52.6, "VENEDI", 70) + region(21.8, 53.7, "GALINDAE", 30) + region(23.2, 54.3, "SVDINI", 24)
               + region(24.4, 55.5, "AESTII", 48) + region(25.4, 57.3, "CARBONES", 32) + region(25.6, 58.9, "OSILI", 30)
               + region(17.2, 53.9, "GOTONES", 28) + region(14.6, 53.6, "RVGII", 26) + region(16.8, 51.0, "LVGII", 30)
               + region(15.0, 59.4, "SCANDIA", 62, -8) + region(17.2, 60.6, "SVIONES", 28, -8) + region(14.6, 57.0, "GOVTAE", 34, -8)
               + region(28.6, 62.4, "FENNI", 44, -10) + region(9.2, 56.2, "CIMBRI", 30, -70) + region(11.4, 51.9, "GERMANIA MAGNA", 44)
               + region(28.6, 53.6, "BVDINI", 34) + region(24.6, 50.2, "BASTARNAE", 30) + region(20.0, 50.3, "SARMATIA", 32)
               + region(10.4, 60.6, "HILLEVIONES", 30, -50) + region(33.0, 55.6, "SARMATIA EVROPAEA", 50, 4)
               + region(36.0, 58.6, "HYPERBOREI", 40, 4))
    seas = (sea(17.7, 55.75, "Mare Svevicum", 62, -16, spacing=22) + sea(19.3, 54.75, "Sinus Venedicus", 22, -4, spacing=2) + sea(19.7, 61.7, "Sinus Bothnicus", 36, -72)
            + sea(26.4, 59.95, "Sinus Finnicus", 34, -6) + sea(23.4, 57.6, "Sinus Rigensis", 26, -40)
            + sea(6.2, 57.0, "Mare Germanicum", 44, -6) + sea(11.0, 57.6, "Sinus Codanus", 24, -60))
    towns = "".join(town(*t) for t in (
        (18.65, 54.35, "Gedanum", "w", True), (18.6, 53.01, "Thorunium", "w"),
        (20.48, 54.71, "Regiomontium", "s", True), (21.13, 55.71, "Memela", "e"), (21.01, 52.23, "Varsovia", "e", True),
        (19.94, 50.06, "Cracovia", "e", True), (16.93, 52.41, "Posnania", "e"), (17.04, 51.11, "Vratislavia", "s"),
        (14.55, 53.43, "Stetinum", "w"), (10.69, 53.87, "Lubeca", "w"), 
        (13.09, 54.31, "Stralesunda", "n"), (12.57, 55.68, "Hafnia", "w", True), (13.19, 55.7, "Lunda", "e"),
        (18.07, 59.33, "Holmia", "e", True), (17.64, 59.86, "Vpsalia", "n"), (18.3, 57.64, "Visbia", "w"),
        (16.36, 56.66, "Calmaria", "w"), (24.1, 56.95, "Riga", "e", True), (23.72, 56.65, "Mitavia", "s"),
        (24.75, 59.44, "Revalia", "s"), (26.72, 58.38, "Dorpatum", "e"), (28.19, 59.38, "Narva", "e"),
        (22.27, 60.45, "Aboa", "e"), (25.28, 54.69, "Vilna", "e", True), (23.9, 54.9, "Kovna", "n"),
        (23.83, 53.68, "Grodna", "e"), (23.69, 52.1, "Brestia", "e"), (22.57, 51.25, "Lublinum", "e"),
        (19.7, 52.55, "Plocia", "n"), (13.4, 52.52, "Berolinum", "w"), (24.03, 49.84, "Leopolis", "e"),
        (30.33, 59.94, "", "e"), (27.56, 53.9, "Minscum", "e")) if t[2])
    succ = amber_drops([(19.0, 54.45), (19.6, 54.55), (20.0, 54.95), (20.6, 54.95), (21.1, 55.3), (21.1, 55.75),
                        (21.05, 56.2), (18.2, 54.8), (17.2, 54.7)])
    note = (sea(16.9, 55.1, "hic succinum legitur", 30, -4, spacing=2, col="#8a4d12", op=0.95))
    over = (mts + trees + regions + seas + towns + succ + note
            + rose(780, 700, 130) + rose(3380, 1240, 90)
            + ship(1000, 1250, 1.05) + ship(*A.proj(20.0, 58.3), 0.7, flip=True)
            + monster(640, 1060, 0.62, flip=True)
            + cartouche(150, 1680, 820, 320, "MARE BALTICVM", "cum regionibus adiacentibus", "Anno MMXXVI")
            + scale_bar(3150, 1960, 400))
    return compose(23, pap, under, body, over)


# ---------------------------------------------------------------- 3. Portolan

PORTS = [
    (-9.14, 38.72, "Olisipo"), (-6.29, 36.53, "Gades"), (-4.42, 36.72, "Malaca"), (-0.98, 37.6, "Carthago Nova"),
    (-0.38, 39.47, "Valentia"), (0.52, 40.81, "Dertosa"), (1.25, 41.12, "Tarraco"), (2.17, 41.39, "Barcino", 1),
    (3.12, 42.13, "Emporiae"), (3.0, 43.18, "Narbo"), (5.37, 43.3, "Massilia", 1), (5.93, 43.12, "Tolonium"),
    (7.27, 43.7, "Nicaea"), (8.93, 44.41, "Genua", 1), (10.3, 43.55, "Pisae", 1), (12.29, 41.73, "Ostia"),
    (13.6, 41.2, "Caieta"), (14.25, 40.85, "Neapolis", 1), (14.76, 40.68, "Salernum"), (15.65, 38.11, "Rhegium"),
    (17.24, 40.47, "Tarentum"), (17.94, 40.63, "Brundisium"), (16.87, 41.12, "Barium"), (13.51, 43.62, "Ancona"),
    (12.2, 44.42, "Ravenna"), (12.33, 45.44, "Venetiae", 1), (13.77, 45.65, "Tergeste"), (13.85, 44.87, "Pola"),
    (15.23, 44.12, "Iadera"), (16.44, 43.51, "Spalatum"), (18.09, 42.65, "Ragusa", 1), (19.45, 41.32, "Dyrrachium"),
    (19.49, 40.47, "Avlona"), (21.73, 38.25, "Patrae"), (21.7, 36.82, "Methone"), (23.64, 37.94, "Piraeus"),
    (22.95, 40.64, "Thessalonica"), (26.4, 40.15, "Callipolis"), (28.98, 41.01, "Constantinopolis", 1),
    (27.14, 38.42, "Smyrna"), (27.34, 37.94, "Ephesus"), (30.7, 36.88, "Attalia"), (34.9, 36.9, "Tarsus"),
    (35.84, 34.44, "Tripolis"), (35.5, 33.89, "Berytus"), (35.2, 33.27, "Tyrus"), (35.07, 32.92, "Acon"),
    (34.75, 32.05, "Ioppe"), (34.45, 31.5, "Gaza"), (31.81, 31.42, "Damiata"), (29.92, 31.2, "Alexandria", 1),
    (25.1, 31.8, "Tobruc"), (21.86, 32.82, "Cyrene"), (20.07, 32.12, "Berenice"), (14.29, 32.64, "Leptis Magna"),
    (13.19, 32.89, "Oea"), (10.76, 34.74, "Sfax"), (10.32, 36.85, "Carthago", 1), (7.77, 36.9, "Hippo Regius"),
    (5.08, 36.75, "Bugia"), (3.06, 36.75, "Icosium"), (-0.64, 35.7, "Oranum"), (-5.32, 35.89, "Septa"),
    (-5.8, 35.77, "Tingis"), (-6.8, 34.02, "Sala"), (13.36, 38.12, "Panormus"), (15.29, 37.08, "Syracusae"),
    (15.55, 38.19, "Messana", 1), (9.11, 39.22, "Caralis"), (8.74, 42.0, "Aiacium"), (14.51, 35.9, "Melita"),
    (25.13, 35.34, "Candia", 1), (28.22, 36.44, "Rhodus", 1), (33.94, 35.12, "Famagusta", 1), (2.65, 39.57, "Palma"),
    (27.91, 43.21, "Varna"), (35.15, 42.03, "Sinope"), (35.38, 45.03, "Caffa", 1), (39.72, 41.0, "Trapezus"),
    (30.73, 46.48, ""), (28.65, 44.18, "Tomis"),
]


def land_mask(land_rings):
    from PIL import Image, ImageDraw
    m = Image.new("L", (W // 2, H // 2), 0)
    dr = ImageDraw.Draw(m)
    for ring in land_rings:
        pts = [(x / 2, y / 2) for x, y in (A.proj(*q[:2]) for q in ring)]
        if len(pts) > 2:
            dr.polygon(pts, fill=255)
    return m


def portolan(ne):
    A.set_view(39.2, 15.0, 4100.0, 1960.0, 1090.0)
    box = (-40.0, 5.0, 70.0, 66.0)
    defs, body = engraved(ne, box, wash=None, river_rank=-1, lines=4)
    body["_defs"] = defs
    pap = "#dcc08c"
    body["land"] = body["land"].replace('fill="#f3e5c0" fill-opacity="0.45"', 'fill="#efdcae" fill-opacity="0.6"')
    body["detail"] = ""  # no borders, no rivers: a sea chart
    # Rhumb network: a central rose and sixteen on a circle.
    cx, cy = A.proj(19.0, 36.0)
    R = 860
    under = rhumbs(cx, cy, 4800, 1.3, 0.3)
    nodes = [(cx + R * math.sin(math.radians(k * 22.5)), cy - R * math.cos(math.radians(k * 22.5))) for k in range(16)]
    for x, y in nodes:
        under += rhumbs(x, y, 4800, 1.1, 0.2)
    under += f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{INK}" stroke-width="1.2" opacity="0.25"/>'
    # Islands in colours, as on the charts.
    cols = ["#b23a2a", "#d1a43c", "#4c6f9b", "#5f8a4a"]
    isl = "".join(f'<path d="{d}" fill="{cols[i % 4]}" fill-opacity="0.75"/>' for i, d in enumerate(islands(ne, box, 14, 260)))
    # Port names at right angles to the coast, on the land.
    rings = []
    for f in A.read(ne, "ne_10m_land"):
        for poly in A.polygons(f["geometry"]):
            rings.append(A.clip_ring(poly[0], box))
    mask = land_mask(rings)
    names = ""
    for lo, la, name, *big in PORTS:
        if not name:
            continue
        x, y = A.proj(lo, la)
        if not (80 < x < W - 80 and 80 < y < H - 80):
            continue
        vx = vy = 0.0
        for k in range(36):
            a = math.radians(k * 10)
            px, py = x + 50 * math.cos(a), y + 50 * math.sin(a)
            if 0 <= px / 2 < W // 2 and 0 <= py / 2 < H // 2 and mask.getpixel((int(px / 2), int(py / 2))):
                vx += math.cos(a)
                vy += math.sin(a)
        ang = math.degrees(math.atan2(vy, vx)) if (vx or vy) else 0
        flip = 90 < ang % 360 < 270
        rot = ang + 180 if flip else ang
        col = RED if big else INK
        size = 30 if big else 25
        anchor = "end" if flip else "start"
        names += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5 if big else 3.5}" fill="{col}"/>'
                  f'<text x="{x:.1f}" y="{y:.1f}" dx="{-12 if flip else 12}" dy="9" {HAND} font-size="{size}" fill="{col}" '
                  f'text-anchor="{anchor}" transform="rotate({rot:.1f} {x:.1f} {y:.1f})">{name}</text>')
    mts = molehills(RANGES["atlas"], 1.0, seed=5) + molehills(RANGES["alpes"], 0.9, seed=6) + molehills(RANGES["taurus"], 0.9, seed=7)
    seas = (sea(5.0, 39.0, "Mare Internum", 70, -4, spacing=26) + sea(18.9, 38.7, "Mare Ionium", 30, -62) + sea(24.0, 33.7, "Mare Libycum", 36)
            + sea(25.4, 39.0, "Archipelagus", 30, -60) + sea(31.0, 43.3, "Pontus Euxinus", 44, -8)
            + sea(-12.0, 38.0, "Oceanus", 44, -80))
    over = (isl + mts + names + seas + rose(cx, cy, 170) + rose(nodes[13][0], nodes[13][1], 70)
            + ship(820, 1500, 1.0) + ship(*A.proj(29.6, 33.9), 0.8, flip=True)
            + cartouche(1430, 1690, 900, 300, "MARE INTERNVM", "charta navigatoria", "Anno MMXXVI", light="#f0dfb4")
            + scale_bar(3150, 1960, 500))
    return compose(37, pap, under, body, over)


# ---------------------------------------------------------------- 4. Septentrio

def ice(lo, la, n, seed):
    rnd = random.Random(seed)
    cx, cy = A.proj(lo, la)
    s = ""
    for _ in range(n):
        x, y, r = cx + rnd.uniform(-180, 180), cy + rnd.uniform(-90, 90), rnd.uniform(10, 26)
        pts = []
        for k in range(7):
            a = k * 2 * math.pi / 7 + rnd.uniform(-0.3, 0.3)
            rr = r * rnd.uniform(0.6, 1.2)
            pts.append(f"{x + rr * math.cos(a):.1f},{y + rr * 0.7 * math.sin(a):.1f}")
        s += f'<path d="M{"L".join(pts)}Z" fill="#f6f1e2" stroke="{INK}" stroke-width="1.5"/>'
    return s


def septentrio(ne):
    A.set_view(64.0, 6.0, 3500.0, 1960.0, 1060.0)
    box = (-80.0, 28.0, 120.0, 86.0)
    defs, body = engraved(ne, box, river_rank=7, lines=7)
    body["_defs"] = defs
    pap = "#e4cf9e"
    under = graticule(step=10, lon=(-60, 70), lat=(40, 85)) + rhumbs(*A.proj(-32.0, 60.5), opacity=0.3) + rhumbs(*A.proj(36.0, 73.5), opacity=0.2)
    mts = (molehills(RANGES["scandes"][3:], 0.7, seed=1) + molehills(RANGES["caledonia"], 0.8, seed=2)
           + molehills([(5.9, 44.2), (7.8, 45.9)], 0.8, seed=4))
    trees = (forest(15.0, 59.8, 16, 80, 1) + forest(34.5, 64.2, 18, 90, 2) + forest(33.0, 61.5, 20, 110, 4)
             + forest(44.0, 62.4, 20, 120, 5) + forest(36.0, 57.8, 20, 120, 6))
    regions = (region(-18.6, 65.0, "THVLE", 50) + region(15.6, 63.2, "SCANDIA", 44, -60) + region(14.4, 66.6, "HALOGIA", 26, -55)
               + region(26.0, 65.6, "FENNI", 34, -50) + region(31.4, 62.8, "CARELIA", 28, -40) + region(25.2, 67.7, "LAPPONIA", 32, -30) + region(9.2, 56.2, "CIMBRI", 26, -70)
               + region(-4.2, 57.0, "CALEDONIA", 28) + region(44.0, 65.6, "BIARMIA", 46, 10) + region(40.0, 57.6, "MOSCOVIA", 40, 10) + region(-38.0, 66.5, "GRONLANDIA", 46, 60)
               + region(11.0, 51.8, "GERMANIA MAGNA", 40) + region(21.0, 52.6, "SARMATIA", 40) + region(25.6, 57.4, "LIVONIA", 30))
    seas = (sea(-8.0, 70.0, "Mare Glaciale", 64, -24, spacing=22) + sea(-22.0, 57.6, "Oceanus Septentrionalis", 50, -14)
            + sea(0.0, 67.2, "Mare Norvegicum", 44, -30) + sea(20.3, 62.0, "Sinus Bothnicus", 26, -70)
            + sea(18.6, 56.6, "Mare Svevicum", 34, -30) + sea(3.0, 56.0, "Mare Germanicum", 34, -16)
            + sea(37.8, 65.6, "Mare Album", 28, 4))
    towns = "".join(town(*t) for t in (
        (10.4, 63.43, "Nidrosia", "e", True), (5.32, 60.39, "Bergae", "w"), (10.75, 59.91, "Asloia", "e"),
        (18.07, 59.33, "Holmia", "e", True), (17.64, 59.86, "Vpsalia", "n"), (22.27, 60.45, "Aboa", "s"),
        (12.57, 55.68, "Hafnia", "w", True), (24.15, 65.85, "Tornea", "e"), (31.1, 70.37, "Vardohusia", "w"),
        (-20.5, 64.15, "Scalholtum", "s"), (-21.9, 64.15, "", "s"), (-3.19, 55.95, "Edinburgum", "e"),
        (24.75, 59.44, "Revalia", "e"), (24.1, 56.95, "Riga", "e"), (-6.77, 62.01, "Thorshavnia", "e")) if t[2])
    x_m, y_m = A.proj(12.6, 67.75)
    malstrom = whirlpool(x_m - 40, y_m + 10, 46) + sea(10.4, 67.2, "Malstrom", 24, -10, spacing=2, col=INK)
    over = (mts + trees + regions + seas + towns + malstrom
            + ice(-22.0, 73.5, 14, 1) + ice(-30.0, 68.6, 10, 2) + ice(25.0, 76.0, 10, 3)
            + rose(*A.proj(-32.0, 60.5), 140) + rose(*A.proj(36.0, 73.5), 90)
            + monster(*A.proj(-19.5, 60.6), 0.7) + monster(*A.proj(-13.0, 55.2), 0.6, flip=True)
            + monster(*A.proj(42.0, 70.5), 0.55, body="#6c5a7a")
            + ship(*A.proj(-1.0, 63.6), 0.95, flip=True) + ship(*A.proj(-26.0, 55.0), 0.85)
            + cartouche(150, 1680, 820, 320, "SEPTENTRIO", "regiones et maria borealia", "Anno MMXXVI")
            + scale_bar(3150, 1960, 1000))
    return compose(41, pap, under, body, over)


def main():
    ne, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    only = sys.argv[3:] or ["1", "2", "3", "4"]
    for i, f in enumerate((europa, baltic, portolan, septentrio), 1):
        if str(i) in only:
            open(os.path.join(out, f"antiqua-{i}.svg"), "w").write(f(ne))


if __name__ == "__main__":
    main()
