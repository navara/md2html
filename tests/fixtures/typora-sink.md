---
title: Typora sink
purpose: elements Typora renders that kitchen-sink.md does not cover
---

[toc]

# Typora sink

Open this file in Typora next to `kitchen-sink.md` when checking an md2html Typora theme. Inline math and ==highlight== need Preferences > Markdown >
Syntax Support: "Inline Math" and "Highlight".

## Callouts

> [!NOTE]
> A note callout with a [link](https://example.com).

> [!TIP]
> A tip callout.

> [!IMPORTANT]
> An important callout.

> [!WARNING]
> A warning callout.

> [!CAUTION]
> A caution callout.

## Math

Inline math $e^{i\pi} + 1 = 0$ inside a sentence.

$$
\int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2}
$$

## Diagram

```mermaid
flowchart LR
    A[Markdown] --> B{md2html}
    B --> C[HTML]
    B --> D[Typora theme]
```

## Inline elements

Text with ==highlight==, <kbd>Ctrl</kbd>+<kbd>P</kbd>, `inline code`, ~~struck~~, **strong**, *emphasis* and a footnote.[^note]

[^note]: The footnote definition.

## Task list

- [x] Done item
- [ ] Open item

## Table

| Column | Aligned centre | Right |
| ------ | :------------: | ----: |
| one    |       two      | three |
| four   |       five     |   six |
| seven  |      eight     |  nine |

## Code

```python
@dataclass
class Point:
    x: int = 0  # a comment

    def norm(self) -> float:
        return math.sqrt(self.x ** 2) if self.x else None
```

```javascript
const greet = (name) => `Hello, ${name}!`;
export default { greet, answer: 42, ok: true, re: /a+b/g };
```

```bash
for f in *.md; do echo "$f"; done
```

```json
{ "name": "md2html", "version": 1, "tags": ["a", "b"], "ok": false, "none": null }
```

```diff
- removed line
+ added line
```

## HTML block

<div class="note">
  <p>A raw HTML block: click into it to check the edit panel colours.</p>
</div>
