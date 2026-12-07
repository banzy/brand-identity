# Design reconstruction: the shared pass after input preparation

Apply this to raster-derived drafts and supplied SVGs. Input format changes how evidence
is obtained, not the quality of the final design. A trace is an observation of the source,
including its noise and damage; it is not a specification that every traced region must
survive. An existing SVG may be a clean original, an auto-trace, or a mixture.

## Decide intent before changing points

View the whole composition and enlarged crops of important parts. Identify the objects,
words and intended construction. For each problematic region, note briefly in scratch:
the observed defect, the intended form, the evidence supporting it, the proposed treatment
and what must remain unchanged. Prioritize recognition and editability: typography,
silhouettes, repeated geometry, then secondary detail.

Use the following treatments per region, not once for the whole document:

| Evidence | Treatment |
| --- | --- |
| Sound native geometry, intentional optical correction | Preserve it |
| Many nodes describe one straight edge, circle, arc or regular polygon | Measure and reconstruct the supported primitive |
| Ragged glyph, broken stem, blocked counter or disconnected letter fragments | Reconstruct the complete letterform |
| Small conventional caption or secondary text with poor tracing | Reset the word in a suitable installed font |
| Distinctive wordmark, custom display glyph or lettering central to identity | Repair its outlines; substitute only if a matching font is established or the user requests redesign |
| Isolated tonal patch contradicts a coherent fill or makes one glyph look damaged | Remove/merge the spurious region and recover the intended silhouette or fill |
| Repeated, coherent shading, intentional distress or material texture | Keep as separate editable detail where practical |
| Thousands of fragments with no useful organization | Group by meaningful objects without changing compositing |

Judge uncertainty using neighboring objects, repeated letters, symmetry, contrast and
the source's visual language. A random patch inside one letter is not automatically an
intentional design feature. Conversely, not every uneven contour or internal shade is
noise. If an identity-defining feature remains ambiguous, retain it or ask one focused
question; do not interrupt for routine choices such as rebuilding an obvious straight stem.
User instructions to preserve exact color, type or distress override the defaults.

## Divide the work between reasoning and geometry tools

The model identifies objects, reads wording, selects the treatment, chooses a font or
construction, and judges the rendered result. Scripts inventory and measure geometry,
fit candidate curves, construct exact paths, perform unions, extract font outlines,
apply transforms and render comparisons. A numeric fit cannot decide whether a shadow
belongs to a letter; the model must inspect that decision.

For SVG input, use the existing XML and `inspect_svg.py` records to locate candidate
elements and transforms. Its `path[index]` names are report indices, not SVG IDs; map
them to the same traversal or assign IDs before editing. Use regional measurements and
bounded summaries for large documents instead of printing full paths or running global
pairwise comparisons repeatedly. Color and bounding boxes narrow a selection but do not
prove membership. Inspect the isolated selection before replacing it.

For raster input, `extract_contours.py` / `fit_curves.py` provide a draft and measurements.
For construction use `construct.py` or explicit SVG primitives. Python scripts may
generate bulk changes from a measured specification, but the agent must verify their
result. Do not mistake a successful script exit for a successful design repair.

## Reconstruct geometry rather than merely deleting nodes

Measure boundaries over a useful span. Replace a wobbly straight edge with one line,
a circle with `<circle>` or circular arcs, and a triangle with three corners. A circular
Bezier representation commonly uses four segments, but it is an approximation; prefer
native exact geometry when the format allows it. Four anchors are not a universal rule
for organic loops or letter O, whose bowls may have optical corrections.

Infer shared centers, radii, widths, tangencies and repeated angles from several features.
Keep purposeful asymmetry. Apply constraints to the complete object; simplifying every
color patch independently leaves a fragmented letter fragmented. For organic shapes,
use few deliberate curves anchored at corners, extrema and changes in curvature. Node
count is diagnostic, not an acceptance threshold.

When a color fragment creates a bite, spur or false join, reconstruct the intended outer
contour and negative space together. Remove the replaced fragment; do not hide it with
an unrelated overlay. If several objects share a boundary, update it consistently or use
a deliberate overlap. A valid Boolean union must retain real counters and holes.

## Typography: repair or reset

Read the exact wording, case, accents and punctuation from the source. Never guess an
unreadable word silently. Select treatment by its role in the design, not by a fixed
pixel-size threshold:

- **Small conventional text:** reset it. Choose a font matching the category, weight,
  proportions, contrast and overall tone. Compare a few plausible installed candidates
  if necessary, at the actual output size. Exact identification is unnecessary unless
  the user requires it or the lettering is part of the identity. This is an intentional
  substitution; record the actual chosen font and disclose it briefly when delivering.
- **Large or distinctive lettering:** reconstruct outlines from its intended letterform.
  Preserve slant, terminals, stroke contrast, baseline and characteristic proportions.
  Large conventional text may also be reset if a suitable match is clear.
- **Already sound live type:** use the known font or its exact native outlines. Replacing
  a font only because it is unavailable is not a faithful conversion; resolve the
  dependency or disclose the proposed substitution.

Measure cap height, baseline, word width, slant and spacing. Prefer size and tracking
adjustments to horizontal distortion. Fit each line as a word; do not match every noisy
character's old bounding box independently. For custom letters, compare stems, counters,
joins and terminals with neighboring letters. Shared construction does not require
identical optical adjustments.

Use `text_outline.py` for reset type. It extracts the font's actual outlines and uses
HarfBuzz shaping for kerning, ligatures and mark placement. It writes a named group with
separate paths per shaped glyph (a ligature can represent several characters), uses
nonzero fill, and records source text and glyph clusters. A supported font need not be
installed system-wide if its file is available. Import the whole group with transforms,
give its IDs a unique prefix, and remove the replaced text fragments. Do not put the new
word over the old traced word and call it repaired.

```sh
python scripts/text_outline.py --list-fonts
python scripts/text_outline.py "Example caption" --font /path/to/font.ttf \
    --height 12 --center 100 80 --tracking 0.02 --fill '#233242' --out caption.svg
```

Requires `fonttools` and `uharfbuzz`. Use a font file and `--font-index` for collection
faces. The helper handles one horizontal directional run at a time; mixed-direction
paragraphs need a proper layout engine. Color fonts are unsupported. Check the actual
font and visible glyphs; missing-glyph boxes are a failure, not a fallback. Arc placement
is optional and must be inspected for spacing and collisions.

## Prove the improvement

Keep a small internal before/after record for the changed regions:

- **Visual:** whole composition, enlarged repair crops, intended display size; optional
  light/dark backgrounds for transparency. Distinguish intended corrections from drift.
- **Geometry:** complete glyphs, intact counters, deliberate joins, exact supported
  primitives, fewer redundant nodes. Inspect outlines, not only filled appearance.
- **Editing:** meaningful named groups, independently selectable words/objects,
  consistent transforms and working local references; no leftover replaced fragments.
- **Scope:** unrelated areas retain their appearance. Compare them separately from the
  repair regions so a justified correction does not conceal accidental damage elsewhere.

Pixel similarity protects untouched regions. It is not the objective inside a repair:
fixing a broken letter or replacing a caption should change those pixels. State the
intended change before inspecting the difference, so any deviation cannot be excused
after the fact. A script report alone cannot establish designer-level quality.

Rework a repair that fails these checks. When meaningful work remains, continue or
explain the concrete blocker; do not deliver a superficial edit as a finished cleanup.
