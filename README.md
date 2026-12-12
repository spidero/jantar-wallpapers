# Jantar wallpapers

Wallpaper sets for the [Jantar](https://github.com/spidero/jantar) desktop, 3840x2160 WebP.

| Set | Package | What |
|---|---|---|
| Amber (Bursztyn) | `jantar-wallpapers-amber` | macro photographs of Baltic amber and an infographic map of amber in Europe (the default set) |
| Resin (Żywica) | `jantar-wallpapers-resin` | glossy abstract amber resin, dark and light |
| Mountains (Góry) | `jantar-wallpapers-mountains` | misty mountain meadows and ridges, warm and cool light |
| Baltic (Bałtyk) | `jantar-wallpapers-baltic` | Baltic shore: dunes, calm sea, breakwaters, cliffs |
| Minimal (Minimal) | `jantar-wallpapers-minimal` | geometric amber shapes on dark and light backgrounds |
| Atlas (Atlas) | `jantar-wallpapers-atlas` | maps of Europe drawn from data: rivers, cities at night, the Hanseatic League, the depths of the seas |
| Old maps (Dawne mapy) | `jantar-wallpapers-antiqua` | Europe in the style of old maps: hand-coloured, with ships, sea monsters and Latin names |
| Sky over Europe (Niebo nad Europą) | `jantar-wallpapers-caelum` | star charts of the sky over Europe: winter and summer nights, a planisphere and Hevelius's constellations |
| Mountains of Europe (Góry Europy) | `jantar-wallpapers-montes` | contour maps of the Tatras, Mont Blanc, the Dolomites and the Geiranger fjord |
| Baltic capitals (Stolice nad Bałtykiem) | `jantar-wallpapers-urbes` | street plans of Warszawa, Vilnius, Rīga, Tallinn, Helsinki and Stockholm |
| all of them | `jantar-wallpapers-all` | a metapackage that installs every set |

Install from Jantar's package repositories (see [installation](https://spidero.github.io/jantar/install.html)):

    sudo apt install jantar-wallpapers-all      # or single sets, e.g. jantar-wallpapers-baltic

Then choose the set in Jantar's settings: Wallpaper, Wallpaper set.

A set is a directory with the images and `set.toml` (name, author, license, translated names);
Jantar also reads sets from `~/.local/share/jantar/wallpapers/<id>/`.

## Support

If Jantar is useful to you, you can support its development through
[GitHub Sponsors](https://github.com/sponsors/spidero) or [PayPal](https://paypal.me/spidero). Support is a voluntary
donation and does not buy features or priority.

## License

The images are licensed under [CC BY-SA 4.0](LICENSE), author: Jantar project.
The amber map (`amber/amber-7.webp`) uses [Natural Earth](https://www.naturalearthdata.com/) data (public domain);
its source is in [`sources/amber-map/`](sources/amber-map/).
The Atlas set uses Natural Earth data too; its source is in [`sources/atlas/`](sources/atlas/).
The Old maps set (`antiqua/`) uses Natural Earth data too; its source is in [`sources/antiqua/`](sources/antiqua/).
The Sky over Europe set (`caelum/`) is drawn from [d3-celestial](https://github.com/ofrohn/d3-celestial) data
(BSD 3-Clause, Olaf Frohn); its source is in [`sources/caelum/`](sources/caelum/).
The Mountains of Europe set (`montes/`) is drawn from the AWS Terrain Tiles (SRTM, EU-DEM © Copernicus,
Kartverket CC BY 4.0); its source is in [`sources/montes/`](sources/montes/).
The Baltic capitals set (`urbes/`) is drawn from OpenStreetMap data, © OpenStreetMap contributors (ODbL);
its source is in [`sources/urbes/`](sources/urbes/).
