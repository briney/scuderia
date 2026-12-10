---
name: ingest-pending-papers
description: Drain the external paper-ingestion queue and report completed pages and unfinished retrieval or archive work.
triggers:
  - "ingest pending papers"
  - "process the key citations"
  - "drain the paper-ingest queue"
  - a scheduled queue-drain run
eval_contract:
  goal: Run queued manuscripts through the same pipeline as an interactive paper request.
  dimensions:
    - "PROGRESS — free workers take the next queued paper without fixed waves"
    - "RECOVERY — unfinished operations remain visible without repeating successful writing"
    - "CLOSEOUT — completed owned pages are published under the instance Git policy"
  hard_fails:
    - Reconstructing the queue from paper stubs or performing a second summary review.
    - Calling missing manuscripts or failed archives complete.
---

# Drain pending papers

Use `skills/paper-ingest/SKILL.md` for the `paper-ingestion` capability and its
Hermes `paper-ingest` command. The queue lives outside the brain.

Run `paper-ingest status`, then start `paper-ingest run --workers 4` in the
background. An existing runner keeps ownership; monitor it instead of dispatching
another set of workers. Adjust concurrency to measured endpoint capacity, with
no separate wave scheduler or paper-specific timeout budget.

Report completed page paths, unavailable manuscripts, failed operations, and actionable
errors from status. Failed or unavailable operations can be resumed with `retry` when their cause
is resolved (or `retry --missing-only` on a completed page when explicitly fetching a missing PDF or
supplement); do not automatically regenerate pages to repair archive or Git errors.
New foundational references remain in the ledger until the configured number of
distinct ingested papers cite them (default seven). They do not hold up the citing
paper. Explicit requests and selected reading lists enter the queue immediately.
Do not scan page frontmatter to recreate a second queue.

The parent closes completed owned pages in coherent groups through `git-ops`,
including the required frontmatter lint. Never stage unrelated edits or fetch/push
once per paper. Preserve the scheduled job's existing delivery destination.
