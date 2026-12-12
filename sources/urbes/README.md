# Baltic capitals: street plans (urbes/)

Street plans of six capitals of the Baltic region, each in its own colours:
Warszawa, Vilnius, Rīga, Tallinn, Helsinki and Stockholm. Streets, railways, water, parks and woods
from [OpenStreetMap](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors,
available under the Open Database License (ODbL). Fonts: Noto Sans and Noto Serif.

The data are fetched once from the Overpass API (with mirrors when it is busy) into `osm/`.
Needs shapely and Pillow, and `svgr` from [`../amber-map/svgr`](../amber-map/svgr).

    python3 -m venv venv && venv/bin/pip install shapely pillow
    cargo build --release --manifest-path ../amber-map/svgr/Cargo.toml
    venv/bin/python -I urbes.py osm out
    for i in 1 2 3 4 5 6; do
        ../amber-map/svgr/target/release/svgr out/urbes-$i.svg out/urbes-$i.png
        venv/bin/python -I -c "from PIL import Image; Image.open('out/urbes-$i.png').convert('RGB').save('urbes-$i.webp', quality=90, method=6)"
    done
