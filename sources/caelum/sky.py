"""Caelum wallpaper set: the sky over Europe, drawn from star catalogue data.

python3 -I sky.py DATA_DIR OUTDIR [numbers]
DATA_DIR holds d3-celestial's stars.6.json, constellations.json, constellations.lines.json,
constellations.bounds.json, mw.json and starnames.json. Writes OUTDIR/caelum-<n>.svg (3840x2160).
The place is 52 deg N, 19 deg E (the middle of Poland); names are Latin.
"""
import json, math, os, random, sys

W, H = 3840, 2160
LAT, LON = 52.0, 19.0
SANS = 'font-family="Noto Sans"'
SERIF = 'font-family="Noto Serif" font-style="italic"'
CAPS = 'font-family="P052"'
HAND = 'font-family="Z003"'
R2D, D2R = 180 / math.pi, math.pi / 180

# Well-known star names (the catalogue has hundreds of new IAU names nobody knows).
NAMES = {"Sirius", "Canopus", "Arcturus", "Vega", "Capella", "Rigel", "Procyon", "Betelgeuse", "Altair",
         "Aldebaran", "Spica", "Antares", "Pollux", "Fomalhaut", "Deneb", "Regulus", "Castor", "Bellatrix",
         "Alnilam", "Alnitak", "Mintaka", "Saiph", "Polaris", "Dubhe", "Merak", "Alkaid", "Mizar", "Alioth",
         "Albireo", "Mirfak", "Algol", "Alpheratz", "Hamal", "Schedar", "Caph", "Denebola", "Rasalhague",
         "Alphecca", "Kochab", "Eltanin", "Elnath", "Alcyone", "Nunki", "Kaus Australis", "Shaula", "Menkar",
         "Enif", "Markab", "Scheat", "Algenib", "Mirach", "Almach", "Alhena", "Adhara", "Wezen", "Mira",
         "Rasalgethi", "Sadr", "Gienah", "Diphda", "Zubenelgenubi", "Cor Caroli", "Thuban"}


# ---------------------------------------------------------------- data
def load(d, name):
    return json.load(open(os.path.join(d, name)))


def stars(d, maxmag=6.0):
    names = load(d, "starnames.json")
    out = []
    for f in load(d, "stars.6.json")["features"]:
        m = f["properties"]["mag"]
        if m > maxmag:
            continue
        ra, de = f["geometry"]["coordinates"]
        try:
            bv = float(f["properties"]["bv"])
        except (TypeError, ValueError):
            bv = 0.6
        n = names.get(str(f["id"]), {}).get("name", "")
        out.append((ra % 360, de, m, bv, n if n in NAMES else ""))
    return out


def lines(d):
    return {f["id"]: f["geometry"]["coordinates"] for f in load(d, "constellations.lines.json")["features"]}


def cnames(d):
    return {f["id"]: (f["properties"]["la"] if "la" in f["properties"] else f["properties"]["name"],
                      f["properties"]["display"] if "display" in f["properties"] else None,
                      f["geometry"]["coordinates"], int(f["properties"].get("rank", 3)))
            for f in load(d, "constellations.json")["features"]}


def bounds(d):
    return {f["id"]: f["geometry"]["coordinates"][0] for f in load(d, "constellations.bounds.json")["features"]}


def milky(d):
    """Five nested brightness levels, each a list of rings of (ra, dec)."""
    return [[ring for poly in f["geometry"]["coordinates"] for ring in poly] for f in load(d, "mw.json")["features"]]


# ---------------------------------------------------------------- sky geometry
def vec(ra, de):
    a, d = ra * D2R, de * D2R
    return (math.cos(d) * math.cos(a), math.cos(d) * math.sin(a), math.sin(d))


def lst(y, mo, day, ut_h):
    """Local sidereal time in degrees at LON."""
    if mo <= 2:
        y, mo = y - 1, mo + 12
    a = y // 100
    jd = int(365.25 * (y + 4716)) + int(30.6001 * (mo + 1)) + day + 2 - a + a // 4 - 1524.5 + ut_h / 24
    return (280.46061837 + 360.98564736629 * (jd - 2451545.0) + LON) % 360


