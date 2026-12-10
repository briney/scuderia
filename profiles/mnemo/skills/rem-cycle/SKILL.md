---
name: rem-cycle
description: >
  Offline cognitive consolidation ("dreaming") — one cohesive daily session
  (with a weekly Sunday deep beat) that digests active signals, evolves living
  domain syntheses in concepts/, appends verified evidence to open hypotheses/,
  and updates docs/rem-cycle/pulse.yaml and PULSE.md for downstream digests,
  podcasts, sweeps, and waking chat. Runs silently on a pinned trusted frontier
  model, or on demand ("run a rem cycle", "dream", "consolidate the brain",
  "show the pulse", "what's the one thing I should look at").
triggers:
  - "run a rem cycle"
  - "dream"
  - "consolidate the brain"
  - "refresh concepts"
  - "show the pulse"
  - "what's the one thing I should look at"
  - "what connections did rem-cycle find"
eval_contract:
  goal: Consolidate newly arrived active vault signals into living concept syntheses, open-hypothesis evidence, and a validated pulse.yaml/PULSE.md state without modifying read-only surfaces.
  dimensions:
    - "PERMISSIONS — writes only concepts/, open hypotheses/ evidence, and docs/rem-cycle/{_state.yaml,pulse.yaml,PULSE.md}"
    - "GROUNDING — every synthesized claim and pulse entry cites real vault sources and preserves verbatim human quotes"
    - "STATE_INTEGRITY — pulse.yaml passes render_pulse.py (preserving existing surfaced_in/used_in tags) and touched pages pass lint-frontmatter.py"
    - "SCOPED_CLOSEOUT — commits only run-owned files prefixed rem-cycle(daily|deep): without sweeping unrelated working-tree edits"
  hard_fails:
    - Modifying papers/, USER/, SOUL.md, STYLE.md, RESEARCH.md, grants/, projects/, notes/, interactions/, methods/, people/, institutions/, tasks/, or conversations/.
    - Dropping or resetting existing consumer surfaced_in / used_in tags in docs/rem-cycle/pulse.yaml.
    - Writing uncited claims, inventing quotes, or performing external web fetches.
    - Committing without passing render_pulse.py and scoped lint-frontmatter.py.
---

# rem-cycle — offline cognitive consolidation ("dreaming")

`rem-cycle` is the brain's cognitive consolidation pass. Rather than doing
structural janitor work (which belongs in upstream ingestion tools and a
separate periodic maintenance job), `rem-cycle` spends focused frontier-model
compute to synthesize new knowledge, strengthen durable cross-vault
connections, and maintain a living meta-knowledge state (`docs/rem-cycle/pulse.yaml`
+ `PULSE.md`) that downstream producers — podcasts, interest-matched digests,
sweeps, and waking conversations — read on their own cadence.

> **Conventions:** `skills/conventions/rem-cycle-contract.md` (ownership
> matrix, `pulse.yaml` & `_state.yaml` schemas, consumer tracking, silent
> delivery), `skills/conventions/synthesis-layer-pages.md` (living concept
> anatomy, `## Shifts` compaction, organic creation bar),
> `skills/conventions/graph-and-links.md` (replaceable `papers/` vs. durable
> outward edges), `skills/conventions/frontmatter.md`, `skills/conventions/quality.md`
> (cite-or-flag, verbatim human quotes), `skills/brain-ops/SKILL.md`,
> `skills/git-ops/SKILL.md`. Character: `SOUL.md`.

## Capabilities

- **Required:** `brain-read`, `brain-search` (semantic + keyword cross-vault
  retrieval), `brain-write` (within write boundary below), `git-ops` (scoped
  commit & push).
- **Offline invariant:** Zero external network/web fetches. Everything
  synthesized comes from committed vault pages (plus the local pre-flight
  briefing packet).

## Strict write boundary

`rem-cycle` may **ONLY** create or modify:

