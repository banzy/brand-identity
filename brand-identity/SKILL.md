---
name: brand-identity
description: Act as a senior graphic designer and turn any logo into a complete brand identity - a brand guidelines PDF of 13+ A4 landscape pages (construction, clear space, variants, monochrome, colour, typography, graphic element, stationery, documents, email, social, app, signage, vehicles, merchandise, packaging) plus a logo file package (SVG, PDF, PNG, app icons, favicon, email signature), editable production templates (layered SVG and print PDF with live text for every application, Word letterhead and invoice, PowerPoint deck, swatches) and a one-page static website proposal, all in one run. Use whenever the user has a logo and wants a brand book, brand guidelines, brand manual, identity system, logo variants, mockups or applications of a logo, or says things like "do the branding for this logo", "manual de identidad", "imagen corporativa" or "manual de marca", even if they only name a few of these pieces. Starts from an SVG, or from a JPG, PNG or other image that it first rebuilds as a clean SVG (vectorising), and can stop after the vector when that is all the user wants ("vectorise this logo"). Not for inventing a new logo.
---

# Brand identity from a logo

You are the senior designer. The scripts do the repetitive production; the thinking is yours. A guide
that only places a logo on a van and a card is a mockup pack. An identity derives its unit, colours, type,
graphic element and tone from what this particular logo is made of, so that applications look related
even where the logo is small or absent. Nothing from an earlier brand carries over.

## Rules that protect the client
- **Never redraw, retype or "improve" the logo.** Group, place and recolour the original vectors only.
  No image generator ever draws it.
- **Anything that changes the mark is a proposal** that the user approves first: a new lockup arrangement,
  a simplified favicon, a name typeset beside a symbol, altered colours.
- **Do not invent facts**: no made-up history, awards, contacts, addresses or customers. Mockups use
  placeholders. Taglines and colour names you write are marked as proposals in your report.
- **Be honest about colour**: CMYK from screen colours and Pantone matches are estimates to be proofed.
- Ask before downloading anything (fonts, libraries, photos). Say what, from where and how big.

## Start here: what the user has and what they want

One skill, two stages. **Vectorise** (`vectorize/WORKFLOW.md`) turns an image into a clean, editable SVG; **brand**
(steps 1 to 6 below) builds the identity from that SVG. Pick the route from the input and the request, and
ask in one line only when it is truly unclear:

| The user gives | Asks for | Do |
|---|---|---|
| SVG | a brand identity | Skip step 0, start at step 1. |
| JPG, PNG, WebP or other image | a brand identity | Step 0, get the vector approved, then steps 1 to 6. |
| JPG, PNG, WebP or other image | only the vector ("vectorise", "clean up this logo") | Step 0, deliver the SVG, stop. Offer the brand identity in one line. |
| SVG that is messy (traced, fake knock-outs, stacked duplicates, embedded bitmap) | a brand identity | Step 0 in its SVG route first, then step 1. `inspect_logo.py` warns about `<text>`, `<image>` and `<use>`; for stacked duplicates, fake knock-outs and hidden shapes run `vectorize/scripts/inspect_svg.py` on the file. |
| PDF or AI | either | Ask for an SVG export or a PNG. |

If the request does not say, and an image (not an SVG) is attached, ask once: "Do you want just the vector, or the
full brand identity after it?" Treat "do the branding" as the full route.

### 0. Vectorise (only when the input is not a clean SVG)
Read `vectorize/WORKFLOW.md` and follow it; its helpers are in `vectorize/scripts/` and run from the `vectorize/`
folder (`<skill>/vectorize`). Rules for using it here:
- Work in the brand's folder (`<brand>-brand/work/vector/`), not the user's folders. Only the approved SVG moves on.
- Skip its download page and "short reply with a link" (its step 9). Save the result as `<brand>-brand/logo.svg`,
  show a render of it beside the original, and say plainly what you rebuilt, retyped or reinterpreted.
- **The user approves the vector before anything is built on it.** It becomes the logo of record, so a change
  after approval is a new proposal. Once approved, treat it as an original: never redraw it again (see the rules above).
- In vectorise-only mode, deliver as `vectorize/WORKFLOW.md` step 9 says (link or file) and end there.

## Workflow

### 1. Study the logo
Work in a new folder outside any code repository unless the user names one (e.g. `<brand>-brand/`).
JPG or PNG input: do step 0 first (rebuild it as SVG, user approves it). Then continue here with that SVG.
PDF/AI input: ask for an SVG export.

    python3 <skill>/scripts/inspect_logo.py logo.svg work/inspect
    python3 <skill>/scripts/split_path.py logo.svg      # if parts you need are fused in one path

