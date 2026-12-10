---
name: literature-sweep
description: Quiet, selective standing scan for fresh publications matching RESEARCH.md (durable lab domains) and docs/rem-cycle/PULSE.md (current tactical focus), submitting top novel hits to paper-ingest enqueue --background. Weekday scheduled run plus on demand.
triggers:
  - "literature sweep"
  - "publication sweep"
  - "anything new in my fields"
  - a scheduled literature sweep
eval_contract:
  goal: Discover recent, source-grounded, high-relevance publications and queue at most 8 novel papers via paper-ingest enqueue --background without pulling historical back-catalog papers, mutating concepts/, or flooding explicit attention.
  dimensions:
    - "RELEVANCE — queries derive from both RESEARCH.md and docs/rem-cycle/PULSE.md with a selective relevance bar (<=8 queued/run)"
    - "IDENTITY — each source record keeps its own title, URL, publication date, and identifiers strictly paired"
    - "SIGNAL_HYGIENE — enqueues via --background (requested=false) so rem-cycle keeps sweep discoveries separate from human-explicit drops"
    - "BOUNDARIES — fresh publications only (<=14d old), temp JSONL cleaned outside the vault, commits only docs/literature-sweep-state.yaml"
  hard_fails:
    - Inventing identifiers or pairing a title with another search result's DOI or URL.
    - Calling paper-ingest enqueue without --background during scheduled sweeps, or launching paper-ingest run inside the sweep.
    - Creating paper stubs, mutating concepts/*.md, or queueing >8 papers / back-catalog papers >14 days old.
    - Writing temporary reading-list files inside the vault or staging unrelated dirty/untracked files.
---

# Standing fresh-publication sweep

`literature-sweep` quietly keeps the vault abreast of **fresh publications**
without turning into a firehose. It derives its query profile from two live
files — never a separate static watchlist:

- **`RESEARCH.md`** — durable core lab directions, active funding, and tracked
  labs/collaborators.
- **`docs/rem-cycle/PULSE.md`** — current weekly/monthly active attention
  themes and live tensions.

Scheduled sweeps cover **fresh publications only**. Historical foundational
back-catalog papers enter organically via the paper runner's citation-threshold
reference ledger as fresh papers cite them; intentional deep historical surveys
belong to `skills/literature-dive/SKILL.md` on demand. Never mutate
`concepts/*.md` or `papers/*.md` during a sweep.

## Standalone state & lookback cursor

Own state lives exclusively in `docs/literature-sweep-state.yaml`:

```yaml
schema_version: 1
last_run_at: "YYYY-MM-DDTHH:MM:SS-08:00"
last_successful_window_end: "YYYY-MM-DD"
last_queued:
  - title: "..."
    id: "doi:10.xxxx/..."
    domain: "..."
    queue_id: 12345
recent_seen_ids:
  - id: "doi:10.xxxx/..."
    seen: "YYYY-MM-DD"
    action: "queued" # queued | skipped | held
```

**Single stateful driver:** the scheduled cron is the sole stateful driver of
`docs/literature-sweep-state.yaml` (mirroring `funding-sweep`). `briefing`
reads `last_queued` from `docs/literature-sweep-state.yaml` rather than
re-running the sweep. If another skill ever invokes `literature-sweep` as a
read-only child sub-agent, return ranked candidates to the parent without
enqueueing, writing state, or touching git.

- **Lookback window:** compute `max(2 days, days since
  last_successful_window_end + 1)`, clamped to at most **7 days** (so Monday
  automatically covers Friday–Sunday cleanly, and an outage never triggers a
  multi-month backfill). If `last_successful_window_end` is absent, default to
  3 days.
- **Publication age ceiling:** reject any search hit published more than **14
  days** ago (including index-lag hits from semantic search or corrupt future
  dates).
- **Seen-ID cache pruning:** prune `recent_seen_ids` entries older than 30 days
  and cap the list at the 500 most recent entries so overlapping windows do not
  re-evaluate already-triaged identifiers.

## Capabilities

- **Required:** `brain-read`, `brain-search` (vault deduplication), `fetch`
  (PubMed E-utilities, bioRxiv/medRxiv API, arXiv API), `paper-ingestion`
  (`paper-ingest enqueue --background`), `git-ops` (scoped commit & push of
  `docs/literature-sweep-state.yaml` only).
- **Optional:** `paperclip-search` (`skills/paperclip-search/SKILL.md`) when
  the binary and API key are healthy; degrade silently to PubMed/bioRxiv/arXiv
  on any outage or error without failing the run.

## Phases

1. **Load live interest profile and state.**
   - Read `RESEARCH.md` (active domains, funding, publication pipeline),
     `docs/rem-cycle/PULSE.md` (active attention and live tensions, if
     present), and `docs/literature-sweep-state.yaml` (if absent, initialize
     with a 3-day lookback and empty `recent_seen_ids`).
   - Compute the clamped lookback window (`2..7` days) and today's date.

2. **Search recent publications across open sources.**
   - Build compact, targeted queries spanning the active `RESEARCH.md` domains
     and the sharpest current `PULSE.md` attention themes (plus key tracked
     collaborator/competitor groups).
   - Query **PubMed**, **bioRxiv**, and **arXiv** bounded to the computed
     lookback window.
   - If `paperclip` and `PAPERCLIP_API_KEY` are available, optionally run a few
     anchored semantic queries (`skills/paperclip-search/SKILL.md`), filtering
     strictly to papers published within the last 14 days and discarding
     corrupt future dates. On any Paperclip error/outage, log the degraded arm
     and continue with PubMed/bioRxiv/arXiv.

3. **Deduplicate and apply a selective relevance bar.**
   - Keep each result's title, source URL, publication date, and identifiers
     (`doi`, `pmid`, `arxiv`) strictly paired per record — never combine
     identifiers across records.
   - Drop any hit whose normalized identifier (`doi:...`, `pmid:...`,
     `arxiv:...`) already appears in `recent_seen_ids` or already exists in
     `papers/` (check full structural identifiers, never bare numeric suffixes).
   - Drop hits published >14 days ago or with implausible future dates.
   - **Be selective:** keep only papers with concrete scientific relevance to an
     active `RESEARCH.md` domain or a current `PULSE.md` theme/tension. Drop
     tangential keyword collisions, generic reviews, and low-signal incremental
     hits.
   - Rank survivors and keep **at most 8 papers** per run.

4. **Enqueue via `paper-ingest enqueue --background`.**
   - If ≥1 paper survives triage:
     1. Write a temporary JSONL reading list **outside the vault** (e.g.,
        `/tmp/lit-sweep-<YYYYMMDD-HHMMSS>.jsonl`), one JSON object per paper
        with available `doi`, `pmid`, `arxiv`, `source_url`, and `title`.
     2. Run `paper-ingest enqueue --background <tmp.jsonl>` in the foreground
        and require exit code `0` plus a valid JSON list of returned queue IDs
        matching the submitted rows. (`--background` queues each paper with
        `status: queued` and `requested: false` so the scheduled drain
        processes it automatically while `rem-cycle` keeps automated sweep
        discoveries separate from human-explicit drops.)
     3. Delete the temporary JSONL file cleanly after the command completes.
        If `paper-ingest enqueue --background` fails (nonzero exit or invalid
        IDs), do **not** mark those candidates as `queued` in
        `recent_seen_ids` and do **not** advance `last_successful_window_end` —
        fail visibly (`[CRON_FAILURE]` on scheduled runs) so failure alerts
        fire.
   - Do **not** launch `paper-ingest run` inside the sweep — the scheduled queue
     drain processes queued papers separately. Do **not** create paper stubs or
     write under `papers/` or `concepts/`.

5. **Update state and close out via `git-ops`.**
   - **Total core-source failure guard:** if all core open-API sources
     (PubMed, bioRxiv, and arXiv) failed, make **zero** writes to
     `docs/literature-sweep-state.yaml`, make **zero** git commits (no
     `last_run_at`-only churn), and fail visibly (`[CRON_FAILURE]` on scheduled
     runs) so failure alerts fire.
   - Otherwise, update `docs/literature-sweep-state.yaml`:
     - `last_run_at`: current ISO-8601 timestamp
     - `last_successful_window_end`: today's `YYYY-MM-DD`
     - `last_queued`: the list of papers queued in this run (with `title`,
       `id`, `domain`, `queue_id`; `[]` if zero survived triage) so `briefing`
       can read recent sweep hits without re-running
     - `recent_seen_ids`: append newly evaluated identifiers (`queued` only for
       confirmed queue IDs, plus `skipped` / `held`), deduplicated by `id`,
       pruned to last 30 days / max 500 entries.
   - Close out via `skills/git-ops/SKILL.md`, staging **ONLY**
     `docs/literature-sweep-state.yaml` (never `git add -A`, never stage
     unrelated working-tree edits or untracked drafts).

6. **Report.**
   - Produce a concise structured summary: lookback window, source status (note
     any degraded optional arm), queued papers (title, identifier, matched
     domain/pulse theme, queue ID), and counts of already-held / skipped
     candidates. Note that queue submission is not completed ingestion and a
     search hit is not verified manuscript evidence.
   - On scheduled runs, delivery stays `local` (logged silently to cron output;
     failures alert the configured failure target). On waking on-demand
     requests ("literature sweep", "anything new in my fields"), return the
     ranked summary directly in conversation.

## Anti-patterns

- **Turning the sweep into a firehose.** Enqueueing >8 papers/run or lowering
  the bar for tangential keyword matches clogs the daily drain.
- **Pulling historical back-catalog papers (>14 days old).** Foundational
  legacy papers belong to the citation-threshold reference ledger or an
  explicit `literature-dive`.
- **Calling `paper-ingest enqueue` without `--background`** on scheduled runs
  (impersonates human-explicit requests in `rem-cycle`).
- **Running `paper-ingest run`**, writing paper stubs, or editing
  `concepts/*.md` during a sweep.
- **Leaving temporary JSONL files inside the vault** or staging unrelated
  working-tree edits.
