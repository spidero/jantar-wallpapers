# Sky over Europe: star charts (caelum/)

Drawn from star catalogue data, not generated: the stars to magnitude 6, constellation lines and
boundaries, and the Milky Way from [d3-celestial](https://github.com/ofrohn/d3-celestial) by Olaf Frohn
(BSD 3-Clause; star data from the HYG database). The place is 52° N, 19° E (the middle of Poland); names are Latin.

- `caelum-1` *Caelum hiemale*: the winter sky to the south, 15 January 21:30: Orion, Sirius, the Pleiades;
- `caelum-2` *Caelum aestivum*: the night of the Perseids, 12 August 23:00, with the Milky Way from
  Sagittarius to Aquila; the meteors point away from the radiant in Perseus;
- `caelum-3` *Septentrio*: a chart of the whole sky that can be seen from Europe, with the circle of stars
  that never set;
- `caelum-4` *Firmamentum Sobiescianum*: the whole sky as an old atlas, with the seven constellations that
  Johannes Hevelius of Gdańsk introduced (1690) and the part of the sky never seen from Europe.

Fonts: Noto Sans, Noto Serif, P052 and Z003 (`fonts-urw-base35`). Needs Pillow and `svgr` from
[`../amber-map/svgr`](../amber-map/svgr).

    mkdir data && cd data
    base=https://raw.githubusercontent.com/ofrohn/d3-celestial/master/data
    for f in stars.6 constellations constellations.lines constellations.bounds mw starnames; do curl -LO $base/$f.json; done
    cd ..
    cargo build --release --manifest-path ../amber-map/svgr/Cargo.toml
    python3 -I sky.py data out
    for i in 1 2 3 4; do
        ../amber-map/svgr/target/release/svgr out/caelum-$i.svg out/caelum-$i.png
        python3 -c "from PIL import Image; Image.open('out/caelum-$i.png').convert('RGB').save('caelum-$i.webp', quality=90, method=6)"
    done
