"""Tests for plan.py decisions, run as a subprocess against a temp HOME.

    python3 -m unittest discover -s ~/.kiro/skills/home/mjolnir/scripts \
        -p test_plan.py
"""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(SCRIPTS, "plan.py")
TODO = os.path.join(os.path.dirname(os.path.dirname(SCRIPTS)),
                    "todo", "scripts", "todo.py")


class PlanDecisionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = dict(os.environ, HOME=self.tmp.name,
                        KIRO_SESSION_ID="test")
        self.path = os.path.join(self.tmp.name, ".kiro-mjolnir", "test",
                                 "plan.md")
        os.makedirs(os.path.dirname(self.path))
        self.run_ok(TODO, "create", self.path, "Goal")
        self.run_ok(TODO, "append", self.path, "Implement")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, script, *args):
        return subprocess.run([sys.executable, script, *args], env=self.env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True)

    def run_ok(self, script, *args):
        result = self.run_cmd(script, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def plan(self, *args):
        return self.run_ok(PLAN, *args)

    def decide_db(self):
        return self.plan("decide", "--choice", "sqlite", "--why", "one file",
                         "--title", "Why not postgres?", "--alt", "postgres",
                         "--alt", "flat json", "--impact", "3",
                         "--files", "db.py,models.py").strip()

    def test_decide_prints_sequential_ids(self):
        self.assertEqual(self.decide_db(), "D1")
        self.assertEqual(self.plan("decide", "--choice", "one owner",
                                   "--why", "small").strip(), "D2")

    def test_alt_without_title_fails(self):
        result = self.run_cmd(PLAN, "decide", "--choice", "x", "--why", "y",
                              "--alt", "z")
        self.assertEqual(result.returncode, 1)
        self.assertIn("--title", result.stderr)

    def test_report_lists_only_decisions_with_alternatives_by_impact(self):
        self.plan("decide", "--choice", "one owner", "--why", "small")
        self.plan("decide", "--choice", "tabs", "--why", "house style",
                  "--title", "Why not spaces?", "--alt", "spaces")
        self.decide_db()
        out = self.plan("decisions", "--report")
        self.assertNotIn("one owner", out)
        self.assertLess(out.index("**D3.** sqlite"), out.index("**D2.** tabs"))
        self.assertIn("*Why not postgres?* one file", out)
        self.assertIn("**A)** postgres **B)** flat json", out)
        self.assertIn("| `D3b` |", out)

    def test_report_without_reviewable_decisions(self):
        self.plan("decide", "--choice", "one owner", "--why", "small")
        self.assertEqual(self.plan("decisions", "--report"),
                         "(no reviewable decisions)\n")

    def test_override_by_letter_replaces_decision_and_reopens_plan(self):
        self.decide_db()
        self.run_ok(TODO, "cross", self.path, "done")
        self.assertEqual(self.run_cmd(TODO, "next", self.path).returncode, 1)
        self.assertEqual(self.plan("override", "D1", "--to", "b").strip(),
                         "D2")
        step = self.run_ok(TODO, "next", self.path)
        self.assertIn("Rework D1 -> flat json: change db.py, models.py", step)
        table = self.plan("decisions")
        self.assertIn("| D1 | sqlite | one file | 2 | overridden | yes |",
                      table)
        self.assertIn("| D2 | flat json | operator override | 0 | taken |",
                      table)
        self.assertEqual(self.plan("decisions", "--report"),
                         "(no reviewable decisions)\n")

    def test_override_with_own_text_and_unknown_letter(self):
        self.decide_db()
        self.plan("override", "D1", "--to", "duckdb", "--note", "need SQL")
        self.assertIn("| D2 | duckdb | operator override: need SQL |",
                      self.plan("decisions"))
        self.decide_db()
        result = self.run_cmd(PLAN, "override", "D3", "--to", "z")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no alternative z", result.stderr)

    def test_override_twice_fails(self):
        self.decide_db()
        self.plan("override", "D1", "--to", "a")
        result = self.run_cmd(PLAN, "override", "D1", "--to", "b")
        self.assertEqual(result.returncode, 1)
        self.assertIn("already overridden", result.stderr)

    def test_override_asks_to_recheck_later_decisions_sharing_files(self):
        self.decide_db()
        self.plan("decide", "--choice", "orm", "--why", "less sql",
                  "--title", "Why not raw sql?", "--alt", "raw sql",
                  "--files", "models.py")
        self.plan("decide", "--choice", "click", "--why", "known",
                  "--title", "Why not argparse?", "--alt", "argparse",
                  "--files", "cli.py")
        self.plan("override", "D1", "--to", "a")
        with open(self.path) as f:
            recheck = [l for l in f if "Re-check" in l]
        self.assertEqual(len(recheck), 1)
        self.assertIn("Re-check D2, which share files with D1", recheck[0])
        self.assertNotIn("D3", recheck[0])

    def test_supersede_after_override_shows_in_after_report(self):
        self.decide_db()
        self.plan("decide", "--choice", "orm", "--why", "less sql",
                  "--title", "Why not raw sql?", "--alt", "raw sql",
                  "--files", "models.py")
        override_id = self.plan("override", "D1", "--to", "a").strip()
        self.plan("decide", "--choice", "raw sql", "--why", "postgres types",
                  "--title", "Why not an orm?", "--alt", "orm",
                  "--files", "models.py", "--supersedes", "D2")
        out = self.plan("decisions", "--report", "--after", override_id)
        self.assertIn("**D4.** raw sql", out)
        self.assertNotIn("D2.", out)
        self.assertNotIn("| Reply |", out)
        self.assertIn("| D2 | orm | less sql | 1 | superseded |",
                      self.plan("decisions"))

    def test_fail_still_blocks_on_third_attempt(self):
        for attempt in (1, 2):
            self.plan("fail", "--hypothesis", f"h{attempt}", "--outcome", "o")
        result = self.run_cmd(PLAN, "fail", "--hypothesis", "h3",
                              "--outcome", "o")
        self.assertEqual(result.returncode, 1)
        self.assertIn("3 failed attempts", result.stderr)


if __name__ == "__main__":
    unittest.main()
