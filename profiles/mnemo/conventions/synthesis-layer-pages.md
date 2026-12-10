# Convention: synthesis-layer page anatomy

The canonical body structure for `concept` and `hypothesis` pages. Frontmatter
fields and edges live in `frontmatter.md` / `graph-and-links.md`; this file
fixes the **prose sections** and maintenance rules so every skill that writes
these pages produces one crisp, durable shape. Full instance rationale lives in
private `docs/specs/`, not shipped in the template.

## `concept` — the living domain synthesis

A `concept` is a persistent, cross-cutting research thesis or lens that draws
evidence from multiple papers, meetings, projects, and grants. Target length:
**~60–150 lines** — a sharp living synthesis, never an unbounded log or a
900-line compendium.

```markdown
---
kind: concept
slug: data-constrained-generative-modeling
title: "Data-constrained generative modeling for antibody sequences"
importance: 0.75
status: active
thesis_updated: 2026-12-10
related_concepts: [concepts/diffusion-language-models]
links: [papers/ni-2025-diffusion-super-data-learners]
tags: [scaling, data-efficiency, generative-modeling]
---

# Data-constrained generative modeling for antibody sequences

## Thesis
The current best synthesis of the bet/lens (1–3 concise paragraphs). Evolves
as evidence accumulates; every substantive claim cites its vault source
(`[[papers/<slug>]]`, `[[interactions/<slug>]]`, or `[Source: your-human, ...]`).

## Frontier
The open, sharpening spurs — each with an inline maturity marker and citation
where grounded:
- Adapt discrete diffusion to AbLMs for >3× per-token efficiency — *sharpening* ([[papers/ni-2025-diffusion-super-data-learners]])
- MoE capacity conditioned on templated/non-templated split — *fuzzy*

## Open questions
The discriminating, mechanism-hungry questions that would settle or falsify
the thesis.

## Shifts
Bounded recent evidence log — dated entries not yet folded into `## Thesis`,
plus at most the ~5–8 most recent integrated entries.
```

`Thesis`, `Frontier`, `Open questions`, and `Shifts` are the core four
sections. A concept's crystallized children (`projects/` / `grants/` carrying
`rests_on:`) are derived backlinks, never a hand-written section. Because
`papers/*.md` are replaceable source artifacts (`links: []`), a concept carries
curated outward `links:` to the papers that ground its synthesis.

### Evolution, autonomy, and `## Shifts` compaction

Unattended `rem-cycle` runs (running on a trusted, operator-pinned frontier
model) are authorized to evolve `concepts/` directly under four guardrails:

1. **Cite every load-bearing claim.** Every synthesized claim in `## Thesis`,
   `## Frontier`, or `## Shifts` cites a real vault page (`[[papers/<slug>]]`,
   `[[interactions/<slug>]]`, etc.) or `[Source: your-human, ...]`. If a
   claim cannot be grounded, omit it or flag `[needs-citation]`.
2. **Preserve verbatim human quotes.** Any blockquote (`>`) or directly cited
   human phrasing (`[Source: your-human, ...]`) is preserved verbatim — never
   paraphrased away during a thesis refresh.
3. **Keep `thesis_updated` current and compact `## Shifts` after integration.**
   When new evidence genuinely shifts the picture, update `## Thesis` /
   `## Frontier` / `## Open questions`, bump `thesis_updated: YYYY-MM-DD`, and
   trim older integrated shift entries so `## Shifts` stays bounded (all
   unintegrated entries plus at most the ~5–8 most recent integrated entries).
   Preserve every cited paper link in prose and frontmatter `links:`; git
   retains the full historical shift trail.
4. **Organic concept creation bar.** Create a new `concepts/<slug>.md` only
   when a cross-cutting theme is grounded in **≥2–3 independent active
   sources** (e.g., multiple explicit papers, a meeting + papers, or an active
   project/grant + supporting papers) and is reusable across threads — never
   for a one-off paper summary or narrow single-target dump.

### `## Shifts` entry format

```markdown
### 2026-12-10 — DLM per-token efficiency
**Source:** [[papers/ni-2025-diffusion-super-data-learners]]
**Shown:** DLMs extract >3× value per *unique* token vs. AR on text
(perplexity + downstream NLP).
```

Entries are dated, deduplicated on `(concept, source)`, and concise (1–3
sentences stating what the source actually showed).

### Retired legacy concept frontmatter

Do **not** write or maintain `tier`, `tier_label`, `tier_basis`,
`tier_updated`, `mention_count`, `first_mention`, `last_mention`, or
`last_swept` on `concepts/*.md`. Live attention momentum belongs in
`docs/rem-cycle/pulse.yaml`, and `concepts/README.md` is a clean topical and
genealogy map.

## `hypothesis` — the proving-ground funnel

```markdown
---
kind: hypothesis
slug: discrete-diffusion-ablm-data-efficiency
title: "Discrete-diffusion AbLMs beat AR AbLMs on paired-data efficiency"
importance: 0.6
status: open
origin: seeded
promise: [Beat, Scale]
draws_on: [concepts/data-constrained-generative-modeling, concepts/diffusion-language-models]
supports: [papers/ni-2025-diffusion-super-data-learners]
refutes: []
tags: [AbLM, diffusion]
---

# Discrete-diffusion AbLMs beat AR AbLMs on paired-data efficiency

## Claim
The falsifiable statement (or candidate-crystallization statement for an
engineering seed).

## Why it clears the bar
The Beat / Unlock / Scale / Explain argument. Thin here = weak hypothesis.

## Discriminating test
What would distinguish this from its strongest rival — or prove it won't work.
For a not-ready seed: what we'd need to see to believe it.

## Evidence
Curated, cited notes mirroring the hypothesis's `supports:` and `refutes:`
frontmatter edges.

## Log
Dated working notes as it is pushed toward maturity or death.
```

Because `papers/*.md` are replaceable machine outputs (`links: []`), the
hypothesis evidence edges (`supports:` and `refutes:`) live **on the
`hypothesis` page itself**, pointing outward to supporting or refuting
`papers/<slug>` and `concepts/<slug>` pages so paper rebuilds never wipe
hypothesis evidence.

Unattended `rem-cycle` runs may **append verified evidence only** to existing
`status: open` hypotheses (`supports:`/`refutes:` + a dated cited entry under
`## Evidence` or `## Log`). Creating, promoting, or killing a hypothesis
remains a waking decision with your human (candidate hypotheses are surfaced in
`docs/rem-cycle/pulse.yaml`). On exit: `status: promoted` (the crystallized
project/grant carries `promoted_from:` back to this page) or `status: killed`
plus `killed_reason` in frontmatter (retained, never deleted).
