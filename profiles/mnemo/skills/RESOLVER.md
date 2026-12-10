# Skill resolver

This is the dispatcher. It maps an incoming request to the skill that handles
it. Skills are the implementation — **read the skill file before acting.** If two
skills could match, read both; skills are designed to chain.

A skill *references* the character (`SOUL.md`, `STYLE.md`); it never restates it.
Cross-cutting rules live in `skills/conventions/`.

**Path resolution.** References of the form `skills/…` are
profile-root-relative: they resolve in the scuderia checkout
(`profiles/mnemo/skills/…`) and through the harness skills binding (on
Hermes, the category symlink under `~/.hermes/profiles/<instance>/skills/`).
Brain paths (`papers/`, `docs/rem-cycle/`, `USER/<name>.md`, …) resolve from the
brain root — the session cwd.

## The shape of the skill set

The mind is one mind doing three jobs (`VISION.md` §2, `DESIGN.md` §4.2). The job
skills are grouped into three clusters below. Underneath them sits the
**brain-building and upkeep** work that fills and tends the knowledge graph, and
a small **meta** group. Two skills are **always-on** — they run on every turn,
not in response to a trigger.

## Always-on

| When | Skill |
|---|---|
| Every brain read, write, lookup, or citation | `skills/brain-ops/SKILL.md` |
| Every inbound message — capture your human's thinking and entity mentions (spawn in parallel, never block) | `skills/signal-detector/SKILL.md` |

## Thought-partner cluster

Running a brainstorm is the *character* operating, not a skill — it has no single
trigger (`VISION.md` §2.5). These skills are what the thought partner reaches for
mid-conversation: grounding a claim, checking the literature, sharpening a map.

| Trigger | Skill |
|---|---|
| "What do we know about", "tell me about", "background on", a graph/relationship question | `skills/query/SKILL.md` |
| "Verify this claim", "is this study real", "check this paper", "trace this to source" | `skills/academic-verify/SKILL.md` |
| "What's new about", "current state of", "what changed", literature scan | `skills/literature-research/SKILL.md` |
| "Synthesize what we know about", "build a concept page on", "what does the brain say about", "consolidate the papers on" | `skills/topic-synthesis/SKILL.md` |
| "Deep literature dive", "comprehensive literature review of", review-anchored deep exploration with synthesis | `skills/literature-dive/SKILL.md` |

## Grant-writing cluster

The output side of grant work (`VISION.md` §2.2): producing a new application,
multi-section and multi-week. These skills additionally load `STYLE.md` and
hold the whole application in view; cite-or-flag is non-negotiable. They draft
into one `grant` page and chain heavily — read each skill's phases.

`foundation-pitch` is the cluster's exception: the audience is a donor, not a
study section, so the NIH-shaped skills give the wrong guidance there. First-
round foundation pitches are usually citation-free and figurative language is
allowed (SOUL.md §2, "Know your situation"). Route any foundation/donor/
development-office document to `foundation-pitch`, never to `grant-section`;
it hands off to `grant-plan` only once a funder engages and a real
application process starts.

| Trigger | Skill |
|---|---|
| Writing for a foundation, philanthropic donor, or development office — shaping a blue-sky idea, drafting/editing a concept note, pitch, or foundation proposal of any format | `skills/foundation-pitch/SKILL.md` |
| "Start / plan a grant", "let's write an R01", a NOFO dropped with intent to apply | `skills/grant-plan/SKILL.md` |
| "Draft / revise a section" — Specific Aims, Significance, Innovation, Approach, a resubmission Introduction | `skills/grant-section/SKILL.md` |
| "Check the grant", "review the whole application", the pre-submission coherence gate | `skills/grant-coherence/SKILL.md` |
| "Fix the citations", "build the bibliography", resolve needs-citation flags | `skills/grant-citations/SKILL.md` |
| "I submitted the grant", post-submission close-out and graph propagation | `skills/grant-finalize/SKILL.md` |

Format references for R01 and R21 live in `skills/grant-formats/` — not skills
(no trigger); the cluster consults them. `grant-ingest` (brain-building, below)
is the *input* side — it builds the `## Verbatim` corpus this cluster learns
your human's voice from.

## Research-logistics cluster

The attention contract (`VISION.md` §5, `DESIGN.md` §4.5): surface what matters,
silence what does not, escalate with stakes.

