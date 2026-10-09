---
name: paper-ingest
description: Ingest a scientific manuscript URL or DOI, or refresh a paper page from archived sources.
triggers:
  - "ingest this paper"
  - a scientific manuscript URL or DOI
  - "refresh this paper"
eval_contract:
  goal: Submit requested manuscripts to the source-to-page runner and report their pages and remaining retrieval work.
  dimensions:
    - "SCIENCE — full manuscript text and a useful scientific summary reach the paper page"
    - "SOURCES — originals and manuscript text are archived in R2; temporary copies are cleaned"
    - "REQUEST — the existing conversation receives results for its own submitted papers"
    - "RECOVERY — retries resume unfinished operations without repeating completed writing"
  hard_fails:
    - Treating an abstract-only result as a full manuscript page.
    - Reintroducing summary reviews, scientific acceptance gates or old-page reconciliation.
    - Claiming unavailable documents or failed uploads are complete.
---

# Ingest a manuscript

Use the `paper-ingestion` capability. Hermes binds it to the installed
`paper-ingest` command; see the harness binding in `docs/harnesses/hermes.md`.
The caller submits work and reports results. The runner owns retrieval, browser
execution, extraction, scientific writing, foundational references, R2 and cleanup.

## Submit and follow the request

1. Write a small JSONL input outside the brain. A row contains available `doi`,
   `pmid`, `arxiv`, `source_url`, and `title`; include `filename` only when already
   assigned. A manuscript URL alone is enough. Identifiers are retrieval leads;
   do not run a separate metadata-validation phase. Do not create a stub page.
2. Run `paper-ingest enqueue --next <input.jsonl>` and retain the returned queue IDs.
   Run `paper-ingest run --workers 4` as a background terminal process so the
   conversation remains responsive. If a runner already owns the queue, the
   command reports that and exits successfully; that runner sees new requests.
   Follow the returned IDs with `status` even when this launch command exits:
   its exit does not mean ingestion has finished. Do not resubmit the paper just
   because another runner is active. Four is a starting setting, not a cap.
   Interactive requests take the next free slot ahead of background rebuild work;
   they start/join work now rather than waiting for the daily cron.
3. Read `paper-ingest status <id> ...` for this request. Report the resulting page
   paths and specific missing files or failed operations in the originating
   conversation. A useful page may exist while an original download remains
   pending. Keep status checks responsive; do not use multi-minute foreground
   sleeps that delay noticing a finished page. Do not wait for the whole
   background queue or a citation tree.
4. Use `paper-ingest retry <identifier-or-id>` for unfinished work after its cause
   is resolved. Use `paper-ingest refresh <identifier-or-id>` only for a requested
   fresh summary from archived sources, then start/join the runner again.

A literature dive can submit several rows and follow their returned IDs through
this same interface. Search/discovery and later synthesis belong to the caller.
Do not send conversation history or old ingestion recipes into the workers.

## Ownership and output

Paper pages contain source bibliographic information, a compact archive locator,
a scientific summary, foundational references and the complete manuscript text.
The runner appends the exact extracted text used by its writer. PDFs, supplements
and standalone text persist in R2; successful jobs remove local source copies.
The external queue is the source of operational status, not paper frontmatter.

Paper pages are replaceable machine outputs. No manual-edit reconciliation,
independent fact checker, summary evaluation or author/concept propagation is part
of ingestion. Foundational references enter the ledger; the runner queues them
only after its configured number of distinct ingested papers cite them (default
three). Explicit requests and selected reading lists bypass this threshold.
A missing full manuscript stays pending, and does not become an abstract summary.

The supervising agent owns Git closeout under `skills/git-ops/SKILL.md` and the
instance's authorization. Close completed owned paths in coherent groups with the
required frontmatter lint. Workers do no Git operations; a failed push does not
repeat ingestion. Reply normally in the originating chat; the runner is not a
Telegram bot or a replacement profile.
