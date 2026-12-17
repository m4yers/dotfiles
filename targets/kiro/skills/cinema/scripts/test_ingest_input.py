"""Tests for the ingest-input task's output path. Run them on the Python
loom runs tool tasks with (io_types.py needs 3.10+):

    uv run --project ~/.kiro/skills/home/loomv2/scripts/loom python -m \
        unittest discover -s ~/.kiro/skills/home/cinema/scripts \
        -p test_ingest_input.py
"""
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

TASK = Path(__file__).resolve().parents[1] / "loom" / "ingest-input"
sys.path.insert(0, str(TASK))
import tool  # noqa: E402
from io_types import IngestInputInput  # noqa: E402


class OutPathTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved_out_dir = tool.OUT_DIR
        tool.OUT_DIR = Path(self.tmp.name)

    def tearDown(self):
        tool.OUT_DIR = self.saved_out_dir
        self.tmp.cleanup()

    def ingest(self):
        before = datetime.now()
        out = Path(tool.ingest_input(IngestInputInput(subject="Video Name")).out_path)
        stamps = {f"{t:%Y%m%d-%H%M}" for t in (before, datetime.now())}
        return out, stamps

    def test_name_starts_with_local_date_time(self):
        out, stamps = self.ingest()
        self.assertEqual(out.parent, Path(self.tmp.name))
        match = re.fullmatch(r"(\d{8}-\d{4})-video-name\.mp4", out.name)
        self.assertIsNotNone(match, out.name)
        self.assertIn(match.group(1), stamps)

    def test_existing_file_gets_a_numbered_name(self):
        first, _ = self.ingest()
        first.touch()
        second, _ = self.ingest()
        # The two calls can straddle a minute boundary; compare within one.
        if second.name.split("-video-name")[0] == first.name.split("-video-name")[0]:
            self.assertEqual(second.name, first.stem + "-2.mp4")
        else:
            self.assertFalse(second.exists())


if __name__ == "__main__":
    unittest.main()
