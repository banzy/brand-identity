# Which applications, and standard sizes

Built-in values for `applications`: stationery, envelopes, documents, email, social, app, signage,
vehicles, merch, packaging, sales, ads, architecture, events.

**Three tiers.** The skill reasons from what the business does; it does not run a lookup.

1. **Universal core: the built-in set above, vehicles included.** A software studio still has a car, a van or a
   stand one day, and an omitted page is a gap the client notices later. Sector never removes a page from it.
   Remove an application only when the client says so.
2. **Sector core: pages this kind of business obviously needs, added by default and never asked about** ("do you
   want a menu?" to a restaurant is a wasted question). They go in `applications` / `custom_pages` and the client
   sees them, with the reason, in the plan (step 2). They are removed only if the client drops them.
3. **Proposed extensions: pages that fit but are not obvious.** Listed in `proposed_extensions` with a one-line
   reason each, off by default. The client opts in with one answer; do not ask about each.

Decide each item by reading this business, not the sector label: a restaurant with a food truck gets vehicles
stressed and a food-truck hatch as an extension; a clinic with a pharmacy gets labels. The table is where to
start. When the sector is not here, reason by who touches the brand and on what: what people wear, hold, read,
sign, eat from, drive, or see from the street.

| Business | Sector core (added by default) | Proposed extensions |
|---|---|---|
| Restaurant, cafe, hotel | menu, uniforms and aprons, table items (coaster, sugar packet, bill folder), key card (hotel) | takeaway bag and box, loyalty card, gift voucher, food-truck hatch, trade-show stand |
| Shop, bakery, food producer | packaging (bag, box, label), stickers, shelf and price tags, window vinyl | loyalty card, tissue paper and ribbon, market-stall banner, delivery van |
| Trades, construction, logistics | workwear and hi-vis, hard hat, equipment decals, site hoarding | quote and invoice pack, tool stickers, pull-up for site offices |
| Clinic, practice, professional services | uniforms or name badge, appointment card, report or letter template, waiting-room signage | prescription or form pad, patient leaflet, room door signs |
| Association, culture, events | poster, programme, tickets, lanyard and badge | roll-up, merch tote, membership card |
| Software, SaaS | slide template, help-centre or docs header, social cards, stickers | conference stand, swag (hoodie, notebook), changelog and release template |

**Sales kit** (`sales`, in every identity): one-pager (A4), flyer (A5, two sides), brochure (8 × A4, saddle
stitched, `print/brochure.pdf`) and `office/sales-deck.pptx` (10 slides of native, editable text and shapes, with a
note on each). Three guide pages show them. The words come from `"sales"` in brand.json, else from the website,
voice and strategy texts; see `config.md`. The layouts are in `scripts/sales.py`.

**Brand architecture** (`architecture`, in every identity). Sub-brand lockups (horizontal and stacked, or
endorsed) in colour, reversed, black and white as finished files with outlined lettering in `logo/brands/` (SVG, PDF,
PNG), editable versions with live text in `templates/brands/`, and partner lockups. The guide adds a map and the
lockups when there are sub-brands, and always a partner page with its rules. A name beside the logo shares the line
the logo's own lettering sits on. A partner's logo is never recoloured. Layouts are in `scripts/architecture.py`.

**Event kit** (`events`, in every identity), in `templates/print/`: roll-up banner 850 × 2000 mm (plus 250 mm that
goes into the base), backdrop 2250 × 2250 mm, table cover front 1800 × 750 mm, lanyard 900 × 20 mm, A6 event badge and
A4 certificate. One guide page shows them. The roll-up lists up to three offers only when the brand has given them;
names, dates and reasons stay placeholders. Suppliers differ: take their template's size and hidden zone before
printing. Layouts are in `scripts/events.py`.

**Digital ads** (`ads`, in every identity), in `templates/ads/`: banners 300×250, 336×280, 728×90, 970×90, 970×250,
160×600, 300×600, 320×50 and 320×100, each PNG kept under 150 KB, and social ads 1080×1080, 1080×1350, 1080×1920
(words clear of the top 14% and bottom 35%, which the app covers) and 1200×628. Two guide pages show them. Ad
networks change their sizes and limits: check the current ones before a campaign. The layouts are in
`scripts/ads.py`.

**Social post kit** (part of `social`): seven editable 4:5 posts (announcement, quote, event, photo, three carousel
slides) and a guide page that shows them. Replace the placeholder words only with the client's real ones; never
write a customer quote for them.

**Built-in kit: restaurant** (cafés and bars too). Set `"sector": "restaurant"`: it adds `menu`, `table` and
`uniforms` to the default applications (with your own `applications` list, name them there), with editable menu,
menu cover, coaster, napkin band, table number, reserved card and apron prints. Ask for the current menu; never
invent dishes, prices or allergens.

**Also built in:** `"sector": "shop"` (shops, bakeries, food producers: price tag, shelf label, sticker, window
vinyl, plus packaging), `"trades"` (construction, logistics: hoarding, hi-vis print, hard-hat and tool decals) and
`"practice"` (clinics, professional services: report cover, appointment card, name badge, door sign). The pieces
are described once in `scripts/kits.py`. Prices, hours and legal labelling come from the client and local law.

Other sector pages have no built-in template unless the guide script has an `a_<name>` function for them. Until one
exists, write the page as a `custom_pages` entry from the brand's own colours, type and graphic element, and check
it like any other page. Do not stretch a template made for another application to fit.

## Sizes
Business card 85×55 mm (EU), 89×51 mm (US), bleed 3 mm · Letterhead A4 210×297 or Letter 216×279 ·
DL 220×110 · C5 229×162 · A4 folder about 220×310 · Slides 16:9 · Email width 600 px ·
Social square 1080×1080, story 1080×1920 · App icon master 1024 px, no transparency for stores ·
Favicon 16/32/48 · Signage capitals about 25 mm per 8 m of reading distance ·
Roll-up 850×2000 mm · Poster A2/A1/A0.

Vehicles are three pages: the van side and rear, light and dark (`vehicles`); how the livery is built, with
keep-clear zones and numbered call-outs (`livery`); and a car, a lorry and the small items that go with them
(`fleet`: magnetic door sign, rear window film, vehicle pass, fleet number). The drawings are in
`scripts/vehicles.py`: flat generic outlines with named zones, so one drawing serves every brand. Rules the
pages teach: one panel for the logo, off seams, handles and arches; graphic element low and never behind the
logo; web address in the heading face, letters about 3 mm tall per metre of reading distance (62 mm at 20 m).
Do not hand-draw a different vehicle per brand; change the brand's `vehicle_rules` and colours instead.

Sector rules to mention where relevant: invoices and food labels have legal fields that vary by country;
signs and vehicle liveries may need permits; production needs the supplier's template.

T-shirt and workwear: show the logo at the size it is really printed. A left-chest print on an adult shirt is
small: about 9 cm wide for a wide mark and 8 cm tall for a compact one, the scale of the Nike or Adidas chest
logo (7 to 10 cm). Never fill the chest. The merch page draws the shirt at 1 mm = 12 mm of cotton, so the print
looks small on purpose, and adds a 5x close-up of that patch of cloth so the artwork can still be judged. Larger
prints (a back or a full front) are a separate, deliberate choice: add them as a custom page, with their size.
