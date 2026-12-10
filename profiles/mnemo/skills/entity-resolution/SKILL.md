---
name: entity-resolution
description: >
  Find pages that denote the same real-world thing and merge verified duplicates
  — and split a person page that has silently fused two distinct people when
  disambiguation is mechanical. The dedup pass for the identity-keyed kinds
  (papers, people, institutions, methods). Runs standalone on demand ("find
  duplicates", "dedupe the brain").
triggers:
  - "find duplicate pages"
  - "dedupe the brain"
  - "resolve entities"
  - "are these two the same"
eval_contract:
  goal: Merge or split identity-keyed pages only when identity is verified, preserving edges and provenance through the merge.
  dimensions:
    - "VERIFICATION — merges rest on exact identifier or corroborated identity, never name similarity alone"
    - "PRESERVATION — aliases, edges, tags, and provenance survive the merge; inbound references are repaired"
    - "SPLIT SAFETY — a fused person page splits only with mechanical disambiguation evidence"
  hard_fails:
    - An unverified merge or split that loses citations, edges, or history.
---

# Entity resolution — one real-world thing, one node

Growth accretes duplicates: the same paper ingested twice under two slugs, one
author split across two ledger entries, a method named two ways. Each duplicate
splits a graph that should converge. This pass finds nodes that denote the same
real-world thing and proposes the merge — and catches the mirror failure, a
single node that has silently fused two distinct people.

> **Conventions:** `author-ledger.md` (curated `people/` policy and derived
> author candidates; legacy YAML author ledger is retired), `graph-and-links.md`
> (folding edges, forward-only, derived backlinks), `frontmatter.md` (the
> identity keys — `doi`/`pmid`/`orcid`), `skills/conventions/quality.md` (the
> notability gate).

## Capabilities

`brain-search`, `brain-read`, `brain-write`. Used for **verified** identity
operations only: pairwise-verified same-key merges and mechanically unambiguous
splits. Anything short of verified is reported for human review rather than
silently merged.

## Scope

This skill dedupes the **identity-keyed** kinds — `paper` (key `doi`/`pmid`),
`person` (key `orcid`), `institution`, and `method`. Concept deduplication and
merging belongs to `rem-cycle` (weekly deep pass) or waking conversation.

## What this guarantees

- **Verified identity merges; unverified pairs are reported.** A merge executes
  only when identity is *verified*: an exact key match (identical
  `doi`/`pmid`/`orcid`), confirmed by re-reading both frontmatters — any key
  difference, even formatting, is NOT verified. A same-name **permutation**
  (reordered identical token multiset, `crotty-shane` ↔ `shane-crotty`, modulo
  middle initials) merges only with corroboration on the pages (shared
  affiliation or co-authors); bare permutations and coincidental
  **name-similarity** are reported without merging.
- **Same-DOI true duplicates.** Two `papers/` pages with an identical `doi`
  (verified pairwise) merge into the canonical page: rewrite inbound references
  vault-wide across durable pages (`concepts/`, `hypotheses/`, `projects/`,
  `grants/`, `methods/`, `notes/`, `interactions/`), remove the duplicate page,
  and validate frontmatter in one commit.
- Every merge/split records the verified shared key as evidence.

## The two directions

### Merge — one thing, many nodes

1. **Cluster (cheap).** Group `paper` pages by `doi`/`pmid`; `person` pages by
   `orcid`; all identity-keyed kinds by normalized slug/name; add `brain-search`
   neighbours.
2. **Adjudicate (shortlist).** Exact key match (same `doi`, same `orcid`),
   re-verified by reading both frontmatters → verified merge candidate.
   **Same-name permutation** → merge only with on-page corroboration
   (affiliation, co-authors). Same key with **conflicting** referents (two
   titles on one `doi`, two names on one `orcid`) is a **key-conflict**, never
   a merge — report for waking lookup.
3. **Apply the merge** (verified pairs only). Choose canonical by priority:
   (1) node whose identity key is **correct/consistent** over one with a known
   defect; (2) the **fuller / more inbound-linked** node. Fold aliases, union
   edges and tags (for non-paper pages), rewrite inbound references across the
   durable layer (forward-only — never a hand-written backlink), append a dated
   `## Merge note` on curated pages, remove the duplicate page, and validate
   with `lint-frontmatter.py` in one commit.

### Split — many things, one node

A `person` page whose papers/notes span **conflicting** ORCIDs or affiliations
has fused two people. **Split only when the disambiguation is mechanical** —
the associations partition cleanly by ORCID/affiliation with no residue — into
disambiguated slugs (`<surname-first>-orcid-<orcid>`, or an institutional tail,
per `author-ledger.md`). Both members get disambiguated together, never one
bare. Report ambiguous fusions to your human rather than guessing.

### Key conflict — one identifier, two referents

One `doi` / `pmid` / `orcid` attached to **two distinct** real-world things is
a **mis-assigned key**, not a merge and not a split. Report both referents for
a waking external lookup — never merge them.

## Output

Report the verified merges/splits applied (with diff summary and shared keys),
plus any unverified pairs or key-conflicts needing human judgment.

## Anti-patterns

- Merging on *coincidental* name similarity (different token sets, or a common
  name) with no key or corroboration.
- Applying a merge you have NOT verified pairwise by re-reading both frontmatters.
- Deduping `concept` pages here — that belongs to `rem-cycle` / waking synthesis.
- Hand-writing a backlinks section when folding edges — inbound edges are derived.
- Splitting or merging a person with no ORCID/affiliation evidence.
- Mixing a disambiguated slug with a bare one for the same collision pair
  (`author-ledger.md`).
