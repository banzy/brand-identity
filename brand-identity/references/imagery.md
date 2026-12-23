# Imagery, illustration, iconography and motion

The skill already has a photography page, `content.photo_rules`, and a graphic
element taken from the logo. Skip empty photo pages when there are no
licensed pictures. This file adds rules so pictures, icons and motion feel
like the same brand when the logo is small or absent.

## Photography
Write three or four short rules, not a moodboard essay: light, crop, subject,
colour treatment. They must follow the audience and the strategy, not a
fashionable stock look. Captions and any words in a scene use the brand
voice.

Do
- Prefer pictures the user owns or has licensed. Ask before downloading.
- Show the people and places the brand actually serves.
- Leave clear space for type and for the logo; do not drop the mark into
  visual noise (the skill already forbids low-contrast and busy fields).

Do not
- Invent events, customers or locations.
- Apply heavy filters that fight the palette.
- Stretch, flip, or collage people unnaturally.

Slack's brand guidelines treat photography as an extension of voice
(considered, not silly). Use that test: if the picture were a sentence,
would it still sound like the brand?

## Illustration
If the brand needs drawing, define **one** style: line weight, corner
behaviour, palette (from the existing scale), whether faces are specific or
generic. The graphic element may be the seed, but illustration is not a
sheet of distorted logos. State where illustration is allowed (empty states,
editorial) and where photography should lead.

## Iconography
Wheeler and Meyerson place iconography in Phase 3, Designing identity, beside
colour and type. Align icons with the logo's geometry: stroke, radius, angle,
and optical weight. One family, one grid, optically aligned — not mixed
icon packs. App and favicon simplifications remain **proposals**
(`favicon_parts`) and must still read as this mark.

UI icons that carry meaning must meet **WCAG 2.2 SC 1.4.11** (3:1 against
adjacent colours) when they are needed to understand the interface.

## Motion
Only if the user asked, or if a digital product needs it. Write principles,
not decoration:

- Motion has a job (orientation, confirmation, hierarchy), not "liveliness."
- Easing and duration stay consistent; the graphic element's rule (scale,
  crop, path) can guide the path of a move.
- Respect reduced-motion preferences. Do not animate the logo in a way that
  redraws or distorts it.
- Do not invent a mascot or a sonic logo unless the user already has one.

Spotify's partner rules are a useful negative list for brand imagery: do not
crop, overlay, rotate or remake artwork; do not put the logo in a sentence
or a new shape; keep contrast. Apply the same respect to this brand's own
pictures and mark.

## Built in
- **Icons** (`icons`): an interface set on a 24-unit grid, shown in the guide and written to `templates/icons/`.
  Set `style` from the logo: `square` for a mark with sharp ends and corners, `round` otherwise; `weight` near
  the mark's own lightest stroke. It is a general set, not a drawing of this logo: say so.
- **Motion** (`motion`): a logo intro in `templates/motion/` (animated SVG; GIF with rsvg-convert and Pillow; MP4
  with ffmpeg too), 1080x1080 and 1080x1920, plus a guide page. Watch it before sending it. It has no sound.
- **Illustration** (`illustration`, off unless asked for): six spot drawings (welcome, empty, sent, search, visit,
  wait) in `flat` or `line` style, written to `templates/illustrations/`. A starter set of objects, the same for
  every brand apart from colour and line: say so, and never present it as commissioned art.
- **Photo style** (`photography`): framing diagrams, three rules and a shot list. Rewrite the rules and the list
  for this client. Never fill the gap with stock or generated pictures presented as the client's.

## Write into `brand.json`
Extend `content.photo_rules`. Illustration, icon and motion notes have no built-in page: put them on a
`custom_pages` entry when the user needs them. If there is nothing licensed to show, say so on the
handover page rather than filling the book with dummy people.

## Sources
- Skill rules: `references/design-principles.md`, `references/review.md`
- Wheeler and Meyerson, 6th ed., Phase 3 (iconography, look and feel): https://www.wiley.com/en-us/shop/graphic-design/designing-brand-identity-a-comprehensive-guide-to-the-world-of-brands-and-branding-6th-edition-p-9781119984818
- Slack Brand Guidelines (PDF, via media kit): https://slack.com/media-kit
  and https://a.slack-edge.com/a29fb/marketing/img/media-kit/Slack-Brand-Guidelines.pdf
- Spotify design and branding guidelines: https://developer.spotify.com/documentation/design
- WCAG 2.2 non-text contrast: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
