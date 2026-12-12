"""Montes wallpaper set: mountains of Europe as contour maps.

python3 -I montes.py TILE_DIR OUTDIR [numbers]
Elevation: AWS Terrain Tiles (terrarium PNG, zoom 12), downloaded into TILE_DIR on first use.
Needs numpy, scikit-image and Pillow. Writes OUTDIR/montes-<n>.svg (3840x2160).
"""
import math, os, sys, urllib.request

import numpy as np
from PIL import Image
from skimage.filters import gaussian
from skimage.measure import find_contours

W, H = 3840, 2160
Z = 12
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
SANS = 'font-family="Noto Sans"'
SERIF = 'font-family="Noto Serif" font-style="italic"'


# ---------------------------------------------------------------- elevation
def tile_xy(lat, lon, z=Z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(lat * math.pi / 180)) / math.pi) / 2 * n
    return x, y


def tile(cache, x, y):
    p = os.path.join(cache, f"{Z}-{x}-{y}.png")
    if not os.path.exists(p):
        urllib.request.urlretrieve(URL.format(z=Z, x=x, y=y), p)
    a = np.asarray(Image.open(p).convert("RGB")).astype(np.float64)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def dem(cache, lat, lon, lat_span):
    """Elevation grid for a 16:9 Web-Mercator window centred on (lat, lon), lat_span degrees high."""
    cx, cy = tile_xy(lat, lon)
    _, y0 = tile_xy(lat + lat_span / 2, lon)
    _, y1 = tile_xy(lat - lat_span / 2, lon)
    hh = (y1 - y0) * 256
    ww = hh * W / H
    px0, py0 = cx * 256 - ww / 2, cy * 256 - hh / 2
    tx0, ty0 = int(px0 // 256), int(py0 // 256)
    tx1, ty1 = int((px0 + ww) // 256), int((py0 + hh) // 256)
    os.makedirs(cache, exist_ok=True)
    big = np.vstack([np.hstack([tile(cache, x, y) for x in range(tx0, tx1 + 1)]) for y in range(ty0, ty1 + 1)])
    ox, oy = int(px0 - tx0 * 256), int(py0 - ty0 * 256)
    g = big[oy:oy + int(hh), ox:ox + int(ww)]
    return g, (px0, py0, ww / W)


def to_px(geo, lat, lon):
    px0, py0, k = geo
    x, y = tile_xy(lat, lon)
    return (x * 256 - px0) / k, (y * 256 - py0) / k


# ---------------------------------------------------------------- drawing
def contours(g, step, lo, hi, k):
    """{level: svg path} for every multiple of step between lo and hi."""
    out = {}
    for lvl in np.arange(math.ceil(lo / step) * step, hi, step):
        d = []
        for c in find_contours(g, lvl):
            if len(c) < 6:
                continue
            c = c[:: max(1, int(1 / k / 2))] if k < 1 else c
            d.append("M" + "L".join(f"{p[1] / k:.1f} {p[0] / k:.1f}" for p in c))
        out[float(lvl)] = "".join(d)
    return out


def text(x, y, s, size, fill, font=SANS, anchor="start", extra=""):
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size:.0f}" fill="{fill}" {font} text-anchor="{anchor}" '
            f'{extra}>{s}</text>')


def peak_at(g, geo, lat, lon, r=40):
    """The highest grid point near a named summit, in frame pixels."""
    x, y = to_px(geo, lat, lon)
    k = geo[2]
    gx, gy = int(x * k), int(y * k)
    y0, x0 = max(0, gy - r), max(0, gx - r)
    win = g[y0:gy + r, x0:gx + r]
    iy, ix = np.unravel_index(np.argmax(win), win.shape)
    return (x0 + ix) / k, (y0 + iy) / k


def lat_s(v, pos, neg):
    d = abs(v)
    return f"{int(d)}°{int(round((d % 1) * 60)):02d}′ {pos if v >= 0 else neg}"