def altaz(ra, de, t):
    """(alt, az) in degrees, az from north through east, at sidereal time t."""
    h, d, p = (t - ra) * D2R, de * D2R, LAT * D2R
    sa = math.sin(d) * math.sin(p) + math.cos(d) * math.cos(p) * math.cos(h)
    alt = math.asin(max(-1, min(1, sa)))
    az = math.atan2(-math.cos(d) * math.sin(h), math.sin(d) * math.cos(p) - math.cos(d) * math.sin(p) * math.cos(h))
    return alt * R2D, az * R2D % 360


class Horizon:
    """The sky as seen standing at LAT, looking towards azimuth az0: stereographic, centred on the horizon
    point at the bottom of the frame (y = hy), so the horizon is a straight line; growing azimuth to the right."""

    CAP = math.cos(115 * D2R)  # rings are clipped to this cap around the view centre before projecting

    def __init__(self, t, az0, scale, hy):
        self.t, self.az0, self.s, self.hy = t, az0, scale, hy
        a = az0 * D2R
        self.c = (math.sin(a), math.cos(a), 0.0)
        self.r = (math.cos(a), -math.sin(a), 0.0)
        self.u = (0.0, 0.0, 1.0)

    def h(self, ra, de):
        alt, az = altaz(ra, de, self.t)
        a, z = alt * D2R, az * D2R
        return (math.cos(a) * math.sin(z), math.cos(a) * math.cos(z), math.sin(a))

    def p3(self, p):
        k = 1 + sum(x * y for x, y in zip(p, self.c))
        if k < 1 + self.CAP - 1e-6:
            return None
        k = 2 / k
        return (W / 2 + self.s * k * sum(x * y for x, y in zip(p, self.r)),
                self.hy - self.s * k * sum(x * y for x, y in zip(p, self.u)))

    def aa(self, alt, az):
        a, z = alt * D2R, az * D2R
        return self.p3((math.cos(a) * math.sin(z), math.cos(a) * math.cos(z), math.sin(a)))

    def __call__(self, ra, de):
        return self.p3(self.h(ra, de))

    def ring(self, ring):
        """Project a ring; points beyond the cap are pushed onto the cap's edge circle (far outside the
        frame), and the edge is followed along its arc, so no chord can cut across the picture."""
        rc = self.s * 2 * math.tan(math.acos(self.CAP) / 2)
        out, last = [], None
        for a, d in dense(list(ring), 1.0):
            p = self.h(a, d)
            q = self.p3(p)
            if q is not None:
                out.append(q)
                last = None
                continue
            x, y = sum(u * v for u, v in zip(p, self.r)), sum(u * v for u, v in zip(p, self.u))
            if abs(x) + abs(y) < 1e-9:
                continue
            ang = math.atan2(y, x)
            if last is not None:
                da = (ang - last + math.pi) % (2 * math.pi) - math.pi
                n = int(abs(da) / 0.05)
                out += [(W / 2 + rc * math.cos(last + da * k / (n + 1)), self.hy - rc * math.sin(last + da * k / (n + 1)))
                        for k in range(1, n + 1)]
            out.append((W / 2 + rc * math.cos(ang), self.hy - rc * math.sin(ang)))
            last = ang
        return path(out, True)


class Polar:
    """Azimuthal equidistant chart centred on the north celestial pole; RA grows anticlockwise as on a planisphere."""

    def __init__(self, r_edge, edge_dec, cx, cy, rot=0.0):
        self.k = r_edge / (90 - edge_dec)
        self.cx, self.cy, self.rot = cx, cy, rot

    def rad(self, de):
        return self.k * (90 - de)

    def __call__(self, ra, de):
        r = self.rad(de)
        a = (ra + self.rot) * D2R
        return (self.cx + r * math.sin(a), self.cy + r * math.cos(a))


class Hammer:
    """Whole-sky Hammer projection, east (growing RA) to the left as seen from inside the sphere."""

    def __init__(self, ra0, rx, cx, cy):
        self.ra0, self.rx, self.cx, self.cy = ra0, rx, cx, cy

    def __call__(self, ra, de):
        l = ((ra - self.ra0 + 180) % 360 - 180) * D2R
        p = de * D2R
        z = math.sqrt(1 + math.cos(p) * math.cos(l / 2))
        x = 2 * math.sqrt(2) * math.cos(p) * math.sin(l / 2) / z
        y = math.sqrt(2) * math.sin(p) / z
        return (self.cx - x / (2 * math.sqrt(2)) * self.rx, self.cy - y / math.sqrt(2) * self.rx / 2)


