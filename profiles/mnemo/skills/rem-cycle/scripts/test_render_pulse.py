from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import unittest

import yaml

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _sample_valid_pulse() -> dict:
    return {
        "schema_version": 1,
        "updated_at": "2026-12-10T03:08:00-08:00",
        "last_mode": "daily",
        "active_attention": [
            {
                "slug": "ligand-mimetic-agonists",
                "theme": "Ligand-mimetic receptor agonist antibodies",
                "velocity": "rising",
                "first_seen": "2026-12-01",
                "last_active": "2026-12-10",
                "explicit_signals_30d": 4,
                "summary": "Four explicit papers and a collaborator sync converge on agonist mimicry.",
                "anchors": ["grants/example-grant", "papers/example-2026-a"],
            }
        ],
        "connections_and_tensions": [
            {
                "id": "2026-12-10-example-tension",
                "discovered": "2026-12-10",
                "kind": "tension",
                "salience": "high",
                "status": "active",
                "title": "New benchmark validates half of aim 2 while leaving repertoire side open",
                "summary": "Recent study confirms structural mimicry but relies on synthetic libraries.",
                "why_now": "Directly affects active grant framing.",
                "sources": ["papers/example-2026-a", "grants/example-grant"],
                "surfaced_in": ["digest:2026-12-14"],
            }
        ],
        "deep_dive_candidates": [
            {
                "id": "2026-12-10-cluster-agonists",
                "added": "2026-12-10",
                "kind": "trending_cluster",
                "topic": "Ligand-mimetic receptor agonists from human repertoires",
                "why_now": "Four explicit ingestions across two active threads in two weeks.",
                "sources": ["papers/example-2026-a", "interactions/2026-12-08-sync"],
                "used_in": ["podcast:2026-12-15"],
            }
        ],
        "recent_graph_moves": [
            {
                "date": "2026-12-10",
                "action": "concept_created",
                "target": "concepts/ligand-mimetic-agonists",
                "note": "Crystallized from 4 explicit papers and collaborator sync.",
            }
        ],
    }


