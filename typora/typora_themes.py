"""Build Typora themes from the md2html templates.

Run from the repository root:

    uv run python typora/typora_themes.py                  rewrite typora/themes/
    uv run python typora/typora_themes.py --install DIR    and copy them into DIR

Each theme is one flat CSS file: a generated :root palette block taken from the
md2html template, the hand-written layers in typora/src/, and code token colours
generated from the template's Pygments style. Edit typora/src/ or the templates,
never typora/themes/; tests/test_typora.py fails when the committed output is stale.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

from pygments.token import (
    Comment,
    Error,
    Generic,
    Keyword,
    Name,
    Number,
    Operator,
    Punctuation,
    String,
    Text,
)

from md2html.converter import _EXTENDS_RE, _EXTENDS_SCAN_LINES, TEMPLATES, _load_resource
from md2html.highlight import _TEMPLATE_PYGMENTS, get_style

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
OUT = HERE / "themes"
PREFIX = "md2html-"
THEMES_REPO = "https://github.com/navara/typora-md2html-themes"
MD2HTML_REPO = "https://github.com/navara/md2html"

# Templates that share one structure port although neither extends the other.
_SHARED_PORT = {"minimal-light": "_minimal.css", "minimal-dark": "_minimal.css"}

# CodeMirror class(es) -> Pygments tokens tried in order; the first with a colour
# wins. CodeMirror 5 modes are coarser than Pygments lexers, so this is close,
# not identical: keyword sub-kinds collapse, and call sites are plain variables.
_CM_MAP = {
    "keyword": (Keyword,),
    "atom": (Keyword.Constant, Name.Constant),
    "number": (Number,),
    "def": (Name.Function, Name.Class),
    "variable": (Name,),
    "variable-2": (Name.Variable, Name),
    "variable-3, type": (Keyword.Type, Name.Class),
    "property": (Name.Attribute, Name),
    "operator": (Operator, Punctuation),
    "comment": (Comment,),
    "string": (String,),
    "string-2": (String.Regex, String.Escape, String),
    "meta": (Comment.Preproc, Name.Decorator),
    "qualifier": (Name.Decorator, Name.Class),
    "builtin": (Name.Builtin,),
    "bracket": (Punctuation,),
    "tag": (Name.Tag,),
    "attribute": (Name.Attribute,),
    "header": (Generic.Heading, Keyword),
    "quote": (String.Doc, Comment),
    "hr": (Comment,),
    "link": (Name.Tag, String),
    "error": (Error, Generic.Deleted),
    "positive": (Generic.Inserted,),
    "negative": (Generic.Deleted,),
}

_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_PALETTE_RULE_RE = re.compile(r"(?m)^\s*(html|main\.md2html)\s*\{([^{}]*)\}")
_DARK_MEDIA_RE = re.compile(r"@media\s*\(\s*prefers-color-scheme\s*:\s*dark\s*\)\s*\{")
_VAR_RE = re.compile(r"var\(\s*(--[\w-]+)\s*\)")
_HEX_RE = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})")


class MissingPort(Exception):
    """A template needs a hand-written file in typora/src/ that does not exist."""


def themes() -> dict[str, tuple[str, str | None]]:
    """Theme name -> (template, variant). A template with a light and a dark
    Pygments style becomes two themes, because one Typora theme cannot switch."""
    out: dict[str, tuple[str, str | None]] = {}
    for template in TEMPLATES:
        if isinstance(_TEMPLATE_PYGMENTS[template], tuple):
            out[f"{template}-light"] = (template, "light")
            out[f"{template}-dark"] = (template, "dark")
        else:
            out[template] = (template, None)
    return out


def extends_parent(text: str) -> str | None:
    """The parent named by a template's @extends header, as the converter reads it."""
    header = "\n".join(text.split("\n", _EXTENDS_SCAN_LINES)[:_EXTENDS_SCAN_LINES])
    m = _EXTENDS_RE.search(header)
    return m.group(1) if m else None


