# Pictos

Our own drawings for emoji, as a tiny font: black, bold, chunky. Type the normal emoji (🤖 🎧 📻 …), the font draws ours instead of the system's colour ones. Made for philament.club.

![The 49 drawings of Pictos, black on a light or dark background](dist/specimen.svg)

```sh
./pictos.py           # dist/: pictos.woff2, pictostext.woff2, pictos.css, index.html and specimen.svg
./pictos.py --inline  # @font-face rules with the fonts inlined, to paste into a page
```

Needs [uv](https://docs.astral.sh/uv/) (dependencies are declared in the script header).

## Use

```html
<link rel="stylesheet" href="pictos.css">
<style>h1 { font: 700 4rem Pictos, ui-monospace, monospace }  p { font: 1rem PictosText, ui-monospace, monospace }</style>
```

`Pictos` sits on the capitals (titles); `PictosText` is lowered to the middle of lowercase letters (running text). A glyph the font does not draw falls through to the next font, so keep a colour-emoji fallback in the stack.

## Add a drawing

One line in `PICTOS` (24 × 24 grid, y down; outlines clockwise, holes counter-clockwise; a tuple `(x1, y1, x2, y2, width)` is a thick line), then `./pictos.py`. `dist/index.html` (live specimen) and `dist/specimen.svg` (the picture above) show the result.

## Licence

[SIL Open Font License 1.1](LICENSE). The script is part of the Font Software.
