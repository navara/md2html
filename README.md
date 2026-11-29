# md2html

Convert Markdown files to **self-contained HTML** — no external CSS, no external JS, optionally no external images. Sixteen built-in themes, Pygments syntax
highlighting, and a watch mode for live preview.

## Features

- **CommonMark + GFM** — tables, task lists, strikethrough, autolinks
- **Plus**: footnotes, definition lists, heading anchors with slug ids
- **Sixteen themes**: `minimal-light`, `minimal-dark`, `github` (auto light/dark via `prefers-color-scheme`), `polished`, `solarized-light`,
  `solarized-dark`, `dracula`, `nord`, `gruvbox-dark`, `midnight`, `sepia`, `rose`, `forest-light`, `forest-dark`, `ocean-light`, `ocean-dark`
- **Syntax highlighting** via Pygments (all 500+ supported languages)
- **Self-contained output**: all CSS inlined; pass `--inline-images` to embed local images as base64 data URIs too (only files with a recognised image
  extension are embedded, so a stray `<img src="../secrets.env">` cannot smuggle itself into the output)
- **Raw HTML** in the source is passed through verbatim, as CommonMark specifies. Nothing md2html emits reaches the network, but a document that writes its
  own `<script src="https://...">` still can, so `--no-raw-html` escapes raw HTML to text when the self-contained property has to hold for input you did not
  write
- **Configurable column width** — sensible defaults per template, override with `--width`
- **Batch mode**: point it at a directory and every `.md` becomes `.html`; a file that fails is reported on stderr, the rest still render, and the exit code is
  non-zero. With `-r`, hidden directories (`.git`, `.venv`, ...) and `node_modules` are skipped
- **Watch mode**: re-render on save for live preview; with `--inline-images`, editing an embedded image re-renders the documents that use it
- **Auto TOC**: pass `--toc` to prepend a navigable table of contents (headings get ids for the TOC links even with `--no-anchors`). A single H1 is treated as
  the title and left out; a document with several H1s gets them listed as its top-level sections

## Install

### Download a ready-made executable

