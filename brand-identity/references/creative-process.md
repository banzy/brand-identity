# Audit and creative directions

A studio does not show one answer. After the interview and before production, look at where the brand stands, then
put two or three directions in front of the client. Skip this stage only when the client says the system is
already decided.

## Audit (short, and only what you saw)
- **Today** (`audit.as_is`): what the brand already uses (site, signs, documents, social), what works and what
  does not. Look at the client's own material.
- **Around it** (`audit.alternatives`): three to five real alternatives the audience could choose. For each, what
  you actually observed (colours, type, tone, imagery) and the `source` where you saw it. Ask the client who
  they are, or search the web. No source, no entry.
- **The opening** (`audit.opportunity`): one sentence on what none of them does that this brand can.

Do not copy a rival's look, and do not claim market research you did not do.

## Directions
Two or three, each a different answer to the same brief, not three colourways. Each has:

| Key | What to write |
|---|---|
| `name` | two or three words that name the idea ("Written at the dock") |
| `idea` | one sentence the client can repeat |
| `why` | why it fits this logo, audience and opening |
| `risk` | what it costs or could get wrong. Be honest: it helps them choose |

and changes only what surrounds the logo: `colours` (supporting ones; logo colours stay exact), `palette`,
`fonts`, `graphic`, `art_direction`, `photos`, `tagline`. The logo is the same in all of them.

Make them differ in at least two of type, graphic element, colour balance and art direction. Fonts need their
files (ask before downloading). The logo keeps its own colours, so if a direction changes `dark`, check the new
ground beside the logo, the icons and the profile picture. Recommend one, say why, and let the client choose or mix.

## Build
    python3 <skill>/scripts/directions.py brand.json              # work/directions.pdf, one page per direction
    python3 <skill>/scripts/directions.py brand.json --apply B    # after the client chooses

Look at `checks/directions-*.png` before showing them.

```jsonc
"audit": {"as_is": [""], "alternatives": [{"name": "", "observed": "", "source": ""}], "opportunity": ""},
"directions": [
  {"name": "", "idea": "", "why": "", "risk": "", "art_direction": "bold",
   "colours": {"tint": "#"}, "graphic": {"file": "graphic-a.svg", "rule": ""}},
  {"name": "", "idea": "", "why": "", "fonts": {"heading": {"family": "", "files": {"700": "fonts/x.ttf"}}}}
]
```
