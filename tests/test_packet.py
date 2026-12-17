import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "game-polish-eval" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import packet
import score


class TestPackets(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.folder = self.path / "set"
        self.images = [self.path / name for name in ("secret-one.png", "secret-two.png")]
        # Synthetic byte fixtures for header checks, not evaluation inputs.
        for i, p in enumerate(self.images):
            p.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes([i]))

    def make(self):
        item = packet.prepare(self.images, self.folder)
        return [{"id": item, "records": [{"rater": "R1", "frames": 2}]}]

    def test_packet_has_separate_tasks_and_no_source_paths(self):
        result = self.make()
        score.check_packet(self.folder, result)
        for name in ["R1", "R2"]:
            task = (self.folder / f"{name}.md").read_text(encoding="utf-8")
            self.assertIn(f"rater `{name}`", task)
            self.assertIn(result[0]["id"], task)
            self.assertNotIn("secret-", task)
            self.assertNotIn(str(self.path), task)
            self.assertIn("frame-1.png, frame-2.png", task)
        with self.assertRaises(FileExistsError):
            packet.prepare(self.images, self.folder)

    def test_reordering_changes_identity(self):
        original = self.make()
        second = self.path / "other"
        packet.prepare(self.images[::-1], second)
        with self.assertRaisesRegex(ValueError, "wrong packet id"):
            score.check_packet(second, original)

    def test_changed_frame_and_missing_frame(self):
        result = self.make()
        frame = self.folder / "frame-1.png"
        frame.write_bytes(frame.read_bytes() + b"X")
        with self.assertRaisesRegex(ValueError, "wrong packet id"):
            score.check_packet(self.folder, result)
        frame.unlink()
        with self.assertRaises(ValueError):
            packet.packet_info(self.folder)

    def test_refuse_duplicate_or_unrecognized_input(self):
        not_picture = self.path / "fake.jpg"
        not_picture.write_text("not a jpeg", encoding="utf-8")
        for inputs in (self.images[:1], [self.images[0]] * 2, self.images * 2,
                       [self.images[0], not_picture]):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                packet.prepare(inputs, self.folder)
            self.assertFalse(self.folder.exists())

    def test_packet_rejects_wrong_rater_or_count(self):
        result = self.make()
        record = result[0]["records"][0]
        record["frames"] = 3
        with self.assertRaisesRegex(ValueError, "frame count"):
            score.check_packet(self.folder, result)
        record.update(frames=2, rater="stranger")
        with self.assertRaisesRegex(ValueError, "expected R1"):
            score.check_packet(self.folder, result)

    def test_markdown_preserves_disagreement_and_escapes_evidence(self):
        data = score.evaluate([ROOT / "examples" / p for p in ("round-a.jsonl", "round-b.jsonl")])
        data[0]["records"][0]["B"][2] = "x|y\n<img src=x> ![photo](url)"
        art = score.markdown(data)
        for needle in ["8.5 / 12", "crosses_9", "R1", "R2", "Insufficient frames",
                       "x\\|y", "&lt;img", "\\[photo\\]"]:
            self.assertIn(needle, art)
        self.assertNotIn("<img", art)
        self.assertNotIn("![photo]", art)

    def test_cli_refuses_to_overwrite(self):
        out = self.path / "report.md"
        cmd = [sys.executable, str(SCRIPTS / "score.py"),
               str(ROOT / "examples" / "round-a.jsonl"), "--markdown", "--out", str(out)]
        subprocess.run(cmd, check=True, capture_output=True)
        self.assertIn("8 / 12", out.read_text(encoding="utf-8"))
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