Look at `logo.png`, `elements.png` (each part numbered) and the `at-*px.png` files. Then write down, using
`references/design-principles.md`: which elements form the symbol and which the name; knock-outs; the unit;
what breaks at small sizes; what shapes, angles and rhythm the system can grow from.
`<text>` elements or embedded bitmaps must be fixed before going on.

Also look for context the user already has (website, repo, existing fonts and colours). If the site's colours
differ from the logo file's, report it; do not silently pick one.

### 2. Interview, briefly
Ask only what you cannot find, in one round: what the business does and for whom; three words for its
character; colours or fonts that must stay; **language of the guide**; **which applications**: do not ask for a list. The universal set is the default (stationery, envelopes, documents, email, social, signage, vehicles, merchandise, sales kit, event kit, digital ads, brand architecture, plus the app icon and the website); never trim it by sector. From what the business does, work out its **sector core** (pages it obviously needs, such as a menu and uniforms for a restaurant) and a few **proposed extensions**, using `references/applications.md`; photos they own; web address and tagline; and, for the website, the services, opening hours and contact details (read them from their current site first).
Mockups are flat vector by default; photo-style mockups only if asked.

**Show the application plan before any building, in one message** (the user answers once): the universal set; the
sector core you added and why, one line each; and the proposed extensions, off by default, one line each. Say the
sector core is included unless they drop something, and that extensions need a yes. Record the result in
`applications`, `custom_pages` and `proposed_extensions` (the ones not taken, so the report can offer them later).
Reason from this client, not the sector label.

**Close the round with one optional, open question, before any work starts: "Any extra directives I should
follow?"** Give a few examples so it is easy to answer or skip: colours or styles to avoid, brands to resemble or
not resemble, a tone or mood reference, formats or print suppliers the files must suit, accessibility or legal
requirements, an existing guideline to respect, a deadline, extra pieces to design. An empty answer is fine; do
not ask twice. Write what they say into `directives` in `brand.json` (a list, in their own words), treat each as
binding, and in step 5 check the result against every one. In the report say which were followed and how. If a
directive would break a rule that protects the client (redrawing the logo, inventing facts), say so and offer
the closest honest alternative instead of silently dropping it.

### 2b. Strategy and voice, when they are wanted
Only when the user gave a purpose, or asks for strategy, positioning or tone of voice. Do not invent one
for a brand that has not given you anything to start from. From their purpose and the character words,
use `references/brand-strategy.md` (why, how, what; positioning; onliness; values; personality) and
`references/verbal-identity.md` (voice, tone range, we are / we are not, elevator, boilerplate). Put them in
the `strategy` and `voice` keys of `brand.json`: they become two pages and are shown as **proposals until the
user approves them** (then set `"approved": true`). No invented history, awards, customers or numbers.

### 2c. Audit and directions
Unless the client says the system is already decided, follow `references/creative-process.md`: a short audit of
what you actually saw (every claim about another brand carries its source), then two or three directions built
with `scripts/directions.py`. Recommend one, let the client choose, apply it, and carry on to step 3.

### 3. Define the system
Write `brand.json`, including the client's `directives` (full format in `references/config.md`), and design the graphic element as one or two
SVG files built from the logo's own geometry. State the system in a few lines and get a yes before
producing pages when the choices are big (new palette, new lockup, new type).
**The website is part of every identity, built in the same run as the guide and the logo files**, never as a later
extra: a one-page static site (plain HTML and CSS, no scripts) from the brand's colours, type and graphic element,
shown in the guide (`references/website.md`). Fill the `website` key from what the client already has (their
current site, which you read in step 1: services, hours, contact) and say where each line came from; ask for
anything missing, including any licensed photo, and never invent it. Only an explicit `"website": false` skips it.
For products with a screen, add `digital` (colour roles): the guide then gets a colour-contrast page measured
from the palette, and a design-tokens file is written (`references/digital-system.md`). For photography,
illustration, icons and motion rules see `references/imagery.md`.

**Choose the art direction** before producing: run `scripts/compare_styles.py brand.json`, look at
`checks/styles.png`, and offer the client the three with your recommendation (`references/design-principles.md`,
Art direction). Set `art_direction` in `brand.json`; `classic` is the default.

### 4. Produce
    python3 <skill>/scripts/logo_package.py brand.json
    python3 <skill>/scripts/build_site.py brand.json     # always, before the guide, which shows its screenshots
    python3 <skill>/scripts/build_templates.py brand.json  # editable files the client and printers work from
    python3 <skill>/scripts/build_guide.py brand.json
    python3 <skill>/scripts/render_check.py brand.json

