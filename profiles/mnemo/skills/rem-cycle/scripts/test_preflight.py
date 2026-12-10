from __future__ import annotations

import datetime
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import yaml

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _git(repo: pathlib.Path, *args: str, env_extra: dict[str, str] | None = None) -> str:
    env = os.environ.copy()
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env.setdefault("GIT_AUTHOR_NAME", "Test")
    env.setdefault("GIT_AUTHOR_EMAIL", "test@example.com")
    env.setdefault("GIT_COMMITTER_NAME", "Test")
    env.setdefault("GIT_COMMITTER_EMAIL", "test@example.com")
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return proc.stdout.strip()


def _init_vault(repo: pathlib.Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "user.email", "test@example.com")
    for subdir in (
        "papers",
        "concepts",
        "hypotheses",
        "projects",
        "grants",
        "notes",
        "interactions",
        "methods",
        "conversations",
        "docs/rem-cycle",
    ):
        (repo / subdir).mkdir(parents=True, exist_ok=True)


def _write_md(path: pathlib.Path, fm: dict, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "---\n" + yaml.safe_dump(fm, sort_keys=False).strip() + "\n---\n\n" + body.strip() + "\n"
    path.write_text(text, encoding="utf-8")


def _commit_all(repo: pathlib.Path, message: str, *, iso_date: str | None = None) -> str:
    _git(repo, "add", "-A")
    extra = None
    if iso_date:
        extra = {"GIT_AUTHOR_DATE": iso_date, "GIT_COMMITTER_DATE": iso_date}
    _git(repo, "commit", "-m", message, env_extra=extra)
    return _git(repo, "rev-parse", "HEAD")


def _create_queue_db(db_path: pathlib.Path, rows: list[tuple[str, dict]]) -> None:
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            "CREATE TABLE papers (id INTEGER PRIMARY KEY, identifiers TEXT NOT NULL, "
            "filename TEXT UNIQUE, progress TEXT NOT NULL, status TEXT NOT NULL, "
            "created REAL NOT NULL, updated REAL NOT NULL)"
        )
        for idx, (filename, progress) in enumerate(rows, start=1):
            conn.execute(
                "INSERT INTO papers VALUES (?, ?, ?, ?, ?, ?, ?)",
                (idx, "{}", filename, json.dumps(progress), "complete", 1.0, 1.0),
            )
        conn.commit()
    finally:
        conn.close()


