# Deriving a system from a logo

## Reading the mark
- **Parts**: symbol, name, descriptor, container. Which can stand alone and still be recognised?
- **Geometry**: stroke weight, corner radius, angles, circle sizes, repeated modules, counter shapes.
- **Character**: round or sharp, heavy or fine, static or moving, historic or technical.
- **Weak points**: hairlines, tiny gaps, thin descriptors, colours that fail on dark, parts that merge when small.
- **The story**: what the shapes literally show. If it shows nothing, say so; do not invent symbolism.

## Choices
**Unit u.** Take it from something real and visible: stroke width, dot, x-height, bar. Express lockup
proportions and clear space in u. If nothing regular exists, use 1/8 of the logo height and say so.

**Clear space** usually 1-2u; check it looks generous, not just measured.

**Minimum size**: judge from the `at-*px.png` renders. If detail turns to noise, propose a small-size cut
(drop or thicken parts) as `favicon_parts`.

**Variants**: keep only those the logo supports. Rearranging symbol and name (`compose`) is only legitimate
when they are separate parts with no designed relationship you would break. Badges and custom lettering
usually stay locked.

**Reversed colours**: any logo colour below 3:1 on the dark background needs a lighter partner in
`reversed_map`. Check it still reads as the same colour.

**Palette**: logo colours lead and stay exact. Add one dark, one very light tint and few supports chosen to
sit with them. Text colours need 4.5:1. A one-colour logo should not suddenly gain a rainbow.

**Type**: if the logo's lettering is a known font, consider its family; otherwise pick a face that agrees with
the geometry without imitating the wordmark. Prefer open licences. Check the guide's language has all glyphs.

**Graphic element**: one idea, taken from the mark: a crop, a repeated module, a path, an angle, a
containment shape. Write its rule (scale, position, how often). It must work on light and dark and not
compete with the logo. Never a distorted copy of the whole logo.

**Photography and tone**: follow the audience, not fashion. Skip the page if there are no licensed photos.

## Key visual and campaign formats
The guide shows the identity working, not only its parts: a key visual (poster, story, billboard), the stationery
laid out together, and posters on a wall. All use one headline (the tagline, eight words or fewer), the logo once
and the graphic element large. A poster (`print/poster-a3`) and a story (`screen/story`) are supplied as editable
files. Look at these pages first: if they are weak, the system is, however tidy the specification pages are.

## Art direction
Decide how the graphic element behaves, from the mark's character and the business, not from taste:

| `art_direction` | What it does | Suits |
|---|---|---|
| `classic` (default) | the element small and contained, logo leading | institutions, fine or detailed marks, when in doubt |
| `bold` | large bands and side panels running off the edges | food, retail, culture, sport; simple repeating geometry |
| `corner` | one oversized crop from the lower right, much space | studios, professional services; a single strong shape |

Run `scripts/compare_styles.py brand.json` (writes `checks/styles.png`), look at it, recommend one with a reason
in terms of this logo, and let the client choose. It applies to the cover, card, letterhead, DL envelope,
folder, social post, banner, link preview, title-slide mockup and website hero. Other pieces, and the
PowerPoint and Word files, keep the classic layout.

## Gradients and fades
The scripts keep them: reversed and one-colour files carry the same fade in the new ink. Stamps, engraving,
flexo and vinyl cutting cannot print a fade. Agree a solid treatment with the user (steps, smaller shapes,
lines), prepare it as a copy of the SVG with the same elements, and set `one_ink_source`.

## Several flat inks
When tones, not outlines, separate the shapes (a black animal over brown rays on a cream disc), the black, white
and mono files fuse them into one blob. Prepare `one_ink_source` as a copy of the SVG with the same elements:
the lightest tone becomes paper (an empty path), and shapes in front keep a thin clear gap (about 0.7% of the
logo's width) cut from the shapes behind by boolean difference of the logo's own paths (for example with
`skia-pathops`: ask before installing it). On dark backgrounds `reversed_keep` lets an element that should stay
dark (the animal, on its light disc) keep its colour while the rest turns light. Both are proposals to approve.

## Fused parts
Letters often share one compound path. `scripts/split_path.py` separates them without changing geometry.

## Awkward shapes
A very wide name with no symbol, or a very tall mark, becomes unreadable in square places (icon, favicon,
profile picture, signature). Do not shrink it and hope: propose a short form built from the logo's own
letters or parts, get approval, and set it as `parts.symbol` in a prepared copy of the SVG. Until then
list it as an open point. Their construction and clear-space pages usually need hand adjustment too.
