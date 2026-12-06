# brand-identity

A Claude Code skill that works as a senior graphic designer: from a logo (SVG best) it builds a brand
identity, as a guidelines PDF (A4 landscape, 13 core pages plus applications) and a logo file package
(SVG, PDF, PNG, app icons, favicon, email signature). Optional: purpose and positioning, voice and tone,
a colour-contrast page and a design-tokens file.

## Install

    git clone <this repository's URL> ~/.claude/skills/brand-identity

Update later with `git -C ~/.claude/skills/brand-identity pull`. Then, in a new Claude Code session:
"Do the branding identity for this logo: path/to/logo.svg".

## Requirements

- Python 3 with Pillow
- `rsvg-convert` (`brew install librsvg`)
- Google Chrome or Chromium (set `CHROME=/path` if it is not found)
- macOS `swift` to render the PDF pages for review (optional)
- fontTools, only when a name has to be typeset beside a symbol
- The `vector-reconstruction` skill, only for JPG or PNG logos (not included here)

## Layout

    SKILL.md      the designer's workflow and rules
    references/   design principles, applications and sizes, review checklist, brand.json format,
                  strategy, voice, digital (contrast, tokens) and imagery guides
    scripts/      logo inspection, path splitting, logo package, guide builder, vehicle drawings, design tokens, PDF check
    assets/       the guide's fixed English text (translated per brand)

## Limits

CMYK values and Pantone matches are estimates to proof before printing. Mockups are flat drawings with
generic vehicle and product outlines. Production artwork needs the supplier's templates.

Logos with knock-out shapes: the one-ink PDF files hold the holes as a bitmap mask. Subtract them in a
vector editor before print or cutting. The SVG files stay vector.