def _block_end(text: str, start: int) -> int:
    """Index just past the brace that closes the block opened before ``start``."""
    depth = 1
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("unbalanced braces in template")


def _palette_from(css: str) -> dict[str, str]:
    """Custom properties and page colour from the html and main.md2html rules."""
    palette: dict[str, str] = {}
    for selector, body in _PALETTE_RULE_RE.findall(css):
        for decl in body.split(";"):
            prop, _, value = decl.partition(":")
            prop, value = prop.strip(), value.strip()
            if prop.startswith("--"):
                palette[prop] = value
            elif selector == "html" and prop in ("background", "background-color"):
                palette["--page"] = value
    return palette


def extract(css: str) -> tuple[dict[str, str], dict[str, str] | None]:
    """Light palette, and the dark one if the template has a dark media block.

    The dark palette is the light one updated by the block, as in the browser.
    """
    css = _COMMENT_RE.sub("", css)
    m = _DARK_MEDIA_RE.search(css)
    if not m:
        return _palette_from(css), None
    end = _block_end(css, m.end())
    light = _palette_from(css[: m.start()] + css[end:])
    dark = {**light, **_palette_from(css[m.end() : end - 1])}
    return light, dark


def resolve(value: str, palette: dict[str, str]) -> str:
    """Replace var() references with palette values until none are left."""
    for _ in range(10):
        new = _VAR_RE.sub(lambda m: palette[m.group(1)], value)
        if new == value:
            return value
        value = new
    raise ValueError(f"var() cycle in {value!r}")


def is_dark(colour: str) -> bool:
    """Typora's own test: brightness of the body background below 0.5
    (appsrc/window/frame.js, File.colorBrightness)."""
    m = _HEX_RE.fullmatch(colour.strip())
    if not m:
        raise ValueError(f"cannot judge brightness of {colour!r}; use #rgb or #rrggbb")
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return (299 * r + 587 * g + 114 * b) / 256000 < 0.5


def fence_text(style_name: str) -> str:
    """Default text colour in a fence: the style's own text colour (what md2html puts on
    .highlight), else the page text."""
    colour = get_style(style_name).style_for_token(Text)["color"]
    return f"#{colour}" if colour else "var(--text)"


def codemirror_css(style_name: str) -> str:
    """Token colours for Typora's code fences from one Pygments style.

    A class whose tokens have no colour inherits the fence colour, so the black
    defaults in Typora's codemirror.css cannot leak onto a dark fence. Token
    backgrounds are dropped, except where the style inverts a token (text in the
    style background on a coloured box): then the box colour becomes the text.
    """
    style = get_style(style_name)
    background = style.background_color.lstrip("#").lower()
    rules = [f'/* Code tokens from the Pygments style "{style_name}" */']
    for classes, tokens in _CM_MAP.items():
        found = [d for d in map(style.style_for_token, tokens) if d["color"]]
        decl = ["color: inherit"]
        if found:
            d = found[0]
            colour = d["color"]
            if d["bgcolor"] and colour.lower() == background:
                colour = d["bgcolor"]
            decl = [f"color: #{colour}"]
            if d["bold"]:
                decl.append("font-weight: bold")
            if d["italic"]:
                decl.append("font-style: italic")
        # codemirror.css styles some classes on the editor element itself as well.
        names = [c.strip() for c in classes.split(",")]
        sel = ", ".join(f".cm-s-inner .cm-{c}, .cm-s-inner.cm-{c}" for c in names)
        rules.append(f"{sel} {{ {'; '.join(decl)}; }}")
    return "\n".join(rules) + "\n"


def _extra_rules(template_css: str) -> str:
    """What a palette template adds beyond its html rule and variable block."""
    css = _COMMENT_RE.sub("", template_css)
    return _PALETTE_RULE_RE.sub("", css).strip()


