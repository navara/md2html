"""Tests for the Typora theme generator in typora/typora_themes.py."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

from md2html.highlight import _TEMPLATE_PYGMENTS

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def gen():
    # typora/ is a repo tool, not part of the package, so it is loaded by path.
    path = ROOT / "typora" / "typora_themes.py"
    spec = importlib.util.spec_from_file_location("typora_themes", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["typora_themes"] = module
    spec.loader.exec_module(module)
    return module


def test_github_template_yields_two_palettes(gen) -> None:
    from md2html.converter import _load_resource

    light, dark = gen.extract(_load_resource("github.css"))
    assert gen.resolve(light["--page"], light) == "#ffffff"
    assert gen.resolve(dark["--page"], dark) == "#0d1117"
    assert dark["--gh-accent"] == "#2f81f7"


def test_palette_template_has_no_dark_block(gen) -> None:
    from md2html.converter import _load_resource

    light, dark = gen.extract(_load_resource("nord.css"))
    assert dark is None
    assert light["--page"] == "#2e3440"
    assert light["--code-chip-bg"] == "rgba(76, 86, 106, 0.6)"


def test_theme_names(gen) -> None:
    names = set(gen.themes())
    assert {"github-light", "github-dark", "nord", "polished"} <= names
    assert "github" not in names
    assert len(names) == 17


@pytest.mark.parametrize(
    ("colour", "dark"),
    [("#2e3440", True), ("#0d1117", True), ("#fff", False), ("#fdf6e3", False)],
)
def test_is_dark(gen, colour: str, dark: bool) -> None:
    assert gen.is_dark(colour) is dark


def test_is_dark_rejects_what_it_cannot_judge(gen) -> None:
    with pytest.raises(ValueError):
        gen.is_dark("var(--x)")


_STYLES = sorted(
    {s for v in _TEMPLATE_PYGMENTS.values() for s in (v if isinstance(v, tuple) else [v])}
)


@pytest.mark.parametrize("style", _STYLES)
def test_codemirror_css_has_one_rule_per_class(gen, style: str) -> None:
    css = gen.codemirror_css(style)
    rules = [line for line in css.splitlines() if line.startswith(".cm-s-inner")]
    assert len(rules) == len(gen._CM_MAP)
    assert "None" not in css


def test_inverted_token_keeps_its_box_colour(gen) -> None:
    # gruvbox draws Generic.Deleted as page-coloured text on a red box.
    css = gen.codemirror_css("gruvbox-dark")
    negative = next(line for line in css.splitlines() if ".cm-negative" in line)
    assert "#282828" not in negative
    assert "#fb4934" in negative.lower()


@pytest.fixture(scope="module")
def built(gen):
    return gen.build_all()[0]


def test_committed_themes_match_the_generator(gen, built) -> None:
    regenerate = "run: uv run python typora/typora_themes.py"
    on_disk = {p.name: p.read_text(encoding="utf-8") for p in gen.OUT.glob("*.css")}
    assert set(on_disk) == set(built), regenerate
    for name, css in built.items():
        assert on_disk[name] == css, f"{name} is stale; {regenerate}"


def test_palette_template_with_extra_rules_needs_a_port(gen) -> None:
    from md2html.converter import _load_resource

    assert gen._extra_rules(_load_resource("midnight.css"))
    assert not gen._extra_rules(_load_resource("nord.css"))


_PORTED_FROM_RE = re.compile(r"/\*! @ported-from (\S+) ([0-9a-f]{12}) \*/")


def test_hand_ports_match_their_templates(gen) -> None:
    import hashlib

    from md2html.converter import _load_resource

    for path in sorted(gen.SRC.glob("*.css")):
        headers = _PORTED_FROM_RE.findall(path.read_text(encoding="utf-8"))
        if path.name not in ("_shell.css", "_dark.css"):
            assert headers, f"typora/src/{path.name} has no @ported-from header"
            # A port must name its own template(s), or a change to them goes unnoticed.
            shared = {"_minimal.css": {"minimal-light.css", "minimal-dark.css"}}
            own = shared.get(path.name, {path.name})
            ported = {t for t, _ in headers}
            assert own <= ported, f"typora/src/{path.name} must port {sorted(own)}"
        for template, digest in headers:
            actual = hashlib.sha256(_load_resource(template).encode("utf-8")).hexdigest()
            assert actual[:12] == digest, (
                f"templates/{template} changed: re-port typora/src/{path.name}, "
                f"then set its @ported-from hash to {actual[:12]}"
            )


# Theme -> dark page? Pinned by hand: a theme that silently stops building (a missing
# layer, a template change) fails here instead of vanishing from typora/themes/.
_EXPECTED = {
    "solarized-light": False,
    "solarized-dark": True,
    "dracula": True,
    "nord": True,
    "gruvbox-dark": True,
    "midnight": True,
    "minimal-light": False,
    "minimal-dark": True,
    "github-light": False,
    "github-dark": True,
    "polished": False,
    "sepia": False,
    "rose": True,
    "forest-light": False,
    "forest-dark": True,
    "ocean-light": False,
    "ocean-dark": True,
}


def test_nothing_is_skipped(gen) -> None:
    assert gen.build_all()[1] == {}


# The palette names _shell.css and the structure ports rely on (see _shell.css).
_CONTRACT = (
    "--page", "--text", "--strong", "--muted", "--accent", "--accent-soft",
    "--border", "--soft-bg", "--row-alt", "--fence-text",
)


def test_every_theme_defines_the_palette_contract(built) -> None:
    for name, css in built.items():
        stripped = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
        # Only top-level :root blocks count: _shell.css reads the contract there.
        roots = re.findall(r"(?m)^:root\s*\{([^{}]*)\}", stripped)
        defined = set(re.findall(r"(--[\w-]+)\s*:", "".join(roots)))
        missing = [v for v in _CONTRACT if v not in defined]
        assert not missing, f"{name} lacks {missing}"


def test_expected_themes_are_built(built) -> None:
    assert set(built) == {f"md2html-{name}.css" for name in _EXPECTED}


def test_dark_layer_and_mermaid_theme(built) -> None:
    dark_marker = "/* Native checkboxes, inputs and selects in their dark style */"
    for name, dark in _EXPECTED.items():
        css = built[f"md2html-{name}.css"]
        assert (dark_marker in css) is dark, name
        # Typora's export (frame.js, mermaidSvgForExportTheme) reads the value after the
        # last occurrence of the variable name and falls back to "default".
        tail = css[css.rindex("--mermaid-theme") :]
        value = re.match(r"--mermaid-theme\s*:\s*([^\s;]+)", tail)
        assert value and value.group(1) == ("dark" if dark else "default"), name


# These outrank Typora's own CodeMirror and image rules (see typora/src/_basic.css).
_FORBIDDEN_RE = re.compile(r"main\.md2html|#write\s+(?:pre(?!\.md-meta-block)|img)\b")
# Defined by Typora's base sheets rather than by the theme.
_TYPORA_VARS = {"--drag-placeholder-color"}


def test_generated_css_hygiene(built) -> None:
    for name, css in built.items():
        stripped = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
        assert stripped.count("{") == stripped.count("}"), name
        bad = _FORBIDDEN_RE.search(stripped)
        assert not bad, f"{name} contains {bad.group(0)!r}"
        defined = set(re.findall(r"(--[\w-]+)\s*:", stripped)) | _TYPORA_VARS
        used = set(re.findall(r"var\((--[\w-]+)\)", stripped))
        assert used <= defined, f"{name} uses undefined {sorted(used - defined)}"
        assert "\u2014" not in css and "\u2013" not in css, name
        assert all(len(line) <= 160 for line in css.splitlines()), name


def test_missing_port_is_reported_not_raised_as_file_error(gen) -> None:
    with pytest.raises(gen.MissingPort):
        gen._src("no-such-port.css", "no-such-template")


@pytest.fixture
def cli(gen, tmp_path, monkeypatch):
    out = tmp_path / "themes"
    out.mkdir()
    monkeypatch.setattr(gen, "OUT", out)
    return out


def test_cli_removes_stale_output(gen, cli, built) -> None:
    (cli / "md2html-gone.css").write_text("x", encoding="utf-8")
    assert gen.main([]) == 0
    assert {p.name for p in cli.glob("*.css")} == set(built)


def test_cli_refuses_a_missing_install_folder(gen, cli, tmp_path) -> None:
    assert gen.main(["--install", str(tmp_path / "missing")]) == 2
    assert not list(cli.glob("*.css"))


def test_cli_installs_and_prunes_only_its_own_themes(gen, cli, tmp_path, built) -> None:
    target = tmp_path / "typora"
    target.mkdir()
    (target / "md2html-gone.css").write_text("x", encoding="utf-8")
    (target / "night.css").write_text("x", encoding="utf-8")
    assert gen.main(["--install", str(target)]) == 0
    assert {p.name for p in target.glob("*.css")} == set(built) | {"night.css"}
    # Installing into the output folder itself must not copy a file onto itself.
    assert gen.main(["--install", str(cli)]) == 0


def test_release_families_cover_every_theme(gen) -> None:
    # typora/release.py packs the themes into one zip per family; a new or renamed theme
    # must be added to its family table, or the release would refuse the checkout.
    path = ROOT / "typora" / "release.py"
    spec = importlib.util.spec_from_file_location("typora_release", path)
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    members = [t for themes in release.FAMILIES.values() for t in themes]
    assert sorted(members) == sorted(gen.themes())


def test_dracula_deletions_are_readable(gen) -> None:
    from md2html.highlight import get_pygments_css

    # Pygments' dracula draws deleted lines #8b080b, 1.45:1 on its background.
    gd = next(r for r in get_pygments_css("dracula").splitlines() if " .gd " in r)
    assert "#F55" in gd, gd
    css = gen.codemirror_css("dracula").splitlines()
    negative = next(line for line in css if ".cm-negative" in line)
    assert "#ff5555" in negative.lower()