class TestPreflight(unittest.TestCase):
    def test_preflight_initial_clean_slate_lookback_and_durable_snapshot(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            _init_vault(vault)

            _write_md(
                vault / "projects" / "ablm.md",
                {"kind": "project", "slug": "ablm", "title": "AbLM Program", "status": "active", "rests_on": ["concepts/ablms"]},
                "# AbLM Program\n",
            )
            _write_md(
                vault / "grants" / "r01-demo.md",
                {"kind": "grant", "slug": "r01-demo", "title": "Demo R01", "funder": "institutions/nih", "mechanism": "R01", "role": "PI", "status": "drafting", "deadline": "2027-02-05"},
                "# Demo R01\n",
            )
            _write_md(
                vault / "hypotheses" / "h1.md",
                {"kind": "hypothesis", "slug": "h1", "title": "Geometry helps", "status": "open", "draws_on": ["concepts/diffusion"], "supports": ["papers/p1"], "refutes": []},
                "# Geometry helps\n",
            )
            _write_md(
                vault / "notes" / "stub1.md",
                {"kind": "note", "slug": "stub1", "title": "Candidate lens", "is_concept_stub": True, "status": "open"},
                "> Verbatim idea\n",
            )
            _write_md(
                vault / "papers" / "smith-2026-demo.md",
                {"kind": "paper", "slug": "smith-2026-demo", "title": "Demo Paper", "status": "published", "year": 2026, "venue": "Nature"},
                "# Demo Paper\n\n## Summary\n### Context\nAntibody language models benefit from paired training.\n### Analysis\nStrong paired-data evidence.\n",
            )
            _commit_all(vault, "seed initial vault", iso_date="2026-12-08T12:00:00-08:00")

            packet = preflight.build_briefing(vault, today=datetime.date(2026, 12, 10))
            self.assertEqual(packet["mode"], "deep")
            self.assertIsNone(packet["last_commit"])
            self.assertFalse(packet["quiet_day"])
            self.assertEqual(len(packet["explicit_papers"]), 1)
            self.assertEqual(packet["explicit_papers"][0]["slug"], "smith-2026-demo")
            self.assertIn("paired training", packet["explicit_papers"][0]["excerpt"])
            self.assertEqual(len(packet["durable_context"]["projects"]), 1)
            self.assertEqual(len(packet["durable_context"]["grants"]), 1)
            self.assertEqual(len(packet["durable_context"]["open_hypotheses"]), 1)
            self.assertEqual(len(packet["durable_context"]["concept_stubs"]), 1)

            rendered = preflight.format_briefing(packet)
            self.assertIn("mode: deep", rendered)
            self.assertIn("smith-2026-demo", rendered)

    def test_preflight_explicit_vs_background_sqlite_classification(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            vault = root / "vault"
            db_path = root / "queue.sqlite"
            _init_vault(vault)

            _write_md(vault / "notes" / "seed.md", {"kind": "note", "slug": "seed", "title": "Seed"}, "Seed.")
            base_sha = _commit_all(vault, "seed", iso_date="2026-12-01T12:00:00-08:00")

            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_run_at": "2026-12-09T03:00:00-08:00",
                        "last_run_mode": "daily",
                        "last_commit": base_sha,
                        "last_deep_run": "2026-12-06",
                        "deferred_papers": [],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )

            rows = []
            for i in range(1, 3):
                fname = f"explicit-{i}.md"
                _write_md(
                    vault / "papers" / fname,
                    {"kind": "paper", "slug": f"explicit-{i}", "title": f"Explicit {i}", "status": "published", "year": 2026},
                    f"## Summary\n### Context\nExplicit paper {i}.\n",
                )
                rows.append((fname, {"requested": True}))
            for i in range(1, 5):
                fname = f"bg-{i}.md"
                _write_md(
                    vault / "papers" / fname,
                    {"kind": "paper", "slug": f"bg-{i}", "title": f"Background {i}", "status": "published", "year": 2024},
                    f"## Summary\n### Context\nBackground paper {i}.\n",
                )
                rows.append((fname, {"requested": False}))

            _create_queue_db(db_path, rows)
            _commit_all(vault, "ingest(papers): add 6 papers", iso_date="2026-12-09T10:00:00-08:00")

            # Thursday (not Sunday, 4 days since deep run -> daily)
            packet = preflight.build_briefing(
                vault, paper_queue_db=db_path, today=datetime.date(2026, 12, 10)
            )
            self.assertEqual(packet["mode"], "daily")
            self.assertEqual([p["slug"] for p in packet["explicit_papers"]], ["explicit-1", "explicit-2"])
            self.assertEqual(packet["background_papers"]["total_count"], 4)
            self.assertEqual(len(packet["background_papers"]["items"]), 4)
            self.assertFalse(packet["quiet_day"])

            # Now test quiet_day threshold when only 2 background papers arrived (<3 -> quiet)
            sha2 = _git(vault, "rev-parse", "HEAD")
            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": sha2,
                        "last_deep_run": "2026-12-06",
                        "deferred_papers": [],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            for i in (5, 6):
                fname = f"bg-{i}.md"
                _write_md(
                    vault / "papers" / fname,
                    {"kind": "paper", "slug": f"bg-{i}", "title": f"Background {i}", "status": "published", "year": 2024},
                    "## Summary\n### Context\nBg.\n",
                )
                rows.append((fname, {"requested": False}))
            db_path.unlink()
            _create_queue_db(db_path, rows)
            _commit_all(vault, "ingest(papers): 2 bg papers", iso_date="2026-12-10T01:00:00-08:00")

            packet2 = preflight.build_briefing(
                vault, paper_queue_db=db_path, today=datetime.date(2026, 12, 10)
            )
            self.assertEqual(packet2["explicit_papers"], [])
            self.assertEqual(packet2["background_papers"]["total_count"], 2)
            self.assertTrue(packet2["quiet_day"])

    def test_preflight_mode_auto_sunday_and_seven_day_deep_trigger(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            _init_vault(vault)
            _write_md(vault / "notes" / "seed.md", {"kind": "note", "slug": "seed", "title": "Seed"}, "Seed.")
            sha = _commit_all(vault, "seed", iso_date="2026-12-01T12:00:00-08:00")

            def _set_deep(last_deep: str) -> None:
                (vault / "docs/rem-cycle/_state.yaml").write_text(
                    yaml.safe_dump(
                        {
                            "schema_version": 1,
                            "last_commit": sha,
                            "last_deep_run": last_deep,
                            "deferred_papers": [],
                            "recent_runs": [],
                        },
                        sort_keys=False,
                    ),
                    encoding="utf-8",
                )

            # Monday 2026-12-07 with deep run yesterday -> daily
            _set_deep("2026-12-06")
            self.assertEqual(
                preflight.build_briefing(vault, today=datetime.date(2026, 12, 7))["mode"],
                "daily",
            )
            # Sunday 2026-12-13 -> deep even if last_deep_run was 3 days ago
            _set_deep("2026-12-10")
            self.assertEqual(
                preflight.build_briefing(vault, today=datetime.date(2026, 12, 13))["mode"],
                "deep",
            )
            # Wednesday 2026-12-16 with last_deep_run 8 days ago -> deep
            _set_deep("2026-12-08")
            self.assertEqual(
                preflight.build_briefing(vault, today=datetime.date(2026, 12, 16))["mode"],
                "deep",
            )

    def test_preflight_burst_overflow_and_deferred_prevents_quiet_day(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            _init_vault(vault)
            _write_md(vault / "notes" / "seed.md", {"kind": "note", "slug": "seed", "title": "Seed"}, "Seed.")
            base_sha = _commit_all(vault, "seed", iso_date="2026-12-01T12:00:00-08:00")

            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": base_sha,
                        "last_deep_run": "2026-12-06",
                        "deferred_papers": [],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            for i in range(1, 6):
                _write_md(
                    vault / "papers" / f"burst-{i}.md",
                    {"kind": "paper", "slug": f"burst-{i}", "title": f"Burst {i}", "status": "published", "year": 2026},
                    f"## Summary\n### Context\nBurst paper {i}.\n",
                )
            head_sha = _commit_all(vault, "ingest(papers): 5 paper burst", iso_date="2026-12-09T12:00:00-08:00")

            p1 = preflight.build_briefing(
                vault, max_explicit_papers=2, today=datetime.date(2026, 12, 10)
            )
            self.assertEqual([x["slug"] for x in p1["explicit_papers"]], ["burst-1", "burst-2"])
            self.assertEqual(
                p1["overflow_to_defer"],
                ["papers/burst-3.md", "papers/burst-4.md", "papers/burst-5.md"],
            )
            self.assertFalse(p1["quiet_day"])

            # Persist deferred_papers and advance last_commit to HEAD; next weekday run must NOT be quiet
            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": head_sha,
                        "last_deep_run": "2026-12-06",
                        "deferred_papers": p1["overflow_to_defer"],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            p2 = preflight.build_briefing(
                vault, max_explicit_papers=2, today=datetime.date(2026, 12, 10)
            )
            self.assertTrue(p2["head_matches_cursor"])
            self.assertFalse(p2["quiet_day"])
            self.assertEqual([x["slug"] for x in p2["explicit_papers"]], ["burst-3", "burst-4"])
            self.assertEqual(p2["overflow_to_defer"], ["papers/burst-5.md"])

            # Verify max_defer bounds bulk-commit overflow so stdout never explodes
            p_capped = preflight.build_briefing(
                vault, max_explicit_papers=2, max_defer=1, today=datetime.date(2026, 12, 10)
            )
            self.assertEqual(len(p_capped["overflow_to_defer"]), 1)
            self.assertEqual(p_capped["overflow_dropped_count"], 0)

            # With 5 new papers, max_explicit=1, max_defer=2 -> 1 selected, 2 deferred, 2 dropped
            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": base_sha,
                        "last_deep_run": "2026-12-06",
                        "deferred_papers": [],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            p_bulk = preflight.build_briefing(
                vault, max_explicit_papers=1, max_defer=2, today=datetime.date(2026, 12, 10)
            )
            self.assertEqual(len(p_bulk["explicit_papers"]), 1)
            self.assertEqual(len(p_bulk["overflow_to_defer"]), 2)
            self.assertEqual(p_bulk["overflow_dropped_count"], 2)

    def test_preflight_ignores_rem_cycle_self_commits(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            _init_vault(vault)
            _write_md(
                vault / "hypotheses" / "h1.md",
                {"kind": "hypothesis", "slug": "h1", "title": "H1", "status": "open", "supports": []},
                "# H1\n",
            )
            base_sha = _commit_all(vault, "seed", iso_date="2026-12-01T12:00:00-08:00")

            # Simulate rem-cycle closeout commit updating hypothesis evidence and recording pre-run HEAD
            _write_md(
                vault / "hypotheses" / "h1.md",
                {"kind": "hypothesis", "slug": "h1", "title": "H1", "status": "open", "supports": ["papers/p1"]},
                "# H1\n\n## Evidence\n- Supported by [[papers/p1]]\n",
            )
            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": base_sha,
                        "last_deep_run": "2026-12-08",
                        "deferred_papers": [],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            _commit_all(
                vault,
                "rem-cycle(daily): append evidence to h1 and update pulse",
                iso_date="2026-12-09T03:05:00-08:00",
            )

            packet = preflight.build_briefing(vault, today=datetime.date(2026, 12, 10))
            self.assertEqual(packet["active_non_papers"], [])
            self.assertEqual(packet["explicit_papers"], [])
            self.assertTrue(packet["quiet_day"])
            self.assertTrue(packet["head_matches_cursor"])
            self.assertEqual(packet["non_rem_commits_since_cursor"], 0)

            # Once a real non-rem-cycle commit lands, head_matches_cursor flips False
            _write_md(
                vault / "notes" / "new-note.md",
                {"kind": "note", "slug": "new-note", "title": "New Note"},
                "A real note.",
            )
            _commit_all(vault, "add real note", iso_date="2026-12-10T01:00:00-08:00")
            packet2 = preflight.build_briefing(vault, today=datetime.date(2026, 12, 10))
            self.assertFalse(packet2["head_matches_cursor"])
            self.assertEqual(packet2["non_rem_commits_since_cursor"], 1)
            self.assertFalse(packet2["quiet_day"])

    def test_preflight_drops_missing_deferred_and_ignores_dirty_worktree(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            _init_vault(vault)
            _write_md(vault / "notes" / "seed.md", {"kind": "note", "slug": "seed", "title": "Seed"}, "Seed.")
            sha = _commit_all(vault, "seed", iso_date="2026-12-01T12:00:00-08:00")

            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": sha,
                        "last_deep_run": "2026-12-08",
                        "deferred_papers": ["papers/deleted-paper.md"],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            # Untracked dirty human draft must not crash or show up in git delta
            _write_md(
                vault / "notes" / "wip-draft.md",
                {"kind": "note", "slug": "wip-draft", "title": "WIP Draft"},
                "Uncommitted draft.",
            )

            packet = preflight.build_briefing(vault, today=datetime.date(2026, 12, 10))
            self.assertEqual(packet["explicit_papers"], [])
            self.assertEqual(packet["active_non_papers"], [])
            self.assertTrue(packet["quiet_day"])

    def test_preflight_sqlite_missing_or_corrupt_falls_back_gracefully(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            vault = root / "vault"
            _init_vault(vault)
            _write_md(vault / "notes" / "seed.md", {"kind": "note", "slug": "seed", "title": "Seed"}, "Seed.")
            base_sha = _commit_all(vault, "seed", iso_date="2026-12-01T12:00:00-08:00")

            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": base_sha,
                        "last_deep_run": "2026-12-08",
                        "deferred_papers": [],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            _write_md(
                vault / "papers" / "p1.md",
                {"kind": "paper", "slug": "p1", "title": "Paper 1", "status": "published", "year": 2026},
                "## Summary\n### Context\nPaper 1 context.\n",
            )
            _commit_all(vault, "add p1", iso_date="2026-12-09T12:00:00-08:00")

            # Missing DB
            p_missing = preflight.build_briefing(
                vault,
                paper_queue_db=root / "does-not-exist.sqlite",
                today=datetime.date(2026, 12, 10),
            )
            self.assertEqual([p["slug"] for p in p_missing["explicit_papers"]], ["p1"])
            self.assertTrue(any("queue" in w.lower() or "sqlite" in w.lower() for w in p_missing["warnings"]))

            # Corrupt DB file
            corrupt = root / "corrupt.sqlite"
            corrupt.write_text("not a sqlite database at all", encoding="utf-8")
            p_corrupt = preflight.build_briefing(
                vault,
                paper_queue_db=corrupt,
                today=datetime.date(2026, 12, 10),
            )
            self.assertEqual([p["slug"] for p in p_corrupt["explicit_papers"]], ["p1"])
            self.assertTrue(any("sqlite" in w.lower() or "queue" in w.lower() for w in p_corrupt["warnings"]))

    def test_preflight_unreachable_commit_falls_back_to_lookback(self) -> None:
        import preflight

        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            _init_vault(vault)
            _write_md(
                vault / "papers" / "recent-p.md",
                {"kind": "paper", "slug": "recent-p", "title": "Recent Paper", "status": "published", "year": 2026},
                "## Summary\n### Context\nRecent work.\n",
            )
            _commit_all(vault, "recent paper", iso_date="2026-12-09T12:00:00-08:00")

            (vault / "docs/rem-cycle/_state.yaml").write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "last_commit": "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
                        "last_deep_run": "2026-12-08",
                        "deferred_papers": [],
                        "recent_runs": [],
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )

            packet = preflight.build_briefing(vault, today=datetime.date(2026, 12, 10))
            self.assertEqual([p["slug"] for p in packet["explicit_papers"]], ["recent-p"])
            self.assertTrue(any("unreachable" in w.lower() for w in packet["warnings"]))


if __name__ == "__main__":
    unittest.main()