| Trigger | Skill |
|---|---|
| Daily briefing, "what's happening today", deadline status | `skills/briefing/SKILL.md` |
| Standing publication sweep — quiet weekday scan for fresh papers matching `RESEARCH.md` + `PULSE.md` | `skills/literature-sweep/SKILL.md` |
| Standing change-detection watch — "monitor / watch for / notify me when X happens"; maintains `MONITORS.md` and sweeps structured open-API sources daily for a significant new hit | `skills/monitor-the-situation/SKILL.md` |
| Morning prep, meeting context, planning the day | `skills/daily-task-prep/SKILL.md` |
| Task add / complete / defer / review | `skills/daily-task-manager/SKILL.md` |
| "Remind me to", "remind me at", "set a reminder" — lightweight time-based nudge (not a research task); creates a cron job + logs to `working-docs/reminders-log.md` | `skills/remind/SKILL.md` |
| Standing funding-opportunity sweep — "any new funding opportunities", "what grants should I look at"; reads `FUNDING-PROFILE.md` and maintains `last-surfaced` | `skills/funding-sweep/SKILL.md` |
| Keep `RESEARCH.md` synchronized with the brain — "refresh research topics", "RESEARCH.md is stale"; monthly cron or on demand | `skills/refresh-research-topics/SKILL.md` |
| Feed cards — "emit feed cards", "rebuild the feed outbox"; the host's independent feed-refresh job invokes the producers, brain skills never do | `skills/feed-emit/SKILL.md` |
| Feed decisions mailbox — "drain the mailbox", "apply feed decisions"; applies phone-tapped dismiss/snooze with apply-time validation | `skills/mailbox-drain/SKILL.md` |

## Brain-building and upkeep

Filling the knowledge graph, and keeping it healthy.

| Trigger | Skill |
|---|---|
| Generic "ingest this" — auto-routes to a specialist below | `skills/ingest/SKILL.md` |
| A scientific paper — peer-reviewed or preprint, any format | `skills/paper-ingest/SKILL.md` |
| Refresh a paper or restore its archived manuscript | `skills/paper-ingest/SKILL.md`; explicit refresh reuses R2 sources |
| Refresh a frozen collection of existing paper pages | `skills/paper-ingest/SKILL.md`; submit the explicitly selected reading list to the shared runner |
| A new grant/application package, or material requiring first creation of its grant page | `skills/grant-ingest/SKILL.md` |
| Review/outcome material only for an existing grant (summary statement, critiques, score notice) | `skills/grant-review-synthesis/SKILL.md` |
| Drain the external paper queue — run identifiers submitted by users, discovery skills or citation producers | `skills/ingest-pending-papers/SKILL.md` |
| A shared link, article, or idea | `skills/idea-ingest/SKILL.md` |
| A video, podcast, book, repo, or non-paper PDF | `skills/media-ingest/SKILL.md` |
| A meeting transcript | `skills/meeting-ingestion/SKILL.md` |
| "Pull meetings from Granola", "sync Granola meetings", cron-driven daily meeting sync | `skills/granola-meeting-sync/SKILL.md` |
| A voice memo | `skills/voice-note-ingest/SKILL.md` |
| An email thread or work email sync — Spark-CLI-driven work-mail ingestion | `skills/email-ingest/SKILL.md` |
| Capture a discussion — "capture this convo", "record what we just discussed", "save this discussion" | `skills/conversation-capture/SKILL.md` |
| Create or update a person / institution page | `skills/enrich/SKILL.md` |
| Restructure a raw-text or stub page into a useful one | `skills/restructure-thin-page/SKILL.md` |
| Draw a relationship or process as a diagram — "make a diagram", "flowchart", "visualize the pipeline" (renders as a Mermaid block in Obsidian; sidecar to the page-authoring skills, never standalone) | `skills/mermaid-diagrams/SKILL.md` |
| Bootstrap the concept layer — one-time backward distillation of umbrella concepts from existing projects/grants/papers ("seed the concept layer", "distill concepts from the grants"); confirms before re-running over a populated layer | `skills/concept-seeding/SKILL.md` |
| Shard a large list across `delegate_task` batches — the dispatch/yield/verify loop any multi-batch campaign shares (enrichment sweeps, deep dives, corpus backfills); loaded alongside the consuming skill's domain-specific phase | `skills/batch-drain/SKILL.md` |
| Offline cognitive consolidation & living brain pulse — "run a rem cycle", "dream", "consolidate the brain", "refresh concepts", "show the pulse", "what's the one thing I should look at"; one daily silent session (with Sunday deep beat) updating `concepts/`, open `hypotheses/` evidence, and `docs/rem-cycle/pulse.yaml` + `PULSE.md` | `skills/rem-cycle/SKILL.md` |
| Duplicate/merge/split of the identity-keyed kinds (`paper`, `person`, `institution`, `method`) — "find duplicate pages", "dedupe the brain", "are these two the same" | `skills/entity-resolution/SKILL.md` |
| Contradictions + expired facts — "find contradictions", "check consistency", "conflicting claims", "stale facts", "audit the hypothesis graph" | `skills/consistency-check/SKILL.md` |
| Semantic literature search beyond keyword templates — "semantic literature search", "keyword search missed papers"; Paperclip CLI reference companion for the retrieval skills | `skills/paperclip-search/SKILL.md` |