# ---------------------------------------------------------------- drawing helpers
def path(pts, close=False):
    out, pen = [], False
    for p in pts:
        if p is None:
            pen = False
            continue
        out.append(f"{'L' if pen else 'M'}{p[0]:.1f} {p[1]:.1f}")
        pen = True
    return "".join(out) + ("Z" if close and out else "")


def dense(ring, step=2.0):
    """Interpolate a ring of (ra, dec) so that long sides stay curved after projection."""
    out = []
    for (a1, d1), (a2, d2) in zip(ring, ring[1:] + ring[:1]):
        da = (a2 - a1 + 180) % 360 - 180
        n = max(1, int(max(abs(da), abs(d2 - d1)) / step))
        out += [(a1 + da * i / n, d1 + (d2 - d1) * i / n) for i in range(n)]
    return out


def wrap_ok(proj, a, b, limit):
    return a is not None and b is not None and math.hypot(a[0] - b[0], a[1] - b[1]) < limit


def poly_path(proj, ring, limit=900, step=2.0):
    pts = [proj(a, d) for a, d in dense(list(ring), step)]
    segs, cur = [], []
    for p in pts:
        if cur and not wrap_ok(proj, cur[-1], p, limit):
            segs.append(cur)
            cur = []
        if p is not None:
            cur.append(p)
    segs.append(cur)
    if len(segs) == 1:
        return path(segs[0], True)
    return "".join(path(s) for s in segs if len(s) > 1)


def line_path(proj, coords, limit=900):
    out = []
    for seg in coords:
        pts = []
        for (a1, d1), (a2, d2) in zip(seg, seg[1:]):
            da = (a2 - a1 + 180) % 360 - 180
            n = max(1, int(max(abs(da), abs(d2 - d1)) / 1.5))
            pts += [(a1 + da * i / n, d1 + (d2 - d1) * i / n) for i in range(n)]
        pts.append(tuple(seg[-1]))
        pp, cur = [proj(a % 360, d) for a, d in pts], []
        for p in pp:
            if p is None or (cur and math.hypot(p[0] - cur[-1][0], p[1] - cur[-1][1]) > limit):
                out.append(path(cur))
                cur = [] if p is None else [p]
            else:
                cur.append(p)
        out.append(path(cur))
    return "".join(o for o in out if "L" in o)


def star_col(bv):
    if bv < 0.0:
        return "#cfe0ff"
    if bv < 0.3:
        return "#eef2ff"
    if bv < 0.6:
        return "#fff8ec"
    if bv < 1.0:
        return "#ffe9c4"
    if bv < 1.4:
        return "#ffd49a"
    return "#ffbd80"


def radius(m, base=11.0, fall=0.42, low=1.1):
    return max(low, base * math.exp(-fall * (m + 1.5)))


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def text(x, y, s, size, fill, font=SANS, anchor="middle", extra=""):
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size:.0f}" fill="{fill}" {font} '
            f'text-anchor="{anchor}" {extra}>{esc(s)}</text>')


def inside(p, m=0):
    return p is not None and -m <= p[0] <= W + m and -m <= p[1] <= H + m


