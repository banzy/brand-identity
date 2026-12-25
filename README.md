# Brand Identity

An AI skill that works as a senior graphic designer: give it a logo (an SVG, or a JPG or PNG it vectorises first) and it builds a
brand identity, as a **guidelines PDF** (A4 landscape, 13 core pages plus applications: stationery,
documents, email, social, app, signage, vehicles, merchandise, packaging) and a **logo file package**
(SVG, PDF, PNG, app icons, favicon, email signature), plus **editable templates** the client and their printers
work from: a layered SVG and a print PDF (bleed, crop marks, embedded fonts, live text) for every application, a
Word letterhead and invoice, a PowerPoint deck in the brand's theme, and an Adobe swatch file.

**Start from an image or from a vector.** Attach a PNG or JPG and the skill first rebuilds it as a clean, editable
SVG (the former [vectorizer](https://github.com/banzy/vectorizer), now built in): it measures how much real detail
the image holds, traces it, removes debris, recovers true circles and curves, and re-sets the lettering. You approve
the vector before anything is built on it. Attach an SVG and it goes straight to the identity. Or ask for only the
vector ("vectorise this logo") and it stops there.

**It offers a choice first.** After a short audit it builds two or three creative directions, one page each, around
your unchanged logo; you pick one and the identity is produced from it.

**It stays editable.** Everything the guide shows comes as a vector file with live text, and the logos in Word and
PowerPoint are vector too. Only photos, video, favicons and the email signature are bitmaps.

**It helps sell.** A one-pager, a two-sided flyer, an eight-page brochure and a ten-slide sales deck, filled with the
brand's own words. Where the brand has not said something (a figure, a customer quote, an offer), the piece carries a
marked placeholder and the build lists it; nothing is invented.

**It shows up.** A roll-up banner, photo backdrop, table cover, lanyard, event badge and certificate, editable, with
print PDFs.

**It handles the family.** Sub-brand lockups (one brand with named parts, or names signed "by" you) as finished
logo files and editable ones, and partner lockups with their rules. It builds only the sub-brands you name.

**It advertises.** Nine standard banner sizes and four social ad sizes, each an editable SVG with an upload-ready
PNG, carrying the tagline (or your own ad headline) and a button. The banners stay under the 150 KB networks allow.

**It moves.** A short logo intro as MP4, GIF and web SVG, built from your own logo and graphic element, with the
timing and rules written down. The logo is never redrawn or stretched.

**It can draw, if you ask.** Six simple spot illustrations in your colours, flat or outline, for empty screens
and confirmations. A starter set, not custom artwork.

**It covers icons and photos.** An editable icon set with round or square ends to suit your logo, and a photo
style page with framing rules and a list of what to shoot first.

**It gives you next week's posts.** Seven editable social templates (announcement, quote, event, photo and a
three-slide carousel) on one margin and type scale.

**It knows a restaurant needs a menu.** Set a sector and it adds what that business needs, as editable files:
restaurant (menu, table items, aprons), shop (tags, labels, window), trades (hoarding, workwear, decals) or
practice (report cover, appointment card, badge, door sign).

**It shows the brand at work.** A key visual, the stationery laid out together and posters on a wall, with an
editable A3 poster and a story.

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
- fontTools, for the editable templates and when a name has to be typeset beside a symbol
- python-docx and python-pptx, for the Word and PowerPoint templates (optional)
- to vectorise an image: numpy, plus fontTools and uharfbuzz to re-set lettering (`pip install numpy fonttools uharfbuzz`)
- A logo as SVG, or as JPG, PNG or another image (vectorised in step 0)

## Layout

    brand-identity/
      SKILL.md        the designer's workflow and rules
      agents/         Codex metadata
      references/     design principles, applications and sizes, review checklist, brand.json format,
                      strategy, voice, digital (contrast, tokens), imagery and website guides
      scripts/        logo inspection, path splitting, logo package, one-page website, guide builder,
                      editable templates (SVG, print PDF, Word, PowerPoint, swatches),
                      vehicle drawings, design tokens, PDF check
      vectorize/      step 0: WORKFLOW.md, its scripts/ (trace, fit curves, clean, compare, inspect) and
                      references/ (design reconstruction, SVG input, production targets)
    tests/            unit tests for the vectorise helpers (python3 -m unittest discover -s tests)
      assets/         the guide's fixed English text (translated per brand)

## Limits

The guide PDF is for reading: open `templates/` to edit. A rebuild regenerates `templates/`; files you changed or
added there are first copied to `templates-backup/`, next to `brand.json`. Illustrator does not read PDF layers, so the layered
files are the SVGs; the PDFs are for print and still open with live text and plain paths.

CMYK values and Pantone matches are estimates to proof before printing. Mockups are flat drawings with
generic vehicle and product outlines. Production artwork needs the supplier's templates.

Logos with knock-out shapes: the one-ink PDF files hold the holes as a bitmap mask. Subtract them in a
vector editor before print or cutting. The SVG files stay vector.