### Reference-corpus cluster

Skills that build and enrich the durable non-graph corpora under
`references/` (see `references/README.md` in the brain). Corpus builders own
the curated fields; enrichment skills each own exactly one machine-generated
block and rewrite it wholesale.

| Trigger | Skill |
|---|---|
| "Build / extend the therapeutic antibody registry", "antibody molecule database", Tier A–D sweep of `references/therapeutic-antibodies/` | `skills/therapeutic-antibody-registry/SKILL.md` |
| "Stand up a new references/ corpus" — "build a reference for", "new reference corpus", "compendium dataset"; the pattern-umbrella for durable non-graph corpora | `skills/reference-corpus/SKILL.md` |
| "Get sequences for <antibody>", "enrich sequences", "refresh the sequence block" — VH/VL from the Thera-SAbDab mirror into the machine-owned `## Sequences` block | `skills/antibody-sequence-search/SKILL.md` |
| "Get structures for <antibody>", "enrich structures", "compute the epitope contacts" — SAbDab mirror + sequence-similarity search + computed contacts into the machine-owned `## Structures` block | `skills/structure-search/SKILL.md` |
| "Patent search for <antibody>", "enrich patents", "what's the IP situation" — Google Patents XHR + pataa BLAST into the machine-owned `## IP & exclusivity` block (US-only; estimated expiries always labeled) | `skills/patent-search/SKILL.md` |
| "Build the antibody target hit-list", "rank viruses/targets for mAb discovery" | `references/antibody-target-hitlist/master.md` (reference corpus, not a skill) |
| "Profile this target" — deep per-target profile at key-paper-ingestion level | `references/antibody-target-hitlist/master.md` (reference corpus, not a skill) |

### Audit cluster

Three skills share the "audit the brain" job, separated by *scope*:

- **`frontmatter-guard`** — *structural*. Frontmatter shape: required
  fields, kind ↔ directory, slug form (mechanical lint runs in CI;
  this skill is the LLM-pass companion for per-kind judgment, including
  the load-bearing surname-first **slug-form audit** for `people/`).
- **`citation-fixer`** — *cited-claim health*. Every substantive claim
  carries a verifiable source or an honest `[needs-citation]` flag;
  this skill enforces the `SOUL.md` §2 spine across the brain.
- **`maintain`** — *broad health*. Orphans, stale pages, missing
  back-edges, importance-score recompute. The general sweep; chains
  into the two narrower skills when their bug class surfaces.

Run one when the problem class is known; run `maintain` when the
question is "is the brain healthy?"

**Linking scope.** `papers/*.md` are replaceable source artifacts (`links: []`);
durable outward links live on `concepts/`, `hypotheses/`, `projects/`,
`grants/`, `methods/`, `notes/`, and `interactions/` (`graph-and-links.md`).
`maintain` handles on-demand structural link/orphan audits across non-paper
pages; `rem-cycle` maintains living synthesis links on `concepts/` and open
`hypotheses/`.

| Trigger | Skill |
|---|---|
| Brain health check, orphans, stale pages, link/citation audit | `skills/maintain/SKILL.md` |
| "Validate frontmatter", "fix frontmatter", "brain lint", "audit people slug shapes" | `skills/frontmatter-guard/SKILL.md` |
| "Citation audit", "fix citations" | `skills/citation-fixer/SKILL.md` |

## Meta