def svg(body, bg, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{defs}</defs><rect width="{W}" height="{H}" fill="{bg}"/>{body}</svg>')


def draw_sky(d, proj, *, maxmag=6.0, mw_col="#c9d4ff", mw_op=(0.035, 0.035, 0.04, 0.045, 0.05), line_col="#8fa3d9",
             line_op=0.32, line_w=2.4, label_col="#8fa3d9", label_size=30, star_scale=1.0, names=True,
             name_col="#d8dff5", limit=900, glow=True, label_min_rank=3, skip_labels=(), names_mag=9.0, skip_names=(), label_at=None):
    """Milky Way, constellation lines and names, stars. Returns SVG and the bright stars on screen."""
    out = []
    for lvl, rings in enumerate(milky(d)):
        dd = "".join(proj.ring(r) if hasattr(proj, "ring") else poly_path(proj, r, limit, 1.0) for r in rings)
        out.append(f'<path d="{dd}" fill="{mw_col}" fill-opacity="{mw_op[lvl]}" fill-rule="evenodd"/>')
    ln = lines(d)
    out.append(f'<path d="{"".join(line_path(proj, c, limit) for c in ln.values())}" fill="none" stroke="{line_col}" '
               f'stroke-opacity="{line_op}" stroke-width="{line_w}" stroke-linecap="round" stroke-linejoin="round"/>')
    for cid, (la, disp, coord, rank) in cnames(d).items():
        if rank > label_min_rank or cid in skip_labels:
            continue
        p = proj(*((label_at or {}).get(cid) or (disp[:2] if disp else coord)))
        if inside(p, -60):
            out.append(text(p[0], p[1], la.upper(), label_size, label_col,
                            extra='letter-spacing="6" fill-opacity="0.85"'))
    st = sorted(stars(d, maxmag), key=lambda s: -s[2])
    bright = []
    for ra, de, m, bv, n in st:
        p = proj(ra, de)
        if not inside(p, 20):
            continue
        r = radius(m) * star_scale
        c = star_col(bv)
        if glow and m < 2.2:
            out.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{r * 2.6:.1f}" fill="{c}" fill-opacity="0.10"/>')
        out.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{r:.1f}" fill="{c}"/>')
        if n:
            bright.append((p, n, m, r))
    seen = set()
    bright = [b for b in sorted(bright, key=lambda b: b[2]) if not (b[1] in seen or seen.add(b[1]))]
    if names:
        for p, n, m, r in bright:
            if m > names_mag or n in skip_names:
                continue
            out.append(text(p[0] + r + 14, p[1] + 10, n, 28, name_col, SERIF, "start", 'fill-opacity="0.8"'))
    return "".join(out), bright


# ---------------------------------------------------------------- landscapes
def ridge(view, az_from, az_to, profile, fill, extra=""):
    pts = []
    n = 400
    for i in range(n + 1):
        az = az_from + (az_to - az_from) * i / n
        pts.append(view.aa(profile(az), az % 360))
    pts = [p for p in pts if p]
    return f'<path d="{path(pts)}L{W + 50} {H + 50}L-50 {H + 50}Z" fill="{fill}" {extra}/>'


def noise(seed):
    rnd = random.Random(seed)
    waves = [(rnd.uniform(0.02, 0.2), rnd.uniform(0, 6.3), rnd.uniform(0.2, 1)) for _ in range(7)]
    return lambda x: sum(a * math.sin(f * x * 6 + ph) for f, ph, a in waves) / 3


def pines(view, az_from, az_to, base, seed, fill, count=60, hmin=1.2, hmax=3.4):
    """Simple fir silhouettes standing on the ridge `base(az)`."""
    rnd = random.Random(seed)
    out = []
    for _ in range(count):
        az = rnd.uniform(az_from, az_to)
        b = base(az)
        h = rnd.uniform(hmin, hmax)
        p0, p1 = view.aa(b - 0.3, az % 360), view.aa(b + h, az % 360)
        if not p0 or not p1:
            continue
        hh = p0[1] - p1[1]
        w = hh * rnd.uniform(0.26, 0.34)
        x, y = p0[0], p0[1]
        pts = [(x, y - hh)]
        tiers = 5
        for k in range(1, tiers + 1):
            yy = y - hh + hh * k / tiers
            ww = w * k / tiers
            pts = [(x - ww, yy), (x - ww * 0.45, yy - hh * 0.06)] + pts + [(x + ww * 0.45, yy - hh * 0.06), (x + ww, yy)]
        out.append(f'<path d="{path(pts, True)}" fill="{fill}"/><rect x="{x - w * 0.06:.1f}" y="{y - 2:.1f}" '
                   f'width="{w * 0.12:.1f}" height="{hh * 0.1 + 6:.1f}" fill="{fill}"/>')
    return "".join(out)


def caption(x, y, title, sub, col, sub_col, anchor="start"):
    return (text(x, y, title, 64, col, SANS, anchor, 'letter-spacing="22" font-weight="300"') +
            text(x, y + 62, sub, 34, sub_col, SERIF, anchor))


# ---------------------------------------------------------------- 1: winter sky
def hiems(d):
    t = lst(2027, 1, 15, 20.5)  # 21:30 CET
    v = Horizon(t, 176, 1380, 1830)
    hy = 1830
    sky, bright = draw_sky(d, v, maxmag=5.6, skip_labels=("Mon", "Lep", "Eri", "Cnc", "Sex", "Col"), label_at={"Ori": (78.5, 15.5)},
                           skip_names=("Mintaka", "Alnitak", "Alnilam", "Menkar", "Markab", "Hamal", "Bellatrix"))
    prof_far = lambda az: 1.8 + 1.2 * noise(4)(az / 9) + 0.9 * math.sin(az / 14)
    prof_near = lambda az: 0.2 + 0.7 * noise(9)(az / 6)
    snow = lambda az: -3.2 + 0.8 * noise(13)(az / 5) + 1.2 * math.sin((az - 150) / 20)
    land = (ridge(v, 70, 290, prof_far, "#141e36") +
            pines(v, 80, 280, prof_far, 2, "#141e36", 150, 1.2, 2.6) +
            ridge(v, 70, 290, prof_near, "#0b1224") +
            pines(v, 70, 290, prof_near, 5, "#0b1224", 60, 2.4, 6.5) +
            ridge(v, 70, 290, snow, "#1b2540"))
    belt = v(83.0, -1.0)
    neb_belt = text(belt[0] + 70, belt[1] + 10, "Cingulum Orionis", 26, "#d8dff5", SERIF, "start", 'fill-opacity="0.7"')
    m42 = v(83.82, -5.39)
    neb = (text(m42[0] - 34, m42[1] + 8, "M42", 24, "#f0b8c8", SANS, "end", 'fill-opacity="0.7"') + neb_belt)
    ple = v(56.75, 24.12)
    neb += text(ple[0] + 50, ple[1] - 34, "Pleiades", 28, "#d8dff5", SERIF, "start", 'fill-opacity="0.8"')
    cap = caption(140, 1990, "CAELVM HIEMALE", "52° N · 15 I · 21:30 — Orion, Sirius, Pleiades", "#e6ebf7", "#f2c46b")
    return svg(sky + neb + land + cap, "#0d1426")


# ---------------------------------------------------------------- 2: summer sky with the Perseids
def aestas(d):
    t = lst(2026, 8, 12, 21.0)  # 23:00 CEST, the night of the Perseids
    v = Horizon(t, 168, 1380, 1830)
    sky, bright = draw_sky(d, v, maxmag=5.6, mw_op=(0.05, 0.05, 0.055, 0.06, 0.07),
                           skip_labels=("Sct", "Sge", "Vul", "Ser", "Del", "Equ", "And", "Psc", "PsA", "Mic"),
                           skip_names=("Mirach", "Rasalgethi", "Kaus Australis"))
    trig = ""
    # Perseids: streaks pointing away from the radiant in Perseus (RA 48, Dec +58).
    q = v.h(48, 58)  # the radiant is far to the left of the frame: project it without the cap
    k = 2 / (1 + sum(x * y for x, y in zip(q, v.c)))
    rad = (W / 2 + v.s * k * sum(x * y for x, y in zip(q, v.r)), v.hy - v.s * k * q[2])
    rnd = random.Random(8)
    met = []
    for _ in range(6):
        x, y = rnd.uniform(500, 3400), rnd.uniform(160, 1200)
        dx, dy = x - rad[0], y - rad[1]
        n = math.hypot(dx, dy)
        ln = rnd.uniform(140, 320)
        x0, y0 = x - dx / n * ln, y - dy / n * ln
        nx, ny = -dy / n * 3.2, dx / n * 3.2
        met.append(f'<path d="M{x0:.1f} {y0:.1f}L{x + nx:.1f} {y + ny:.1f}L{x - nx:.1f} {y - ny:.1f}Z" fill="#fff4dc" '
                   f'fill-opacity="0.6"/><circle cx="{x:.0f}" cy="{y:.0f}" r="3.4" fill="#fff8ea"/>')
    # Baltic dunes: low sand hills with grass and the sea line on the right
    dune = lambda az: 0.8 + 2.4 * max(0, math.sin((az - 95) / 19)) ** 2 + 0.3 * noise(3)(az / 3)
    near = lambda az: -1.5 + 2.2 * max(0, math.sin((az - 60) / 23)) + 0.25 * noise(6)(az / 2)
    grass = []
    rg = random.Random(12)
    for _ in range(420):
        az = rg.uniform(70, 260)
        b = near(az)
        p0 = v.aa(b - 0.2, az % 360)
        if not p0:
            continue
        hgt = rg.uniform(40, 120)
        bend = rg.uniform(-24, 24)
        grass.append(f'M{p0[0]:.0f} {p0[1] + 4:.0f}Q{p0[0] + bend / 3:.0f} {p0[1] - hgt / 2:.0f} '
                     f'{p0[0] + bend:.0f} {p0[1] - hgt:.0f}')
    sea_pts = [v.aa(0.05, az) for az in range(150, 291)]
    sea = f'<path d="{path(sea_pts)}" stroke="#9fb0d8" stroke-opacity="0.22" stroke-width="2" fill="none"/>'
    land = (sea + ridge(v, 60, 300, dune, "#121a2c") + ridge(v, 60, 300, near, "#0a0f1c") +
            f'<path d="{"".join(grass)}" stroke="#0a0f1c" stroke-width="3.2" fill="none" stroke-linecap="round"/>')
    cap = caption(140, 1990, "CAELVM AESTIVVM", "52° N · 12 VIII · 23:00 — Via Lactea et Perseides",
                  "#e6ebf7", "#f2c46b")
    return svg(sky + trig + "".join(met) + land + cap, "#0c1222")


# ---------------------------------------------------------------- 3: planisphere
def septentrio(d):
    cx, cy, r = 2440, 1080, 960
    pr = Polar(r, -38, cx, cy, rot=180)
    clip = f'<clipPath id="disc"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
    sky, _ = draw_sky(d, pr, maxmag=5.4, label_size=24, star_scale=0.85, limit=3000, label_min_rank=1,
                      names_mag=1.3, skip_names=("Fomalhaut", "Canopus", "Antares"),
                      skip_labels=("Aql", "Cyg", "CMa", "Tau", "Sco", "Sgr"))
    grid = []
    for dec in (-30, 0, 30, 60):
        rr = pr.rad(dec)
        grid.append(f'<circle cx="{cx}" cy="{cy}" r="{rr:.1f}" fill="none" stroke="#8fa3d9" stroke-opacity="0.16" '
                    f'stroke-width="1.6"/>')
    for h in range(24):
        a = pr(h * 15, 89.0)
        b = pr(h * 15, -38)
        grid.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" stroke="#8fa3d9" stroke-opacity="0.10" '
                    f'stroke-width="1.4"/>')
    # circle of stars that never set at 52 N (dec > 38)
    rc = pr.rad(38)
    circ = (f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="none" stroke="#f2c46b" stroke-opacity="0.55" '
            f'stroke-width="2.6" stroke-dasharray="3 14" stroke-linecap="round"/>')
    eq = pr(180, 38)
    # ecliptic
    eps = 23.44 * D2R
    ecl = []
    for i in range(361):
        lam = i * D2R
        ra = math.atan2(math.sin(lam) * math.cos(eps), math.cos(lam)) * R2D
        de = math.asin(math.sin(eps) * math.sin(lam)) * R2D
        ecl.append(pr(ra % 360, de))
    eclp = (f'<path d="{path(ecl)}" fill="none" stroke="#f2c46b" stroke-opacity="0.30" stroke-width="2" '
            f'stroke-dasharray="20 14"/>')
    ring = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#c9d4ff" stroke-opacity="0.45" '
            f'stroke-width="3"/><circle cx="{cx}" cy="{cy}" r="{r + 70}" fill="none" stroke="#c9d4ff" '
            f'stroke-opacity="0.25" stroke-width="2"/>']
    for h in range(24):
        a = (h * 15 + 180) * D2R
        x, y = cx + (r + 36) * math.sin(a), cy + (r + 36) * math.cos(a)
        ring.append(text(x, y + 11, f"{h}h", 30, "#c9d4ff", SANS, "middle", 'fill-opacity="0.6"'))
        for k in range(1, 4):
            b = (h * 15 + k * 3.75 + 180) * D2R
            ring.append(f'<circle cx="{cx + (r + 36) * math.sin(b):.1f}" cy="{cy + (r + 36) * math.cos(b):.1f}" '
                        f'r="2.6" fill="#c9d4ff" fill-opacity="0.35"/>')
    body = (f'<g clip-path="url(#disc)"><circle cx="{cx}" cy="{cy}" r="{r}" fill="#101a33"/>{"".join(grid)}'
            f'{sky}{eclp}{circ}</g>{"".join(ring)}'
            + text(eq[0], eq[1] + 44, "semper supra horizontem", 26, "#f2c46b", SERIF, "middle",
                   'fill-opacity="0.85"'))
    n_vis = sum(1 for s in stars(d) if s[1] > -38)
    n_cp = sum(1 for s in stars(d) if s[1] > 38)
    info = [caption(160, 330, "SEPTENTRIO", "caelum quod ex Europa conspicitur", "#e6ebf7", "#f2c46b")]
    facts = [(f"{n_vis}", "stellae oculo nudo visibiles"), (f"{n_cp}", "numquam occidunt"),
             ("88", "constellationes in toto caelo"), ("52° N", "latitudo")]
    for i, (big, small) in enumerate(facts):
        y = 640 + i * 230
        info.append(f'<rect x="160" y="{y - 70}" width="6" height="120" fill="#f2c46b" fill-opacity="0.8"/>')
        info.append(text(200, y + 4, big, 84, "#e6ebf7", SANS, "start", 'font-weight="300"'))
        info.append(text(200, y + 50, small, 32, "#a9b6d8", SERIF, "start"))
    return svg(body + "".join(info), "#0b1222", clip)


