// svgr IN.svg OUT.png: render an SVG at its own size, with system fonts.
use resvg::usvg;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let data = std::fs::read(&a[1]).expect("read");
    let opt = usvg::Options::default();
    let fonts = usvg::FontdbResolver::system();
    let res = usvg::Resolvers { font: &fonts, ..Default::default() };
    let tree = usvg::Tree::from_data(&data, &opt, &res).expect("parse");
    let s = tree.size().to_int_size();
    let mut pm = resvg::tiny_skia::Pixmap::new(s.width(), s.height()).expect("pixmap");
    resvg::render(&tree, resvg::tiny_skia::Transform::default(), &mut pm.as_mut());
    pm.save_png(&a[2]).expect("save");
}
