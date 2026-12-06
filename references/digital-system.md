# Digital colour, type, contrast and tokens

`design-principles.md` already requires logo colours to stay exact, a dark and
a tint, and **4.5:1** for text. This file extends that into **roles**,
**scales**, a **type scale**, **WCAG 2.2** checks, and **design tokens** so
the identity can move into a product UI without a second, invented palette.

## Colour roles
Do not only list swatches. Give each colour a job, as Material 3 does with
**color roles** (the "numbers" in a paint-by-numbers system): brand fill,
on-brand text, surface, on-surface text, accent, danger, success, disabled.
A role is a promise: "this is the colour of primary text on a light surface."
The same hex may not play two conflicting roles.

Build **tints and shades** of each main colour (a short scale, not a rainbow).
Use them for hover, backgrounds and charts. Do not introduce a new hue to
solve a contrast problem if a darker or lighter step of an existing colour
works.

Record every colour in the formats the work needs: **HEX and RGB** for
screen; **CMYK and Pantone** only as estimates, already labelled as such in
the skill. GitLab's brand colour pages are a clear model of this table.

## Contrast (WCAG 2.2)
Check real pairs, not isolated swatches. Use the WebAIM Contrast Checker.

From W3C Understanding **SC 1.4.3 Contrast (Minimum), Level AA**:

- Normal text and images of text: contrast ratio at least **4.5:1**.
- Large-scale text (18 point, or 14 point bold; about 24 px and 18.5 px):
  at least **3:1**.
- Incidental or decorative text, and **text that is part of a logo or brand
  name**, have no contrast requirement under this criterion. Still keep
  logo-on-background combinations legible; the skill already maps weak logo
  colours in `reversed_map` when they fall below 3:1 on the dark field.

From **SC 1.4.11 Non-text Contrast, Level AA**: visual information needed to
identify controls and states, and parts of graphics needed to understand
content, must reach at least **3:1** against adjacent colours. Inactive
components are excepted.

List passing and failing pairs in `brand.json` (or a custom contrast page).
Fix failures by changing the role or the scale step, not by asking users to
"just use the bright one."

## Type scale
The skill's typography page shows a heading face and a body face. For UI and
web, add a **scale**: display, heading, title, body, label (Material 3's type
scale is the reference: a set of named styles, each with size, weight, line
height and tracking). Two families are enough. Do not multiply heading levels
for their own sake — Butterick: two or three heading levels, not a deep
outline; prefer space and modest size change over all-caps and underline.

## Design tokens
Name the decisions so they can be shared with developers. The Design Tokens
Community Group **Format Module 2025.10** (stable) defines a vendor-neutral
JSON format: tokens live in groups; a token has a `$value` (and may have
`$type`, `$description`). Start with color, typography and spacing. The skill writes
`<slug>.tokens.json` (colours, roles and typefaces) when `brand.json` has a `digital` key; a colour's `$value` is an
object (`colorSpace`, `components`, `hex`), not a bare hex string. Do not invent a private syntax.

## Sources
- Material 3 color roles: https://m3.material.io/styles/color/roles
- Material 3 typography: https://m3.material.io/styles/typography/overview
- WCAG 2.2 Understanding 1.4.3: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
- WCAG 2.2 Understanding 1.4.11: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
- WebAIM Contrast Checker: https://webaim.org/resources/contrastchecker/
- Design Tokens Format Module 2025.10: https://www.designtokens.org/TR/2025.10/format/
- GitLab brand colour (roles, HEX/RGB/CMYK/PMS, contrast): https://design.gitlab.com/brand-design/color
- Butterick, headings: https://practicaltypography.com/headings.html
