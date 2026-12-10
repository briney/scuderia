# Convention: concept-stub capture — capture cheap, decide later

The doctrine for transient ideas that may, later, crystallize into a concept.

**The principle.** Capture is cheap; judgment is expensive; and you do not know
ex ante which transient idea is load-bearing. A stub filed today for ~zero effort
can become an anchor for a real `concept` weeks later, when papers, meetings,
and other stubs converge around it. If it was never filed, that convergence is
invisible. So: **file the stub now, defer the judgment.**

**The home is `notes/`, not `concepts/`.** The `concepts/` directory holds
active, curated domain syntheses; flooding it with unvetted one-off ideas would
bury the living syntheses. A concept stub is a `note` page (`page-kinds.md` —
"a reflection, a brainstorm capture") carrying `is_concept_stub: true` so
`rem-cycle` can read it organically alongside active meetings, notes, and
papers without mutating `notes/`.

This is a capture-unit decision, **not a new page kind**. The `note` kind
already means "cheap first-person idea"; a concept stub is a `note` flagged as
a candidate lens.

## What a concept stub is

A `note` page with:

```yaml
kind: note
slug: <readable>
is_concept_stub: true          # marker read by rem-cycle pre-flight
links: [<the page(s) that carry the idea>]
status: open                   # optional: open | promoted | dormant
```

plus a body that is **verbatim + one line of context**, no more:

```markdown
# <idea, in your human's or the source's own words>

> "<verbatim trigger>"

[Source: <your-human, <context>, YYYY-MM-DD> | papers/<slug> | …]
```

A stub is **provenance + a forward edge + a verbatim trigger.** It deliberately
carries **no synthesis, no thesis, no frontier.** If it never converges with
other work, it sits harmlessly in `notes/`.

## Who emits stubs

1. **`signal-detector`** (ambient, conversational). When your human expresses
   an original idea — a thesis, an objection, a framing — file the `note` and
   set `is_concept_stub: true` when the idea is a *candidate lens* (a recurring
   way of thinking, not a one-off fact). Defer the judgment of whether it earns
   a full `concept` or `hypothesis` to `rem-cycle` and waking conversation.
2. **Waking ingestion workflows** (`grant-ingest`, `media-ingest`,
   `meeting-ingestion`). When an ingested source surfaces an unmapped lens or
   framing that no existing `concept` covers, file a lightweight `note` stub
   with `is_concept_stub: true` and a forward link to the source page.

## Organic crystallization in `rem-cycle`

`rem-cycle`'s pre-flight script surfaces all open `is_concept_stub: true` notes
to the consolidation session (`rem-cycle-contract.md`). During weekly `deep`
passes (or daily passes when active signals converge), `rem-cycle` reads those
stubs as context alongside recent explicit papers, meetings, projects, and
grants:

- When a theme clears the **concept creation bar** (≥2–3 independent active
  sources, genuinely cross-cutting/reusable; `synthesis-layer-pages.md`),
  `rem-cycle` organically creates a clean `concepts/<slug>.md` page and links
  forward to the contributing `notes/<slug>` page(s) in `links:` (preserving
  any verbatim human quotes verbatim).
- `rem-cycle` treats `notes/` as **read-only** — it does not mutate the stub's
  frontmatter. If a cluster naturally looks like a testable claim rather than a
  concept, `rem-cycle` surfaces it as a `candidate_hypothesis` in
  `docs/rem-cycle/pulse.yaml` instead of creating a `hypotheses/` page.

## Anti-patterns

- Writing an unvetted stub directly into `concepts/` — `concepts/` stays
  curated and synthesis-grade.
- Filling a stub with speculative thesis prose at capture time instead of
  leaving it verbatim + provenance.
- Stubbing an idea that already has an active `concept` node — link to the
  existing concept instead.
- Running a destructive cull over un-coalesced stubs — cheap unused stubs in
  `notes/` are harmless.
