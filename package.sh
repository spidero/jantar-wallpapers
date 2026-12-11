#!/usr/bin/env bash
# Build one package per wallpaper set: jantar-wallpapers-<id> as .deb (Architecture: all)
# and .rpm (noarch), installing the set to /usr/share/jantar/wallpapers/<id>/.
#
#   ./package.sh VERSION [OUT]      (OUT defaults to ./dist)
#
# A set is a directory here with images and set.toml (name, author, license, [names]).
# jantar-wallpapers-all is a metapackage that depends on every set.
# Needs dpkg-deb and rpmbuild.
set -euo pipefail

VERSION=${1:?usage: package.sh VERSION [OUT]}
VERSION=${VERSION#v}
ROOT=$(cd "$(dirname "$0")" && pwd)
OUT=$(mkdir -p "${2:-$ROOT/dist}" && cd "${2:-$ROOT/dist}" && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
SETS=()

for dir in "$ROOT"/*/; do
    id=$(basename "$dir")
    [[ -f $dir/set.toml ]] || continue
    pkg=jantar-wallpapers-$id
    SETS+=("$pkg")
    name=$(sed -n 's/^name = "\(.*\)"/\1/p' "$dir/set.toml" | head -n 1)
    dest=usr/share/jantar/wallpapers/$id

    # deb
    deb=$WORK/deb-$id
    install -d "$deb/$dest" "$deb/DEBIAN" "$deb/usr/share/doc/$pkg"
    install -m644 "$dir"/*.webp "$dir/set.toml" "$deb/$dest/"
    install -m644 "$ROOT/LICENSE" "$deb/usr/share/doc/$pkg/copyright"
    cat >"$deb/DEBIAN/control" <<CONTROL
Package: $pkg
Version: $VERSION
Architecture: all
Maintainer: Piotr Skwarna <piotr@skwarna.eu>
Installed-Size: $(du -sk --exclude=DEBIAN "$deb" | cut -f1)
Enhances: jantar
Section: x11
Priority: optional
Homepage: https://github.com/spidero/jantar-wallpapers
Description: $name wallpapers for the Jantar desktop
 A set of 4K wallpapers for the Jantar desktop. Choose it in Jantar's
 settings (Wallpaper, Wallpaper set). License: CC BY-SA 4.0.
CONTROL
    dpkg-deb --root-owner-group -Zxz --build "$deb" "$OUT/${pkg}_${VERSION}_all.deb" >/dev/null
    echo "$OUT/${pkg}_${VERSION}_all.deb"

    # rpm
    cat >"$WORK/$id.spec" <<SPEC
Name:           $pkg
Version:        $VERSION
Release:        1
Summary:        $name wallpapers for the Jantar desktop
License:        CC-BY-SA-4.0
URL:            https://github.com/spidero/jantar-wallpapers
BuildArch:      noarch
Enhances:       jantar

%description
A set of 4K wallpapers for the Jantar desktop. Choose it in Jantar's settings
(Wallpaper, Wallpaper set).

%install
install -d %{buildroot}/$dest %{buildroot}%{_licensedir}/%{name}
install -m644 $dir/*.webp $dir/set.toml %{buildroot}/$dest/
install -m644 $ROOT/LICENSE %{buildroot}%{_licensedir}/%{name}/LICENSE

%files
%license %{_licensedir}/%{name}/LICENSE
/$dest/
SPEC
    rpmbuild -bb --quiet --define "_topdir $WORK/rpm" --define "_rpmdir $OUT" \
        --define "_build_name_fmt %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm" "$WORK/$id.spec" >/dev/null
    echo "$OUT/$pkg-$VERSION-1.noarch.rpm"
done

# Metapackage: every set at once, the same version.
pkg=jantar-wallpapers-all
deb=$WORK/deb-all
install -d "$deb/DEBIAN" "$deb/usr/share/doc/$pkg"
install -m644 "$ROOT/LICENSE" "$deb/usr/share/doc/$pkg/copyright"
deps=""
for s in "${SETS[@]}"; do deps+="${deps:+, }$s (= $VERSION)"; done
cat >"$deb/DEBIAN/control" <<CONTROL
Package: $pkg
Version: $VERSION
Architecture: all
Maintainer: Piotr Skwarna <piotr@skwarna.eu>
Depends: $deps
Enhances: jantar
Section: x11
Priority: optional
Homepage: https://github.com/spidero/jantar-wallpapers
Description: all wallpaper sets for the Jantar desktop
 Metapackage that installs every wallpaper set for the Jantar desktop.
CONTROL
dpkg-deb --root-owner-group -Zxz --build "$deb" "$OUT/${pkg}_${VERSION}_all.deb" >/dev/null
echo "$OUT/${pkg}_${VERSION}_all.deb"

{
    cat <<SPEC
Name:           $pkg
Version:        $VERSION
Release:        1
Summary:        All wallpaper sets for the Jantar desktop
License:        CC-BY-SA-4.0
URL:            https://github.com/spidero/jantar-wallpapers
BuildArch:      noarch
Enhances:       jantar
SPEC
    for s in "${SETS[@]}"; do echo "Requires:       $s = $VERSION"; done
    cat <<SPEC

%description
Metapackage that installs every wallpaper set for the Jantar desktop.

%files
SPEC
} >"$WORK/all.spec"
rpmbuild -bb --quiet --define "_topdir $WORK/rpm" --define "_rpmdir $OUT" \
    --define "_build_name_fmt %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm" "$WORK/all.spec" >/dev/null
echo "$OUT/$pkg-$VERSION-1.noarch.rpm"
