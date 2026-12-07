# Brand Identity

An AI skill that works as a senior graphic designer: give it a logo (SVG is best) and it builds a
brand identity, as a **guidelines PDF** (A4 landscape, 13 core pages plus applications: stationery,
documents, email, social, app, signage, vehicles, merchandise, packaging) and a **logo file package**
(SVG, PDF, PNG, app icons, favicon, email signature).

**It derives, it does not decorate.** The unit, colours, type, graphic element and tone come from what
your logo is made of, so applications look related even where the logo is small or absent. It never
redraws or retypes the logo: it groups, places and recolours the original vectors. Anything that would
change the mark (a new lockup, a simplified favicon, altered colours) is a proposal you approve first.

**Always included:** a **one-page static website** (plain HTML and CSS, no scripts) built from the brand in the
same run and checked at phone, tablet and desktop widths. It reads services and contact details from the client's
current site where there is one, and never invents them.

**Optional, only when you ask or supply the input:** purpose and positioning, voice and tone, a computed
colour-contrast page and a design-tokens file (`<brand>.tokens.json`, W3C format) for developers.

## Install

**Codex or Claude Code** (needs Node.js; run it once, then start a new chat or session):

```sh
npx -y skills add banzy/brand-identity --full-depth -a codex -g -y
npx -y skills add banzy/brand-identity --full-depth -a claude-code -g -y
```

<details>
<summary>Manual install</summary>

Download this repo (**Code → Download ZIP**, or `git clone`) and copy the `brand-identity` folder to:

- Claude Code: `~/.claude/skills/` (all projects) or `.claude/skills/` (one project)
- Codex: `~/.codex/skills/`
- Claude.ai / Claude desktop: zip the folder so `brand-identity/` is at the top level, then upload it
  in **Settings → Capabilities → Skills**.

</details>

## Use it

Attach the logo and ask:

> Do the branding identity for this logo: path/to/logo.svg

The designer studies the logo, asks only what it cannot find out (name, sector, where the brand will
appear), shows you any proposal before applying it, builds the files, and looks at every page of the PDF
before handing over.

## Requirements

- Python 3 with Pillow
- `rsvg-convert` (`brew install librsvg`)
- Google Chrome or Chromium (set `CHROME=/path` if it is not found)
- to render the PDF pages for review (optional): `swift` on macOS, or `pdftoppm` on Linux (`apt install poppler-utils`)
- fontTools, only when a name has to be typeset beside a symbol
- A vector logo. For a JPG or PNG, a vectorising skill such as
  [vector-reconstruction](https://github.com/banzy/vectorizer) is needed first (not included here)

## Layout

    brand-identity/
      SKILL.md        the designer's workflow and rules
      agents/         Codex metadata
      references/     design principles, applications and sizes, review checklist, brand.json format,
                      strategy, voice, digital (contrast, tokens), imagery and website guides
      scripts/        logo inspection, path splitting, logo package, one-page website, guide builder,
                      vehicle drawings, design tokens, PDF check
      assets/         the guide's fixed English text (translated per brand)

## Limits

CMYK values and Pantone matches are estimates to proof before printing. Mockups are flat drawings with
generic vehicle and product outlines. Production artwork needs the supplier's templates.

Logos with knock-out shapes: the one-ink PDF files hold the holes as a bitmap mask. Subtract them in a
vector editor before print or cutting. The SVG files stay vector.
