"""Urbes wallpaper set: street plans of the capitals around the Baltic.

python3 -I urbes.py CACHE_DIR OUTDIR [numbers]
Data: OpenStreetMap (ODbL) through the Overpass API, cached in CACHE_DIR as JSON.
Needs shapely. Writes OUTDIR/urbes-<n>.svg (3840x2160).
"""
import json, math, os, sys, time, urllib.parse, urllib.request

from shapely import geometry as G
from shapely.ops import linemerge, polygonize, unary_union

W, H = 3840, 2160
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
SANS = 'font-family="Noto Sans"'
SERIF = 'font-family="Noto Serif" font-style="italic"'

ROADS = {  # class: (stroke width in px at 3840, group)
    "motorway": (9, "major"), "trunk": (9, "major"), "primary": (7.5, "major"), "secondary": (6, "major"),
    "motorway_link": (4, "major"), "trunk_link": (4, "major"), "primary_link": (4, "major"),
    "secondary_link": (3.5, "major"), "tertiary": (4.6, "mid"), "tertiary_link": (3, "mid"),
    "unclassified": (3, "mid"), "residential": (2.6, "minor"), "living_street": (2.2, "minor"),
    "pedestrian": (2.2, "minor"), "service": (1.5, "minor"), "footway": (1.0, "path"), "path": (1.0, "path"),
    "cycleway": (1.0, "path"),
}


