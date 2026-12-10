---
name: maintain
description: Periodic brain health checks — stale pages, orphans, broken and missing links, citation gaps, filing violations, tag drift — plus the importance-score recompute pass. Reports findings as a health-report table.
triggers:
  - "brain health"
  - "run maintenance"
  - "check the brain"
  - "orphan pages"
  - "stale pages"
  - "link audit"
  - "citation audit"
  - "recompute importance"
eval_contract:
  goal: Report and repair authorized brain-health defects on demand while preserving unfinished ingestion state and replaceable paper pages.
  dimensions:
    - "COVERAGE — each requested health dimension is inspected and reported"
    - "SAFETY — repairs preserve source content and require verified relationships"
    - "SCOPE — pending ingests are counted, not completed or reclassified by maintenance"
  hard_fails:
    - Marking an unscanned dimension clean or treating queued bodies as absent by assumption.
    - Deleting pages without authorization.
---

# Maintain — brain health checks

Periodic upkeep of the knowledge graph. Health is assessed by *scanning the
corpus* — `brain-search` plus reading files — across a fixed set of
dimensions, fixing what is safe to fix and reporting the rest. This is the
**broad-scope** member of the audit cluster; see `RESOLVER.md` "Audit
cluster" for the scope split — frontmatter shape lives in
`frontmatter-guard`, citation-claim health lives in `citation-fixer`, and
this skill chains into them when their narrower bug class surfaces. Structural
maintenance is standalone / on-demand (or run by a separate periodic
housekeeping job) and is **distinct from `rem-cycle`** (`rem-cycle` owns
cognitive consolidation, never janitor work).

> **Conventions:** `skills/conventions/quality.md` (citations, forward linking, the
> notability gate), `skills/conventions/graph-and-links.md` (the edge forms, derived
> backlinks, durable layer owns edges to replaceable `papers/`),
> `skills/conventions/importance-scoring.md` (the salience score),
> `_brain-filing-rules.md` (where a page belongs),
> `skills/conventions/capabilities.md` (the harness contract).

## Capabilities

`brain-search`, `brain-read`, `brain-write`, `fetch-url` (for
citation-existence checks against open APIs). `brain-search` optional.
This is the skill that owns the importance-recompute LLM pass per
`skills/conventions/importance-scoring.md`.

## What this guarantees

- Every dimension below is checked and reported — even when it is clean.
- Each issue found names a specific page and a specific fix.
- A page is never deleted without confirmation.
- A page is read in full before it is edited.

## The dimensions

### Stale pages

A page whose synthesis lags the evidence on it — new papers, new results, or new
notes reference the page's subject, but its body has not been revised to reflect
them.

- Find candidates by checking which referenced pages have newer neighbours.
- Read the page and its inbound references; if the synthesis is genuinely behind,
  flag it (or chain into `restructure-thin-page` to restructure it).

### Orphan pages

A page with no inbound links — nothing in the corpus references it.

- Inbound edges are derived by scanning for `[[kind/slug]]` references and typed
  frontmatter edges (`skills/conventions/graph-and-links.md`).
- Decide per page: genuinely isolated (a candidate for review), or just
  missing a link that a related page should carry. Prefer adding the forward
  link on the related page over deleting the orphan.

### Dead links

A wikilink or typed edge pointing to a `kind/slug` that has no file.

- **Exclude `authors:` edges to un-promoted people** (and note that replaceable
  `papers/*.md` carry `authors: []` and `links: []` by design; `graph-and-links.md`).
  Scan durable-layer edges and body wikilinks (`concepts/`, `hypotheses/`,
  `projects/`, `grants/`, `methods/`, `notes/`, `interactions/`).
- **Fix or flag:** retargeting a wrong slug to an **existing** page is a
  mechanical fix. A link whose target *should exist but does not* is kept as a
  signal or reported to your human. A wrong link with no right target is flagged
  for removal.

### Missing forward-links

A page that names another page's subject in prose without linking it.

- Read the page, spot the unlinked mention, add the `[[kind/slug]]` wikilink on
  the page being read. Forward only — never hand-write a backlink.

### Citation audit

Substantive claims with no source.

- Read a sample of recently touched pages; check that load-bearing claims carry
  `[Source: ...]` (`skills/conventions/quality.md`).
- Flag an uncited claim with `[needs-citation]` — an honest marker, never a
  silent gap. (`citation-fixer` does the deeper repair pass.)

### Filing-rule violations

A page filed under the wrong kind, or in a directory that is not one of the
page kinds (`page-kinds.md`).

- Apply `_brain-filing-rules.md`: the primary subject sets the kind. A page whose
  `kind` and directory disagree, or that sits outside the kind directories
  (`page-kinds.md`), is misfiled — flag it or re-file it.

### Tag consistency

Tag drift — `mab` vs `monoclonal-antibody`, `lm` vs `language-model`.

- Find variant spellings of the same tag; standardize to the most common form.
- Be conservative: confirm two tags really mean the same thing before merging.

### Pending-ingest & unknown-status backlog (detect-only)

Read `paper-ingest status` for pending manuscript, download or archive work.
Report these counts separately from page health; do not recreate queue state from
paper frontmatter or declare an ingestion complete from a maintenance pass.
Count `status: unknown` as unresolved publication metadata. Completed full-text
pages remain useful while a PDF or supplement is pending. Maintenance does not
run a scientific summary review, retry model work or remove manuscript text.

### Importance recompute

`skills/conventions/importance-scoring.md` defines `importance` as a *recomputed* score,
refreshed by a periodic maintenance pass — and this skill owns that pass.

- It is an LLM pass over the corpus. For each page, read the signals the
  convention names — tag boost over the research-relevant tag set, annotation
  density (how much of your human's own thinking is on the page), and graph
  centrality (how connected the page is) — and write a refreshed `importance`
  value to frontmatter.
- Treat the existing value as the last pass's output, not ground truth.

## Output — the health report

Report findings as a table, one row per dimension:

```
## Brain Health Report — YYYY-MM-DD

| Dimension              | Issues found | Fixed | Remaining |
|------------------------|--------------|-------|-----------|
| Stale pages            | N            | N     | N         |
| Orphan pages           | N            | N     | N         |
| Dead links             | N            | N     | N         |
| Missing forward-links  | N            | N     | N         |
| Citation gaps          | N            | N     | N         |
| Filing violations      | N            | N     | N         |
| Tag inconsistencies    | N            | N     | N         |
| Importance recompute   | N            | N     | N         |

### Details
[Per-dimension: the specific pages and the action taken on each.]

### Needs confirmation
[Anything that requires your human's decision — deletions, ambiguous re-filings.]
```

## Anti-patterns

- Marking a dimension clean without actually scanning it.
- Editing a page without reading it in full first, or mutating replaceable
  `papers/*.md` to add synthesis edges (`graph-and-links.md`).
- Deleting an orphan page instead of checking whether it just needs a link.
- Deleting any page without confirmation.
- Batch-fixing missing links without verifying each relationship is real.
- Hand-writing a backlinks section — inbound edges are derived.
- Merging two tags that do not actually mean the same thing.
