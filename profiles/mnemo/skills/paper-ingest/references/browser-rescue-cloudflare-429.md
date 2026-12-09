# Browser rescue of Cloudflare-walled or 429'd ingest sources

When a pending job's missing-list names an unresolved Cloudflare challenge
on a publisher page (cell.com, nature.com, OUP), or a bioRxiv 429 with a
hard Cloudflare block, the worker's headless session cannot clear it — but
the real-profile browser on CDP :9222 often can, because it holds
institutional access and standing clearance.

## Pre-flight: read the full missing-list first

Parse the status JSON scratch file for `progress.source.missing` (each
entry carries `url`, `filename`, `reason`), plus `complete_text` and
`text_origin`. Only rescue entries whose reason names a real content gap:

- Open-access articles behind a publisher wall are often already recovered
  by the worker from an alternate same-version source (PMC JATS, Elsevier
  CDN copy). The wall on the publisher URL is then a redundant-format
  non-gap; a browser session spent on it is wasted.
- A `.supplementary-material` endpoint returning `text/html` is the article
  landing page, not a supplement file. Many bioRxiv preprints ship no
  separate supplements (appendices inside the main PDF).
- The authoritative place to enumerate real supplement files is the
  `.supplementary-material` PAGE itself — load it in the cleared browser
  session and collect the `DC1/embed/media-N.*` anchor hrefs
  (`content/biorxiv/early/YYYY/MM/DD/<id>/DC1/embed/media-N.docx?download=true`).
  A guessed or truncated supplements URL returns the landing HTML under a
  200 — verify magic bytes of every rescued file before retry
  (`%PDF-` for PDFs, `PK\x03\x04` for docx/xlsx). A file starting `<!DO`
  is a redirect page wearing the right name — delete it from `sources/`
  before retry or the worker ingests the HTML as a supplement.
- Cell Press (cell.com and sub-journals): enumerate real supplement
  endpoints with `document.querySelectorAll('a[href*="attachment"]')`
  filtered to paths matching `attachment/<uuid>/mmcN.<ext>`. Each file
  carries a distinct UUID:
  `https://www.cell.com/cms/10.1016/<slug>.<year>.<num>/<uuid>/mmcN.<ext>`.
  The visible `#mmcN` anchors on the article page are FRAGMENT links to
  in-page captions, NOT the download endpoint — skip them. Expect three
  or more files per article (mmc1.pdf, mmc2.xlsx, mmc3.pdf, ...); fetch
  each through the same in-page async pattern and verify magic bytes
  (`%PDF-` or `PK\x03\x04`) before writing. Some Cell articles are
  open-access with the full text readable in the landing HTML; save that
  HTML as a source before spending a fetch on the walled PDF, since the
  page text may already complete the manuscript.
- OpenReview forum pages (`openreview.net/forum?id=<id>`) render as a SPA
  with late-arriving abstract text, so the worker archives a stub and
  settles at "pending" with no usable manuscript. Open the forum in the
  real browser, poll body length until the abstract renders (up to ~60 s),
  save the outer HTML, then fetch `https://openreview.net/pdf?id=<id>`
  with the in-page pattern. The PDF serves directly and is small
  (hundreds of KB), so one store-and-poll cycle suffices. A resulting
  `metadata-api` gap (Semantic Scholar rate-limited, venue has no DOI) is
  a metadata non-gap when the PDF is archived and `complete_text` is
  true — commit normally.
- If no real supplement links exist, the 429 is a non-gap: retry the job
  and let the worker record "no supplementary files advertised".

## Procedure

1. Open the article URL in the browser session; confirm the document title
   is the article, not a challenge interstitial. biorxiv titles in this
   profile carry a leading emoji — that is the article, not a challenge
   page; check the title TEXT.
2. Save the HTML: write `document.documentElement.outerHTML` to
   `work/paper-<id>/sources/<missing-list filename>` — use the exact
   filename the job's missing-list specifies, or the retry will not
   recognize it.
