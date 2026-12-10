#!/usr/bin/env python3
"""Validate docs/rem-cycle/pulse.yaml and render docs/rem-cycle/PULSE.md."""

from __future__ import annotations

import argparse
import datetime
import os
import pathlib
import sys
import tempfile
from typing import Any

import yaml

VALID_MODES = frozenset({"daily", "deep", "initial"})
VALID_VELOCITIES = frozenset({"rising", "steady", "cooling"})
VALID_CONNECTION_KINDS = frozenset(
    {"tension", "bridge", "convergence", "opportunity", "candidate_hypothesis"}
)
VALID_SALIENCE = frozenset({"high", "medium"})
VALID_CONNECTION_STATUS = frozenset({"active", "superseded", "resolved"})
VALID_DEEP_DIVE_KINDS = frozenset({"single_paper", "trending_cluster"})
VALID_GRAPH_ACTIONS = frozenset(
    {
        "concept_created",
        "thesis_refreshed",
        "shift_logged",
        "concept_merged",
        "hypothesis_evidence",
    }
)

MAX_ACTIVE_ATTENTION = 15
MAX_ACTIVE_CONNECTIONS = 25
MAX_UNUSED_DEEP_DIVES = 10
MAX_RECENT_GRAPH_MOVES = 50


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_date_or_str(value: Any) -> bool:
    if isinstance(value, (datetime.date, datetime.datetime)):
        return True
    return _is_nonempty_str(value)


def _as_text(value: Any) -> str:
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return str(value).strip()


def _is_str_list(value: Any, *, non_empty: bool = False) -> bool:
    if not isinstance(value, list):
        return False
    if non_empty and len(value) == 0:
        return False
    return all(_is_nonempty_str(item) for item in value)


