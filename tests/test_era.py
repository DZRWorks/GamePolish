import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "game-polish" / "scripts"))
import score


class EraTests(unittest.TestCase):
    def setUp(self):
        self.results = score.evaluate([ROOT / "examples" / f"round-{k}.jsonl" for k in "ab"])
        self.config = json.loads((ROOT / "examples/era.json").read_text(encoding="utf8"))
        self.item = self.config["items"]["X1"]

    def apply(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "metadata.json"
            path.write_text(json.dumps(self.config), encoding="utf8")
            return score.with_era(self.results, path)

    def test_example_and_backwards_compatibility(self):
        original = json.dumps(self.results)
        a, b = self.apply()
        self.assertEqual(json.dumps(self.results), original)
        self.assertEqual(a["total"], 76)
        self.assertEqual(a["blind_total"], 76)
        self.assertEqual(a["review_reasons"], ["G_gap"])
        self.assertIsNone(b["era"])
        self.assertAlmostEqual(a["era"]["total"], 77.5, places=3)
        self.assertAlmostEqual(a["era"]["credit"], 1.5, places=3)
        self.assertAlmostEqual(a["era"]["scores"]["B"], 9, places=3)
        self.assertEqual(a["era"]["scores"]["G"], 6)
        self.assertIn("77.50/100", score.markdown([a, b]))
        self.assertNotIn("Era-adjusted", score.markdown(self.results))

    def test_release_day_no_bonus_and_chronology(self):
        self.config["as_of"] = self.item["released"]
        self.assertEqual(self.apply()[0]["era"]["credit"], 0)
        self.config["as_of"] = "2021-12-18"
        mid = self.apply()[0]["era"]
        self.assertAlmostEqual(mid["credit"], 1, places=3)
        self.config["as_of"] = "2099-12-18"
        much_later = self.apply()[0]["era"]
        self.assertTrue(mid["credit"] < much_later["credit"] <= 2)
        self.config["half_life_years"] = 100
        self.assertLess(self.apply()[0]["era"]["credit"], much_later["credit"])

    def test_missing_metadata_and_zero_adjustment_are_distinct(self):
        self.item["gaps"] = {}
        self.assertEqual(self.apply()[0]["era"]["total"], 76)
        self.config["items"]["X2"] = self.item
        self.assertIsNone(self.apply()[1]["era"])
        self.config["items"] = {}
        self.assertIsNone(self.apply()[0]["era"])

    def test_both_axes_never_above_ten(self):
        self.item["gaps"]["B"]["points"] = 2.5
        self.item["gaps"]["C"] = dict(self.item["gaps"]["B"], points=1, frames=[1])
        self.config["half_life_years"] = 0.001
        output = self.apply()[0]["era"]
        self.assertEqual(output["total"], 79.5)
        self.assertEqual((output["scores"]["B"], output["scores"]["C"]), (10, 10))

    def test_reject_out_of_scope_and_unsupported_claims(self):
        good = self.item["gaps"]["B"]
        for invalid in ({"G": good}, {"B": {}}, [], {"C": dict(good, points=1, frames=[3])},
                        *[{"B": dict(good, points=p)} for p in (0, -1, True, "1", 0.2, 3, float("nan"))],
                        *[{"B": dict(good, frames=f)} for f in ([], [0], [True], [1, 1], [4])],
                        {"B": dict(good, evidence=" ")}, {"B": dict(good, source="")}):
            with self.subTest(gaps=invalid), self.assertRaises(ValueError):
                self.item["gaps"] = invalid
                self.apply()

    def test_bad_format_dates_and_parameters(self):
        valid = self.config
        for change in ({"items": {"typo": self.item}}, {"as_of": "1990-01-01"},
                       {"as_of": "2026-02-29"}, {"as_of": "20261218"}, {"as_of": None},
                       {"items": {"X1": dict(self.item, source="")}},
                       *[{"half_life_years": h} for h in (0, -2, True, float("inf"), 10**400, "five")]):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.config = {**valid, **change}
                self.apply()

    def test_markdown_escapes_claims(self):
        self.item["note"] = "<unsafe>\n# next"
        self.item["gaps"]["B"]["evidence"] = "[click](bad)"
        md = score.markdown(self.apply())
        self.assertNotIn("<unsafe>", md)
        self.assertNotIn("[click](bad)", md)


if __name__ == "__main__":
    unittest.main()