3. Fetch the PDF from WITHIN the cleared article tab:
   `fetch(pdfUrl, {credentials: 'include'})` in page JS, base64 the
   response, decode to `sources/manuscript.pdf`, verify `%PDF-` head bytes.
   Opening the PDF URL as a navigation or clicking download often fails
   even after the article page loads — clearance is bound to session
   cookies, and only an in-page same-origin fetch carries them.

### Large files: store-and-poll (the reliable pattern)

For LARGE files (tens of MB), a single awaited `js()` eval times out the
daemon's response limit even when the fetch itself succeeds — the eval
call dies but the page keeps running. Use store-and-poll:

- Kick off the async fetch with a body that sets `window.__pdfState =
  'running'`, builds the base64 string, stores it plus status on
  `window.__pdfResult`, and returns a synchronous marker ('started')
  WITHOUT awaiting the promise — a fire-and-return kick-off never hits the
  eval timeout.
- Poll `js("window.__pdfState")` from separate calls until `done`.
- The completed-result read does not time out because the value is already
  in memory when the eval runs. Large base64 strings (tens of MB) can
  exceed what a single `js()` return value carries — slice them in Python
  from the window variable across successive small evals (sub-1M-char
  slices) and join the parts before decoding.
- Avoid Python-side double-wrapping of the JS string: a `.startswith` or
  `print` of a `fetch` returns the source text of the fetch itself. Only
  call the fetch as the body of an IIFE assigned to a window variable.
- Name window variables distinctly per file (`__pdfResult`, `__s2Result`)
  when rescuing several files in one tab.

Apply the acceptance bar: status 200, `application/pdf` content type, magic
bytes. A CMS attachment endpoint that still 403s to the in-page fetch is a
genuine gap.

## Retry and re-placement

4. Before retrying, read `status` again: if it is still `running`, do NOT
   run `paper-ingest retry` — the queue rejects it with `ValueError: paper
   is running`. Leave the rescued files in `sources/` and let the live
   worker settle, then read the missing-list again. Retry only once the job
   is no longer running.

   When retry is accepted, relaunch the runner if none is alive
   (`ps aux | grep -c '[i]ngest.py'` returning 0 means none). The worker
   picks up placed files and writes the page.

   A retry can RECREATE the workspace and wipe `sources/` even on a pending
   (not archived) job — the worker re-fetches from scratch, discarding
   placed files. Do not treat pre-retry placement as durable: place the
   rescued file, or verify it still exists, AFTER the retry has re-queued
   and the workspace has settled. Keeping the fetch result in a window
   variable makes re-placement a decode, not a re-fetch; recreate the
   `sources/` directory before decoding if the retry removed it.

5. Expect SUCCESSIVE rescue cycles: biorxiv rate-limits per file, so
   clearing one gap can leave the job pending on the NEXT missing artifact
   (PDF rescued, then supplement 429s). After every retry, re-read the
   full missing-list before assuming the job is done.

   Multi-artifact rescue: place EVERY rescued artifact for the job before
   the FIRST retry of that job, and after any later retry re-place the
   full set, not just the newest file. Each retry re-fetches the still
   missing items and can drop earlier-placed files that were never
   registered in the ledger, so rescuing the main PDF on retry 1 and the
   supplements on retry 2 can leave the archived source set holding only
   the HTML and supplements — the publisher PDF is silently lost even
   though you rescued it. A job whose page reads fine still ships an
   incomplete archive; check `progress.source.files` against the set you
   rescued, not just `complete_text`. Re-placement is cheap because the
   browser cache survives in the window variables; re-decode the whole
   set after the final retry before calling the job done. For multi-file
   supplement sets (Cell mmc1/mmc2/mmc3), fetch them all in one browser
   session then place them together — a supplement-only retry does not
   preserve a separately rescued publisher PDF.

   Post-archive retry: a job that already COMPLETED and archived has had
   its `work/paper-<id>/` directory deleted. Retry first, wait for
   `work/paper-<id>/sources/` to reappear, then place the rescued file.
   The window-stored fetch result persists across browser_exec calls, so
   a fetch performed before discovering the deleted workspace does NOT
   need repeating — re-read the same window variable after the retry
   recreates `sources/` and decode it there.

6. A supplement that still 403s to the in-page fetch stays a genuine gap:
   report it as pending, do not block the commit on it.
