"""Meaningful checks for public-data isolation and truthful card generation."""

import importlib.util
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update_profile.py"
SPEC = importlib.util.spec_from_file_location("update_profile", SCRIPT)
profile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(profile)


def repo(name, **overrides):
    value = dict(name=name, private=False, fork=False, visibility="public",
                 owner={"login": "example"}, stargazers_count=2, pushed_at="2026-11-29T10:00:00Z")
    value.update(overrides)
    return value


class ProfileTests(unittest.TestCase):
    def test_private_forks_and_foreign_repos_never_reach_language_endpoint(self):
        pages = [[repo("public"), repo("secret", private=True, visibility="private"),
                  repo("fork", fork=True), repo("unknown", visibility=None)],
                 [repo("second", stargazers_count=3, pushed_at="2026-11-30T01:00:00Z"),
                  repo("foreign", owner={"login": "someone-else"})]]
        with patch.object(profile, "api", side_effect=[pages, {"Python": 200}, {"Python": 100, "Rust": 100}]) as api:
            snapshot = profile.collect_snapshot("example")
        self.assertEqual(snapshot["repository_count"], 2)
        self.assertEqual(snapshot["stars"], 5)
        self.assertEqual(snapshot["languages"], {"Python": 300, "Rust": 100})
        self.assertEqual(snapshot["last_push"], "2026-11-30")
        self.assertEqual([call.args[0] for call in api.call_args_list[1:]],
                         ["repos/example/public/languages", "repos/example/second/languages"])

    def test_api_failure_preserves_both_existing_cards(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "profile").mkdir()
            for filename in ("stats.svg", "top-langs.svg"):
                (root / "profile" / filename).write_text("previous snapshot", encoding="utf-8")
            with patch.object(profile, "ROOT", root), patch.object(profile, "api", side_effect=RuntimeError("API unavailable")):
                with self.assertRaises(RuntimeError):
                    profile.main()
            for filename in ("stats.svg", "top-langs.svg"):
                self.assertEqual((root / "profile" / filename).read_text(), "previous snapshot")

    def test_empty_account_has_truthful_empty_state(self):
        with patch.object(profile, "api", return_value=[[]]):
            snapshot = profile.collect_snapshot("example")
        self.assertEqual(snapshot["repository_count"], 0)
        self.assertEqual(snapshot["last_push"], "No public pushes yet")
        cards = profile.render_cards(snapshot)
        self.assertIn("No public language data yet.", cards["top-langs.svg"])
        for svg in cards.values():
            ET.fromstring(svg)

    def test_language_labels_are_escaped_and_overflow_grouped_as_other(self):
        snapshot = dict(repository_count=1, stars=0, last_push="2026-11-30", updated="2026-11-30",
                        languages={"A<script>&": 1000, **{f"Language {i}": 100-i for i in range(8)}})
        svg = profile.render_cards(snapshot)["top-langs.svg"]
        ET.fromstring(svg)
        self.assertNotIn("<script>", svg)
        self.assertIn("A&lt;script&gt;&amp;", svg)
        self.assertIn(">Other</text>", svg)
        self.assertNotIn(">Language 7</text>", svg)

    def test_small_nonzero_language_share_is_not_reported_as_zero(self):
        snapshot = dict(repository_count=1, stars=0, last_push="2026-11-30", updated="2026-11-30",
                        languages={"Python": 100000, "Shell": 1})
        svg = profile.render_cards(snapshot)["top-langs.svg"]
        self.assertIn("&lt;0.1%", svg)


if __name__ == "__main__":
    unittest.main()
