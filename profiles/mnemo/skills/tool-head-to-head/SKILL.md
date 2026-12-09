---
name: tool-head-to-head
description: Use when comparing our implementation to one named tool.
triggers:
  - "what are we doing better than <tool>"
  - "what can we learn from <tool>"
  - "compare our implementation and <tool>"
  - "look at both our pipeline and <tool>"
  - "is <tool> doing something we should adopt"
---

# tool-head-to-head — our implementation vs one external tool

Single-tool head-to-head: OUR live implementation against a named OSS
tool, judged at source level, ending in a subjective verdict plus ranked
learnings. For surveying many tools across a domain, use
`tool-landscape-survey` instead; this skill is the one-tool deep dive.

The default assignment is analysis-only: learnings are proposals for the
user's acceptance, never code changes applied silently.

## Procedure

1. **Locate our live implementation first.** Find the owning repo and the
   package directory (recent `git log --oneline` across the working repos,
   then `find <repo> -name "<package>" -not -path "*/.venv/*"`). Read our
   spec/README plus the core modules before touching theirs.
   Pitfall: review documents in a working-docs/ tree are commentary on the
   code — comparing against them compares us to a description of us.
   Compare against code.
2. **Shallow-clone theirs** (`git clone --depth 1` into /tmp). The README
   sells breadth; only source shows what the code does. Skip ecosystem
   enumeration entirely.
3. **Read their modules analogous to ours.** In extraction/conversion code
   the numeric constants and bail-out thresholds ARE the design — quote
   them (values, file, rough line). Then read their test fixtures: fixtures
   reveal the real design target better than the README, and docstrings
   often state the honest scope limit. Invoice/receipt fixtures mean
   invoice-tuned heuristics, whatever the README claims about documents.
4. **Build the comparison on evidence axes** — output model, fidelity on
   our data, layout/extraction philosophy, provenance of model output,
   acquisition, integrity/security, performance — every axis grounded in a
   file:line or quoted constant from one of the two codebases. No axis
   without evidence.
5. **Verdict in three parts:**
   - where we're ahead, with the mechanism named;
   - where they're ahead, named plainly — a comparison that only flatters
     us is worthless;
   - learnings, each classified: ADOPT (bounded ephemeral use of their
     tool, with the boundary stated), TRANSPLANT (a technique to copy
     into our code — proposed, awaiting authorization), or VERIFY (a
     checkable question our code might already answer).
6. **Speed claims:** a converter that looks dramatically faster is usually
   doing no semantic work. Name the actual cost driver before calling
   anything faster, and check whether our architecture already made that
   trade deliberately.

## Rules

- VERIFY before proposing: grep/read our tree for the capability first.
  Proposing something we already have costs trust.
- Analysis-only means no code edits, installs, or dependency changes; end
  with proposals awaiting authorization.
- Distilled findings for tools already reviewed go in `references/`; extend an existing topic file before creating another.