1. `concepts/*.md` and `concepts/README.md`
2. Existing `status: open` pages in `hypotheses/*.md` — **append verified
   evidence only** (`supports:`/`refutes:` + dated cited entry under
   `## Evidence` / `## Log`; never auto-create, promote, or kill a hypothesis)
3. `docs/rem-cycle/pulse.yaml`, `docs/rem-cycle/PULSE.md` (via `render_pulse.py`),
   and `docs/rem-cycle/_state.yaml`

**Strictly read-only (never edit in `rem-cycle`):** `papers/`, `USER/`,
`SOUL.md`, `STYLE.md`, `RESEARCH.md`, `grants/`, `projects/`, `notes/`,
`interactions/`, `methods/`, `people/`, `institutions/`, `tasks/`,
`conversations/`.

## Scheduled consolidation flow

A scheduled run receives the stdout of `skills/rem-cycle/scripts/preflight.py`
injected directly at the top of the prompt (showing `mode: daily` or
`mode: deep`, `head_commit`, `quiet_day`, `active_non_papers`,
`explicit_papers`, `overflow_to_defer`, `background_papers`, durable context
snapshot, and current `pulse.yaml`). If run on demand without pre-flight
injection, invoke `skills/rem-cycle/scripts/preflight.py --vault <vault>` first
(passing `--paper-queue-db` when configured).

### 1. Quiet-day short-circuit

If `quiet_day: true` in the pre-flight header (`mode: daily`, zero explicit or
deferred papers, zero active non-paper changes, fewer than 3 background papers):

- Make **zero file writes and zero git commits** and exit cleanly immediately.
- Do **not** advance `_state.yaml → last_commit` on a quiet night — leaving the
  cursor unchanged both prevents empty quiet-night commit loops and lets 1–2
  background papers accumulate naturally across nights until a real active run
  or Sunday `mode: deep` sweep processes them.

### 2. Read newly arrived active signals

- Read every listed file in `active_non_papers` (`interactions/`, `notes/`,
  `grants/`, `projects/`, `hypotheses/`, `conversations/`, `methods/`) in full.
- Read every listed file in `explicit_papers`: read frontmatter + `## Summary`
  (`Context`, `Approach`, `Findings`, `Limitations`, `Analysis`). Do **not**
  read the multi-page `## Full manuscript text` unless verifying a specific
  quoted number or claim (`quality.md`).
- **Weight active attention accurately:** `explicit_papers` (requested/dropped
  by your human or active skills) plus `active_non_papers` drive
  `active_attention` and emerging trends. Scan `background_papers` titles only
  as low-weight context — engage a background paper only if ≥3 background
  papers cluster around an active thread or a title directly bears on an active
  concept, project, grant, or open hypothesis.

### 3. Explore cross-vault connections

Use `brain-search` and `brain-read` to follow real intellectual threads across
the vault: check how new findings bear on active `projects/`, `grants/`,
existing `concepts/`, open `hypotheses/`, open concept stubs in `notes/`, and
prior `interactions/` or `papers/`. Look specifically for:

- **Tensions / collisions** (new evidence challenging a grant aim, project
  assumption, or concept thesis)
- **Bridges / convergences** (two separate threads, meetings, or methods
  silently informing each other)
- **Opportunities / candidate hypotheses** (falsifiable bets ripe for waking
  discussion — surface in `pulse.yaml`, never auto-mint into `hypotheses/`)

### 4. Evolve `concepts/` and `concepts/README.md`

