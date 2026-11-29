"""Pygments-based syntax highlighting for fenced code blocks."""

from __future__ import annotations

from functools import cache, lru_cache
from html import escape

from pygments import highlight as _pygments_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.style import Style
from pygments.styles import get_style_by_name
from pygments.token import Error, Generic
from pygments.util import ClassNotFound

# template name → Pygments style (str) or (light, dark) tuple for media-query swap
_TEMPLATE_PYGMENTS: dict[str, str | tuple[str, str]] = {
    "minimal-light": "default",
    "minimal-dark": "monokai",
    "github": ("default", "github-dark"),
    "polished": "monokai",
    "solarized-light": "solarized-light",
    "solarized-dark": "solarized-dark",
    "dracula": "dracula",
    "nord": "nord",
    "gruvbox-dark": "gruvbox-dark",
    "midnight": "fruity",
    "sepia": "xcode",
    "rose": "github-dark",
    "forest-light": "xcode",
    "forest-dark": "native",
    "ocean-light": "xcode",
    "ocean-dark": "native",
}

# Token colours a Pygments style ships that are unreadable on its own background.
_STYLE_FIXES = {
    # Deleted diff lines are #8b080b on #282a36 (1.45:1); #ff5555 is Dracula's own red.
    "dracula": {Generic.Deleted: "#ff5555"},
    # On the dusk fences (#2e4434, #2c4152) native's error, deleted and inserted colours
    # are 1.4:1 and 3:1; these reach 4.6:1 and more.
    "native": {
        Error: "#ff8a8a",
        Generic.Deleted: "#ff8a8a",
        Generic.Inserted: "#8fd46a",
    },
}


@cache
def get_style(name: str) -> type[Style]:
    """A Pygments style by name, with the fixes from ``_STYLE_FIXES`` applied."""
    base = get_style_by_name(name)
    fixes = _STYLE_FIXES.get(name)
    if not fixes:
        return base
    return type(base.__name__, (base,), {"styles": {**base.styles, **fixes}})


_FORMATTER = HtmlFormatter(cssclass="highlight", nowrap=False)
# Every unlabelled fence in every document shares this one; highlighting does
# not carry state between calls.
_TEXT_LEXER = TextLexer(stripall=False)


@lru_cache(maxsize=128)
def _get_lexer(lang: str) -> object | None:
    """Cached lexer lookup; ``get_lexer_by_name`` scans entry points."""
    try:
        return get_lexer_by_name(lang, stripall=False)
    except ClassNotFound:
        return None


def highlight_code(source: str, lang: str | None) -> str:
    """Render a fenced code block as `<div class="highlight"><pre>...</pre></div>`.

    Falls back to escaped plain text if the language is unknown or absent.
    """
    if lang:
        lexer = _get_lexer(lang)
        if lexer is None:
            return _plain_fence(source, lang)
    else:
        lexer = _TEXT_LEXER
    return _pygments_highlight(source, lexer, _FORMATTER)


def _plain_fence(source: str, lang: str) -> str:
    cls = f' class="language-{escape(lang)}"' if lang else ""
    return f'<div class="highlight"><pre><code{cls}>{escape(source)}</code></pre></div>'


@cache
def get_pygments_css(template: str) -> str:
    """Return CSS rules for the given template's chosen Pygments style.

    For the `github` template, light and dark styles are emitted with a
    `prefers-color-scheme: dark` media query for automatic theme switching.
    """
    style = _TEMPLATE_PYGMENTS.get(template, "default")
    if isinstance(style, tuple):
        light_style, dark_style = style
        light_css = _style_defs(light_style)
        dark_css = _style_defs(dark_style)
        return f"{light_css}\n@media (prefers-color-scheme: dark) {{\n{dark_css}\n}}"
    return _style_defs(style)


def _style_defs(style: str) -> str:
    """CSS for one Pygments style, every rule under ``main.md2html .highlight``.

    Scoped like the templates, so a page the output is embedded in keeps its
    own ``.highlight`` styles. ``get_style_defs`` also emits a bare
    ``pre { line-height }`` and the line-number rules; every template sets its
    own ``pre`` line-height and we never render line numbers, so those are
    left out.
    """
    fmt = HtmlFormatter(style=get_style(style))
    scope = "main.md2html .highlight"
    return "\n".join(
        fmt.get_background_style_defs(scope) + fmt.get_token_style_defs(scope)
    )
