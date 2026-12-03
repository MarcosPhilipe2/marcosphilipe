import unittest
import xml.etree.ElementTree as ET
from scripts.language_stats import collect, render


class LanguageStatsTests(unittest.TestCase):
    def test_collect_excludes_profile_forks_private_and_aggregates(self):
        def repo(name, fork=False, private=False):
            return dict(name=name, fork=fork, private=private, owner={"login": "owner"})
        responses = {
            "/users/owner/repos?type=owner&per_page=100&page=1":
                [repo("a"), repo("b"), repo("owner"), repo("fork", True), repo("private", private=True)],
            "/repos/owner/a/languages": {"Python": 30},
            "/repos/owner/b/languages": {"Python": 20, "HTML": 50},
        }
        self.assertEqual(collect("owner", responses.__getitem__), {"Python": 50, "HTML": 50})

    def test_pagination(self):
        repos = [dict(name="owner", fork=False, private=False, owner={"login": "owner"})] * 100
        calls = []
        def get(path):
            calls.append(path)
            return repos if path.endswith("page=1") else []
        self.assertEqual(collect("owner", get), {})
        self.assertEqual(len(calls), 2)

    def test_svg_percentages_and_escaping(self):
        svg = render({"Python": 75, "A&B": 25})
        ET.fromstring(svg)
        self.assertIn("75.0%", svg)
        self.assertIn("25.0%", svg)
        self.assertIn("A&amp;B", svg)

    def test_other_bucket(self):
        svg = render({str(i): 1 for i in range(8)})
        self.assertIn("Other", svg)
        self.assertIn("25.0%", svg)

    def test_empty_data_fails(self):
        with self.assertRaises(ValueError):
            render({})

    def test_api_failure_propagates(self):
        def fail(path):
            raise OSError("API failure")
        with self.assertRaises(OSError):
            collect("owner", fail)


if __name__ == "__main__":
    unittest.main()
