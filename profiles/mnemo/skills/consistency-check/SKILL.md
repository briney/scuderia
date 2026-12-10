---
name: consistency-check
description: >
  Find contradictions and expired facts — incompatible claims across the graph,
  conflicts in the hypothesis supports/refutes evidence graph, and time-sensitive
  facts that have gone stale. Distinguishes a genuine conflict from mere
  succession. Runs standalone on demand ("find contradictions", "check consistency").
triggers:
  - "find contradictions"
  - "check consistency"
  - "conflicting claims"
  - "stale facts"
  - "audit the hypothesis graph"
eval_contract:
  goal: Surface genuine contradictions and expired facts across the graph without destroying either side of a conflict.
  dimensions:
    - "DISTINCTION — genuine conflicts distinguished from succession, updates, and hedged disagreement"
    - "EVIDENCE — each conflict carries both spans and sources, never a silent winner"
    - "STALENESS — time-sensitive facts checked against their validity window"
  hard_fails:
    - Deleting or rewriting one side of a conflict to make it disappear.
    - Reporting a contradiction without both verbatim spans.
---

# Consistency check — contradictions and expired facts

Growth accretes not just duplicates and missing links but *disagreements*: two
pages stating incompatible facts, a paper cited as both support and refutation, a
"forthcoming" that shipped a year ago. Most apparent contradictions are only
**succession** — a fact that was true and is now superseded — and the discipline
of this whole skill is telling that apart from a genuine conflict.

> **Conventions:** `graph-and-links.md` (the `supports:`/`refutes:` hypothesis
> evidence graph stored directly on `hypotheses/*.md`), `frontmatter.md` (the
> temporal fields — a paper's `status`, a grant's `status`/`deadline`/
> `decision_date`, a task's due date), `skills/conventions/quality.md`
> (cite-or-flag). Character: `SOUL.md` — surface the conflict, never paper over
> it to keep the graph tidy.

## Capabilities

`brain-search`, `brain-read`, `brain-write` (used only to add an unambiguous
`stale` tag when confirmed; contradictions are always reported with both
verbatim spans, never resolved silently).

## Scope — the line against the neighbours

- `maintain`'s *stale-pages* dimension = a page whose **synthesis lags** newer
  evidence (an out-of-date body). This skill = a **time-sensitive fact that
  expired** (a dated claim gone false) and **incompatible claims**. Synthesis-lag
  → `maintain`; contradiction/expiry → here.
- `citation-fixer` = a claim with **no source**. This skill = a claim that
  **conflicts** with another, or with the clock.
- `entity-resolution` = two nodes, one thing. This skill = one entity, two
  **incompatible facts**. A **slug-form or publication-year artifact** (a slug
  year differing from the `year:` field — usually preprint-year vs
  publication-year) is *not* a factual conflict; it belongs to
  `entity-resolution` / `frontmatter-guard`. This skill owns **semantic**
  conflicts (incompatible claims about the world), not naming artifacts.

## What this guarantees

- **Succession is not conflict.** Check temporal metadata *first*: two claims with
  different validity windows are a *supersession* (was → is), not a
  contradiction. Only same-window incompatible claims are conflicts.
- **Never silently pick a winner.** Surface every genuine conflict with **both**
  verbatim evidence spans and sources so your human can resolve it in conversation.
- **No external lookups.** A flip that needs the outside world (did this preprint
  publish? was this paper retracted? was this grant funded?) is reported as
  detect-only for a waking lookup, never guessed here.
- The only automatic write (when your human authorizes repairs) is adding a
  non-destructive `stale` tag on an unambiguously-expired non-paper fact — never
  a deletion and never an edit to replaceable `papers/*.md`.

## The surfaces

### The hypothesis evidence graph (the distinctive one)

Each `hypotheses/*.md` page stores its own `supports:` and `refutes:` outward
lists pointing to `papers/<slug>` or `concepts/<slug>` (`graph-and-links.md`).
Hunt:

- a source appearing in **both** `supports:` and `refutes:` on one hypothesis —
  an error or a genuinely two-edged result; report with the source's finding quoted.
- two hypotheses whose evidence sets conflict (one's support is the other's
  refutation) — surface the tension.
- a hypothesis whose net evidence has **flipped** (refutations now outweigh
  support) — report as a status signal.

### Cross-page attribute conflicts

Sample pairs of claims about the same entity/attribute — a person's affiliation,
a paper's venue/year, a grant's mechanism, a number. Incompatible **and same
validity window** → conflict (propose, both spans). Different windows →
succession: treat the current value as canonical, note the prior as superseded,
do not raise a conflict.

### Expired time-sensitive facts

A task past its due date; a grant `status: under-review` whose `decision_date`
has passed; a "next week" / "forthcoming" / "in press" / "submitted" written long
ago. **Unambiguously** expired → **commit** a `stale` flag (add `stale` to `tags:`).
Ambiguous (still plausibly true) → drop. A resolution that needs the outside
world (the actual publication or decision) → `notable:` detect-only observation.
**Grants are the primary temporal surface** — their `status` / `decision_date` /
`submitted` fields give real validity windows; pages without dated metadata fall
back to prose judgment, so weight the succession test to where the dates
actually are.

## Output

Surface conflicts inline with both verbatim spans and source links, plus any
unambiguous `stale` flags applied or recommended.

## Anti-patterns

- Calling a succession a contradiction — check validity windows first; "was" then
  "is" is an update, not a conflict.
- Silently resolving a conflict by picking a side — always show both spans.
- Reaching outside the vault to resolve a status or retraction — detect and
  report for a waking lookup.
- Flagging a still-plausible fact `stale` — reserve the stale flag for
  unambiguous expiry.
- Hand-writing a backlink when noting supersession — inbound edges are derived.