Each [release](https://github.com/navara/md2html/releases) has a standalone `md2html` for Windows (x64), Linux (x64) and macOS (Apple silicon). It needs no
Python: unpack the archive and put `md2html` (`md2html.exe` on Windows) somewhere on your `PATH`. `SHA256SUMS` in the release lists the checksum of every file.

The executables are not code-signed. Windows SmartScreen may warn on first run ("More info", then "Run anyway"). On macOS, clear the download quarantine once:

```bash
xattr -d com.apple.quarantine md2html
```

### With Python

From a checkout:

```bash
pip install -e .
```

Or with `pipx` to get an isolated CLI:

```bash
pipx install .
```

Requires Python 3.10+. Dependencies: `markdown-it-py[linkify]`, `mdit-py-plugins`, `Pygments`, `watchdog`. Each release also carries the wheel and sdist.

## Usage

```bash
# Convert one file (output: doc.html next to doc.md)
md2html doc.md

# Choose a template
md2html doc.md -t github
md2html doc.md -t polished

# Send output somewhere else
md2html doc.md -o /tmp/out.html    # a value with an extension is a file
md2html doc.md -o /tmp/site        # no extension (or a trailing separator)
                                   # means a directory: /tmp/site/doc.html

# Convert every .md in a folder, output alongside sources
md2html ./docs

# Convert recursively into a mirrored output tree
md2html ./docs -r -o ./site -t github

# Add a table of contents
md2html doc.md --toc

# Replace an existing output (skip-existing is the default)
md2html doc.md --overwrite
md2html ./docs --overwrite          # regenerate the whole folder

# Embed local images as data URIs (truly portable)
md2html doc.md --inline-images

# Escape raw HTML rather than passing it through
md2html doc.md --no-raw-html

# Set the <title> (default: first H1, then the file name) and <html lang>
md2html doc.md --title "Release notes" --lang cs

# Override column width (plain number = ch; unit accepted otherwise)
md2html doc.md --width 90          # 90ch
md2html doc.md --width 1200px      # explicit px
md2html doc.md --width 70rem       # rem also works

# Watch for changes and re-render
md2html doc.md --watch

# List available templates
md2html --list-templates
```

Or run as a module without installing the CLI shim:

```bash
python -m md2html doc.md -t github
```

## Templates

| Template          | Look                                                       | Pygments style    |
| ----------------- | ---------------------------------------------------------- | ----------------- |
| `minimal-light`   | White, system sans, almost no chrome                       | `default`         |
| `minimal-dark`    | Near-black counterpart                                     | `monokai`         |
| `github`          | Faithful GH-README look, auto adapts to system theme       | github light/dark |
| `polished`        | Warm cream paper, serif body, sans headings, accents       | `monokai`         |
| `solarized-light` | The classic Solarized cream palette                        | `solarized-light` |
| `solarized-dark`  | Solarized teal-dark counterpart                            | `solarized-dark`  |
| `dracula`         | Dracula — purple / pink / cyan on `#282a36`                | `dracula`         |
| `nord`            | Nord — frosty blues on cool slate                          | `nord`            |
| `gruvbox-dark`    | Warm yellow + brown on dark, retro Gruvbox look            | `gruvbox-dark`    |
| `midnight`        | Deep navy with cyan/magenta neon glow on headings and code | `fruity`          |
| `sepia`           | Warm brown on parchment, for long reading                  | `xcode`           |
| `rose`            | Soft pink on dark plum                                     | `github-dark`     |
| `forest-light`    | Deep green on pale green                                   | `xcode`           |
| `forest-dark`     | Pale green on a dusky mid-dark green                       | `github-dark`     |
| `ocean-light`     | Navy on pale blue                                          | `xcode`           |
| `ocean-dark`      | Pale blue on a dusky mid-dark blue                         | `github-dark`     |

Most templates share a common stylesheet (`_basic.css`) and customize only the palette via CSS variables — adding a new theme is one file with ~10 lines.
Templates with unique typography (`minimal-*`, `github`, `polished`) stand on their own.

All content styles, syntax highlighting included, are scoped under `main.md2html`, so embedding the rendered HTML into another page won't leak them. The only
page-level rules are the template's `html` background and a `body { margin: 0 }`.

### Column width

All templates default to a `1470px` reading column (matching `github`) for visual consistency across themes. Pass `--width` to override:

```bash
md2html doc.md --width 80          # 80ch
md2html doc.md --width 1280px      # exact pixel width
md2html doc.md --width 60rem       # any CSS length unit works
```

Plain numbers are interpreted as `ch` (character widths). Anything else is passed through after a sanity check.

## Typora themes

Every template is also available as a theme for the [Typora](https://typora.io) editor, so a document looks the same while you write it as after
conversion. The themes are generated into `typora/themes/` as `md2html-<template>.css`; `github` becomes two themes, `md2html-github-light` and
`md2html-github-dark`, which you can pair with Preferences > Appearance > "Use separate theme in dark mode".

To install them, start Typora once, open Preferences > Appearance > Open Theme Folder, and copy the files there, or run from a clone of this repository:

```bash
uv run python typora/typora_themes.py --install "<the theme folder>"   # on Windows usually %APPDATA%\Typora\themes
```

Restart Typora and pick a theme from the Themes menu. Differences from the HTML output:

- The text column takes 90% of the window instead of a fixed `1470px`.
- Typora does not distinguish tight and loose lists, so all lists use the tight spacing.
- Code colours come from the same Pygments style, translated to Typora's CodeMirror highlighter, which splits code into coarser categories; colours are
  close, not identical. Low contrast that a Pygments style already has (for example `nord` comments) is kept.
- Typora's own interface (sidebar, menus, dialogs) follows each theme's palette; elements md2html has no design for (callouts, math, diagrams, front
  matter, `[toc]`, highlights) get one derived from the palette.

The `typora/` folder is a repository tool: it is not part of the package or the release executable. After changing a template, regenerate with
`uv run python typora/typora_themes.py`; the tests fail while the committed themes or the hand-written ports in `typora/src/` are out of date.

## Programmatic use

```python
from md2html import convert

html = convert(
    "# Hello\n\nSome **markdown**.",
    template="github",
    with_toc=True,
)
```

`convert()` returns the complete HTML document as a string.

## Development

### With [uv](https://docs.astral.sh/uv/) (recommended)

```bash
uv sync                    # creates .venv, installs editable + locked dev deps
uv run pytest              # run tests
uv run ruff check .        # lint
uv run md2html doc.md      # run the CLI without activating the venv
uv build                   # build wheel + sdist into dist/
```

`uv.lock` is committed so every contributor and CI run gets bit-identical transitive dependencies.

### With stock pip / venv

```bash
py -m venv .venv
.venv\Scripts\python -m pip install -e . pytest ruff build
.venv\Scripts\pytest
.venv\Scripts\ruff check .
.venv\Scripts\python -m build
```

Tests live in `tests/test_converter.py` and exercise every template against the `tests/fixtures/kitchen-sink.md` document.

CI runs the lint and the tests on Linux and Windows against Python 3.10 and 3.13. The two platforms are not redundant: `Path.glob` is case-sensitive on one and
not the other, which this project has already been bitten by. `ruff format` is deliberately not part of the checks, so existing hand-tuned layout stays as
written.

### Releasing

A release is cut by pushing a version tag; merging to `main` publishes nothing.

1. Bump the version in `pyproject.toml` and `src/md2html/__init__.py` (a test checks they agree), run `uv lock`, and commit.
2. Tag that commit and push the tag:

   ```bash
   git tag v0.3.0
   git push origin v0.3.0
   ```

The [release workflow](.github/workflows/release.yml) refuses a tag that does not match the `pyproject.toml` version and runs the full CI matrix. It then builds
the executables with PyInstaller (`packaging/launcher.py`) on Windows, Linux and macOS, and runs `packaging/smoke_test.py` against each one: it renders a page
and checks that templates, highlighting and linkify survived freezing. Only when all of that passes does it publish the GitHub release, with the archives, the
wheel, the sdist, `SHA256SUMS` and release notes generated from the merged pull requests. A failed run publishes nothing, so after a fix delete the tag, re-tag
and push again.

To prove the builds without releasing, run the workflow by hand from `main` (`gh workflow run release.yml`): it does everything except publish.

## Out of scope

- Custom CSS injection — fork or extend the template files instead
- Mermaid / KaTeX rendering — they would require JS, breaking the self-contained guarantee
- PDF output

## License

MIT, see [LICENSE](LICENSE).
