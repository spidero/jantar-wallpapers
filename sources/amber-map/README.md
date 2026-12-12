# Amber map of Europe (amber/amber-7.webp)

The map is drawn from data, not generated: country shapes from
[Natural Earth](https://www.naturalearthdata.com/) 1:10m admin-0 countries, Poland's point of view (Crimea is Ukraine) (public domain),
Lambert azimuthal equal-area projection centred on 52° N 15° E. Europe only; of Russia only the
Kaliningrad oblast (Sambia, the largest amber deposit).

`europe.py` writes five styles as SVG; the wallpaper is the first one, `1-noc` (night).
`svgr` renders an SVG to PNG with resvg and the system fonts (Noto Sans, Noto Serif).

    curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries_pol.geojson
    cargo build --release --manifest-path svgr/Cargo.toml
    mkdir -p out
    SVGR=svgr/target/release/svgr python3 -I europe.py ne_10m_admin_0_countries_pol.geojson out
    svgr/target/release/svgr out/1-noc.svg out/1-noc.png
    python3 -c "from PIL import Image; Image.open('out/1-noc.png').convert('RGB').save('amber-7.webp', quality=90, method=6)"

What it shows:

- amber deposits (glows): the Baltic coast from Sambia to Latvia, Kurpie, Polesia, Jutland, the North Sea
  coast, Bitterfeld, Scania, Norfolk, Oise, Buzău, Sicily (simetite), northern and eastern Spain;
- the Roman Amber Road (*Via Sucinaria*), Sambia – Gdańsk – Kalisz – Wrocław – Brno – Carnuntum – Sopron –
  Szombathely – Ptuj – Ljubljana – Aquileia;
- right card: the word for amber in sixteen European languages, the legend, the age of Baltic amber
  (about 44 million years) and the Greek ἤλεκτρον, which gave "electricity" its name;
- left card: resin of conifers (*Pinus succinifera*) turning into amber, about 90% of the world's amber in
  Sambia, the Amber Road (over 1200 km, 1st–2nd century) and the salt-water test (amber sinks in fresh
  water, floats in salt water).