# ---------------------------------------------------------------- 4: Hevelius, on paper
HEVELIUS = {"Lac": "Lacerta", "Lyn": "Lynx", "Sex": "Sextans", "LMi": "Leo Minor", "CVn": "Canes Venatici",
            "Vul": "Vulpecula", "Sct": "Scutum"}


def firmamentum(d):
    ink, red = "#3a2715", "#9b3221"
    pr = Hammer(180, 1650, W / 2, 1190)
    defs = ('<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" '
            'baseFrequency="0.9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 0.35 0 0 0 0 0.25 0 0 0 0 '
            '0.12 0 0 0 0.10 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>'
            '<filter id="stain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" '
            'baseFrequency="0.0016" numOctaves="4" seed="21"/><feColorMatrix values="0 0 0 0 0.55 0 0 0 0 0.38 '
            '0 0 0 0 0.16 0 0 0 0.55 -0.12"/></filter>'
            '<pattern id="hatch" width="18" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">'
            f'<path d="M0 0V18" stroke="{ink}" stroke-opacity="0.22" stroke-width="2"/></pattern>')
    outline = [pr(180.001 + 0, de) for de in range(-90, 91)] + [pr(179.999, de) for de in range(90, -91, -1)]
    outline = [pr(359.999, de) for de in range(-90, 91)] + [pr(0.001, de) for de in range(90, -91, -1)]
    oval = path(outline, True)
    clip = f'<clipPath id="oval"><path d="{oval}"/></clipPath>'
    bnd = bounds(d)
    shade = []
    cols = ["#c9706a", "#7f9e5a", "#d6a83f", "#c88a48", "#9d8aa0", "#6f97b4", "#b07c5a"]
    for i, cid in enumerate(HEVELIUS):
        shade.append(f'<path d="{poly_path(pr, bnd[cid], 2000, 0.5)}" fill="{cols[i]}" fill-opacity="0.55"/>')
    allb = "".join(poly_path(pr, b, 2000, 1.0) for b in bnd.values())
    # the part of the sky that never rises at 52 N
    south = ([(0.01, -38)] + [(ra, -38) for ra in range(2, 359, 2)] + [(359.99, -38), (359.99, -89.9)] +
             [(ra, -89.9) for ra in range(358, 1, -2)] + [(0.01, -89.9)])
    hidden = f'<path d="{poly_path(pr, south, 2000, 2)}" fill="url(#hatch)"/>'
    grid = []
    for dec in range(-60, 61, 30):
        grid.append(line_path(pr, [[(ra, dec) for ra in range(0, 361, 3)]], 2000))
    for ra in range(0, 360, 30):
        grid.append(line_path(pr, [[(ra + 0.001, de) for de in range(-90, 91, 3)]], 2000))
    lns = "".join(line_path(pr, c, 2000) for c in lines(d).values())
    st = []
    for ra, de, m, bv, n in sorted(stars(d, 5.5), key=lambda s: -s[2]):
        p = pr(ra, de)
        rr = radius(m, 9.5, 0.45, 1.1)
        if m < 2.5:  # old atlases draw bright stars as little stars
            k = [(p[0] + (rr * 1.9 if j % 2 == 0 else rr * 0.75) * math.sin(j * math.pi / 4),
                  p[1] - (rr * 1.9 if j % 2 == 0 else rr * 0.75) * math.cos(j * math.pi / 4)) for j in range(8)]
            st.append(f'<path d="{path(k, True)}" fill="{ink}"/>')
        else:
            st.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{rr:.1f}" fill="{ink}"/>')
    labels = []
    cn = cnames(d)
    for cid, (la, disp, coord, rank) in cn.items():
        p = pr(*(disp[:2] if disp else coord))
        if cid in HEVELIUS:
            labels.append(text(p[0], p[1] + 14, la.upper(), 40, red, CAPS, "middle", 'letter-spacing="4" font-weight="bold"'))
        elif rank <= 1:
            labels.append(text(p[0], p[1] + 10, la, 30, ink, HAND, "middle", 'fill-opacity="0.85"'))
    eps = 23.44 * D2R
    ecl = [(math.atan2(math.sin(i * D2R) * math.cos(eps), math.cos(i * D2R)) * R2D % 360,
            math.asin(math.sin(eps) * math.sin(i * D2R)) * R2D) for i in range(0, 361, 2)]
    body = (f'<rect width="{W}" height="{H}" fill="#e8d4a6"/>'
            f'<rect width="{W}" height="{H}" filter="url(#stain)"/>'
            f'<g clip-path="url(#oval)">{hidden}'
            f'<path d="{"".join(grid)}" fill="none" stroke="{ink}" stroke-opacity="0.18" stroke-width="1.6"/>'
            f'<path d="{allb}" fill="none" stroke="{ink}" stroke-opacity="0.28" stroke-width="1.4" '
            f'stroke-dasharray="2 8" stroke-linecap="round"/>{"".join(shade)}'
            f'<path d="{line_path(pr, [ecl], 2000)}" fill="none" stroke="{red}" stroke-opacity="0.6" stroke-width="2.4"/>'
            f'<path d="{lns}" fill="none" stroke="{ink}" stroke-opacity="0.35" stroke-width="1.8"/>'
            f'{"".join(st)}{"".join(labels)}</g>'
            f'<path d="{oval}" fill="none" stroke="{ink}" stroke-width="5"/>'
            f'<path d="{oval}" fill="none" stroke="{ink}" stroke-width="1.6" transform="translate({W / 2} 1190) '
            f'scale(1.012) translate({-W / 2} -1190)"/>')
    title = (text(W / 2, 170, "FIRMAMENTVM SOBIESCIANVM", 86, ink, CAPS, "middle", 'letter-spacing="14"') +
             text(W / 2, 240, "constellationes novae Johannis Hevelii, Gedani MDCXC", 46, red, HAND, "middle"))
    note = (f'<g transform="translate(150 1880)">{text(0, 0, "pars caeli in Evropa numquam conspecta", 36, ink, HAND, "start")}'
            f'<rect x="-70" y="-34" width="50" height="40" fill="url(#hatch)" stroke="{ink}" stroke-width="1.5"/></g>')
    leg = []
    for i, cid in enumerate(HEVELIUS):
        x = W - 760 + (i % 2) * 330
        y = 1800 + (i // 2) * 62
        leg.append(f'<rect x="{x}" y="{y - 30}" width="40" height="36" fill="{cols[i]}" fill-opacity="0.55" '
                   f'stroke="{ink}" stroke-width="1.5"/>' + text(x + 56, y, HEVELIUS[cid], 34, ink, HAND, "start"))
    return svg(body + title + note + "".join(leg) + f'<rect width="{W}" height="{H}" filter="url(#grain)"/>',
               "#e8d4a6", defs + clip)


def main():
    d, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    only = sys.argv[3:] or ["1", "2", "3", "4"]
    for i, f in enumerate((hiems, aestas, septentrio, firmamentum), 1):
        if str(i) in only:
            open(os.path.join(out, f"caelum-{i}.svg"), "w").write(f(d))


if __name__ == "__main__":
    main()
