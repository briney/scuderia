#!/usr/bin/env python3
"""Deterministic pre-flight delta & durable-context builder for rem-cycle."""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sqlite3
import subprocess
import sys
import urllib.parse
from typing import Any

import yaml

ACTIVE_NON_PAPER_DIRS = frozenset(
    {
        "interactions",
        "notes",
        "grants",
        "projects",
        "hypotheses",
        "conversations",
        "methods",
    }
)
ACTIVE_GRANT_STATUSES = frozenset(
    {"active", "funded", "drafting", "planned", "submitted", "under-review"}
)
ACTIVE_PROJECT_STATUSES = frozenset({"active", "in-progress", "planning", ""})
SHIFT_HEADING_RE = re.compile(r"^###\s+(\d{4}-\d{2}-\d{2})\b", re.M)
MAX_PULSE_YAML_CHARS = 12000


def _run_git(vault: pathlib.Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(vault), "-c", "core.quotepath=false", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        if text.endswith("\n---"):
            end = len(text) - 4
            body = ""
        else:
            return {}, text
    else:
        body = text[end + 5 :]
    try:
        parsed = yaml.safe_load(text[4:end])
    except yaml.YAMLError:
        return {}, body
    return (parsed if isinstance(parsed, dict) else {}), body


def _as_date_str(value: Any) -> str | None:
    if isinstance(value, datetime.datetime):
        return value.date().isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _parse_iso_date(value: Any) -> datetime.date | None:
    text = _as_date_str(value)
    if not text:
        return None
    try:
        return datetime.date.fromisoformat(text[:10])
    except ValueError:
        return None


def _extract_section_excerpt(body: str, max_chars: int = 250) -> str:
    for heading in ("### Context", "### Analysis"):
        match = re.search(
            rf"^{re.escape(heading)}\s*\n+(.*?)(?:\n##|\n###|\Z)",
            body,
            re.M | re.S,
        )
        if match:
            snippet = " ".join(match.group(1).split())
            if snippet:
                return snippet[:max_chars]
    # Fallback: first non-heading, non-empty line
    for line in body.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return " ".join(stripped.split())[:max_chars]
    return ""


def _read_yaml_file(path: pathlib.Path) -> tuple[dict[str, Any], str | None]:
    if not path.is_file():
        return {}, None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return {}, f"Failed to parse {path.name}: {exc}"
    if data is None:
        return {}, None
    if not isinstance(data, dict):
        return {}, f"{path.name} is not a YAML mapping"
    return data, None


def _resolve_mode(requested_mode: str, last_deep_run: Any, today: datetime.date) -> str:
    if requested_mode in {"daily", "deep"}:
        return requested_mode
    if today.weekday() == 6:  # Sunday
        return "deep"
    last_deep = _parse_iso_date(last_deep_run)
    if last_deep is None:
        return "deep"
    if (today - last_deep).days >= 7:
        return "deep"
    return "daily"


def _commit_exists(vault: pathlib.Path, sha: str) -> bool:
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", sha):
        return False
    proc = _run_git(vault, "cat-file", "-e", f"{sha}^{{commit}}")
    return proc.returncode == 0


def _collect_git_delta(
    vault: pathlib.Path,
    *,
    last_commit: str | None,
    lookback_since: str,
    warnings: list[str],
) -> tuple[list[str], list[str], str, int, bool]:
    """Return (new_paper_relpaths, active_non_paper_relpaths, cursor_basis, non_rem_commits, cursor_valid)."""
    # Default git log order (newest commit first) ensures recent drops and meetings
    # surface ahead of older backlog commits when capping bursts.
    git_args = ["log", "--root", "--name-status", "--format=COMMIT\x1f%H\x1f%s"]
    cursor_basis = f"since:{lookback_since}"
    cursor_valid = False

    if last_commit:
        if _commit_exists(vault, last_commit):
            git_args.append(f"{last_commit}..HEAD")
            cursor_basis = f"commit:{last_commit}"
            cursor_valid = True
        else:
            warnings.append(
                f"Cursor commit {last_commit} is unreachable; falling back to lookback since {lookback_since}"
            )
            git_args.extend([f"--since={lookback_since}", "HEAD"])
    else:
        git_args.extend([f"--since={lookback_since}", "HEAD"])

    proc = _run_git(vault, *git_args)
    if proc.returncode != 0:
        warnings.append(f"git log failed ({proc.returncode}): {proc.stderr.strip()}")
        return [], [], cursor_basis, 0, False

    new_papers: list[str] = []
    seen_papers: set[str] = set()
    active_non_papers: list[str] = []
    seen_non_papers: set[str] = set()
    non_rem_commits = 0

    skip_commit = False
    for raw_line in proc.stdout.splitlines():
        if raw_line.startswith("COMMIT\x1f"):
            parts = raw_line.split("\x1f", 2)
            subject = parts[2] if len(parts) == 3 else ""
            skip_commit = subject.startswith("rem-cycle(")
            if not skip_commit:
                non_rem_commits += 1
            continue
        if skip_commit or not raw_line.strip():
            continue

        fields = raw_line.split("\t")
        if len(fields) < 2:
            continue
        status = fields[0].strip()
        relpath = fields[2].strip() if status.startswith("R") and len(fields) >= 3 else fields[1].strip()
        if not relpath.endswith(".md"):
            continue
        path_parts = pathlib.PurePosixPath(relpath).parts
        if len(path_parts) < 2 or path_parts[-1] == "README.md":
            continue
        top_dir = path_parts[0]

        if top_dir == "papers" and status.startswith("A"):
            if relpath not in seen_papers and (vault / relpath).is_file():
                seen_papers.add(relpath)
                new_papers.append(relpath)
        elif top_dir in ACTIVE_NON_PAPER_DIRS and status[:1] in {"A", "M", "R"}:
            if relpath not in seen_non_papers and (vault / relpath).is_file():
                seen_non_papers.add(relpath)
                active_non_papers.append(relpath)

    return new_papers, active_non_papers, cursor_basis, non_rem_commits, cursor_valid


def _lookup_paper_requested_flags(
    db_path: pathlib.Path | None,
    filenames: list[str],
    warnings: list[str],
) -> dict[str, bool] | None:
    """Return {filename: requested_bool} or None on fallback (treat all as explicit)."""
    if db_path is None:
        return None
    if not db_path.is_file():
        warnings.append(f"Paper queue SQLite DB not found at {db_path}; treating new papers as explicit")
        return None
    if not filenames:
        return {}

    encoded = urllib.parse.quote(str(db_path.expanduser().resolve()))
    conn: sqlite3.Connection | None = None
    last_err: Exception | None = None
    for uri in (f"file:{encoded}?mode=ro", f"file:{encoded}?mode=ro&immutable=1"):
        try:
            conn = sqlite3.connect(uri, uri=True, timeout=2.0)
            # Touch schema to fail fast on corrupt files
            conn.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
            break
        except (sqlite3.Error, OSError) as exc:
            last_err = exc
            if conn is not None:
                conn.close()
                conn = None

    if conn is None:
        warnings.append(
            f"Paper queue SQLite DB unreadable ({last_err}); treating new papers as explicit"
        )
        return None

    result: dict[str, bool] = {}
    try:
        chunk_size = 400
        for start in range(0, len(filenames), chunk_size):
            batch = filenames[start : start + chunk_size]
            placeholders = ",".join("?" for _ in batch)
            rows = conn.execute(
                f"SELECT filename, progress FROM papers WHERE filename IN ({placeholders})",
                batch,
            ).fetchall()
            for fname, progress_raw in rows:
                if not fname:
                    continue
                try:
                    progress = json.loads(progress_raw) if isinstance(progress_raw, str) else {}
                except json.JSONDecodeError:
                    progress = {}
                result[str(fname)] = bool(isinstance(progress, dict) and progress.get("requested"))
    except sqlite3.Error as exc:
        warnings.append(
            f"Paper queue SQLite query failed ({exc}); treating new papers as explicit"
        )
        return None
    finally:
        conn.close()

    return result


def _summarize_paper(vault: pathlib.Path, relpath: str, *, include_excerpt: bool) -> dict[str, Any]:
    path = vault / relpath
    text = path.read_text(encoding="utf-8", errors="replace")
    fm, body = _split_frontmatter(text)
    info: dict[str, Any] = {
        "path": relpath,
        "slug": str(fm.get("slug") or path.stem),
        "title": str(fm.get("title") or path.stem),
        "year": fm.get("year"),
        "venue": fm.get("venue"),
        "status": fm.get("status"),
    }
    if include_excerpt:
        info["excerpt"] = _extract_section_excerpt(body, max_chars=250)
    return info


def _summarize_other_page(vault: pathlib.Path, relpath: str) -> dict[str, Any]:
    path = vault / relpath
    text = path.read_text(encoding="utf-8", errors="replace")
    fm, _ = _split_frontmatter(text)
    return {
        "path": relpath,
        "kind": str(fm.get("kind") or pathlib.PurePosixPath(relpath).parts[0].rstrip("s")),
        "slug": str(fm.get("slug") or path.stem),
        "title": str(fm.get("title") or path.stem),
        "status": fm.get("status"),
        "date": _as_date_str(fm.get("date")),
        "tags": fm.get("tags") if isinstance(fm.get("tags"), list) else [],
    }


def _snapshot_durable_context(vault: pathlib.Path) -> dict[str, Any]:
    concepts: list[dict[str, Any]] = []
    concepts_dir = vault / "concepts"
    if concepts_dir.is_dir():
        for p in sorted(concepts_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            fm, body = _split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            thesis_updated = _parse_iso_date(fm.get("thesis_updated"))
            shift_dates = [_parse_iso_date(m) for m in SHIFT_HEADING_RE.findall(body)]
            if thesis_updated is not None:
                shifts_since = sum(1 for d in shift_dates if d is not None and d > thesis_updated)
            else:
                shifts_since = len(shift_dates)
            links = fm.get("links") if isinstance(fm.get("links"), list) else []
            concepts.append(
                {
                    "slug": str(fm.get("slug") or p.stem),
                    "title": str(fm.get("title") or p.stem),
                    "thesis_updated": _as_date_str(fm.get("thesis_updated")),
                    "shifts_since_thesis": shifts_since,
                    "links_count": len(links),
                }
            )

    open_hypotheses: list[dict[str, Any]] = []
    hyp_dir = vault / "hypotheses"
    if hyp_dir.is_dir():
        for p in sorted(hyp_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            fm, _ = _split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            if fm.get("status") != "open":
                continue
            supports = fm.get("supports") if isinstance(fm.get("supports"), list) else []
            refutes = fm.get("refutes") if isinstance(fm.get("refutes"), list) else []
            draws_on = fm.get("draws_on") if isinstance(fm.get("draws_on"), list) else []
            open_hypotheses.append(
                {
                    "slug": str(fm.get("slug") or p.stem),
                    "title": str(fm.get("title") or p.stem),
                    "draws_on": draws_on,
                    "supports_count": len(supports),
                    "refutes_count": len(refutes),
                }
            )

    concept_stubs: list[dict[str, Any]] = []
    notes_dir = vault / "notes"
    if notes_dir.is_dir():
        for p in sorted(notes_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            fm, _ = _split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            if fm.get("is_concept_stub") is True and fm.get("status", "open") == "open":
                concept_stubs.append(
                    {
                        "slug": str(fm.get("slug") or p.stem),
                        "title": str(fm.get("title") or p.stem),
                        "links": fm.get("links") if isinstance(fm.get("links"), list) else [],
                    }
                )

    projects: list[dict[str, Any]] = []
    proj_dir = vault / "projects"
    if proj_dir.is_dir():
        for p in sorted(proj_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            fm, _ = _split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            status = str(fm.get("status") or "").strip().lower()
            if status in ACTIVE_PROJECT_STATUSES:
                projects.append(
                    {
                        "slug": str(fm.get("slug") or p.stem),
                        "title": str(fm.get("title") or p.stem),
                        "status": status or "active",
                        "rests_on": fm.get("rests_on") if isinstance(fm.get("rests_on"), list) else [],
                    }
                )

    grants: list[dict[str, Any]] = []
    grants_dir = vault / "grants"
    if grants_dir.is_dir():
        for p in sorted(grants_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            fm, _ = _split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            status = str(fm.get("status") or "").strip().lower()
            if status in ACTIVE_GRANT_STATUSES:
                grants.append(
                    {
                        "slug": str(fm.get("slug") or p.stem),
                        "title": str(fm.get("title") or p.stem),
                        "status": status,
                        "deadline": _as_date_str(fm.get("deadline")),
                        "rests_on": fm.get("rests_on") if isinstance(fm.get("rests_on"), list) else [],
                    }
                )

    return {
        "concepts": concepts,
        "open_hypotheses": open_hypotheses,
        "concept_stubs": concept_stubs,
        "projects": projects,
        "grants": grants,
    }


def build_briefing(
    vault: pathlib.Path,
    *,
    paper_queue_db: pathlib.Path | None = None,
    mode: str = "auto",
    max_explicit_papers: int = 15,
    max_defer: int = 45,
    max_background_papers: int = 20,
    max_other_pages: int = 20,
    initial_lookback_days: int = 14,
    today: datetime.date | None = None,
) -> dict[str, Any]:
    """Build structured rem-cycle pre-flight briefing packet."""
    vault = vault.expanduser().resolve()
    run_date = today or datetime.date.today()
    warnings: list[str] = []

    state_path = vault / "docs" / "rem-cycle" / "_state.yaml"
    state, state_warn = _read_yaml_file(state_path)
    if state_warn:
        warnings.append(state_warn)

    head_proc = _run_git(vault, "rev-parse", "HEAD")
    head_sha = head_proc.stdout.strip() if head_proc.returncode == 0 else None
    if head_proc.returncode != 0:
        warnings.append(f"Unable to resolve HEAD: {head_proc.stderr.strip()}")

    raw_last_commit = state.get("last_commit")
    last_commit = str(raw_last_commit).strip() if isinstance(raw_last_commit, str) and raw_last_commit.strip() else None
    last_deep_run = _as_date_str(state.get("last_deep_run"))
    resolved_mode = _resolve_mode(mode, last_deep_run, run_date)

    lookback_since = (run_date - datetime.timedelta(days=initial_lookback_days)).isoformat()
    new_papers, active_non_paper_paths, cursor_basis, non_rem_commits, cursor_valid = _collect_git_delta(
        vault,
        last_commit=last_commit,
        lookback_since=lookback_since,
        warnings=warnings,
    )

    # Active non-papers (capped)
    other_overflow = max(0, len(active_non_paper_paths) - max_other_pages)
    active_non_papers = [
        _summarize_other_page(vault, rel)
        for rel in active_non_paper_paths[:max_other_pages]
    ]

    # Classify new papers into explicit vs background via optional read-only SQLite
    new_filenames = [pathlib.PurePosixPath(rel).name for rel in new_papers]
    requested_map = _lookup_paper_requested_flags(paper_queue_db, new_filenames, warnings)

    explicit_new: list[str] = []
    background_new: list[str] = []
    for rel in new_papers:
        fname = pathlib.PurePosixPath(rel).name
        if requested_map is None:
            explicit_new.append(rel)
        elif requested_map.get(fname, True):
            # Papers not present in queue.sqlite (e.g., manually ingested) default to explicit
            explicit_new.append(rel)
        else:
            background_new.append(rel)

    # Combine existing-on-disk deferred_papers + explicit_new (deduped, preserving order)
    raw_deferred = state.get("deferred_papers")
    deferred_valid: list[str] = []
    seen_explicit: set[str] = set()
    if isinstance(raw_deferred, list):
        for item in raw_deferred:
            if not isinstance(item, str) or not item.strip():
                continue
            rel = item.strip()
            if rel not in seen_explicit and (vault / rel).is_file():
                seen_explicit.add(rel)
                deferred_valid.append(rel)

    combined_explicit = list(deferred_valid)
    for rel in explicit_new:
        if rel not in seen_explicit:
            seen_explicit.add(rel)
            combined_explicit.append(rel)

    selected_explicit_paths = combined_explicit[:max_explicit_papers]
    raw_overflow = combined_explicit[max_explicit_papers:]
    overflow_to_defer = raw_overflow[:max_defer]
    overflow_dropped_count = max(0, len(raw_overflow) - max_defer)
    if overflow_dropped_count > 0:
        warnings.append(
            f"{overflow_dropped_count} older explicit papers exceeded max_defer ({max_defer}) and were skipped"
        )

    explicit_papers = [
        _summarize_paper(vault, rel, include_excerpt=True)
        for rel in selected_explicit_paths
    ]
    background_items = [
        _summarize_paper(vault, rel, include_excerpt=False)
        for rel in background_new[:max_background_papers]
    ]

    # Current pulse.yaml text (bounded)
    pulse_path = vault / "docs" / "rem-cycle" / "pulse.yaml"
    pulse_yaml_text = ""
    if pulse_path.is_file():
        raw_pulse = pulse_path.read_text(encoding="utf-8", errors="replace")
        if len(raw_pulse) > MAX_PULSE_YAML_CHARS:
            pulse_yaml_text = raw_pulse[:MAX_PULSE_YAML_CHARS] + "\n# ... truncated ...\n"
            warnings.append(
                f"docs/rem-cycle/pulse.yaml exceeded {MAX_PULSE_YAML_CHARS} chars; truncated in briefing"
            )
        else:
            pulse_yaml_text = raw_pulse

    durable_context = _snapshot_durable_context(vault)
    head_matches_cursor = bool(
        head_sha
        and last_commit
        and (head_sha == last_commit or (cursor_valid and non_rem_commits == 0))
    )
    quiet_day = (
        resolved_mode == "daily"
        and len(explicit_papers) == 0
        and len(active_non_papers) == 0
        and len(background_new) < 3
    )

    return {
        "run_date": run_date.isoformat(),
        "mode": resolved_mode,
        "head_commit": head_sha,
        "last_commit": last_commit,
        "last_deep_run": last_deep_run,
        "cursor_basis": cursor_basis,
        "head_matches_cursor": head_matches_cursor,
        "non_rem_commits_since_cursor": non_rem_commits,
        "quiet_day": quiet_day,
        "warnings": warnings,
        "explicit_papers": explicit_papers,
        "overflow_to_defer": overflow_to_defer,
        "overflow_dropped_count": overflow_dropped_count,
        "background_papers": {
            "total_count": len(background_new),
            "items": background_items,
        },
        "active_non_papers": active_non_papers,
        "other_pages_overflow": other_overflow,
        "durable_context": durable_context,
        "pulse_yaml": pulse_yaml_text,
    }


def format_briefing(packet: dict[str, Any]) -> str:
    """Format the briefing packet as compact Markdown/YAML for agent prompt injection."""
    header = {
        "run_date": packet["run_date"],
        "mode": packet["mode"],
        "head_commit": packet["head_commit"],
        "last_commit": packet["last_commit"],
        "last_deep_run": packet["last_deep_run"],
        "cursor_basis": packet["cursor_basis"],
        "head_matches_cursor": packet["head_matches_cursor"],
        "non_rem_commits_since_cursor": packet["non_rem_commits_since_cursor"],
        "quiet_day": packet["quiet_day"],
        "counts": {
            "explicit_papers": len(packet["explicit_papers"]),
            "overflow_to_defer": len(packet["overflow_to_defer"]),
            "overflow_dropped": packet["overflow_dropped_count"],
            "background_papers": packet["background_papers"]["total_count"],
            "active_non_papers": len(packet["active_non_papers"]),
            "other_pages_overflow": packet["other_pages_overflow"],
        },
    }
    lines: list[str] = [
        "# rem-cycle Pre-Flight Briefing",
        "",
        "```yaml",
        yaml.safe_dump(header, sort_keys=False).strip(),
        "```",
    ]

    if packet["warnings"]:
        lines.extend(["", "## Warnings", ""])
        for warn in packet["warnings"]:
            lines.append(f"- {warn}")

    lines.extend(["", "## Active non-paper changes", ""])
    if not packet["active_non_papers"]:
        lines.append("_(none)_")
    else:
        for item in packet["active_non_papers"]:
            meta = [item["kind"]]
            if item.get("status"):
                meta.append(str(item["status"]))
            if item.get("date"):
                meta.append(str(item["date"]))
            lines.append(f"- `{item['path']}` — **{item['title']}** ({', '.join(meta)})")
        if packet["other_pages_overflow"] > 0:
            lines.append(f"- _(+{packet['other_pages_overflow']} additional pages capped)_")

    lines.extend(["", "## Explicit new / deferred papers (high-weight active attention)", ""])
    if not packet["explicit_papers"]:
        lines.append("_(none)_")
    else:
        for paper in packet["explicit_papers"]:
            venue_year = ", ".join(
                str(x) for x in (paper.get("venue"), paper.get("year")) if x is not None and str(x).strip()
            )
            suffix = f" ({venue_year})" if venue_year else ""
            lines.append(f"- `{paper['path']}` — **{paper['title']}**{suffix}")
            if paper.get("excerpt"):
                lines.append(f"  - {paper['excerpt']}")
    if packet["overflow_to_defer"]:
        lines.extend(["", "### overflow_to_defer (save to `_state.yaml → deferred_papers`)", ""])
        for rel in packet["overflow_to_defer"]:
            lines.append(f"- `{rel}`")

    bg = packet["background_papers"]
    lines.extend(
        [
            "",
            f"## Background reference-chain papers ({bg['total_count']} total — low-weight corpus)",
            "",
        ]
    )
    if not bg["items"]:
        lines.append("_(none)_")
    else:
        for paper in bg["items"]:
            year = f" ({paper['year']})" if paper.get("year") else ""
            lines.append(f"- `{paper['path']}` — {paper['title']}{year}")

    ctx = packet["durable_context"]
    lines.extend(["", "## Current durable context", ""])

    lines.append(f"### Existing concepts ({len(ctx['concepts'])})")
    if not ctx["concepts"]:
        lines.append("_(none)_")
    else:
        for c in ctx["concepts"]:
            lines.append(
                f"- `concepts/{c['slug']}.md` — {c['title']} "
                f"(thesis_updated={c['thesis_updated']}, shifts_since={c['shifts_since_thesis']}, links={c['links_count']})"
            )

    lines.append("")
    lines.append(f"### Open hypotheses ({len(ctx['open_hypotheses'])})")
    if not ctx["open_hypotheses"]:
        lines.append("_(none)_")
    else:
        for h in ctx["open_hypotheses"]:
            lines.append(
                f"- `hypotheses/{h['slug']}.md` — {h['title']} "
                f"(supports={h['supports_count']}, refutes={h['refutes_count']})"
            )

    lines.append("")
    lines.append(f"### Open concept stubs in notes/ ({len(ctx['concept_stubs'])})")
    if not ctx["concept_stubs"]:
        lines.append("_(none)_")
    else:
        for s in ctx["concept_stubs"]:
            lines.append(f"- `notes/{s['slug']}.md` — {s['title']}")

    lines.append("")
    lines.append(f"### Active projects ({len(ctx['projects'])})")
    if not ctx["projects"]:
        lines.append("_(none)_")
    else:
        for proj in ctx["projects"]:
            lines.append(f"- `projects/{proj['slug']}.md` — {proj['title']} ({proj['status']})")

    lines.append("")
    lines.append(f"### Active / drafting / planned grants ({len(ctx['grants'])})")
    if not ctx["grants"]:
        lines.append("_(none)_")
    else:
        for g in ctx["grants"]:
            dl = f", deadline={g['deadline']}" if g.get("deadline") else ""
            lines.append(f"- `grants/{g['slug']}.md` — {g['title']} ({g['status']}{dl})")

    lines.extend(["", "## Current `docs/rem-cycle/pulse.yaml`", ""])
    if packet["pulse_yaml"].strip():
        lines.extend(["```yaml", packet["pulse_yaml"].rstrip(), "```"])
    else:
        lines.append("_(absent)_")

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compute git + optional SQLite delta and durable context for rem-cycle."
    )
    parser.add_argument("--vault", required=True, help="Path to the brain vault root")
    parser.add_argument(
        "--paper-queue-db",
        default=None,
        help="Optional path to paper-ingest queue.sqlite (read-only)",
    )
    parser.add_argument(
        "--mode",
        choices=("auto", "daily", "deep"),
        default="auto",
        help="Run mode override (default: auto)",
    )
    parser.add_argument("--max-explicit-papers", type=int, default=15)
    parser.add_argument("--max-defer", type=int, default=45)
    parser.add_argument("--max-background-papers", type=int, default=20)
    parser.add_argument("--max-other-pages", type=int, default=20)
    parser.add_argument("--initial-lookback-days", type=int, default=14)
    parser.add_argument("--today", default=None, help="Override run date (YYYY-MM-DD)")
    args = parser.parse_args(argv)

    today_val = None
    if args.today:
        try:
            today_val = datetime.date.fromisoformat(args.today)
        except ValueError:
            print(f"Invalid --today date: {args.today}", file=sys.stderr)
            return 2

    db_path = pathlib.Path(args.paper_queue_db).expanduser() if args.paper_queue_db else None
    packet = build_briefing(
        pathlib.Path(args.vault),
        paper_queue_db=db_path,
        mode=args.mode,
        max_explicit_papers=args.max_explicit_papers,
        max_defer=args.max_defer,
        max_background_papers=args.max_background_papers,
        max_other_pages=args.max_other_pages,
        initial_lookback_days=args.initial_lookback_days,
        today=today_val,
    )
    print(format_briefing(packet))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