# ---------------------------------------------------------------- data
def overpass(cache, name, query):
    p = os.path.join(cache, name + ".json")
    if not os.path.exists(p):
        os.makedirs(cache, exist_ok=True)
        data = urllib.parse.urlencode({"data": query}).encode()
        for attempt in range(6):  # busy servers: try the mirrors in turn
            req = urllib.request.Request(OVERPASS[attempt % len(OVERPASS)], data, {"User-Agent": "wallpaper-maps/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=400) as r:
                    open(p, "wb").write(r.read())
                break
            except Exception as e:  # busy server: wait and retry
                print("overpass", name, e, file=sys.stderr)
                time.sleep(20)
        else:
            raise SystemExit("overpass failed: " + name)
    return json.load(open(p))["elements"]


class Frame:
    """Local equirectangular projection: (lat, lon) to frame pixels, width_m metres across."""

    def __init__(self, lat, lon, width_m):
        self.lat, self.lon = lat, lon
        self.mpp = width_m / W
        self.kx = 111320 * math.cos(math.radians(lat))
        self.ky = 110540
        dlon = W / 2 * self.mpp / self.kx * 1.04
        dlat = H / 2 * self.mpp / self.ky * 1.04
        self.bbox = f"{lat - dlat:.5f},{lon - dlon:.5f},{lat + dlat:.5f},{lon + dlon:.5f}"
        self.rect = G.box(-20, -20, W + 20, H + 20)

    def __call__(self, lat, lon):
        return (W / 2 + (lon - self.lon) * self.kx / self.mpp, H / 2 - (lat - self.lat) * self.ky / self.mpp)

    def line(self, geom):
        return [self(p["lat"], p["lon"]) for p in geom]


def areas(elements, fr, test):
    """Union of the polygons (ways and multipolygon relations) whose tags pass test."""
    polys = []
    for e in elements:
        t = e.get("tags", {})
        if not test(t):
            continue
        if e["type"] == "way" and len(e.get("geometry", [])) > 3:
            pts = fr.line(e["geometry"])
            if pts[0] == pts[-1]:
                polys.append(G.Polygon(pts).buffer(0))
        elif e["type"] == "relation":
            outer = [G.LineString(fr.line(m["geometry"])) for m in e.get("members", [])
                     if m.get("role") == "outer" and len(m.get("geometry") or []) > 1]
            inner = [G.LineString(fr.line(m["geometry"])) for m in e.get("members", [])
                     if m.get("role") == "inner" and len(m.get("geometry") or []) > 1]
            o = unary_union(list(polygonize(linemerge(outer)))) if outer else None
            if o is None or o.is_empty:
                continue
            if inner:
                o = o.difference(unary_union(list(polygonize(linemerge(inner)))))
            polys.append(o.buffer(0))
    if not polys:
        return G.Polygon()
    return unary_union(polys).intersection(fr.rect)


def sea(elements, fr):
    """Water side of the coastline inside the frame (land is on the left of a coastline way)."""
    lines = [G.LineString(fr.line(e["geometry"])) for e in elements
             if e["type"] == "way" and e.get("tags", {}).get("natural") == "coastline"]
    if not lines:
        return G.Polygon()
    coast = unary_union(lines).intersection(fr.rect)
    faces = list(polygonize(unary_union([coast, fr.rect.exterior])))
    merged = [l for l in lines]
    out = []
    for f in faces:
        p = f.representative_point()
        best, side = 1e18, 0
        for l in merged:
            d = l.project(p)
            if l.distance(p) < best:
                best = l.distance(p)
                a = l.interpolate(max(0, d - 0.5))
                b = l.interpolate(min(l.length, d + 0.5))
                q = l.interpolate(d)
                # cross > 0: point on the right in screen coordinates (y down) -> water
                side = (b.x - a.x) * (p.y - q.y) - (b.y - a.y) * (p.x - q.x)
        if side > 0:
            out.append(f)
    return unary_union(out) if out else G.Polygon()


# ---------------------------------------------------------------- svg
def path_of(geom):
    if geom.is_empty:
        return ""
    if geom.geom_type == "Polygon":
        rings = [geom.exterior, *geom.interiors]
        return "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in r.coords[:-1]) + "Z" for r in rings)
    if geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        return "".join(path_of(g) for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon"))
    return ""


def text(x, y, s, size, fill, font=SANS, anchor="start", extra=""):
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size:.0f}" fill="{fill}" {font} text-anchor="{anchor}" '
            f'{extra}>{s}</text>')


def deg(v, pos, neg):
    d = abs(v)
    return f"{int(d)}°{int(round((d % 1) * 60)):02d}′ {pos if v >= 0 else neg}"


def wallpaper(cache, n, spec):
    lat, lon, width_m = spec["view"]
    fr = Frame(lat, lon, width_m)
    roads = overpass(cache, f"roads-{n}", f"""[out:json][timeout:300][bbox:{fr.bbox}];
(way["highway"~"^({'|'.join(ROADS)})$"]; way["railway"="rail"];); out geom;""")
    land = overpass(cache, f"areas-{n}", f"""[out:json][timeout:300][bbox:{fr.bbox}];
(nwr["natural"="water"]; nwr["waterway"="riverbank"]; way["natural"="coastline"];
 nwr["leisure"="park"]; nwr["landuse"~"^(forest|cemetery|grass|meadow)$"]; nwr["natural"="wood"];); out geom;""")
    pal = spec["palette"]
    water = unary_union([sea(land, fr), areas(land, fr, lambda t: t.get("natural") == "water"
                                              or t.get("waterway") == "riverbank")]).simplify(0.4)
    green = areas(land, fr, lambda t: t.get("leisure") == "park" or t.get("natural") == "wood"
                  or t.get("landuse") in ("forest", "cemetery", "grass", "meadow"))
    green = green.difference(water).simplify(0.4)
    body = [f'<rect width="{W}" height="{H}" fill="{pal["bg"]}"/>']
    if pal.get("green"):
        body.append(f'<path d="{path_of(green)}" fill="{pal["green"]}" fill-rule="evenodd"/>')
    body.append(f'<path d="{path_of(water)}" fill="{pal["water"]}" fill-rule="evenodd"/>')
    groups = {}
    for e in roads:
        t = e.get("tags", {})
        g = e.get("geometry")
        if not g or len(g) < 2:
            continue
        if t.get("railway") == "rail":
            key = ("rail", 2.0)
        else:
            if t.get("highway") not in ROADS:
                continue
            w, grp = ROADS[t["highway"]]
            key = (grp, w)
        pts = fr.line(g)
        if all(not (-50 < x < W + 50 and -50 < y < H + 50) for x, y in pts):
            continue
        groups.setdefault(key, []).append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts))
    order = ["path", "rail", "minor", "mid", "major"]
    scale = spec.get("road_scale", 1.0)
    for grp in order:
        col = pal[grp] if grp != "rail" else pal.get("rail", pal["minor"])
        op = pal.get(grp + "_op", 1.0)
        for (g2, w), ds in sorted(groups.items()):
            if g2 != grp:
                continue
            dash = ' stroke-dasharray="10 6"' if grp == "rail" else ""
            body.append(f'<path d="{"".join(ds)}" fill="none" stroke="{col}" stroke-opacity="{op}" '
                        f'stroke-width="{w * scale:.2f}" stroke-linecap="round" stroke-linejoin="round"{dash}/>')
    # title block
    tx, ty = spec.get("title_at", (150, 1930))
    a = "end" if tx > W / 2 else "start"
    plate = pal.get("plate")
    if plate:
        # wide enough for the spaced title and for the subtitle
        pw = max(len(spec["title"]) * 92, (len(spec["sub"]) + 26) * 17) + 120
        px = tx - 60 if a == "start" else tx - pw + 60
        body.append(f'<rect x="{px}" y="{ty - 110}" width="{pw}" height="240" fill="{plate}"/>')
    body.append(text(tx, ty, spec["title"], 92, pal["text"], SANS, a, 'letter-spacing="30" font-weight="300"'))
    body.append(f'<path d="M{tx if a == "start" else tx - 120} {ty + 34}h120" stroke="{pal["accent"]}" '
                f'stroke-width="3"/>')
    body.append(text(tx, ty + 96, f'{spec["sub"]} · {deg(lat, "N", "S")} · {deg(lon, "E", "W")}', 34,
                     pal["accent"], SERIF, a))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            + "".join(body) + "</svg>")


