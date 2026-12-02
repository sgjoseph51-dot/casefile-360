# CASEFILE brand assets

The logo for CASEFILE, an incident investigation and response platform.

## The mark

A case folder holding one anomaly spike on an otherwise flat line. The folder says *casefile*; the spike says the folder holds an investigation rather than storage. It is drawn solid rather than as an outline so that it still reads at 16 pixels.

## Files

| File | Use |
| --- | --- |
| `logo-horizontal-dark.svg` | Default. App header, README, slides on dark backgrounds |
| `logo-horizontal-light.svg` | Same lockup for white or light backgrounds |
| `logo-stacked-dark.svg` | Where width is tight: covers, posters, centred layouts |
| `logo-stacked-light.svg` | Stacked, for light backgrounds |
| `mark-dark.svg`, `mark-light.svg` | The folder on its own, without the wordmark |
| `favicon.svg` | Browser tab, avatar, app icon |
| `png/` | Raster exports, for anywhere SVG is not accepted |

## Colours

| Role | Hex | Where |
| --- | --- | --- |
| Navy | `#0B1220` | Background |
| White | `#FFFFFF` | The folder and wordmark on dark |
| Orange | `#F97316` | The spike and the diamonds. Accent only, never body text |
| Muted | `#93A1B8` | Descriptor text on dark |
| Slate | `#5D6B84` | Descriptor text on light |

Orange is the one note that separates this from the field of blue security brands. Use it sparingly: the spike, the diamonds, and one call-to-action per screen.

## The wordmark is geometry, not text

Every letter is stored as path data rather than as an SVG `<text>` element. The logo therefore renders identically everywhere, with no font to install and no fallback to go wrong.

The trade-off: you cannot retype the wordmark by editing the SVG. To change the words, edit `WORDMARK` or `DESCRIPTOR` in `tools/build_logo.py` and run it. The script outlines the text from Inter and re-spaces the descriptor so it stays flush with the wordmark above it, whatever either one says.

## Clear space and minimum size

- Keep clear space around the logo equal to the height of the folder mark.
- Horizontal lockup: not below 180px wide, or the descriptor becomes unreadable.
- Stacked lockup: not below 120px wide.
- Below that, use the mark on its own.

## Do not

- Recolour the mark outside the palette above.
- Stretch either lockup. Scale both dimensions together.
- Put the dark lockup on a light background, or the reverse. Use the matching file.
- Add effects: no drop shadows, gradients, outlines or bevels.
- Redraw the folder as an outline. It was made solid so it survives small sizes.
- Rebuild the wordmark by typing it in another font. The spacing will not match.

---
CASEFILE is a portfolio project. NexaCore Technologies and all evidence in it are fictional.
