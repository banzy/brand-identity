# One-page static website

A first page that proves the identity works on a screen. Plain HTML and CSS, no scripts, no build step, no
framework: the client can open `index.html`, host the folder anywhere and change the words in a text editor.
`scripts/build_site.py` writes it from `brand.json` in every run (an explicit `"website": false` skips it); this file says what to decide before running it and
what to check afterwards. It is a **proposal**: the guide shows it, and the client approves it before anyone
builds more pages.

## What the page holds
Only the first page, in this order (a section with nothing true to say is left out, not filled):
1. **Header**: logo, a few anchor links, one button. A badge or stacked logo is too tall for a slim header, so
   the header carries the symbol (at or above its minimum size) and the hero shows the full logo.
2. **Hero**: the headline, one or two sentences, one primary action. A licensed photo if the client has one
   (darkened so text keeps 4.5:1), otherwise the brand's graphic element on the dark colour. Never a stock
   photo or an invented one.
3. **What we do**: three to six short blocks. The client supplies the names; do not invent services.
4. **How we work**: the strategy values, when `strategy` exists.
5. **About**: the boilerplate, when `voice` exists.
6. **Contact**: phone, email, address, hours, whatever the client gave. A static page has no back end, so no
   form: use `tel:` and `mailto:` links and say so if the client expects a form.
7. **Footer**: logo, the same anchors, copyright line.

## Copy
Take it from the brand pages (tagline, elevator, boilerplate, values, contact) or from the client's current
site. Where nothing exists the page shows plain placeholders and `build_site.py` lists them. The headline is the
tagline if it is approved, otherwise say so. Write in the voice page's voice. Lead with the point; buttons are
verbs (Call us, Request a price), never "Click here". Set the page language (`language`), and write link text
that makes sense out of context.

## Design rules
- Colour and type come from the palette and fonts of `brand.json`; roles from `digital` where it exists.
  The dark colour is the hero, the tint alternates sections, the primary colour holds the buttons and the
  contact band. No new colours for the web.
- One idea per section, generous space, one column on a phone. Headings in the heading face, text in the body
  face at 17 px or more, line length under 70 characters.
- The graphic element appears once above the fold and follows its own rule (never behind the logo).
- No carousels, popups, autoplay, parallax or cookie-heavy widgets. Motion, if any, respects
  `prefers-reduced-motion`.

## Accessibility (WCAG 2.2 AA)
Text and button pairs reach 4.5:1 (`build_site.py` measures them and reports failures); visible focus rings; a
skip link; one `h1`, then `h2`, `h3` in order; landmarks (`header`, `nav`, `main`, `footer`); alt text on
the logo and `alt=""` on decoration; touch targets at least 24 px; no layout break at 200% zoom or 320 px width.
The script also checks horizontal overflow at 390, 768 and 1440 px.

## Performance, privacy and search
- One HTML file, one CSS file, SVG logos inline-sized with `width` and `height` (no layout shift), no JavaScript.
- Google Fonts is a third-party request that sends visitors' addresses to Google: fine for a proposal, but
  host the fonts on the same server before launch (`fonts.<role>.files` in `brand.json`) and say so in the
  handover. Any other third party (analytics, maps, chat, forms) must be named in the client's privacy notice.
- `title`, `description`, canonical, Open Graph and Twitter tags are written; `assets/og.png` is built from the
  logo, headline and graphic. Favicons come from `logo/icons`. A privacy and cookie notice, imprint and terms
  are the client's to supply and may be legally required.

## Handover
Say what is placeholder, that the page needs a real host and domain, that forms and any further pages are
outside this proposal, and that screenshots are of Chrome only (test other browsers before launch).

## Sources
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- web.dev, Core Web Vitals: https://web.dev/vitals/
- Open Graph protocol: https://ogp.me/
