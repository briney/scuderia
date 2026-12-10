# Convention: the graph layer — links and backlinks

The brain is a graph. Edges are expressed in two markdown-native ways, and
backlinks are **derived, never stored**. Authoritative source: `DESIGN.md` §2.4.

## Two edge forms

**1. Wikilinks in body prose** — the Obsidian-native form:

```markdown
This rests on [[methods/preferential-masking]] and contradicts the
drift model in [[concepts/repertoire-drift]].
```

Wikilinks keep the graph navigable directly in the Obsidian vault. Use them
freely wherever one page mentions another in running prose.

**2. Typed links in frontmatter** — structured, queryable edges:

```yaml
links: [methods/preferential-masking, concepts/repertoire-drift]
cites: [papers/foundational-result-2019]
supports: [papers/foundational-result-2019]
refutes: [papers/counterexample-2025]
```

`links:` is the general typed-edge list on the spine. Edge-typed lists carry
the graphs that matter: `cites:` carries citations; `supports:` / `refutes:`
carry the hypothesis evidence graph; `authors:` on a paper and `author_on:` on
a person carry the authorship graph. Use a typed edge when the *relationship*
needs to be queryable — not just the fact that two pages are related.

## Durable layer owns edges to replaceable `papers/`

`papers/*.md` pages are **replaceable machine-generated source artifacts**
owned by the paper ingester (`links: []`, `tags: []`, `authors: []` by default).
Rebuilding or refreshing a paper overwrites the file. Therefore:

- **Do not rely on writing synthesis edges into `papers/*.md`.**
- **Durable synthesis and work pages hold the outward links to `papers/`.**
  `concepts/`, `hypotheses/`, `projects/`, `grants/`, `methods/`, `notes/`,
  and `interactions/` point outward to `papers/<slug>` via frontmatter lists
  (`links:`, `supports:`, `refutes:`, `cites:`) and body `[[papers/<slug>]]`
  wikilinks.
- When scanning inbound context for a paper, backlinks are derived from those
  durable pages pointing at it — never hand-written onto the paper.

## Authorship is a verified typed relationship

A paper's complete ordered `author_names` comes from the source. Its `authors`
contains independently verified `people/<slug>` associations for curated person
pages (commonly empty on freshly ingested papers). A curated person page's
`author_on` represents the reverse relationship. No person creation is required
to publish a scientific paper page. Existing valid relationships elsewhere
remain intact when an old summary is replaced.

For authors without a `people/` page, no `author_on:` edge or YAML ledger entry
is maintained — `author_names` remains searchable across the corpus, and
`skills/enrich/scripts/author_candidates.py` derives recurring unpaged authors
on demand when deciding who earns a curated `people/` page (`author-ledger.md`).

## The synthesis-layer edges

The concept → hypothesis → project/grant pipeline is wired with forward-only
typed edges, while keeping all paper links on the durable side:

```yaml
# on a concept page — sibling relationships + curated grounding papers
related_concepts: [concepts/diffusion-language-models]
links: [papers/ni-2025-diffusion-super-data-learners]

# on a hypothesis page — parent concepts + durable outward evidence links
draws_on: [concepts/data-constrained-generative-modeling, concepts/diffusion-language-models]
supports: [papers/ni-2025-diffusion-super-data-learners]
refutes: [papers/counterexample-2025]

# on a project/grant page — concepts it rests on, and hypothesis it came from
rests_on: [concepts/data-constrained-generative-modeling]
promoted_from: [hypotheses/discrete-diffusion-ablm-data-efficiency]
```

Storing `supports:` and `refutes:` directly on `hypotheses/*.md` (pointing
outward to supporting/refuting `papers/<slug>` or `concepts/<slug>`) ensures
paper refreshes never wipe hypothesis evidence. A concept's crystallized
children (`rests_on:`) and a hypothesis's promotions (`promoted_from:`) remain
derived backlinks — never hand-written.

## Backlinks are derived

A page's inbound edges are **computed by scanning the corpus**, never written by
hand. Link and timeline extraction over the brain is a mechanical pass — a body
capability provided by the harness, or surfaced live by Obsidian's own backlinks
pane. Do not maintain a backlinks section in markdown.

## Targets

Link targets are `kind/slug` references (e.g. `methods/preferential-masking`) —
the same identity used everywhere. A link to a page that does not exist yet is
acceptable: it marks an edge worth filling, not an error.

Deferred paper-side author/link corrections use the manuscript runtime's guarded
`stage` amendment and `publish` operations so the page remains equal to its
archived revision. Reuse the retained draft and sources; no new manuscript
synthesis or factual checker call is needed for graph metadata alone.