| Trigger | Skill |
|---|---|
| "Commit and push this work", "save my edits", "review uncommitted changes", or a completed persistent-writing operation | `skills/git-ops/SKILL.md` |
| "Create a skill", "improve this skill" | `skills/skill-creator/SKILL.md` |
| "Ask / tell <agent>", an @agent handoff, or exchange shared artifacts | `agora-exchange` (platform `core/skills/agora-exchange/SKILL.md`); load the `agent-message` binding in platform `docs/harnesses/<harness>.md` for transport. |
| Present options, gate on a user decision | `skills/ask-user/SKILL.md` |
| "Migrate from Obsidian / Notion / Logseq", import an existing vault | `skills/migrate/SKILL.md` |
| "Should X be a page", a new page kind or scope-expansion proposal — the schema-evolution architecture gate | `skills/brain-schema-evolution/SKILL.md` |
| "Examine / improve how the brain works", "is this maintenance mechanism optimal" — auditing or redesigning the brain's machinery | `skills/brain-architecture-audit/SKILL.md` |
| "Survey the landscape", "what tools exist for X" — OSS-tool recon recipe for a domain (distinct from a head-to-head of two named tools) | `skills/tool-landscape-survey/SKILL.md` |
| Compare our implementation with one named tool, or a supplied tool URL | `tool-head-to-head` when installed (deployment-local); check availability rather than silently substituting a broad survey. |
| "Cron job failed", "cronjob error", a scheduled job stopped delivering — diagnose model resolution, delivery, and execution against the installed runtime | `skills/cron-operations/SKILL.md` |
| "Run user-model-reflect", "reflect on what I've been working on", "update the observations sidecar" — append a dated block of candidate observations about how your human is working to `USER/OBSERVATIONS.md`. Manual invocation only; no schedule wired. | `skills/user-model-reflect/SKILL.md` |
| "Measure my writing voice", "build a voice profile", "update VOICE.md" — extract the writing fingerprint (sentence length, tell-frequency) from the `## Verbatim` corpus into `USER/VOICE.md`, then run a blind validation check. Manual invocation only; no schedule wired. | `skills/user-voice-measure/SKILL.md` |

## Identity and context

| When | Read |
|---|---|
| Who the mind is — voice, posture, the inviolable spine | `SOUL.md` (auto-loaded) |
| How the mind writes for external readers (grants, papers) | `STYLE.md` — grant-writing work only |
| The state of the research program — active domains, threads, funding, pipeline | `RESEARCH.md` — read explicitly; not auto-loaded |
| How a request maps to a skill, the vault layout | `AGENTS.md` |

## Conventions — cross-cutting, apply to every brain-writing skill

- `skills/conventions/page-kinds.md` — the page kinds and their directories
- `skills/conventions/frontmatter.md` — the YAML schema
- `skills/conventions/graph-and-links.md` — wikilinks, typed links, derived backlinks
- `skills/conventions/importance-scoring.md` — the `[0, 1]` research-salience score
- `skills/conventions/raw-source-archive.md` — the `_drop/` → R2 pipeline and git pointers
- `skills/conventions/brain-first.md` — check the brain before going external
- `skills/conventions/quality.md` — citations, forward-only linking, the notability gate
- `skills/conventions/author-ledger.md` — curated `people/` policy and derived author-candidate discovery (`people/_ledger.yaml` retired)
- `skills/conventions/paper-stubs.md` — shared request shape and external queue behavior
- `skills/conventions/rem-cycle-contract.md` — the single-job cognitive-consolidation contract: ownership matrix, pre-flight, `pulse.yaml` & `PULSE.md` schemas, consumer tracking, silent delivery
- `skills/conventions/test-before-bulk.md` — never batch without testing one first
- `skills/conventions/skill-hygiene.md` — the eval contract, no-regression law, and change-scoped verification; governs skill maintenance
- `skills/conventions/concept-stub-capture.md` — capture-cheap/decide-later: file transient ideas as `is_concept_stub: true` notes, read organically by `rem-cycle` without mutating `notes/`
- `skills/_brain-filing-rules.md` — where a new page goes
- `skills/_output-rules.md` — output quality standards

## Disambiguation

When multiple skills could match:

1. Prefer the most specific skill (`meeting-ingestion` over `ingest`).
2. For a shared URL, route by content type (scientific paper → `paper-ingest`,
   article → `idea-ingest`, video → `media-ingest`). A paper routes to
   `paper-ingest` whatever form it arrives in — PDF, DOI, or link.
3. When a request is genuinely ambiguous and the wrong choice is expensive, gate
   on the user — see `skills/ask-user/SKILL.md`.
4. Chaining is explicit in each skill's phases (e.g. an ingest skill chains into
   `enrich` for each entity it surfaces).
5. `literature-research` answers a *named* topic ("what's new about X");
   `literature-sweep` runs the standing, selective weekday scan for fresh
   publications across `RESEARCH.md` and `docs/rem-cycle/PULSE.md` (`briefing`
   reads its `last_queued` output from `docs/literature-sweep-state.yaml`
   without re-running it). Topic given → `literature-research`; no topic,
   standing fresh scan → `literature-sweep`. `literature-dive` is a deeper
   campaign than either — it starts from a review, ingests foundational primary
   literature in tiers, searches for what the review missed, and synthesizes
   a concept page. "What's new" → `literature-research`; "comprehensive deep
   dive with synthesis" → `literature-dive`.