def _is_nonneg_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def validate_pulse(data: Any) -> list[str]:
    """Validate pulse.yaml structure, enums, uniqueness, and caps."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["pulse.yaml root must be a YAML mapping"]

    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if not _is_date_or_str(data.get("updated_at")):
        errors.append("updated_at must be a non-empty ISO timestamp string")
    if data.get("last_mode") not in VALID_MODES:
        errors.append(
            f"last_mode must be one of {sorted(VALID_MODES)}, got {data.get('last_mode')!r}"
        )

    # active_attention
    attention = data.get("active_attention")
    if not isinstance(attention, list):
        errors.append("active_attention must be a list")
    else:
        if len(attention) > MAX_ACTIVE_ATTENTION:
            errors.append(
                f"active_attention has {len(attention)} items (max {MAX_ACTIVE_ATTENTION})"
            )
        seen_slugs: set[str] = set()
        for idx, item in enumerate(attention):
            prefix = f"active_attention[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be a mapping")
                continue
            slug = item.get("slug")
            if not _is_nonempty_str(slug):
                errors.append(f"{prefix}.slug must be a non-empty string")
            elif slug in seen_slugs:
                errors.append(f"{prefix}.slug duplicate value {slug!r}")
            else:
                seen_slugs.add(slug)
            if not _is_nonempty_str(item.get("theme")):
                errors.append(f"{prefix}.theme must be a non-empty string")
            if item.get("velocity") not in VALID_VELOCITIES:
                errors.append(
                    f"{prefix}.velocity must be one of {sorted(VALID_VELOCITIES)}"
                )
            if not _is_date_or_str(item.get("first_seen")):
                errors.append(f"{prefix}.first_seen must be a non-empty date string")
            if not _is_date_or_str(item.get("last_active")):
                errors.append(f"{prefix}.last_active must be a non-empty date string")
            if not _is_nonneg_int(item.get("explicit_signals_30d")):
                errors.append(
                    f"{prefix}.explicit_signals_30d must be a non-negative integer"
                )
            if not _is_nonempty_str(item.get("summary")):
                errors.append(f"{prefix}.summary must be a non-empty string")
            if not _is_str_list(item.get("anchors"), non_empty=True):
                errors.append(f"{prefix}.anchors must be a non-empty list of strings")

    # connections_and_tensions
    connections = data.get("connections_and_tensions")
    if not isinstance(connections, list):
        errors.append("connections_and_tensions must be a list")
    else:
        seen_ids: set[str] = set()
        active_count = 0
        for idx, item in enumerate(connections):
            prefix = f"connections_and_tensions[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be a mapping")
                continue
            item_id = item.get("id")
            if not _is_nonempty_str(item_id):
                errors.append(f"{prefix}.id must be a non-empty string")
            elif item_id in seen_ids:
                errors.append(f"{prefix}.id duplicate value {item_id!r}")
            else:
                seen_ids.add(item_id)
            if not _is_date_or_str(item.get("discovered")):
                errors.append(f"{prefix}.discovered must be a non-empty date string")
            if item.get("kind") not in VALID_CONNECTION_KINDS:
                errors.append(
                    f"{prefix}.kind must be one of {sorted(VALID_CONNECTION_KINDS)}"
                )
            if item.get("salience") not in VALID_SALIENCE:
                errors.append(
                    f"{prefix}.salience must be one of {sorted(VALID_SALIENCE)}"
                )
            status = item.get("status")
            if status not in VALID_CONNECTION_STATUS:
                errors.append(
                    f"{prefix}.status must be one of {sorted(VALID_CONNECTION_STATUS)}"
                )
            elif status == "active":
                active_count += 1
            if not _is_nonempty_str(item.get("title")):
                errors.append(f"{prefix}.title must be a non-empty string")
            if not _is_nonempty_str(item.get("summary")):
                errors.append(f"{prefix}.summary must be a non-empty string")
            if not _is_nonempty_str(item.get("why_now")):
                errors.append(f"{prefix}.why_now must be a non-empty string")
            if not _is_str_list(item.get("sources"), non_empty=True):
                errors.append(f"{prefix}.sources must be a non-empty list of strings")
            if not _is_str_list(item.get("surfaced_in"), non_empty=False):
                errors.append(f"{prefix}.surfaced_in must be a list of strings")
        if active_count > MAX_ACTIVE_CONNECTIONS:
            errors.append(
                f"connections_and_tensions has {active_count} active items (max {MAX_ACTIVE_CONNECTIONS})"
            )

    # deep_dive_candidates
    deep_dives = data.get("deep_dive_candidates")
    if not isinstance(deep_dives, list):
        errors.append("deep_dive_candidates must be a list")
    else:
        seen_dd_ids: set[str] = set()
        unused_count = 0
        for idx, item in enumerate(deep_dives):
            prefix = f"deep_dive_candidates[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be a mapping")
                continue
            item_id = item.get("id")
            if not _is_nonempty_str(item_id):
                errors.append(f"{prefix}.id must be a non-empty string")
            elif item_id in seen_dd_ids:
                errors.append(f"{prefix}.id duplicate value {item_id!r}")
            else:
                seen_dd_ids.add(item_id)
            if not _is_date_or_str(item.get("added")):
                errors.append(f"{prefix}.added must be a non-empty date string")
            if item.get("kind") not in VALID_DEEP_DIVE_KINDS:
                errors.append(
                    f"{prefix}.kind must be one of {sorted(VALID_DEEP_DIVE_KINDS)}"
                )
            if not _is_nonempty_str(item.get("topic")):
                errors.append(f"{prefix}.topic must be a non-empty string")
            if not _is_nonempty_str(item.get("why_now")):
                errors.append(f"{prefix}.why_now must be a non-empty string")
            if not _is_str_list(item.get("sources"), non_empty=True):
                errors.append(f"{prefix}.sources must be a non-empty list of strings")
            used_in = item.get("used_in")
            if not _is_str_list(used_in, non_empty=False):
                errors.append(f"{prefix}.used_in must be a list of strings")
            elif len(used_in) == 0:
                unused_count += 1
        if unused_count > MAX_UNUSED_DEEP_DIVES:
            errors.append(
                f"deep_dive_candidates has {unused_count} unused items (max {MAX_UNUSED_DEEP_DIVES})"
            )

    # recent_graph_moves
    moves = data.get("recent_graph_moves")
    if not isinstance(moves, list):
        errors.append("recent_graph_moves must be a list")
    else:
        if len(moves) > MAX_RECENT_GRAPH_MOVES:
            errors.append(
                f"recent_graph_moves has {len(moves)} items (max {MAX_RECENT_GRAPH_MOVES})"
            )
        for idx, item in enumerate(moves):
            prefix = f"recent_graph_moves[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be a mapping")
                continue
            if not _is_date_or_str(item.get("date")):
                errors.append(f"{prefix}.date must be a non-empty date string")
            if item.get("action") not in VALID_GRAPH_ACTIONS:
                errors.append(
                    f"{prefix}.action must be one of {sorted(VALID_GRAPH_ACTIONS)}"
                )
            if not _is_nonempty_str(item.get("target")):
                errors.append(f"{prefix}.target must be a non-empty string")
            if not _is_nonempty_str(item.get("note")):
                errors.append(f"{prefix}.note must be a non-empty string")

    return errors


def _format_links(items: list[str]) -> str:
    return ", ".join(f"[[{item}]]" for item in items)


def render_pulse_markdown(data: dict[str, Any]) -> str:
    """Deterministically render validated pulse.yaml content as Markdown."""
    lines: list[str] = [
        "# Brain Pulse",
        "",
        f"> Generated from `docs/rem-cycle/pulse.yaml` · Updated: `{_as_text(data['updated_at'])}` · Mode: `{data['last_mode']}`",
        "",
        "## Active attention",
        "",
    ]

    attention = data.get("active_attention", [])
    if not attention:
        lines.append("_(none)_")
    else:
        for item in attention:
            lines.append(
                f"- **{item['theme']}** (`{item['slug']}` · **{item['velocity']}** · "
                f"{item['explicit_signals_30d']} explicit signals / 30d · active `{_as_text(item['last_active'])}`)"
            )
            lines.append(f"  - {item['summary']}")
            lines.append(f"  - Anchors: {_format_links(item['anchors'])}")

    lines.extend(["", "## Connections and tensions", ""])
    connections = data.get("connections_and_tensions", [])
    if not connections:
        lines.append("_(none)_")
    else:
        for item in connections:
            surfaced = ", ".join(item["surfaced_in"]) if item["surfaced_in"] else "unsurfaced"
            lines.append(
                f"### [{item['salience']}] {item['title']} (`{item['kind']}` · `{item['status']}` · `{_as_text(item['discovered'])}`)"
            )
            lines.append(f"- **ID:** `{item['id']}` · **Surfaced:** {surfaced}")
            lines.append(f"- **Summary:** {item['summary']}")
            lines.append(f"- **Why now:** {item['why_now']}")
            lines.append(f"- **Sources:** {_format_links(item['sources'])}")
            lines.append("")
        if lines[-1] == "":
            lines.pop()

    lines.extend(["", "## Deep-dive candidates", ""])
    deep_dives = data.get("deep_dive_candidates", [])
    if not deep_dives:
        lines.append("_(none)_")
    else:
        for item in deep_dives:
            used = ", ".join(item["used_in"]) if item["used_in"] else "unused"
            lines.append(
                f"- **{item['topic']}** (`{item['kind']}` · added `{_as_text(item['added'])}` · {used})"
            )
            lines.append(f"  - ID: `{item['id']}`")
            lines.append(f"  - Why now: {item['why_now']}")
            lines.append(f"  - Sources: {_format_links(item['sources'])}")

    lines.extend(["", "## Recent graph moves", ""])
    moves = data.get("recent_graph_moves", [])
    if not moves:
        lines.append("_(none)_")
    else:
        for item in moves:
            lines.append(
                f"- `{_as_text(item['date'])}` · `{item['action']}` · [[{item['target']}]] — {item['note']}"
            )

    lines.append("")
    return "\n".join(lines)


def _atomic_write_text(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".pulse-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def validate_and_render(vault: pathlib.Path, *, check_only: bool = False) -> pathlib.Path:
    """Validate <vault>/docs/rem-cycle/pulse.yaml and atomically write PULSE.md."""
    rc_dir = vault / "docs" / "rem-cycle"
    yaml_path = rc_dir / "pulse.yaml"
    md_path = rc_dir / "PULSE.md"

    if not yaml_path.is_file():
        raise ValueError(f"missing {yaml_path}")

    try:
        raw = yaml_path.read_text(encoding="utf-8")
        data = yaml.safe_load(raw)
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"failed to parse {yaml_path}: {exc}") from exc

    errors = validate_pulse(data)
    if errors:
        raise ValueError("invalid pulse.yaml:\n- " + "\n- ".join(errors))

    rendered = render_pulse_markdown(data)
    if not check_only:
        _atomic_write_text(md_path, rendered)
    return md_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate docs/rem-cycle/pulse.yaml and render docs/rem-cycle/PULSE.md."
    )
    parser.add_argument("--vault", required=True, help="Path to the brain vault root")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate pulse.yaml without writing PULSE.md",
    )
    args = parser.parse_args(argv)

    try:
        validate_and_render(pathlib.Path(args.vault).expanduser().resolve(), check_only=args.check_only)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