class TestRenderPulse(unittest.TestCase):
    def test_valid_empty_clean_slate_pulse_renders_clean_markdown(self) -> None:
        import render_pulse

        empty_pulse = {
            "schema_version": 1,
            "updated_at": "2026-12-10T00:00:00-08:00",
            "last_mode": "initial",
            "active_attention": [],
            "connections_and_tensions": [],
            "deep_dive_candidates": [],
            "recent_graph_moves": [],
        }
        self.assertEqual(render_pulse.validate_pulse(empty_pulse), [])

        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp)
            rc = vault / "docs" / "rem-cycle"
            rc.mkdir(parents=True)
            (rc / "pulse.yaml").write_text(yaml.safe_dump(empty_pulse, sort_keys=False), encoding="utf-8")

            out_path = render_pulse.validate_and_render(vault)
            self.assertEqual(out_path, rc / "PULSE.md")
            md = out_path.read_text(encoding="utf-8")
            self.assertIn("# Brain Pulse", md)
            self.assertIn("## Active attention", md)
            self.assertIn("## Connections and tensions", md)
            self.assertIn("## Deep-dive candidates", md)
            self.assertIn("## Recent graph moves", md)
            self.assertIn("_(none)_", md)

    def test_valid_populated_pulse_renders_deterministically_and_preserves_consumer_tags(self) -> None:
        import render_pulse

        pulse = _sample_valid_pulse()
        self.assertEqual(render_pulse.validate_pulse(pulse), [])

        md1 = render_pulse.render_pulse_markdown(pulse)
        md2 = render_pulse.render_pulse_markdown(pulse)
        self.assertEqual(md1, md2)
        self.assertIn("Ligand-mimetic receptor agonist antibodies", md1)
        self.assertIn("rising", md1)
        self.assertIn("digest:2026-12-14", md1)
        self.assertIn("podcast:2026-12-15", md1)
        self.assertIn("concepts/ligand-mimetic-agonists", md1)

    def test_rejects_invalid_enums_missing_sources_and_duplicate_ids(self) -> None:
        import render_pulse

        bad = _sample_valid_pulse()
        bad["active_attention"][0]["velocity"] = "exploding"
        bad["connections_and_tensions"][0]["kind"] = "vibe"
        bad["connections_and_tensions"][0]["sources"] = []
        dup = dict(bad["deep_dive_candidates"][0])
        bad["deep_dive_candidates"].append(dup)

        errors = render_pulse.validate_pulse(bad)
        joined = "\n".join(errors)
        self.assertIn("velocity", joined)
        self.assertIn("kind", joined)
        self.assertIn("sources", joined)
        self.assertIn("duplicate", joined.lower())

    def test_rejects_cap_overflows(self) -> None:
        import render_pulse

        pulse = _sample_valid_pulse()
        # 16 active attention themes exceeds cap of 15
        pulse["active_attention"] = [
            {
                "slug": f"theme-{i}",
                "theme": f"Theme {i}",
                "velocity": "steady",
                "first_seen": "2026-12-01",
                "last_active": "2026-12-10",
                "explicit_signals_30d": 1,
                "summary": "Summary.",
                "anchors": [f"papers/p-{i}"],
            }
            for i in range(16)
        ]
        # 26 active connections exceeds cap of 25
        pulse["connections_and_tensions"] = [
            {
                "id": f"conn-{i}",
                "discovered": "2026-12-10",
                "kind": "bridge",
                "salience": "medium",
                "status": "active",
                "title": f"Bridge {i}",
                "summary": "Summary.",
                "why_now": "Now.",
                "sources": [f"papers/p-{i}"],
                "surfaced_in": [],
            }
            for i in range(26)
        ]
        # 11 unused deep dives exceeds cap of 10
        pulse["deep_dive_candidates"] = [
            {
                "id": f"dd-{i}",
                "added": "2026-12-10",
                "kind": "single_paper",
                "topic": f"Topic {i}",
                "why_now": "Now.",
                "sources": [f"papers/p-{i}"],
                "used_in": [],
            }
            for i in range(11)
        ]

        errors = render_pulse.validate_pulse(pulse)
        joined = "\n".join(errors)
        self.assertIn("active_attention", joined)
        self.assertIn("connections_and_tensions", joined)
        self.assertIn("deep_dive_candidates", joined)

        # Resolved connections and already-used deep dives do NOT trip active caps
        pulse["active_attention"] = pulse["active_attention"][:15]
        pulse["connections_and_tensions"][0]["status"] = "resolved"
        pulse["deep_dive_candidates"][0]["used_in"] = ["podcast:2026-12-15"]
        self.assertEqual(render_pulse.validate_pulse(pulse), [])

    def test_render_pulse_fails_closed_without_clobbering_existing_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp)
            rc = vault / "docs" / "rem-cycle"
            rc.mkdir(parents=True)
            sentinel = "# Existing Valid Pulse\nDO NOT CLOBBER\n"
            pulse_md = rc / "PULSE.md"
            pulse_md.write_text(sentinel, encoding="utf-8")

            bad = _sample_valid_pulse()
            bad["connections_and_tensions"][0]["sources"] = []
            (rc / "pulse.yaml").write_text(yaml.safe_dump(bad, sort_keys=False), encoding="utf-8")

            script = SCRIPTS_DIR / "render_pulse.py"
            proc = subprocess.run(
                [sys.executable, str(script), "--vault", str(vault)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("sources", proc.stderr)
            self.assertEqual(pulse_md.read_text(encoding="utf-8"), sentinel)

            # Valid --check-only exits 0 and does not rewrite PULSE.md
            good = _sample_valid_pulse()
            (rc / "pulse.yaml").write_text(yaml.safe_dump(good, sort_keys=False), encoding="utf-8")
            proc_check = subprocess.run(
                [sys.executable, str(script), "--vault", str(vault), "--check-only"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_check.returncode, 0, proc_check.stderr)
            self.assertEqual(pulse_md.read_text(encoding="utf-8"), sentinel)


if __name__ == "__main__":
    unittest.main()