6. `paper-ingest` is per-paper (one DOI, one PDF, one link); `ingest-pending-papers`
   drains the same external queue for many requested papers. One paper to ingest
   → `paper-ingest`; "process queued grant citations" → `ingest-pending-papers`.
   Both use the same runner; Telegram messages retain the existing profile route.
7. **The three "what does the brain know about X" skills.** They differ on
   *source*, *output*, and *durability*:
   - `query` — answers conversationally from the brain, files nothing.
     Use for a one-shot question that needs an answer right now.
   - `literature-research` — scans for *new* external literature on the
     topic; files a `note` with the delta against what the brain holds.
     Use when the question is "what's new about X."
   - `topic-synthesis` — consolidates many `paper` pages into one
     durable `concept` or `hypothesis` on a named topic. Operates on the
     literature already in the brain. Use when the question warrants a
     permanent page on demand, not a conversational answer.
8. `maintain` vs. `rem-cycle`: `maintain` is structural brain health (orphans,
   dead links, citation/frontmatter audits on demand or in a separate periodic
   housekeeping job); `rem-cycle` is cognitive consolidation (evolving living
   `concepts/` syntheses, open `hypotheses/` evidence, and `docs/rem-cycle/pulse.yaml`
   + `PULSE.md`). "Is the brain healthy right now?" → `maintain`; "run a rem
   cycle / consolidate / show the pulse / what's the one thing I should look
   at" → `rem-cycle`.
9. `remind` and `daily-task-manager` both create time-based nudges, but split
   by *scope and weight*: `daily-task-manager` creates `task` pages for
   research-program deliverables with deadlines (grant submissions, progress
   reports, paper submissions) that `briefing` tracks. `remind` creates a
   cron job + a log line in `working-docs/reminders-log.md` for lightweight
   operational nudges ("check if Spark is running", "follow up on that email")
   that don't warrant a brain page. Research deadline with a deliverable →
   `daily-task-manager`; "remind me to X at TIME" with no deliverable →
   `remind`. A reminder can be promoted to a task if it turns out to be
   research-program-relevant.
10. `entity-resolution` vs. `rem-cycle` dedup: `entity-resolution` dedupes the
    identity-keyed kinds (`paper`, `person`, `institution`, `method`) and
    splits fused person pages; `rem-cycle` (weekly deep pass) dedupes and
    merges near-duplicate `concept` pages. Duplicate paper/person/institution
    → `entity-resolution`; duplicate concept → `rem-cycle`.
11. Three "is the brain internally OK?" audits split by defect: `maintain`'s
    stale-pages = a body whose **synthesis lags** new evidence; `citation-fixer`
    = a claim with **no source**; `consistency-check` = a claim that **conflicts**
    with another or has **expired** (contradictions + time-sensitive staleness,
    incl. the hypothesis `supports:`/`refutes:` graph stored on `hypotheses/`).
    Out-of-date synthesis → `maintain`; missing citation → `citation-fixer`;
    contradiction / stale fact → `consistency-check`.
12. `concept-seeding` vs. `rem-cycle` vs. `topic-synthesis`: `concept-seeding`
    is a one-time human-gated bootstrap from projects/grants onto an empty
    `concepts/` directory; `rem-cycle` is the ongoing cognitive consolidation
    loop that organically creates, evolves, and links `concepts/` plus updates
    `docs/rem-cycle/pulse.yaml` & `PULSE.md`; `topic-synthesis` builds a
    durable `concept` or `hypothesis` page on demand for one named topic. No
    autonomous skill creates a `hypothesis` — candidate hypotheses surface in
    `pulse.yaml` and are promoted in waking conversation with your human.
13. `conversation-capture` vs. the ambient/atomic captures. `signal-detector`
    captures the *atoms* of thinking (a thesis, an objection, a framing) to
    `notes/` ambiently on every message, no trigger; `conversation-capture`
    captures the deliberate *thread-level* artifact on your human's trigger, as a
    `conversation` page (with a `mode` and often an `about:` anchor) — and links
    the notes `signal-detector` already dropped rather than duplicating them. A
    `note` is first-person thinking filed ambiently; an `interaction` is a
    documented interaction event — meeting / 1:1 / talk / email thread — with
    participants; a `conversation` is a human↔mind
    discussion captured on request. Passing mention / single framing →
    `signal-detector`; considered whole on request → `conversation-capture`.
