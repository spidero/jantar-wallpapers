# Mountains of Europe: contour maps (montes/)

Contour lines drawn from real elevation data:

- `montes-1` *Tatry*: the High Tatras with Rysy and Gerlachovský štít, 50 m contours;
- `montes-2` *Mont Blanc*: the Mont Blanc massif between Chamonix and Courmayeur, 100 m contours;
- `montes-3` *Dolomiti*: the Dolomites around Cortina d'Ampezzo, with flat tints for every 250 m;
- `montes-4` *Geirangerfjorden*: the Geiranger fjord in Norway, 50 m contours.

Elevation: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) on AWS (zoom 12), which combine
SRTM (public domain, NASA), EU-DEM (produced using Copernicus data and information funded by the European Union)
and Kartverket data for Norway (CC BY 4.0). Fonts: Noto Sans and Noto Serif.

Needs numpy, scikit-image and Pillow, and `svgr` from [`../amber-map/svgr`](../amber-map/svgr). The tiles
are downloaded into `tiles/` on the first run.

    python3 -m venv venv && venv/bin/pip install numpy scikit-image pillow
    cargo build --release --manifest-path ../amber-map/svgr/Cargo.toml
    venv/bin/python -I montes.py tiles out
    for i in 1 2 3 4; do
        ../amber-map/svgr/target/release/svgr out/montes-$i.svg out/montes-$i.png
        venv/bin/python -I -c "from PIL import Image; Image.open('out/montes-$i.png').convert('RGB').save('montes-$i.webp', quality=90, method=6)"
    done
