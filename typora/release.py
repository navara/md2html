"""Check a typora-md2html-themes checkout and build its release zips.

Run from the repository root, after typora_themes.py --install DIR:

    uv run python typora/release.py DIR

Writes one flat zip per family to DIR/dist/ (the css files at the zip root, as Typora
reads them, plus the licence) and checks the gallery post drafts in DIR/gallery/.
Exits 1 on any problem, 2 if DIR is not a folder.
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

PREFIX = "md2html-"
LICENSE_NAME = "md2html-LICENSE.txt"
REPO_URL = "https://github.com/navara/typora-md2html-themes"
DOWNLOAD = f"{REPO_URL}/releases/latest/download/"

# Family -> themes (md2html-<theme>.css). One release zip and one gallery post each.
FAMILIES: dict[str, list[str]] = {
    "solarized": ["solarized-light", "solarized-dark"],
    "minimal": ["minimal-light", "minimal-dark"],
    "github": ["github-light", "github-dark"],
    "dracula": ["dracula"],
    "nord": ["nord"],
    "gruvbox-dark": ["gruvbox-dark"],
    "midnight": ["midnight"],
    "polished": ["polished"],
    "sepia": ["sepia"],
    "rose": ["rose"],
    "forest": ["forest-light", "forest-dark"],
    "ocean": ["ocean-light", "ocean-dark"],
}


def problems(root: Path) -> list[str]:
    """The family table against the css files, and one valid post per family."""
    out = []
    members = [t for themes in FAMILIES.values() for t in themes]
    twice = sorted({t for t in members if members.count(t) > 1})
    out += [f"{t} is in more than one family" for t in twice]
    on_disk = {p.name for p in root.glob(f"{PREFIX}*.css")}
    expected = {f"{PREFIX}{t}.css" for t in members}
    out += [f"{name} is not in FAMILIES" for name in sorted(on_disk - expected)]
    out += [f"{name} is missing (run --install)" for name in sorted(expected - on_disk)]
    if not (root / "LICENSE").is_file():
        out.append("LICENSE is missing")

    post_dir = root / "gallery" / "_posts" / "theme"
    owned = tuple(f"-{PREFIX}{family}.md" for family in FAMILIES)
    out += [
        f"{p.name} belongs to no family"
        for p in sorted(post_dir.glob("*.md"))
        if not p.name.endswith(owned)
    ]
    for family in FAMILIES:
        posts = sorted(post_dir.glob(f"*-{PREFIX}{family}.md"))
        if len(posts) != 1:
            out.append(f"family {family}: expected one post, found {len(posts)}")
            continue
        lines = posts[0].read_text(encoding="utf-8").splitlines()
        # The gallery lists only category: theme posts and loads
        # /media/thumbnails/<thumbnail>.
        required = [
            "layout: theme",
            "category: theme",
            "built-in: false",
            f"thumbnail: {PREFIX}{family}.png",
            f"download: {DOWNLOAD}{PREFIX}{family}.zip",
        ]
        out += [
            f"{posts[0].name}: front matter lacks the line '{r}'"
            for r in required
            if r not in lines
        ]
    return out


def build(root: Path, dist: Path) -> list[Path]:
    dist.mkdir(exist_ok=True)
    zips = []
    for family, themes in FAMILIES.items():
        path = dist / f"{PREFIX}{family}.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            for theme in themes:
                zf.write(root / f"{PREFIX}{theme}.css", arcname=f"{PREFIX}{theme}.css")
            # MIT wants the notice with every copy; Typora lists only css as themes.
            zf.write(root / "LICENSE", arcname=LICENSE_NAME)
        zips.append(path)
    return zips


def verify(root: Path, zips: list[Path]) -> list[str]:
    """Each zip is flat, holds its family and the licence, and matches the checkout."""
    out = []
    for path, themes in zip(zips, FAMILIES.values(), strict=True):
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()
            want = [f"{PREFIX}{t}.css" for t in themes] + [LICENSE_NAME]
            if names != want:
                out.append(f"{path.name}: holds {names}, expected {want}")
                continue
            for name in want[:-1]:
                if zf.read(name) != (root / name).read_bytes():
                    out.append(f"{path.name}: {name} differs from the checkout")
    return out


def missing_images(root: Path) -> list[str]:
    media = root / "gallery" / "media"
    paths = []
    for family, themes in FAMILIES.items():
        paths.append(media / "thumbnails" / f"{PREFIX}{family}.png")
        paths += [media / "theme" / f"{PREFIX}{family}" / f"{t}.png" for t in themes]
    return [p.relative_to(root).as_posix() for p in paths if not p.is_file()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("dir", type=Path, help="the typora-md2html-themes checkout")
    args = parser.parse_args(argv)
    root = args.dir
    if not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 2
    dist = root / "dist"
    # Drop the previous build first, so a failed run leaves no stale zips to upload.
    for old in dist.glob("*.zip"):
        old.unlink()
    found = problems(root)
    if not found:
        zips = build(root, dist)
        found = verify(root, zips)
    if found:
        print("\n".join(f"error: {p}" for p in found), file=sys.stderr)
        return 1
    for path in missing_images(root):
        print(f"warning: missing image {path}")
    print(f"{len(zips)} zips in {dist}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
