# Changelog

Notes for users of each release: what to do before updating, what is new, what behaves differently, what was fixed, known problems.

## 1.3.0 (2026-11-29)

### Before you update

- The templates `basic-light` and `basic-dark` are gone, and a command that names one stops with an error. Use `github`, which has nearly the same colours and
  follows the reader's light or dark setting.

### New

- Six templates: `sepia`, `rose`, `forest-light`, `forest-dark`, `ocean-light` and `ocean-dark`.
- Every template is also available as a theme for the Typora editor, from
  [typora-md2html-themes](https://github.com/navara/typora-md2html-themes/releases/latest).

### Fixed

- Deleted lines in `diff` code blocks were almost unreadable in the `dracula` template.

## 1.2.1 (2026-11-16)

### Different

- The ready-made executables are smaller and start faster: on Windows 8.0 MB instead of 10.8 MB, and about 0.2 s quicker. The converter itself is unchanged, so
  there is no need to update if you installed with Python.

## 1.2.0 (2026-11-16)

First published release: converts Markdown into one self-contained HTML file, with twelve templates, syntax highlighting, a table of contents, folder conversion
and a watch mode. Ready-made executables for Windows, Linux and macOS (Apple silicon) need no Python; with Python, 3.10 or later is required.

### Before you start

- The executables are not code-signed. Windows SmartScreen may warn on first run ("More info", then "Run anyway"). On macOS, run
  `xattr -d com.apple.quarantine md2html` once.

### If you used an earlier copy from the repository

New:

- `--title` and `--lang` set the page title and language.
- `--no-raw-html` shows raw HTML in the source as text instead of passing it through.
- With `--watch` and `--inline-images`, editing an embedded image renders the documents that use it again.

Different:

- An existing HTML file is skipped unless you pass `--overwrite`.
- `-r` skips hidden folders and `node_modules`.
- A table of contents lists the H1 headings when a document has more than one.
- `--inline-images` embeds only files with an image extension.
- A heading that ends with an image gets a slightly different id (`foo-` instead of `foo`), so links to such a heading need the new id.

Fixed:

- An output path that is the source file is refused; with `--overwrite` it replaced the Markdown with its own HTML.
- Images whose file names contain spaces together with parentheses are rendered instead of left as text.
- Code colours no longer affect other code blocks on a page the HTML is embedded in.
