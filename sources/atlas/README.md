# Atlas: maps of Europe (atlas/)

The maps are drawn from data, not generated: [Natural Earth](https://www.naturalearthdata.com/) 1:10m
(public domain), Lambert azimuthal equal-area projection. Borders come from Natural Earth's file for
Poland's point of view, so Crimea is part of Ukraine. Names are Latin, so the pictures do not depend
on a language.

- `atlas-1` *Flumina*: rivers and lakes, with the lengths of eight great rivers;
- `atlas-2` *Noctu*: cities as lights, sized by population, with the largest ones;
- `atlas-3` *Hansa*: the Hanseatic League, its four kontors (London, Bruges, Bergen, Novgorod), towns and
  sea and land routes, 1356–1669;
- `atlas-4` *Maria*: the seas by depth, with the deepest points of the Mediterranean (Calypso Deep,
  −5 267 m) and the Baltic (Landsort Deep, −459 m).

`svgr` (the SVG renderer) is in [`../amber-map/svgr`](../amber-map/svgr).

    mkdir ne && cd ne
    base=https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson
    for f in admin_0_countries_pol rivers_lake_centerlines_scale_rank rivers_europe lakes lakes_europe \
             populated_places_simple bathymetry_L_0 bathymetry_K_200 bathymetry_J_1000 bathymetry_I_2000 \
             bathymetry_H_3000 bathymetry_G_4000 bathymetry_F_5000; do curl -LO $base/ne_10m_$f.geojson; done
    cd ..
    cargo build --release --manifest-path ../amber-map/svgr/Cargo.toml
    python3 -I atlas.py ne out
    for i in 1 2 3 4; do
        ../amber-map/svgr/target/release/svgr out/atlas-$i.svg out/atlas-$i.png
        python3 -c "from PIL import Image; Image.open('out/atlas-$i.png').convert('RGB').save('atlas-$i.webp', quality=90, method=6)"
    done