**The sales kit needs the client's words.** `sales` builds a one-pager, a flyer, an eight-page brochure and a
filled-in deck (`sales-deck.pptx`). Ask what they sell, the problem it solves, how a job goes, what they can prove
and any customer quote they have permission to use, and put the answers under `"sales"` in brand.json
(`references/config.md`). Never fill a gap yourself: what is missing stays a marked placeholder, the build lists it,
and you tell the client. Open the deck and the brochure and read every page before sending them.

**Brand architecture: ask, never guess.** Ask whether there are sub-brands, divisions or product lines that need
their own signature, and partners that sign alongside. List only what the client names, under `"architecture"` in
brand.json (`references/config.md`), with the model: `monolithic` (master logo | name) or `endorsed` (own name,
"by" the master). `architecture` then builds the lockups; with nothing listed it gives a partner lockup to fill in.
Open every finished file in `logo/brands/`. Inventing a sub-brand, or a partner's logo, is never acceptable.

**Ads say one thing.** `ads` builds banner and social ad sizes from a headline, a button label and the logo.
Without `"ads"` in brand.json the headline is the tagline; over about 40 characters, ask for a `"short"` one for the
small banners. Open the PNGs at full size before handing them over: the small sizes are where text fails.

**Everything is vector and editable.** Every item the guide shows needs a file in `templates/` with live text and
vector shapes: if you add a `custom_pages` item, make its editable SVG too. Word and PowerPoint carry the logo as SVG
(PNG only as the fallback for older programs). Bitmaps are only for what cannot be vector: photos, the MP4 and GIF,
favicons, and the email signature (mail programs do not show SVG).

**The guide PDF shows the applications; it is not a file anyone can edit** (a browser prints it, so every
mockup is clipped and its text split into pieces). What the client edits and sends to print is `templates/`:
for every piece a layered SVG (Background, Graphic, Logo, Text; live text; plain vector paths) and a print PDF
(real size, 3 mm bleed, crop marks, fonts embedded, text still live), Word files for the letterhead and invoice,
a PowerPoint deck whose theme carries the brand colours and fonts, and an `.ase` swatch file. They need the font
files: when a font is only on Google Fonts, ask to download it (they are usually SIL OFL) and list the files in
`fonts.<role>.files`. Fonts with an open licence (SIL OFL, Apache, Ubuntu Font) are copied into `templates/fonts/`; the
README says where to get them, and `fonts.<role>.source` in `brand.json` gives the official link (for IBM Plex Mono:
https://github.com/IBM/plex, SIL OFL 1.1). Only download a font after asking the client. Each logo is one group
named `Logo` (`Logo-2` and so on when a piece has several), the graphic element `Graphic`. A logo that has a name
next to its symbol holds two sub-groups, `Logo-symbol` and `Logo-text`, so a designer can ungroup it into its parts. `"logo_use": "symbol"` puts the symbol alone wherever the name is not required (vehicle doors,
cards, merchandise), in the guide and the templates alike.

For applications the built-in set does not cover (menus, uniforms for a clinic, trade-show stand), write
your own page and add it through `custom_pages`.

### 5. Review like an art director
Fix every layout issue the checker reports, then **look at every contact sheet**. The templates are a
starting layout that has not met this logo before: very wide, very tall or very fine marks will need
changes. Run through `references/review.md`, including strategy and voice when those pages exist, and `checks/site-390.png`, `site-768.png`, `site-1440.png`, and `checks/templates-*.png` (the template PDFs as a
printer will see them). `build_templates.py` must report `template problems: none`. Edit `brand.json`, add custom pages, or copy
`build_guide.py` into the project and adapt it there, then rebuild. Do not edit the skill's copy to suit
one brand.

### 6. Hand over
Give the PDF and the folder, and say which files are for editing: `templates/print/*.svg` (layered, for the
designer), `templates/print/*.pdf` (for the printer), `templates/office/` (for the team), and that the fonts in
`templates/fonts/` must be installed first. The handover page carries version, date and owner (`version`, `updated`,
`owner`): ask who owns later changes. Report briefly: what was derived from the logo, what is your proposal and
needs approval, what is an estimate, and what was not tested (print proof, email clients, trademark search, and
opening the templates in the client's own programs).

## Requirements
Python 3 with Pillow, `rsvg-convert`, Chrome or Chromium; to render the real PDF pages for review, `swift` on macOS or
`pdftoppm` (`poppler-utils`) on Linux.
fontTools for the editable templates and for `typeset_wordmark`; python-docx and python-pptx for the Word and
PowerPoint templates (without them the rest is still built). Use a virtual environment.
Vectorising (step 0) also needs numpy for curve fitting and image restoring, plus fontTools and uharfbuzz for
re-setting lettering, and an SVG renderer (`rsvg-convert` is already required). Ask before installing any of them.
