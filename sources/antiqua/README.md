# Old maps: Europe in the style of old maps (antiqua/)

Drawn from [Natural Earth](https://www.naturalearthdata.com/) 1:10m data (public domain), like the Atlas set,
but engraved and hand-coloured in the manner of old maps: paper stains, water lining along the coasts,
rhumb lines, compass roses, ships, sea monsters and a title cartouche. There are no modern borders and no
modern state names: land is one mass, named with Roman and Ptolemaic names of lands and peoples.

- `antiqua-1` *Evropa*: the whole of Europe (Gallia, Germania Magna, Sarmatia Evropaea, Scythia...);
- `antiqua-2` *Mare Balticvm*: the Baltic and the peoples of Tacitus and Ptolemy, the amber coast of the Aestii;
- `antiqua-3` *Mare Internvm*: a portolan chart of the Mediterranean, ports written at right angles to the coast;
- `antiqua-4` *Septentrio*: the North, from Greenland and Thule to Biarmia, with ice, monsters and the Malstrom.

It needs `../atlas/atlas.py` (projection and data helpers), the fonts P052 and Z003 (`fonts-urw-base35`),
Pillow and `svgr` from [`../amber-map/svgr`](../amber-map/svgr).

    mkdir ne && cd ne
    base=https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson
    for f in land rivers_lake_centerlines_scale_rank lakes lakes_europe; do curl -LO $base/ne_10m_$f.geojson; done
    cd ..
    cargo build --release --manifest-path ../amber-map/svgr/Cargo.toml
    python3 -I antiqua.py ne out
    for i in 1 2 3 4; do
        ../amber-map/svgr/target/release/svgr out/antiqua-$i.svg out/antiqua-$i.png
        python3 -c "from PIL import Image; Image.open('out/antiqua-$i.png').convert('RGB').save('antiqua-$i.webp', quality=90, method=6)"
    done