def _src(name: str, template: str) -> str:
    """A per-template port; a missing one skips the theme (main() then exits with 1)."""
    path = SRC / name
    if not path.is_file():
        raise MissingPort(f"template {template}.css needs typora/src/{name}")
    return path.read_text(encoding="utf-8")


def _shared(name: str) -> str:
    """A layer every theme needs; a missing one is an error, never a skip."""
    return (SRC / name).read_text(encoding="utf-8")


def build_theme(name: str) -> str:
    """The complete CSS of one Typora theme."""
    template, variant = themes()[name]
    text = _load_resource(f"{template}.css")
    light, dark = extract(text)
    palette = dark if variant == "dark" else light
    if palette is None:
        raise ValueError(f"{template}: no dark palette for theme {name}")
    style = _TEMPLATE_PYGMENTS[template]
    if isinstance(style, tuple):
        style = style[1] if variant == "dark" else style[0]
    page = resolve(palette["--page"], palette)
    dark_theme = is_dark(page)

    parent = extends_parent(text)
    layers = [_shared("_shell.css")]
    if parent:
        layers.append(_src(parent, template))
        if _extra_rules(text):
            layers.append(_src(f"{template}.css", template))
    elif template in _SHARED_PORT:
        # The shared structure port uses the palette contract; <template>.css supplies it.
        layers.append(_src(f"{template}.css", template))
        layers.append(_src(_SHARED_PORT[template], template))
    else:
        layers.append(_src(f"{template}.css", template))
    if dark_theme:
        layers.append(_shared("_dark.css"))
    layers.append(codemirror_css(style))

    root = {**palette, "--page": page, "--fence-text": fence_text(style)}
    root["--mermaid-theme"] = "dark" if dark_theme else "default"
    head = [
        f"/* {PREFIX}{name} for Typora: {THEMES_REPO}",
        f"   Typora version of the md2html template {template}.css ({MD2HTML_REPO}).",
        "   Generated by md2html's typora/typora_themes.py; do not edit. */",
        ":root {",
        *(f"  {k}: {v};" for k, v in root.items()),
        "}",
    ]
    return "\n".join(head) + "\n\n" + "\n".join(layer.rstrip() + "\n" for layer in layers)


def build_all() -> tuple[dict[str, str], dict[str, str]]:
    """(file name -> CSS for every buildable theme, theme -> reason it was skipped)."""
    built: dict[str, str] = {}
    skipped: dict[str, str] = {}
    for name in themes():
        try:
            built[f"{PREFIX}{name}.css"] = build_theme(name)
        except MissingPort as exc:
            skipped[name] = str(exc)
    return built, skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--install",
        type=Path,
        metavar="DIR",
        help="also copy the themes into this existing Typora theme folder",
    )
    args = parser.parse_args(argv)
    if args.install and not args.install.is_dir():
        print(f"error: {args.install} is not a folder. Open Typora once, then use "
              "Preferences > Appearance > Open Theme Folder to find it.", file=sys.stderr)
        return 2

    built, skipped = build_all()
    OUT.mkdir(exist_ok=True)
    for stale in sorted(set(p.name for p in OUT.glob("*.css")) - built.keys()):
        (OUT / stale).unlink()
        print(f"removed {OUT / stale}")
    for file_name, css in built.items():
        (OUT / file_name).write_text(css, encoding="utf-8", newline="\n")
        print(f"wrote {OUT / file_name}")
    for name, reason in skipped.items():
        print(f"skipped {name}: {reason}")
    print(f"{len(built)} written, {len(skipped)} skipped")

    if args.install and args.install.resolve() != OUT.resolve():
        for file_name in built:
            shutil.copy2(OUT / file_name, args.install / file_name)
        # The prefix is ours, so a renamed or dropped theme can be removed safely.
        installed = {p.name for p in args.install.glob(f"{PREFIX}*.css")}
        for stale in sorted(installed - built.keys()):
            (args.install / stale).unlink()
            print(f"removed {args.install / stale}")
        print(f"{len(built)} installed into {args.install}; restart Typora to see them")
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
