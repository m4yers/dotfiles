"""Tests for the retro-table dashboard, run as a subprocess against temp dirs.

    python3 -m unittest discover -s ~/.kiro/skills/home/retro/scripts \
        -p test_retro_table.py
"""
import json
import os
import re
import subprocess
import tempfile
import unittest

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
RETRO_TABLE = os.path.join(SCRIPTS, "retro-table.sh")
RETRO_SKILL = os.path.dirname(SCRIPTS)


class DashboardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def item(self, key, title, severity, area="skill", target="sifu", **extra):
        data = dict(area=area, action="update", severity=severity,
                    target=target, title=title, **extra)
        with open(os.path.join(self.tmp.name, key + ".json"), "w") as f:
            json.dump(data, f)

    def run_table(self, *args):
        result = subprocess.run(
            [RETRO_TABLE, "--dir", self.tmp.name] + list(args),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def rows(self):
        """Dashboard body rows as lists of cell strings."""
        lines = [l for l in self.run_table().splitlines() if l.startswith("|")]
        header, rule, body = lines[0], lines[1], lines[2:]
        self.assertEqual(split(header), ["#", "Date", "Severity", "Where", "Finding"])
        self.assertTrue(set(rule) <= set("|- "), rule)
        return [split(l) for l in body]

    def test_newest_day_first_then_severity_then_newest_time(self):
        self.item("20261220-094500-000000", "today low", "low")
        self.item("20261220-120000-000000", "today medium", "medium")
        self.item("20261220-101500-000000", "today high", "high")
        self.item("20261219-080000-000000", "yesterday high early", "high")
        self.item("20261219-230000-000000", "yesterday high late", "high")
        self.item("manual-note", "undated medium", "medium")

        rows = self.rows()

        self.assertEqual([r[4] for r in rows], [
            "today high", "today medium", "today low",
            "yesterday high late", "yesterday high early", "undated medium"])
        self.assertEqual([r[0] for r in rows], ["1", "2", "3", "4", "5", "6"])
        self.assertEqual(rows[0][1], "Dec 20 10:15")
        self.assertEqual(rows[5][1], "—")

    def test_list_numbers_match_dashboard_and_have_no_groups(self):
        self.item("20261219-080000-000000", "older", "high")
        self.item("20261220-080000-000000", "newer", "low")

        listed = json.loads(self.run_table("--list"))

        self.assertEqual([(i["id"], i["title"]) for i in listed],
                         [(1, "newer"), (2, "older")])
        self.assertTrue(all("group" not in i for i in listed))
        self.assertEqual([r[4] for r in self.rows()], ["newer", "older"])

    def test_where_names_project_path_tail_and_deferred(self):
        self.item("20261220-080000-000000", "long code path", "high",
                  area="code", root="/home/u/dotfiles",
                  target="targets/kiro/skills/sifu/references/completion.md")
        self.item("20261220-070000-000000", "short code path", "high",
                  area="code", root="/home/u/celeste", target="scripts/host.sh")
        self.item("20261220-060000-000000", "edits retro", "high",
                  area="code", root=RETRO_SKILL, target="SKILL.md")

        where = [r[3] for r in self.rows()]

        self.assertEqual(where[0], "dotfiles · `…/sifu/references/completion.md`")
        self.assertEqual(where[1], "celeste · `scripts/host.sh`")
        self.assertTrue(where[2].endswith("*(deferred)*"), where[2])

    def test_pipe_in_title_stays_in_its_cell(self):
        self.item("20261220-080000-000000", "a | b", "high")

        rows = self.rows()

        self.assertEqual(len(rows[0]), 5)
        self.assertEqual(rows[0][4], "a \\| b")


def split(line):
    """Cells of a markdown table row, honouring escaped pipes."""
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]


if __name__ == "__main__":
    unittest.main()
