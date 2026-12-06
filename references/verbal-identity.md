# Verbal identity

The skill already collects a tagline and three character words, and marks
invented lines as proposals. This file turns strategy into a **voice**, a
**tone range**, and a **messaging hierarchy**. Visual tone in the guide must
match these words. All visible copy in the PDF stays in the guide's language.

## Voice is stable; tone moves
Mailchimp's distinction: you have the same **voice** all the time; **tone**
changes with the reader's situation (a launch is not an outage). Write the
voice once. Then say how tone tightens or softens for: first visit, sale,
help, error, legal.

Mailchimp's practical tests, useful for any brand: be plainspoken; be genuine;
translate jargon; use humour only when it is natural. Clarity beats
entertainment. Prefer active voice, short words, and specific examples.

## Four dimensions
Place the default voice on Nielsen Norman Group's four spectra, and note
where a page type may shift one step — not to the extreme:

- Formal ↔ casual
- Serious ↔ funny
- Respectful ↔ irreverent
- Matter-of-fact ↔ enthusiastic

NN/g's finding: users notice these shifts, and a joke on a frequent error can
irritate. Formal institutions should not suddenly turn irreverent in an
error state. Pick a handful of target words ("calm, precise") and a few
anti-words ("not cute, not corporate-bland").

## We are / we are not
Borrow GitLab's pattern: for each personality trait, a short table of
what you are and what you are not (for example visionary but not arrogant;
clear but not pushy). Two or three traits are enough. Every example in the
guide should pass this table.

## Messaging hierarchy
Write these as proposals, shortest first. Each line must be usable without
the others:

1. **Purpose** (the why, already in `strategy`).
2. **Positioning paragraph** (Moore template).
3. **Tagline** — one line that can sit with the logo. Already a field in
   `brand.json`; still a proposal until approved. If nothing true and short
   exists, leave it empty rather than inventing a slogan.
4. **Elevator pitch** — two or three spoken sentences: who it is for, what
   it is, why it is the only one that does this.
5. **Boilerplate** — a 25–50 word third-person paragraph for About pages,
   press and the guide's cover or handover. No invented scale, awards or
   dates.
6. **Product or offer names** — only real names the user supplied.

Lead with the point. Do not say "click here". Buttons are actions.

## In the guide
Voice can live in `content.idea`, in `content.leads`, or on a **Voice and tone** page (the `voice` key in `config.md` builds one). Show one message rewritten in
on-brand and off-brand versions (Mailchimp and NN/g both work this way),
including an error line. Photography captions and mockup UI copy must use
this voice, or stay clearly placeholder.

## Sources
- Mailchimp voice and tone: https://styleguide.mailchimp.com/voice-and-tone/
- Mailchimp TL;DR: https://styleguide.mailchimp.com/tldr/
- NN/g, four dimensions (Kate Moran, reviewed 16 Aug 2023): https://www.nngroup.com/articles/tone-of-voice-dimensions/
- GitLab brand voice: https://design.gitlab.com/brand-messaging/brand-voice
