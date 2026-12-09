#!/usr/bin/env python3
"""Scan papers/*.md author_names to find unpaged authors appearing on >= N papers.

Replaces the hand-maintained people/_ledger.yaml with a fast derived report
computed directly from paper frontmatter.

Usage:
    python3 author_candidates.py --instance <brain> [--min-papers 5] [--top 30] [--json]
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import yaml


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def name_to_slug(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", name.strip())
    if not cleaned:
        return ""
    if "," in cleaned:
        surname, given = [part.strip() for part in cleaned.split(",", 1)]
        first = given.split()[0] if given.split() else ""
        return slugify(f"{surname} {first}")
    parts = cleaned.split()
    if len(parts) == 1:
        return slugify(parts[0])
    # Handle common multi-token surnames like "van der X", "de la X" conservatively
    first = parts[0]
    surname = parts[-1]
    return slugify(f"{surname} {first}")


def read_frontmatter(path: Path) -> dict | None:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            first = fh.readline()
            if first.rstrip("\r\n") != "---":
                return None
            lines = []
            for line in fh:
                if line.rstrip("\r\n") == "---":
                    break
                lines.append(line)
                if len(lines) > 400:
                    return None
            else:
                return None
    except OSError:
        return None
    try:
        data = yaml.safe_load("".join(lines))
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def load_paged_people(people_dir: Path) -> tuple[set[str], set[str]]:
    slugs: set[str] = set()
    normalized_titles: set[str] = set()
    if not people_dir.is_dir():
        return slugs, normalized_titles
    for md in people_dir.glob("*.md"):
        slugs.add(md.stem)
        fm = read_frontmatter(md)
        if fm:
            if isinstance(fm.get("slug"), str):
                slugs.add(fm["slug"])
            if isinstance(fm.get("title"), str):
                s = name_to_slug(fm["title"])
                if s:
                    normalized_titles.add(s)
    return slugs, normalized_titles


def scan_authors(instance: Path, min_papers: int, include_paged: bool) -> list[dict]:
    papers_dir = instance / "papers"
    people_dir = instance / "people"
    paged_slugs, paged_titles = load_paged_people(people_dir)
    known = paged_slugs | paged_titles

    papers_by_slug: dict[str, set[str]] = defaultdict(set)
    key_pos_by_slug: dict[str, set[str]] = defaultdict(set)  # first or last author
    names_by_slug: dict[str, Counter] = defaultdict(Counter)

    if papers_dir.is_dir():
        for md in papers_dir.glob("*.md"):
            fm = read_frontmatter(md)
            if not fm:
                continue
            author_names = fm.get("author_names")
            if not isinstance(author_names, list) or not author_names:
                continue
            paper_id = f"papers/{md.stem}"
            total = len(author_names)
            for idx, raw_name in enumerate(author_names):
                if not isinstance(raw_name, str) or not raw_name.strip():
                    continue
                s = name_to_slug(raw_name)
                if not s or "-" not in s:
                    continue
                papers_by_slug[s].add(paper_id)
                names_by_slug[s][raw_name.strip()] += 1
                if idx == 0 or idx == total - 1:
                    key_pos_by_slug[s].add(paper_id)

    results = []
    for s, paper_set in papers_by_slug.items():
        if len(paper_set) < min_papers:
            continue
        paged = s in known
        if paged and not include_paged:
            continue
        display_name = names_by_slug[s].most_common(1)[0][0]
        results.append({
            "slug": s,
            "name": display_name,
            "variants": [n for n, _ in names_by_slug[s].most_common(5)],
            "paper_count": len(paper_set),
            "first_or_last_count": len(key_pos_by_slug[s]),
            "paged": paged,
            "sample_papers": sorted(paper_set)[:5],
        })

    results.sort(key=lambda r: (-r["paper_count"], -r["first_or_last_count"], r["slug"]))
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--instance", type=Path, default=Path("."), help="Path to brain root")
    ap.add_argument("--min-papers", type=int, default=5, help="Minimum paper count (default: 5)")
    ap.add_argument("--top", type=int, default=30, help="Maximum candidates to show (0 = all)")
    ap.add_argument("--include-paged", action="store_true", help="Include authors who already have people/ pages")
    ap.add_argument("--json", dest="as_json", action="store_true", help="Emit JSON instead of table")
    args = ap.parse_args()

    candidates = scan_authors(args.instance.resolve(), args.min_papers, args.include_paged)
    total = len(candidates)
    shown = candidates[: args.top] if args.top > 0 else candidates

    if args.as_json:
        print(json.dumps({"total_candidates": total, "min_papers": args.min_papers, "candidates": shown}, indent=2))
        return 0

    print(f"Unpaged author candidates (>= {args.min_papers} papers): {total} total (showing {len(shown)})\n")
    print(f"{'Papers':>6}  {'1st/Last':>8}  {'Slug':<28}  {'Most Common Name'}")
    print("-" * 78)
    for row in shown:
        print(f"{row['paper_count']:>6}  {row['first_or_last_count']:>8}  {row['slug']:<28}  {row['name']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
