import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "game-polish" / "scripts"))
import score


def record(rater="one", marks="7" * 10, **kwargs):
    axes = {k: [int(v), [1, 2], "图 1 与图 2 的相同信封"] for k, v in zip(score.AXES, marks)}
    row = dict(id="M", rater=rater, frames=2, blind=True, **axes,
               action="保留信封", check="查找信封的缺口")
    return {**row, **kwargs}


class TestEval(unittest.TestCase):
    def run_files(self, *rounds):
        with TemporaryDirectory() as d:
            paths = []
            for i, rows in enumerate(rounds):
                path = Path(d) / f"{i}.jsonl"
                path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
                paths.append(path)
            return score.evaluate(paths)

    def test_examples(self):
        x, y = score.evaluate([ROOT / "examples" / f"round-{s}.jsonl" for s in "ab"])
        self.assertEqual((x["status"], x["total"], x["review_reasons"]),
                         ("paired", 76, ["G_gap"]))
        self.assertEqual((y["status"], y["total"]), ("insufficient", None))

    def test_zero_is_a_score(self):
        out, = self.run_files([record(marks="0"*10)])
        self.assertEqual((out["status"], out["total"]), ("single", 0))

    def test_scores_preserve_half_points_and_order(self):
        a, b = record(marks="6"*10), record("two", "7"+"6"*9)
        for left, right in ((a, b), (b, a)):
            out, = self.run_files([left], [right])
            self.assertEqual((out["status"], out["total"], out["scores"]["A"]),
                             ("paired", 60.5, 6.5))

    def test_equal_totals_can_hide_axis_gaps(self):
        out, = self.run_files([record(marks="93"+"7"*8)], [record("two", "39"+"7"*8)])
        self.assertEqual(out["review_reasons"], ["A_gap", "B_gap"])

    def test_total_gap_at_boundary(self):
        out, = self.run_files([record(marks="7"*10)], [record("two", "8"*10)])
        self.assertEqual(out["review_reasons"], ["total_gap"])

    def test_unpaired_ids(self):
        result = self.run_files([record(id="B")], [record("two", id="A")])
        self.assertEqual([r["id"] for r in result], ["A", "B"])
        self.assertTrue(all(r["total"] is None and r["status"] == "incomplete" for r in result))

    def test_no_false_blind_pair(self):
        for other in (record("two", frames=3),
                      dict(id="M", rater="two", frames=1, blind=True,
                           status="insufficient", reason="只有一张")):
            out, = self.run_files([record()], [other])
            self.assertEqual((out["total"], out["status"]), (None, "incomplete"))
        out, = self.run_files([record(blind=False)])
        self.assertEqual(out["status"], "informed_single")

    def test_informed_pair_preserves_evidence_and_flags(self):
        out, = self.run_files([record()], [record("two", "9"*10, blind=False)])
        self.assertEqual(out["status"], "informed_pair")
        self.assertIsNone(out["blind_total"])
        self.assertEqual(out["total"], 80)
        self.assertEqual(out["review_reasons"], ["total_gap"])
        self.assertEqual(out["totals"], {"one": 70, "two": 90})

    def test_hundred_and_group_weights(self):
        out, = self.run_files([record(marks=[10]*10)])
        self.assertEqual((out["total"], out["scale"], out["blind_total"]), (100, 100, 100))
        self.assertEqual(out["groups"], dict(craft=40, clarity=20, play=30, coverage=10))

    def test_nearby_scores(self):
        out, = self.run_files([record()], [record("two", "8"*9+"7")])
        self.assertEqual((out["total"], out["review_reasons"]), (74.5, []))

    def test_legacy_needs_rescoring(self):
        with self.assertRaisesRegex(ValueError, "rescore"):
            self.run_files([record(marks="2222")])

    def test_last_axis_boundary(self):
        out, = self.run_files([record()], [record("two", "7"*9+"4")])
        self.assertEqual(out["review_reasons"], ["J_gap"])

    def test_invalid_cells(self):
        for cell in ([True, [1], "a"], [2.0, [1], "a"], [-1, [1], "a"],
                     [11, [1], "a"], [1, [1, 1], "a"], [1, [], "a"],
                     [2, [3], "a"], [2, [1], "   "], [], None):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                score.validate(record(A=cell))

    def test_wrong_fields(self):
        for kw in (dict(blind=1), dict(id=""), dict(frames=1), dict(rater=" "),
                   dict(check="  "), dict(total=12), dict(frames=True)):
            with self.subTest(fields=kw), self.assertRaises(ValueError):
                score.validate(record(**kw))

    def test_reused_rater_duplicate_ids_and_mixed_round(self):
        for data in (([record()], [record()]), ([record(), record()],),
                     ([record(), record("two", id="N")],), ([],)):
            with self.assertRaises(ValueError):
                self.run_files(*data)

    def test_json_keys_must_be_unique(self):
        with self.assertRaises(ValueError):
            json.loads('{"id":"X","id":"Y"}', object_pairs_hook=score.unique_keys)


if __name__ == "__main__":
    unittest.main()
