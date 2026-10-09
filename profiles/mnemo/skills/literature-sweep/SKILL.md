---
name: literature-sweep
description: Scan new publications and rotate through concept coverage gaps, submitting relevant papers to the external ingestion queue.
triggers:
  - "literature sweep"
  - "publication sweep"
  - "anything new in my fields"
  - "brain coverage gaps"
  - a scheduled literature sweep
eval_contract:
  goal: Discover source-grounded on-topic papers and queue them without doing their manuscript work inside the sweep.
  dimensions:
    - "RELEVANCE — queries and selections derive from the research program"
    - "IDENTITY — each source record retains its own title and identifiers"
    - "PROVENANCE — the report records query, origin and scientific relevance"
    - "COVERAGE — new publications, concept rotation and lenient inclusion remain intact"
  hard_fails:
    - Inventing identifiers or pairing a title with another search result's DOI.
    - Creating paper stubs or review gates instead of submitting queue requests.
    - Running manuscript extraction or summary checking inside the sweep.
---

# Standing literature scan

Read `RESEARCH.md` for active domains, threads and the publication pipeline.
Use this program context to decide what is relevant; do not maintain another
watchlist. Prefer including a potentially useful paper over excluding it with an
arbitrary importance filter. All requests go through `paper-ingest enqueue` under
`skills/paper-ingest/SKILL.md`; the existing drain processes them later.

## Mode 1: New publications

Search PubMed, arXiv and bioRxiv for papers published or indexed since the last
sweep, ordinarily the last 1–2 days. Include relevant authors/labs from the research
program. When Paperclip is available, use its semantic search as a complement with
a broader publication-date window, since its indexing may lag; see
`skills/paperclip-search/SKILL.md` for that interface and source matching.

Keep each result's title, source URL and identifiers together. Check for an existing
paper or queue entry using its identifier. Existing work is reused, not refreshed
because it appears in a new search. Submit novel on-topic results as a JSONL reading
list; a source URL, PMID or title can be a retrieval lead when no DOI is available.
Record the query and scientific relevance in the sweep report. Do not make paper
frontmatter stubs or derive cited-by edges from a search hit.

## Mode 2: Concept coverage gaps

Select the three concepts with the oldest `last_swept` dates, never-swept first,
skipping concepts swept within the last 14 days. Rotate across the concept corpus,
including low-importance pages; do not repeatedly choose only the highest scores.

Read each concept's thesis, tags, mechanisms and open questions. Search relevant
keyword indexes and optional semantic sources without a recency restriction. Look
for load-bearing studies, supplementary evidence and plausible missing approaches.
Keep the concept anchor in queries so adjacent-but-unrelated topics do not dominate.
When relevance is uncertain, favor inclusion when the paper could close a meaningful
gap. Queue new candidates through the same reading-list interface.

If an existing paper is clearly relevant but unlinked, add the forward link on the
concept page. Do not invent a link to an unwritten paper; retain its identifier in
the report until ingestion returns a path. Update only `last_swept` for the rotation
cursor; do not change concept importance as part of a sweep. Report any concept
whose findings suggest its importance deserves separate reconsideration.

## Report and closeout

Return the new-publication candidates, concept gaps found, queue IDs, already-held
papers and links repaired, with source identifiers and brief reasons. Mark standout
papers worth immediate attention. A run with no new papers reports that directly.
Queue submission is not completed ingestion, and a discovery hit is not evidence
for an unread manuscript's findings.

Follow `skills/git-ops/SKILL.md` for owned concept/cursor/report changes, with the
required frontmatter lint. There are no new paper files to commit from queueing.
The scheduled job retains its configured delivery destination. Manuscript reading,
R2 storage, page writing and source cleanup belong to the shared runner.
