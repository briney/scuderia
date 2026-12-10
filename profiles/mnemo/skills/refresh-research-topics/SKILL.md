---
name: refresh-research-topics
description: Keeps RESEARCH.md concise and synchronized as the durable, high-level research program spine — auto-adds committed explicit artifacts, rewrites active domains/funding/preprints in place, and surfaces only new durable Tier 3 domain proposals or new grant contradictions. Monthly quiet scheduled run plus on demand.
triggers:
  - "refresh research topics"
  - "update RESEARCH.md"
  - "RESEARCH.md is stale"
  - "sync RESEARCH.md"
  - a scheduled run (monthly)
eval_contract:
  goal: Keep RESEARCH.md concise (<200 lines) and synchronized with explicit projects, active/upcoming grants, and active lab preprints without auto-writing inferred Tier 3 domains or re-nagging previously surfaced flags.
  dimensions:
    - "DURABLE_ALTITUDE — maintains high-level lab directions and active/upcoming funding without absorbing transient weekly pulse chatter or historical unfunded grant lists"
    - "REPLACE_IN_PLACE — updates domain framing and grant statuses concisely in place (<200 lines total) without append-only meeting chronicles"
    - "FLAG_DEDUPE — tracks reported_flags (keyed by source_commit) and proposed_tier3 in docs/research-refresh-state.yaml so unresolved items never re-nag across runs"
    - "SCOPED_CLOSEOUT — reads committed history for Tier 1, writes only RESEARCH.md and docs/research-refresh-state.yaml, outputs literal [SILENT] on routine scheduled syncs"
  hard_fails:
    - Writing inferred Tier 3 topics directly into RESEARCH.md without human approval.
    - Writing into docs/rem-cycle/_state.yaml or mutating read-only graph pages (projects/, grants/, papers/, concepts/).
    - Adding a Threads in flight meeting chronicle or letting RESEARCH.md exceed 200 lines.
    - Combining [SILENT] with prose on routine scheduled runs or staging unrelated dirty/untracked working-tree files.
---

# refresh-research-topics — maintain the durable research program spine

`RESEARCH.md` is the **durable, high-level state of the research program** (grant
and funding altitude): enduring lab directions that rarely get deleted once
established, active and upcoming funding with real deadlines, and active
lab-authored preprints. Downstream skills (`literature-sweep`, `funding-sweep`,
`grant-plan`, `briefing`, `paper-ingest`) read it for declared program context.

Keep the boundary with `docs/rem-cycle/PULSE.md` / `pulse.yaml` sharp:
- **`RESEARCH.md`** holds durable lab directions and active funding — slow-moving,
  concise, rewritten cleanly in place.
- **`docs/rem-cycle/PULSE.md`** (owned by `rem-cycle`) holds transient weekly and
  monthly tactical focus — specific methods, cross-vault tensions, and next
  reads or deep-dives.

> **Conventions:** `brain-ops` (never blind-overwrite; patch sections rather
> than regenerating wholesale), `skills/conventions/quality.md` (every claim
> traceable to a real brain page; every `[[...]]` target resolves on disk),
> `skills/git-ops/SKILL.md` (strict scoped staging and push verification).

## Target shape of `RESEARCH.md`

Keep `RESEARCH.md` tight — target **~120–160 lines** (hard ceiling **<200 lines**):

- **Header (4–6 lines):** One-paragraph role split vs. `docs/rem-cycle/PULSE.md`,
  three-tier rule summary, and a single-line `Last refresh: YYYY-MM-DD` (never a
  multi-line run changelog).
- **`## Active domains`:** One concise bullet (**~3–5 lines**) per durable lab
  direction mapped to `projects/<slug>`: standing framing, current strategic
  direction, and live open question. Rewrite in place when a direction pivots —
  never append dated meeting transcripts. Include a single-line `Dormant:` note
  at the bottom only if dormant projects exist.
- **`## Active & upcoming funding`:** Concise **1–2 line** entries grouped under
  `Funded / active`, `Submitted / under review`, `Drafting`, `Upcoming / planned
  (with deadlines)`, and `Planned (no date set)` (covering `grant.status` values
  `funded`, `active`, `submitted`, `under-review`, `drafting`, and `planned`).
  Exclude historical `scored-not-funded`, `not-discussed`, `shelved`, and
  `closed` grants — those pages stay intact in `grants/` for search and
  `grant-plan`, not in `RESEARCH.md`.
- **`## Publication pipeline`:** Active lab-authored manuscripts in flight
  derived from `papers/` (`status: preprint`), most recent first, excluding
  stale archival preprints older than ~3 years unless actively under revision.

Do **not** maintain a `## Threads in flight` chronicle section in `RESEARCH.md`.

## The three-tier model