SPECS = [
    dict(title="WARSZAWA", sub="Polska", view=(52.2380, 21.0200, 11000),
         palette=dict(bg="#111723", water="#22344d", green="#151d2a", major="#f0b55a", mid="#d39a4c",
                      minor="#8a6a45", path="#5a4a3a", rail="#6a5640", text="#f4ead8", accent="#f0b55a",
                      plate="#111723", minor_op=0.9, path_op=0.7)),
    dict(title="VILNIUS", sub="Lietuva", view=(54.6860, 25.2850, 9000),
         palette=dict(bg="#efe7d8", water="#9fb8bf", green="#e3dcc6", major="#2b2620", mid="#3d362e",
                      minor="#6a6155", path="#a59c8d", rail="#8a8073", text="#2b2620", accent="#a3412c",
                      plate="#efe7d8"), title_at=(3690, 1930)),
    dict(title="RĪGA", sub="Latvija", view=(56.9500, 24.1100, 10000),
         palette=dict(bg="#6e1f24", water="#4d1418", green="#641c21", major="#fbf1e6", mid="#f1ddd0",
                      minor="#e2c3b7", path="#b88a82", rail="#c8a39a", text="#fbf1e6", accent="#fbf1e6",
                      plate="#6e1f24", minor_op=0.75, path_op=0.5)),
    dict(title="TALLINN", sub="Eesti", view=(59.4330, 24.7450, 9000),
         palette=dict(bg="#dfe6ea", water="#25425c", green="#d2dbe0", major="#1c2c3b", mid="#2c3d4d",
                      minor="#55687a", path="#8b9aa7", rail="#6d7c89", text="#1c2c3b", accent="#b5532f",
                      plate="#dfe6ea"), title_at=(3690, 1930)),
    dict(title="HELSINKI", sub="Suomi · Finland", view=(60.1660, 24.9450, 10000),
         palette=dict(bg="#f7f6f2", water="#1f4e79", green="#e7eadf", major="#141414", mid="#2a2a2a",
                      minor="#555555", path="#9a9a9a", rail="#777777", text="#141414", accent="#1f4e79",
                      plate="#f7f6f2")),
    dict(title="STOCKHOLM", sub="Sverige", view=(59.3260, 18.0700, 10000),
         palette=dict(bg="#0f1d1a", water="#1c3a3c", green="#13241f", major="#e7c77d", mid="#cdb276",
                      minor="#8f8a6a", path="#4f5a4c", rail="#6f6a50", text="#efe6cf", accent="#e7c77d",
                      plate="#0f1d1a", minor_op=0.85, path_op=0.7), title_at=(3690, 1930)),
]


def main():
    cache, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    only = sys.argv[3:] or [str(i) for i in range(1, len(SPECS) + 1)]
    for i, spec in enumerate(SPECS, 1):
        if str(i) in only:
            open(os.path.join(out, f"urbes-{i}.svg"), "w").write(wallpaper(cache, i, spec))
            print("done", i, file=sys.stderr)


if __name__ == "__main__":
    main()