- **Update existing concepts genuinely moved by new evidence:**
  - Append concise, dated, cited entries to `## Shifts` (deduped on
    `(concept, source)`) and add outward `links:` to the grounding
    `papers/<slug>` / `interactions/<slug>` and sibling `related_concepts:`.
  - Refresh `## Thesis`, `## Frontier`, and `## Open questions` whenever new
    evidence substantively moves the picture, updating `thesis_updated: YYYY-MM-DD`.
  - **Compact `## Shifts` after integration:** once older shifts are folded
    into `## Thesis` / `## Frontier` (with citations preserved in prose and
    paper slugs preserved in `links:`), trim integrated entries so `## Shifts`
    retains unintegrated entries plus at most the ~5–8 most recent integrated
    entries.
  - Preserve every verbatim human quote (`>` blocks and `[Source: your-human, ...]`)
    untouched. Never write retired legacy frontmatter (`tier`, `tier_label`,
    `tier_basis`, `tier_updated`, `mention_count`, `first_mention`,
    `last_mention`, `last_swept`).
- **Organically create a new `concepts/<slug>.md`:**
  - Only when a cross-cutting theme clears the creation bar: grounded in **≥2–3
    independent active sources** (e.g., multiple explicit papers, meeting +
    papers, or active project/grant + papers) and genuinely reusable across
    threads — never for a one-off paper or narrow single-target dump.
  - Author the clean canonical 4-section body (`Thesis`, `Frontier`,
    `Open questions`, `Shifts`), target **~60–150 lines**, clean frontmatter
    (`kind: concept`, `slug`, `title`, `importance`, `status: active`,
    `thesis_updated`, `related_concepts`, `links`, `tags`), linking forward to
    contributing `papers/`, `interactions/`, and `notes/` (without mutating
    `notes/`).
- **Weekly deep beat (`mode: deep` — Sundays or ≥7d since `last_deep_run`):**
  - Run all daily steps above, **plus** zoom out over the past 7–14 days of
    `active_attention`, active `projects/` and `grants/`, open concept stubs in
    `notes/`, and existing `concepts/`:
    1. Crystallize multi-day emerging themes into new `concepts/` pages. When
       merging a duplicate concept, fold its content, aliases, and links into
       the canonical `concepts/<canonical>.md` and convert the duplicate into a
       short `status: dormant` + `superseded_by: concepts/<canonical>` redirect
       stub rather than deleting it or editing read-only `projects/`/`grants/`/
       `hypotheses/` inbound references.
    2. Refresh any concept whose accumulated `## Shifts` have outrun its
       `## Thesis` / `## Frontier`, compacting integrated shifts.
    3. Hunt higher-order cross-vault connections/tensions across projects,
       grants, concepts, and hypotheses.
    4. Curate and prune `pulse.yaml` for the week ahead (cool/prune stale
       attention >45d inactive unless anchored to an active grant/project; mark
       superseded/resolved connections; refresh `deep_dive_candidates`).
- **Update `concepts/README.md`** whenever concepts are created, merged, or
  reorganized — a clean topical index + brief `## Genealogies` list (no tier
  math or inbound paper counts).

### 5. Append verified evidence to open `hypotheses/` (when applicable)

If a newly read paper or meeting directly supports or refutes an existing
`status: open` page in `hypotheses/*.md`:

- Add the source slug (`papers/<slug>` or `concepts/<slug>`) to its
  frontmatter `supports:` or `refutes:` list (deduped).
- Append one dated, cited line under `## Evidence` or `## Log`.
- Never auto-create, promote, or kill a hypothesis page.

### 6. Update `docs/rem-cycle/pulse.yaml`

Read existing `docs/rem-cycle/pulse.yaml` and update it in place while strictly
preserving every existing consumer tracking tag (`surfaced_in` and `used_in`):

- **`active_attention`** (max 15): update themes, `velocity` (`rising` |
  `steady` | `cooling`), `last_active`, `explicit_signals_30d`, `summary`, and
  `anchors` weighted toward explicit activity.
- **`connections_and_tensions`** (max 25 `status: active`): add only genuinely
  high-signal, non-duplicate insights (`tension` | `bridge` | `convergence` |
  `opportunity` | `candidate_hypothesis`), grounded with concrete vault
  `sources`, `salience` (`high` | `medium`), and `surfaced_in: []` on new
  entries.