def wallpaper(cache, spec):
    lat, lon, span = spec["view"]
    g, geo = dem(cache, lat, lon, span)
    g = np.maximum(g, -1)
    sm = gaussian(g, spec.get("blur", 1.2), preserve_range=True)
    k = geo[2]
    step, idx = spec["step"], spec["index"]
    lo, hi = max(float(sm.min()), spec.get("floor", 1)), float(sm.max())
    lines = contours(sm, step, lo, hi, k)
    pal = spec["palette"]
    body = [f'<rect width="{W}" height="{H}" fill="{pal["bg"]}"/>']
    if "bands" in pal:  # flat hypsometric tints, one per index interval
        cols = pal["bands"]
        for i, lvl in enumerate(np.arange(math.ceil(lo / idx) * idx, hi, idx)):
            # pad with a low rim so every contour closes along the frame edge
            d = "".join("M" + "L".join(f"{(p[1] - 1) / k:.1f} {(p[0] - 1) / k:.1f}" for p in c) + "Z"
                        for c in find_contours(np.pad(sm, 1, constant_values=-1e4), lvl) if len(c) > 6)
            body.append(f'<path d="{d}" fill="{cols[min(i, len(cols) - 1)]}" fill-rule="nonzero"/>')
    if "water" in pal:  # sea and fjords: everything at or below 1 m
        wd = "".join("M" + "L".join(f"{(p[1] - 1) / k:.1f} {(p[0] - 1) / k:.1f}" for p in c) + "Z"
                     for c in find_contours(-np.pad(g, 1, constant_values=100), -1.0) if len(c) > 10)
        body.insert(1, f'<path d="{wd}" fill="{pal["water"]}" fill-rule="evenodd"/>')
        body[0] = f'<rect width="{W}" height="{H}" fill="{pal["bg"]}"/>'
    thin = "".join(d for lvl, d in lines.items() if round(lvl) % idx)
    thick = "".join(d for lvl, d in lines.items() if round(lvl) % idx == 0)
    body.append(f'<path d="{thin}" fill="none" stroke="{pal["line"]}" stroke-opacity="{pal.get("thin_op", 0.45)}" '
                f'stroke-width="{pal.get("thin_w", 1.6)}" stroke-linejoin="round"/>')
    body.append(f'<path d="{thick}" fill="none" stroke="{pal["line"]}" stroke-opacity="{pal.get("thick_op", 0.9)}" '
                f'stroke-width="{pal.get("thick_w", 3.2)}" stroke-linejoin="round"/>')
    for name, plat, plon, height, side in spec["peaks"]:
        x, y = peak_at(g, geo, plat, plon)
        if not (80 < x < W - 80 and 80 < y < H - 80):
            print("peak outside", name, file=sys.stderr)
            continue
        body.append(f'<path d="M{x:.0f} {y - 15:.0f}L{x + 13:.0f} {y + 9:.0f}L{x - 13:.0f} {y + 9:.0f}Z" '
                    f'fill="{pal["peak"]}"/>')
        a = "start" if side > 0 else "end"
        tx = x + 26 * side
        body.append(f'<g style="paint-order:stroke" stroke="{pal["bg"]}" stroke-width="9" stroke-linejoin="round">'
                    + text(tx, y - 2, name, 34, pal["text"], SERIF, a)
                    + text(tx, y + 36, f"{height} m", 28, pal["peak"], SANS, a, 'letter-spacing="2"') + "</g>")
    for name, plat, plon, size in spec.get("places", []):
        x, y = to_px(geo, plat, plon)
        body.append(f'<g style="paint-order:stroke" stroke="{pal["bg"]}" stroke-width="9">'
                    + text(x, y, name, size, pal["text"], SERIF, "middle", 'fill-opacity="0.85"') + "</g>")
    tx, ty = spec.get("title_at", (150, 1950))
    a = "end" if tx > W / 2 else "start"
    sub = f'{lat_s(lat, "N", "S")} · {lat_s(lon, "E", "W")} · Δ {step} m'
    body.append(f'<g style="paint-order:stroke" stroke="{pal["bg"]}" stroke-width="16" stroke-linejoin="round">'
                + text(tx, ty, spec["title"], 76, pal["text"], SANS, a, 'letter-spacing="24" font-weight="300"')
                + text(tx, ty + 66, sub, 34, pal["peak"], SERIF, a) + "</g>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            + "".join(body) + "</svg>")


# ---------------------------------------------------------------- the four maps
SPECS = [
    dict(title="TATRY", view=(49.205, 20.06, 0.235), step=50, index=250,
         palette=dict(bg="#151b26", line="#e8b45a", peak="#e8b45a", text="#f1eadc", thin_op=0.38),
         peaks=[("Gerlachovský štít", 49.1640, 20.1340, 2655, 1), ("Rysy", 49.1795, 20.0881, 2499, 1),
                ("Lomnický štít", 49.1953, 20.2133, 2634, 1), ("Kriváň", 49.1626, 19.9995, 2494, -1),
                ("Świnica", 49.2195, 20.0095, 2301, 1), ("Giewont", 49.2510, 19.9340, 1894, -1),
                ("Kasprowy Wierch", 49.2319, 19.9817, 1987, -1)],
         places=[("Zakopane", 49.296, 19.955, 40)]),
    dict(title="MONT BLANC", view=(45.86, 6.90, 0.20), step=100, index=500, blur=1.4,
         palette=dict(bg="#ece4d4", line="#6b4a2b", peak="#a2462a", text="#2c241b", thin_op=0.42, thick_op=0.8),
         peaks=[("Mont Blanc", 45.8326, 6.8652, 4806, 1), ("Grandes Jorasses", 45.8689, 6.9878, 4208, 1),
                ("Aiguille Verte", 45.9348, 6.9700, 4122, 1), ("Dôme du Goûter", 45.8428, 6.8402, 4304, -1),
                ("Aiguille du Midi", 45.8786, 6.8874, 3842, -1)],
         places=[("Chamonix", 45.924, 6.870, 40), ("Courmayeur", 45.792, 6.972, 40)], title_at=(3690, 1950)),
    dict(title="DOLOMITI", view=(46.50, 12.00, 0.34), step=50, index=250, blur=1.5,
         palette=dict(bg="#1d2b26", line="#f3e6c8", peak="#f2b36b", text="#f6efe0", thin_op=0.28, thick_op=0.7,
                      thin_w=1.3, thick_w=2.6,
                      bands=["#1d2b26", "#22322c", "#283a33", "#2e423a", "#354b42", "#3d544a", "#465e53",
                             "#50695d", "#5b7467", "#678072", "#738b7d", "#7f9788"]),
         peaks=[("Marmolada", 46.4344, 11.8508, 3343, 1), ("Sassolungo", 46.5225, 11.7317, 3181, -1),
                ("Piz Boè", 46.5100, 11.8278, 3152, 1), ("Tre Cime di Lavaredo", 46.6187, 12.3050, 2999, -1),
                ("Civetta", 46.3803, 12.0531, 3220, 1), ("Pelmo", 46.4294, 12.1397, 3168, 1),
                ("Tofana di Mezzo", 46.5368, 12.0697, 3244, -1), ("Antelao", 46.4519, 12.2622, 3264, 1)],
         places=[("Cortina d'Ampezzo", 46.538, 12.137, 40)]),
    dict(title="GEIRANGERFJORDEN", view=(62.10, 7.10, 0.20), step=50, index=250, floor=1,
         palette=dict(bg="#e9eef0", water="#7d9fb2", line="#2b4250", peak="#b5532f", text="#1d2a33",
                      thin_op=0.35, thick_op=0.75),
         peaks=[("Dalsnibba", 62.0476, 7.2700, 1476, 1), ("Grindalsnibba", 62.1460, 7.1220, 1474, -1)],
         places=[("Geiranger", 62.110, 7.150, 40)], title_at=(3690, 1950)),
]


def main():
    cache, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    only = sys.argv[3:] or ["1", "2", "3", "4"]
    for i, spec in enumerate(SPECS, 1):
        if str(i) in only:
            open(os.path.join(out, f"montes-{i}.svg"), "w").write(wallpaper(cache, spec))


if __name__ == "__main__":
    main()