| Tier | What | Action | Approval |
|---|---|---|---|
| **1 — Explicit artifacts** | Newly committed or reactivated `grants/` (`funded`, `active`, `submitted`, `under-review`, `drafting`, `planned`) or explicit `projects/` pages | Add to `RESEARCH.md` automatically | None — human's own artifact |
| **2 — Replace-in-place enrichment** | Domain framing & open questions, active grant status/deadlines, active lab preprints | Rewrite cleanly in place automatically | None — git commit is the audit record |
| **3 — Durable derived domains** | Sustained program-level themes in `docs/rem-cycle/pulse.yaml` with no `RESEARCH.md` home | Propose in delivered report only | **Required** — never written directly |

## Standalone state & dedupe cursor

Own state lives exclusively in `docs/research-refresh-state.yaml` (never write
to `docs/rem-cycle/_state.yaml`):

```yaml
schema_version: 1
last_run_at: "YYYY-MM-DDTHH:MM:SS-08:00"
last_commit: "<40-char-sha>"
reported_flags:
  - id: "<grant-or-project-slug>"
    first_flagged: "YYYY-MM-DD"
    last_surfaced: "YYYY-MM-DD"
    source_commit: "<sha-of-latest-commit-touching-source-page>"
proposed_tier3:
  - slug: "<candidate-slug>"
    first_proposed: "YYYY-MM-DD"
    status: "pending" # pending | accepted | declined
```

- **`reported_flags` dedupe rule:** Before surfacing a contradiction on a grant
  or project page, inspect `git log -1 --format=%H -- <source_path>`. If an
  entry for that issue already exists in `reported_flags` with the same
  `source_commit`, **do not re-surface it** and do not append repeating date
  chains into `RESEARCH.md`. Only re-surface if the underlying source page has a
  newer commit (`source_commit` changed) and the contradiction persists.
- **`proposed_tier3` dedupe rule:** Never re-propose a slug already recorded in
  `proposed_tier3` as `pending` or `declined`.

## Capabilities

- **Required:** `brain-read`, `brain-search`, `brain-write` (`RESEARCH.md` and
  `docs/research-refresh-state.yaml` only), `git-ops` (scoped commit & push).
- **Offline invariant:** Zero external network/web fetches. Never mutate
  `projects/`, `grants/`, `papers/`, `concepts/`, or `docs/rem-cycle/`.

## Phases

1. **Load current state.**
   - Read `RESEARCH.md` in full, `docs/research-refresh-state.yaml` (if absent,
     treat `last_commit` as `null` and `reported_flags`/`proposed_tier3` as
     empty), and `docs/rem-cycle/pulse.yaml` (read-only).
   - Record current `HEAD` commit SHA (`git rev-parse HEAD`).
   - Treat uncommitted or untracked working-tree files in `grants/` or
     `projects/` as in-progress human drafts — do **not** ingest them as Tier 1
     and never touch or stage them.

2. **Tier 1 — add newly committed or reactivated explicit artifacts.**
   - If `last_commit` is present and reachable, inspect newly added **or
     modified** committed files via
     `git log <last_commit>..HEAD --diff-filter=AM --name-only -- grants/ projects/`.
     If `last_commit` is null or unreachable, compare all committed files in
     `grants/` and `projects/` against `RESEARCH.md`.
   - For each committed `grants/*.md` not yet in `RESEARCH.md` whose `status` is
     `funded`, `active`, `submitted`, `under-review`, `drafting`, or `planned`,
     add a 1–2 line entry in the matching funding group. Skip `shelved`,
     `closed`, `scored-not-funded`, and `not-discussed`.
   - For each committed `projects/*.md` not yet in `RESEARCH.md` whose `status`
     is `active` (or `planned`), verify provenance (must be human-explicit, not
     synthesis-created) before adding a 3–5 line entry under `## Active domains`.
     Skip `dormant`/`paused`/`completed` projects; synthesis-created project
     pages belong in Tier 3.

