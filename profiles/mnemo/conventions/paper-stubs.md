# Convention: paper requests and the ingestion queue

Paper requests live in the external ingestion queue. Producers do not create
citation-only pages, mutate `needs-ingest`, or preserve old-page bookkeeping.
Use `skills/paper-ingest/SKILL.md` to submit a JSONL reading list and retain the
returned IDs; the same runner handles interactive requests and the scheduled drain.

A request contains available DOI, PMID, arXiv ID, source URL or title. Include an
existing assigned filename when present. A missing DOI does not exclude an article.
Resolve article identity while retrieving its primary source, without requiring
agreement across metadata services. The runner deduplicates resolved identifiers.

Grant key citations, selected literature-dive papers, on-topic sweep discoveries,
and foundational references may all enter the queue. No citation-count threshold
or prerequisite stub is required. A discovery hit is not a scholarly citation:
record its selection reason on the caller's grant/concept/report as appropriate.
The foundational-reference ledger records the identifier, citing paper and reason.

Completed pages hold scientific content and full manuscript text. They do not hold
queue flags, attempt counters, completion receipts or execution logs. Status returns
page paths and any unfinished source/archive operations. An unavailable full
manuscript remains pending; a missing PDF or supplement may remain pending alongside
a completed full-text page. A retry repairs that operation without another summary.

Citation producers link existing paper pages by their returned paths; until a new
page exists, use the source identifier or URL. Paper filename preservation restores
existing inbound links during the clean corpus rebuild, without a link-repair pass.
