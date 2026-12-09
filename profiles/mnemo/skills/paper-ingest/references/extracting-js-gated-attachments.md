# Extracting JS-gated funding-portal attachments

Funder solicitation pages increasingly require a live browser session,
but plain `browser_exec` clicks may do nothing, because the SPA download
links carry no `href` — they are Angular/router elements whose download
fires only on a real trusted event.

## The pattern that works

1. Open the opportunity URL; wait for the SPA to render the opportunity
   text (poll `document.body.innerText.length` until it grows past the
   loading shell).
2. `cdp('Browser.setDownloadBehavior', behavior='allow',
   downloadPath=<scratch dir>)` — the default behavior discards downloads.
   This setting resets per browser restart; set it before every download
   session.
3. Find the attachment anchors (`a.file-link` on SAM.gov). Their `href` is
   empty; do not look for a URL.
4. Dispatch a synthetic MouseEvent with `bubbles: true, cancelable: true,
   view: window` — `element.dispatchEvent(new MouseEvent('click', ...))`.
   A plain `element.click()` also works on SAM.gov, but the dispatched
   event is reliable across SPAs. Sequential clicks can silently drop
   downloads; click each attachment individually with a pause between.
5. Verify each expected file landed in the download dir with a nonzero
   size; re-click misses.

## After extraction

- SHA-256 the files and record hashes + filenames in the grant page's
  `sources:` block (the vault convention for non-URL sources).
- Read the topic announcement and any amendment in full (pymupdf) before
  writing the grant page — the attachment, not the portal summary, is the
  authoritative solicitation text.
- An attachment endpoint that 403s to the in-page credential fetch while
  the article page itself loads fine (publisher CMS attachment CDNs sit
  behind a separate wall) is a genuine gap: record it as pending, do not
  block the commit on it.

## Plain-HTML NOFO URLs

A grants.gov file-store URL (an `RFA-*-Full-Announcement.html` link)
renders fully in the browser without any SPA machinery. Save
`document.body.innerText` to a scratch text file and grep it for the
sections a grant page needs (funds available, responsiveness criteria,
eligibility, deadlines, contacts) instead of paging through the live tab.

A NOFO whose responsiveness gate kills the lab's lead-pitch (e.g. "solely
computational tools are non-responsive" plus mandatory human clinical
samples) still merits a fit-assessment section on the grant page naming
the component role that DOES fit (a Data and Modeling Core or a Research
Project inside another group's Center application), so the page stays
actionable if a collaborator with cohort access surfaces later.