3. **Tier 2 — replace-in-place enrichment.**
   - **Active domains:** Re-read each linked `projects/<slug>.md`, any closely
     related living `concepts/*.md`, and `docs/rem-cycle/pulse.yaml`. If a
     domain's core strategic direction or live open question shifted, **replace**
     the stale sentences cleanly in place (staying within ~3–5 lines per domain)
     and remove any dead wikilinks. Do not accumulate dated meeting logs.
   - **Active & upcoming funding:** Re-read every committed grant page currently
     listed in `RESEARCH.md`. Update status/deadline transitions in place. Move
     a grant out of `RESEARCH.md` if its page transitioned to `shelved`,
     `closed`, `scored-not-funded`, or `not-discussed` (the grant page stays in
     `grants/`).
   - **Publication pipeline:** Scan committed `papers/*.md` for lab-authored
     entries with `status: preprint`, sorted newest first. Exclude stale archival
     preprints older than ~3 years unless the page notes active revision, and
     remove any paper whose status transitioned to `published`. If none exist,
     state that concisely rather than leaving stale placeholders.
   - **Flag-don't-guess (with dedupe):** When a committed grant or project page
     contains an unresolvable contradiction needing a human call (e.g., `planned`
     or `drafting` grant with a passed deadline, duplicate grant pages with
     conflicting deadlines, `scored-not-funded` grant contradicting a project
     page claiming funded/pending NoA), do **not** guess the resolution. Note:
     historical pre-award proposal prose inside a `status: funded` grant page
     (e.g., an ingested proposal or SoW labeled "draft" before funding was
     awarded) is provenance, not a contradiction. Check `reported_flags` against
     `git log -1 --format=%H -- <source_path>`:
     - If already recorded with the same `source_commit`, stay quiet.
     - If genuinely **new** (or `source_commit` advanced and contradiction
       remains), add/update its entry in `reported_flags` and include it once in
       the delivered report.

4. **Tier 3 — screen for durable derived domain candidates.**
   - Review `docs/rem-cycle/pulse.yaml` (`active_attention` and
     `connections_and_tensions`).
   - Only propose a new durable `RESEARCH.md` domain when a theme clears a high
     program-level bar:
     - Sustained across **≥30 days** in `pulse.yaml` (or anchored to an active
       explicit project/grant that has **no** home in either `## Active domains`
       or `## Active & upcoming funding`), AND
     - Represents a durable lab direction (grant/funding altitude), **not** a
       transient technique, single paper, or short-lived experiment, AND
     - Not already tracked in `proposed_tier3` as `pending` or `declined`.
   - Never write Tier 3 candidates into `RESEARCH.md`. Record new proposals in
     `proposed_tier3` (`status: pending`) and include them in the delivered
     report with proposed 3-line entry text and concrete vault links.

5. **Validate, update cursor, and close out via `git-ops`.**
   - Patch `RESEARCH.md` section by section. Verify:
     - Total line count is `< 200` lines.
     - Every `[[...]]` wikilink in `RESEARCH.md` resolves to an existing `.md`
       file on disk.
     - Header `Last refresh:` date is updated **only** if `RESEARCH.md` content
       actually changed.
   - Update `docs/research-refresh-state.yaml` (`last_run_at`, `last_commit` =
     pre-run `HEAD`, updated `reported_flags` / `proposed_tier3`) and close out
     through `skills/git-ops/SKILL.md` (staging **ONLY** `RESEARCH.md` and
     `docs/research-refresh-state.yaml`) whenever **any** of these is true:
     1. `RESEARCH.md` changed,
     2. new `reported_flags` or `proposed_tier3` were recorded, or
     3. committed `grants/` or `projects/` changes arrived since `last_commit`
        (`git log <last_commit>..HEAD -- grants/ projects/` is non-empty — so
        skipped artifacts are marked processed and not re-scanned every month).
   - If none of those three occurred, make **zero** file writes and **zero** git
     commits (do not create a churn commit merely to bump `last_run_at`).

6. **Deliver (silent by default on scheduled runs).**
   - **Scheduled cron run:**
     - If there are **zero new Tier 3 domain proposals** AND **zero new flags**,
       respond with exact literal `[SILENT]` (and nothing else — no commentary,
       no markdown wrapper). Routine Tier 1/2 syncs stay quiet in Telegram; git
       history is the audit trail.
     - If there is **≥1 new Tier 3 domain proposal** or **≥1 new flag**, output
       a crisp report containing only: brief 1-line summary of any Tier 1/2 sync
       committed, the new flag(s) needing a human call, and/or the new Tier 3
       candidate(s) with evidence links.
   - **On-demand waking request:** Always reply concisely in conversation with
     what changed (or confirm `RESEARCH.md` is already current), any new flags,
     and any Tier 3 candidates.

## Anti-patterns

- **Appending meeting chronicles into `RESEARCH.md`.** Tactical weekly/monthly
  momentum lives in `docs/rem-cycle/PULSE.md` and `projects/*.md`; `RESEARCH.md`
  rewrites domain state cleanly in place.
- **Keeping historical unfunded/dropped grants in `RESEARCH.md`.** Those stay in
  `grants/` where `grant-plan` and `brain-search` find them.
- **Re-nagging unresolved flags month after month.** Respect `reported_flags` +
  `source_commit` dedupe.
- **Writing into `docs/rem-cycle/_state.yaml` or relying on retired legacy
  rem-cycle queue, inbox, or decision files.**
- **Touching or staging uncommitted human drafts.** Only committed history feeds
  Tier 1, and only `RESEARCH.md` + `docs/research-refresh-state.yaml` are staged.
- **Combining `[SILENT]` with prose** on a scheduled no-op/routine run.
