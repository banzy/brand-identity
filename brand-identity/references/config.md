# brand.json
Paths are relative to the file. Element numbers come from `inspect_logo.py`.

```jsonc
{
  "icons": {"style": "round", "weight": 2, "names": []},   // "square" for a sharp, angular mark; false for none
  "photography": {"rules": [{"title": "", "text": ""}], "shots": [""]},   // defaults by sector; false for no page
  "motion": {"style": "rise", "seconds": 3},   // rise | fade | grow (default follows style); false for none
  "illustration": {"style": "flat", "scenes": []},   // flat | line; off unless set (true for all scenes)
  "sector": "restaurant",   // restaurant | shop | trades | practice: adds that kit; see applications.md
  "menu": {"sections": [{"title": "", "items": [{"name": "", "desc": "", "price": ""}]}], "note": ""},   // the client's own; placeholders if absent
  "wayfinding": [""],   // the client's own sign words, at most five
  "audit": {}, "directions": [],   // the creative stage before production: see creative-process.md
  "directives": ["optional extra instructions from the client, in their own words; binding, checked in review"],
  "name": "Brand", "tagline": "", "web": "example.com", "language": "en", "version": "0.1",
  "source": "logo.svg", "out": "deliverables",

  "parts": {"symbol": [0,1], "wordmark": [2,3]},   // omit what the logo does not have
  "one_ink_source": "logo-solid.svg",  // optional artwork for black, white and mono files when fades or tones cannot print (needs approval)
  "reversed_keep": [],             // elements that keep their own colour on dark (e.g. a dark animal sitting on a light disc)
  "knockout": [],                  // light shapes sitting on dark ones: they stay the background colour in one-ink versions
  "favicon_parts": [0],            // optional simplified small-size cut (needs approval)
  "compose": {"horizontal": {"word_height": 0.42, "gap": 0.16},   // optional new arrangements (need approval);
              "stacked": {"word_height": 0.3, "gap": 0.14, "max_width": 1.4}},  // ratios of symbol height / width
  "typeset_wordmark": {"font": "Font.ttf", "weight": 600, "spans": [["Brand", "#111111"]],
                       "cap_ratio": 0.42, "gap_ratio": 0.16, "tracking": -0.02},   // ONLY if the file has no name

  "colours": {"primary": "#0", "dark": "#0", "accent": "#0", "tint": "#0", "icon_bg": "#0"},
  "reversed_map": {"#sourcecolour": "#colour-on-dark"},   // unmapped colours become white
  "icon_variant": "reversed",      // "colour" if icon_bg is light
  "palette": [{"name": "", "hex": "#", "role": "main", "pantone": "PANTONE 000 C"},
              {"name": "", "hex": "#", "role": "support"}],       // up to 4 main, 6 support

  "unit": 48.2,                    // u in SVG units
  "clear_space_units": 2,
  "min_size": {"primary": {"mm": 28, "px": 120}, "symbol": {"mm": 8, "px": 24}},
  "construction_layout": "primary",

  "fonts": {"heading": {"family": "Name", "google": true, "weights": "400;600;700", "licence": "SIL OFL", "source": "https://official-source-page"},
            "body": {"family": "Name", "files": {"400": "fonts/a.ttf", "700": "fonts/b.ttf"}}},
  "charset": "optional specimen for non-Latin or accented languages",

  "graphic": {"file": "graphic.svg", "file_on_dark": "graphic-dark.svg", "rule": "How to use it."},
  "art_direction": "classic",      // how the graphic element is composed: classic (default), bold, corner; see design-principles.md
  "photos": [],                    // licensed files only; the first two also back reversed-logo examples
  "logo_use": "lockup",            // or "symbol": the symbol alone wherever the name is not required (doors, cards, merch)
  "templates": true,               // false skips build_templates.py (editable SVG/PDF, Word, PowerPoint, swatches)
  "applications": ["architecture","stationery","envelopes","documents","email","social","signage","vehicles","merch","sales","events","ads"],   // the default and the full set: keep it whole unless the client drops something
  "proposed_extensions": [{"key": "loyalty-card", "reason": "one line why it fits this business"}],   // offered, not built; one the client accepts moves to custom_pages. Sector core pages go straight into applications / custom_pages
  "sales": {                        // the sales kit; every field optional, and never filled with invented facts
    "headline": "", "lead": "", "about": "", "cta": "",   // defaults: website, then tagline, voice and strategy texts
    "problem": "",                                        // what the customer struggles with, in their words
    "offer": [{"title": "", "text": ""}],                 // up to 6; default website.services
    "steps": [{"title": "", "text": ""}],                 // up to 4: how a job goes
    "reasons": [""],                                      // up to 4; default strategy.values
    "proof": [{"figure": "", "text": ""}],                // up to 3, only figures the client can prove
    "quotes": [{"text": "", "who": ""}]                   // a real customer's, with permission; the first is used
  },
  "architecture": {                 // sub-brands and partners: only ones the client names, never invented
    "model": "monolithic",          // master logo | name; or "endorsed": own name large, "by" the master under it
    "brands": [{"name": "Acme Roofing", "short": "Roofing", "logo": "roofing.svg"}],
                                    // or just "Acme Roofing"; short is what sits beside the master logo (default: the name
                                    // without the master's); a sub-brand with its own logo (SVG) is always endorsed
    "partners": [{"name": "Harbour Co-op", "logo": "coop.svg", "logo_reversed": "coop-white.svg"}]
                                    // their own SVG files, with their approval; without "logo" the lockup holds a box
  },
  "events": {"headline": "", "rollup_base": 250},   // optional: the banner's own headline; mm hidden in its base
  "ads": {                          // digital ads; every field optional
    "headline": "",                 // default: tagline, else the name
    "short": "",                    // for the small banners when the headline is long
    "line": "",                     // one more sentence on the large sizes; default voice.elevator
    "cta": ""                       // the button; default website.cta.label
  },
  "vehicles": ["car", "truck"],     // optional: bodies shown after the vans (car, truck); the vans and the livery page are always drawn
  "contact": {"phone": "", "email": "", "address": "", "legal": ""},   // optional: the client's real details replace the placeholders in mockups; never invent them
  "website": {                      // built by default (build_site.py, two guide pages); {} gives placeholders, false skips it; see website.md
    "headline": "", "lead": "", "eyebrow": "", "title": "", "description": "",   // defaults: tagline, voice.elevator or strategy.what, name + tagline
    "cta": {"label": "Call us", "href": "tel:+10000000000"}, "cta2": {"label": "", "href": ""},   // default: call, else email
    "services": [{"title": "", "text": ""}],        // 3 to 6, supplied by the client; placeholders if absent
    "values": [""], "about": "", "hours": "", "contact_text": "", "footer": "",   // values, about default to strategy.values, voice.boilerplate
    "photo": "hero.jpg",                             // optional licensed photo behind the hero
    "social": [{"label": "", "href": ""}],
    "services_title": "", "values_title": "", "about_title": "", "contact_title": "", "skip_label": "", "menu_label": ""   // page words, in the page language
  },
  "updated": "YYYY-MM-DD", "owner": "",   // shown with the version on the handover page

  // optional pages, each shown as a proposal until "approved": true (see references/brand-strategy.md, verbal-identity.md)
  "strategy": {"purpose": "", "how": "", "what": "", "audience": "", "positioning": "", "onliness": "",
               "values": ["", ""], "personality": "", "archetype": "", "approved": false},
  "voice": {"summary": "",
            "dimensions": {"formal_casual": 3, "serious_funny": 2, "respectful_irreverent": 2, "matter_of_fact_enthusiastic": 3},  // 1 to 5
            "we_are": ["", ""], "we_are_not": ["", ""],        // pairs, same order
            "examples": [{"label": "Error", "on": "", "off": ""}],   // up to 3
            "elevator": "", "boilerplate": "", "approved": false},
  "digital": {"roles": [{"role": "on-surface text", "hex": "#"}]},   // its presence adds the contrast page and <slug>.tokens.json
  "custom_pages": [{"key": "menu", "title": "Menu", "lead": "", "file": "menu.html"}],

  "strings": "strings.es.json",    // required for any non-English guide: translate every key of assets/strings.en.json
  "content": {
    "idea": [{"title": "", "text": "", "layout": "symbol"}],   // 1-3; or "image": "part.svg"
    "unit_note": "what u is", "construction_notes": ["", ""],
    "primary_note": "", "favicon_note": "", "palette_note": "",
    "variant_notes": ["when to use each variant, in the order shown: layouts, app icon, favicon"],
    "photo_rules": [{"title": "", "text": ""}], "vehicle_rules": [""],
    "open_points": [""],
    "leads": {"idea": "", "palette": ""}, "titles": {}
  }
}
```

Custom page files are HTML fragments placed on a 297×210 mm page below the title, using absolutely
positioned elements in mm (`<div class="abs" style="left:18mm;top:48mm">`). Logos are at
`logo/svg/<slug>-<layout>-<variant>.svg`; copied images go in the output's `assets/`.
No `box-shadow`.

`knockout` shapes are cut out of the one-ink versions with an SVG mask. SVG stays vector, but the PDF
export stores the mask as a bitmap. For production print or cutting files, subtract the shapes properly
in a vector editor and say so in the handover.
