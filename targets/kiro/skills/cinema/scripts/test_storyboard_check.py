"""Tests for storyboard_check.py image and diagram beats, run through its CLI.

    python3 -m unittest discover -s ~/.kiro/skills/home/cinema/scripts \
        -p test_storyboard_check.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECK = Path(__file__).resolve().parent / "storyboard_check.py"
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1640 680"/>'


class ImageBeatTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, name, text):
        path = self.dir / name
        path.write_text(text)
        return str(path)

    def check(self, image):
        board = {"title": "t", "slug": "t", "scenes": [{"id": "s", "beats": [
            {"id": "pic", "narration": "n",
             "visual": {"kind": "image", "title": "t", "image": image}}]}]}
        path = self.file("board.json", json.dumps(board))
        run = subprocess.run([sys.executable, str(CHECK), path],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True)
        return run.returncode, run.stdout

    def test_svg_with_namespace_passes(self):
        self.assertEqual(self.check({"source_path": self.file("a.svg", SVG)}), (0, "\n"))

    def test_png_passes(self):
        self.assertEqual(self.check({"source_path": self.file("a.PNG", "x")})[0], 0)

    def test_missing_file_fails(self):
        code, out = self.check({"source_path": str(self.dir / "gone.svg")})
        self.assertEqual(code, 1)
        self.assertIn("pic: image source_path is not an absolute file", out)

    def test_relative_path_fails(self):
        code, out = self.check({"source_path": "a.svg"})
        self.assertEqual(code, 1)
        self.assertIn("not an absolute file", out)

    def test_no_image_field_fails(self):
        self.assertEqual(self.check(None)[0], 1)

    def test_unsupported_type_fails(self):
        code, out = self.check({"source_path": self.file("a.pdf", "x")})
        self.assertEqual(code, 1)
        self.assertIn("a.pdf is not one of", out)

    def test_svg_without_namespace_fails(self):
        code, out = self.check({"source_path": self.file("a.svg", "<svg/>")})
        self.assertEqual(code, 1)
        self.assertIn("not well-formed SVG", out)

    def test_malformed_svg_fails(self):
        code, out = self.check({"source_path": self.file("a.svg", SVG[:-2])})
        self.assertEqual(code, 1)
        self.assertIn("not well-formed SVG", out)


class DiagramBeatTest(unittest.TestCase):
    def check(self, dot):
        board = {"title": "t", "slug": "t", "scenes": [{"id": "s", "beats": [
            {"id": "graph", "narration": "n",
             "visual": {"kind": "diagram", "title": "t", "dot": dot}}]}]}
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            json.dump(board, f)
            f.flush()
            run = subprocess.run([sys.executable, str(CHECK), f.name],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 universal_newlines=True)
        return run.returncode, run.stdout

    def test_valid_dot_passes(self):
        self.assertEqual(self.check('digraph G { a [label="x"]; a -> b; }'), (0, "\n"))

    def test_unescaped_quote_in_label_fails(self):
        code, out = self.check('digraph G { a [label="say "hi""]; }')
        self.assertEqual(code, 1)
        self.assertIn("graph: dot cannot draw the diagram", out)
        self.assertIn("syntax error", out)

    def test_empty_dot_fails(self):
        code, out = self.check("  ")
        self.assertEqual(code, 1)
        self.assertIn("graph: diagram beat has no dot source", out)


if __name__ == "__main__":
    unittest.main()
