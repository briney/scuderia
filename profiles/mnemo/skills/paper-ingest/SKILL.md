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
   paths and any `unavailable` or `failed` operations (plus missing originals recorded
   in `progress.source.missing` when relevant) in the originating conversation. A
   full-text page completes as `complete` even if an optional PDF or supplement download
   was blocked. Keep status checks responsive; do not use multi-minute foreground
   sleeps that delay noticing a finished page. Do not wait for the whole
   background queue or a citation tree.
4. Use `paper-ingest retry <identifier-or-id>` for `unavailable` or `failed` work after
   its cause is resolved, or `paper-ingest retry --missing-only <identifier-or-id>` when
   explicitly rescuing a missing PDF/supplement for an already-completed paper. Use
   `paper-ingest refresh <identifier-or-id>` only for a requested fresh summary from
   archived sources, then start/join the runner again.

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
seven). Explicit requests and selected reading lists bypass this threshold.
A missing full manuscript settles as `unavailable` (with its temporary workspace
pruned) and never becomes an abstract summary.

The supervising agent owns Git closeout under `skills/git-ops/SKILL.md` and the
instance's authorization. Close completed owned paths in coherent groups with the
required frontmatter lint (`lint-frontmatter.py --instance <vault> --paths <page>`).
Workers do no Git operations; a failed push does not repeat ingestion. Reply
normally in the originating chat; the runner is not a Telegram bot or a
replacement profile.

## Queue operations and diagnostics

- **Enqueue vs. run separation:** run `paper-ingest enqueue --next <input.jsonl>`
  in the foreground to capture returned queue IDs, then launch
  `paper-ingest run --workers 4` as a separate detached/background process
  anchored at the vault root (not a transient scratch subdir). Never chain
  `enqueue && run` in one background command — a benign nonzero exit from an
  already-active runner looks like a failed enqueue. Never run `paper-ingest run`
  in a short foreground shell that will kill in-flight workers on timeout.
- **Background feeder submissions (`--background`):** automated discovery jobs
  (such as `literature-sweep`) submit reading lists with
  `paper-ingest enqueue --background <input.jsonl>` (mutually exclusive with
  `--next`). Rows enter `status: queued` for the scheduled drain while keeping
  `progress.requested: false` so `rem-cycle` distinguishes automated sweep
  discoveries from explicit human drops (re-enqueueing an already-explicit row
  with `--background` never downgrades `requested: true`).
- **Duplicate-aware IDs and full-ID pre-checks:** `enqueue` returns an existing
  ID when the identifier was already submitted; run `status <id>` and report the
  existing page rather than resubmitting. When checking the vault first ("ingest
  if not already ingested"), search for the full structural identifier (full DOI,
  dated bioRxiv path, or arXiv ID), never a bare numeric suffix. Rewrite GitHub
  `blob/...` PDF links to `raw/refs/heads/...` before enqueueing.
- **Status vocabulary and non-gaps:**
  - `complete` with `page:` set and an R2 `archive:` locator means the full-text
    page is DONE and archived (its workspace is already removed). Any blocked
    optional originals (publisher PDF, supplement, HTML/XML wrapper) remain
    recorded in `progress.source.missing` without holding the row back — commit
    normally and mention genuine PDF/supplement gaps if relevant. Use
    `paper-ingest retry --missing-only <id>` only if your human asks to rescue
    a missing original.
  - `unavailable` means the worker ran cleanly (`exit 0`) without obtaining
    complete manuscript text and pruned its workspace. Re-queue via
    `paper-ingest retry <id>` after rescuing sources or resolving access.
  - `failed` means an unexpected crash (after automatic bounded retries), R2
    archive error, or external-browser-copy cleanup blocker; its workspace is
    preserved for inspection/recovery.
  - `running` with no phase durations and an idle workspace across polls means a
    suspected orphan; verify `ps aux | grep -c '[i]ngest.py'` before relaunching
    a single runner. Never glob all of `work/`.
  - Avoid piping `status` into an interpreter (`status <id> | python3 -c`) in
    unattended calls; redirect to a scratch file and read it instead. Keep
    `paper-ingest retry <id>` as a standalone call.
- **Browser rescue:** when a genuine manuscript PDF or supplement gap hits a
  Cloudflare wall or bioRxiv 429, follow
  `references/browser-rescue-cloudflare-429.md`. For JS-gated funder portals
  (which route to `grant` pages per `funding-sweep`, not the paper queue), see
  `references/extracting-js-gated-attachments.md`.
- **No-op / concurrent-index closeout:** check `git status <page>` before
  staging — if an already-committed page is unchanged (e.g., an archive-only
  retry), report the outcome without an empty commit. If another writer holds
  staged entries in the shared index, commit by pathspec (`git commit <page>`)
  and verify `git show --stat HEAD` before pushing.

## Reporting back to your human

An ingest reply is a scientific delivery, not just a status ping. After
committing, read the page's Summary/Findings/Limitations/Analysis sections and
deliver, in order:

1. **Bibliographic facts:** title, lead authors, venue/version, posting date,
   and one-line file/commit/push outcome (naming any rescued sources or pending
   non-gaps).
2. **What it is:** the method or claim in concrete numbers (parameters, dataset
   sizes, effect sizes, benchmarks).
3. **Why it matters to active threads:** consult `RESEARCH.md` and recent pages
   to name the specific threads touched and position the paper against prior
   pages or evidentiary sequences.
4. **Caveats:** demonstrated vs. inferred claims, failure regimes, and key
   limitations. Place methodological caveats up front for fully in-silico
   evaluation loops (correlated learned bias), retrospective date-gated agent
   evals (pretraining contamination), vendor technical reports (author-selected
   benchmarks), and review/perspective pieces (synthesis, not new data). For a
   new version in a versioned report series, report the delta against v1.
