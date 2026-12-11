"""Tests for todo.py, run as a subprocess against temp files.

    python3 -m unittest discover -s ~/.kiro/skills/home/todo/scripts \
        -p test_todo.py
"""
import os
import subprocess
import sys
import tempfile
import unittest

TODO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "todo.py")


class TodoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "todo.md")

    def tearDown(self):
        self.tmp.cleanup()

    def todo(self, command, *args):
        return subprocess.run(
            [sys.executable, TODO, command, self.path] + list(args),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)

    def ok(self, command, *args):
        result = self.todo(command, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def write(self, text):
        with open(self.path, "w") as f:
            f.write(text)

    def read(self):
        with open(self.path) as f:
            return f.read()

    def test_help_prints_commands_and_format(self):
        result = subprocess.run(
            [sys.executable, TODO, "help"], stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        for word in ("create", "strike", "- [-] ~~struck item~~", "Exit codes"):
            self.assertIn(word, result.stdout)

    def test_create_writes_title(self):
        self.ok("create", "Plan")
        self.assertEqual(self.read(), "# Plan\n\n")

    def test_create_refuses_existing_file(self):
        self.write("# Old\n")
        result = self.todo("create", "Plan")
        self.assertEqual(result.returncode, 2)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(self.read(), "# Old\n")

    def test_delete_removes_file(self):
        self.ok("create", "Plan")
        self.ok("delete")
        self.assertFalse(os.path.exists(self.path))

    def test_missing_file_fails(self):
        result = self.todo("next")
        self.assertEqual(result.returncode, 2)
        self.assertIn(self.path, result.stderr)

    def test_next_prints_first_open_item(self):
        self.write("# T\n\n- [x] a\n  > done\n- [ ] b\n- [ ] c\n")
        self.assertEqual(self.ok("next"), "b\n")

    def test_next_exits_1_when_all_done(self):
        self.write("# T\n\n- [x] a\n")
        result = self.todo("next")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")

    def test_append_adds_at_end(self):
        self.ok("create", "T")
        self.ok("append", "a")
        self.ok("append", "b")
        self.assertEqual(self.read(), "# T\n\n- [ ] a\n- [ ] b\n")

    def test_insert_goes_before_current_and_becomes_current(self):
        self.write("# T\n\n- [x] a\n- [ ] b\n")
        self.ok("insert", "c")
        self.assertEqual(self.read(), "# T\n\n- [x] a\n- [ ] c\n- [ ] b\n")
        self.assertEqual(self.ok("next"), "c\n")

    def test_insert_appends_when_nothing_current(self):
        self.write("# T\n\n- [x] a\n")
        self.ok("insert", "b")
        self.assertEqual(self.read(), "# T\n\n- [x] a\n- [ ] b\n")

    def test_cross_marks_done_with_comment(self):
        self.write("# T\n\n- [ ] a\n- [ ] b\n")
        self.ok("cross", "done\nsecond line")
        self.assertEqual(
            self.read(),
            "# T\n\n- [x] a\n  > done\n  > second line\n- [ ] b\n")
        self.assertEqual(self.ok("next"), "b\n")

    def test_strike_marks_skipped_with_comment(self):
        self.write("# T\n\n- [ ] a\n- [ ] b\n")
        self.ok("strike", "not needed")
        self.assertEqual(
            self.read(), "# T\n\n- [-] ~~a~~\n  > not needed\n- [ ] b\n")
        self.assertEqual(self.ok("next"), "b\n")

    def test_struck_item_is_never_current(self):
        self.write("# T\n\n- [-] ~~a~~\n")
        self.assertEqual(self.todo("next").returncode, 1)

    def test_cross_and_strike_exit_1_without_current(self):
        self.write("# T\n\n- [x] a\n")
        for command in ("cross", "strike"):
            result = self.todo(command, "c")
            self.assertEqual(result.returncode, 1, command)
            self.assertIn("no current item", result.stderr)
        self.assertEqual(self.read(), "# T\n\n- [x] a\n")

    def test_cross_and_strike_reject_blank_comment(self):
        text = "# T\n\n- [ ] a\n"
        self.write(text)
        for command in ("cross", "strike"):
            result = self.todo(command, " \n")
            self.assertEqual(result.returncode, 2, command)
            self.assertIn("comment", result.stderr)
        self.assertEqual(self.read(), text)

    def test_unexpected_line_fails_with_line_number(self):
        text = "# T\n\n- [ ] a\nstray\n"
        self.write(text)
        for args in (("next",), ("append", "b"), ("cross", "c")):
            result = self.todo(*args)
            self.assertEqual(result.returncode, 2, args)
            self.assertIn("line 4", result.stderr)
        self.assertEqual(self.read(), text)

    def test_multi_line_item_text_rejected(self):
        self.ok("create", "T")
        result = self.todo("append", "a\nb")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.read(), "# T\n\n")


if __name__ == "__main__":
    unittest.main()
