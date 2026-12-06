# Which applications, and standard sizes

Built-in values for `applications`: stationery, envelopes, documents, email, social, app, signage,
vehicles, merch, packaging.

**Default: all of them, vehicles included.** A software studio still has a car, a van or a stand one day, and an
omitted page is a gap the client notices later. The table only says where to put the emphasis and what to mention
in the report; it never removes a page. Remove an application only when the client says so.

| Business | Matters most | Mention as lower priority |
|---|---|---|
| Software, SaaS | documents, email, social, app, merch | vehicles, packaging |
| Shop, bakery, food | packaging, signage, social, merch, stationery | app |
| Restaurant, hotel | signage, merch, social, custom: menu, key card | vehicles |
| Trades, construction, logistics | vehicles, signage, merch (workwear), documents | app, packaging |
| Professional practice, clinic | stationery, envelopes, documents, email, signage | packaging, vehicles |
| Association, culture | social, stationery, signage, merch, custom: poster | app |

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