- **`deep_dive_candidates`** (max 10 unused): maintain ready fuel (`single_paper`
  or `trending_cluster`) for weekly/biweekly podcasts or briefings, with
  `used_in: []` on new entries.
- **`recent_graph_moves`** (max 50, rolling ~14d): record each concept creation,
  thesis refresh, shift log, concept merge, or hypothesis evidence append.

### 7. Deterministic validation & scoped closeout

Run every check before committing — never skip a gate:

1. **Validate & render pulse:**
   ```bash
   python3 <scuderia>/profiles/mnemo/skills/rem-cycle/scripts/render_pulse.py --vault <vault>
   ```
   Fix any validation error until exit code is `0` and `docs/rem-cycle/PULSE.md`
   is atomically refreshed.
2. **Scoped frontmatter lint (when ≥1 existing graph page was created or modified):**
   ```bash
   python3 <scuderia>/core/tools/lint-frontmatter.py --instance <vault> --paths <existing_touched_concepts_or_hypotheses_md>
   ```
   Pass only existing `.md` files created or modified under `concepts/` or
   `hypotheses/` (skip this step on pulse-only runs where no graph page changed,
   and never pass deleted file paths). Must return `0 error(s)`.
3. **Update `docs/rem-cycle/_state.yaml`:**
   - `schema_version: 1`
   - `last_run_at`: current ISO-8601 timestamp
   - `last_run_mode`: `daily` or `deep`
   - `last_commit`: the `head_commit` SHA from the pre-flight header (remember:
     `preflight.py` excludes `rem-cycle(` commits so this run's closeout commit
     will not re-trigger the next run)
   - `last_deep_run`: today's `YYYY-MM-DD` if `mode == deep`, otherwise preserve
     prior value
   - `deferred_papers`: exact `overflow_to_defer` list from pre-flight (or `[]`)
   - `recent_runs`: append compact run summary (`date`, `mode`, `quiet`,
     `explicit_papers`, `active_non_papers`, `concepts_touched`,
     `connections_added`), keeping the rolling last 14 entries.
4. **Scoped commit & push via `git-ops`:**
   - Stage **only** the exact files modified or created by this run (never
     `git add -A`; preserve unrelated human edits in the working tree).
   - Commit subject MUST start with `rem-cycle(daily):` or `rem-cycle(deep):`
     followed by a concise summary of actual moves.
   - Push to remote via `git-ops`. If push fails, keep the valid local commit
     intact and report the publication block clearly.

## Waking / standalone usage

- **"Show the pulse" / "what's the one thing I should look at" / "what connections did rem-cycle find":**
  Read `docs/rem-cycle/PULSE.md` (and `pulse.yaml` if filtering unsurfaced
  `high`-salience connections). Present the highest-leverage unsurfaced
  connection or rising attention theme directly in conversation — concise,
  grounded in vault links, no padding.
- **"Run a rem cycle" / "consolidate the brain" / "refresh concepts":**
  Run `skills/rem-cycle/scripts/preflight.py --vault <vault>` (passing
  `--mode deep` if your human asked for a deep pass), execute steps 2–7 above,
  and summarize concisely what moved.

## Anti-patterns

- Mutating `papers/`, `grants/`, `projects/`, `notes/`, `RESEARCH.md`, or
  `USER/` during `rem-cycle`.
- Treating bulk reference-chain `background_papers` as active research-interest
  signals without clear clustering or active-thread relevance.
- Leaving `## Shifts` uncompacted after refreshing `## Thesis` / `## Frontier`,
  or writing retired `tier`/`mention_count`/`last_swept` frontmatter fields.
- Dropping existing `surfaced_in` or `used_in` consumer tags in `pulse.yaml`.
- Performing external web/API fetches during offline consolidation.
- Running `git add -A` or sweeping unrelated working-tree edits into a
  `rem-cycle` commit.
