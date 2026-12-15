"""Custom script-conventions autochecks: SCR-5-1, 5-3, 5-5, 5-6, 6-1."""
from __future__ import annotations

import subprocess

from conftest import codes, findings_for

SKILL_MD = "---\nname: {name}\ndescription: Demo.\ntype: tool\n---\n# Demo\n"

DEP_PYPROJECT = (
    '[project]\nname = "rep"\nversion = "0.1.0"\n'
    'dependencies = ["pyyaml>=6.0"]\n'
)
SHIM = (
    "#!/usr/bin/env bash\n"
    'D="$(cd "$(dirname "$0")" && pwd)"\n'
    'exec uv run --project "$D/rep" python -m rep "$@"\n'
)


def _dep_skill(extra: dict | None = None, name: str = "demo") -> dict:
    files = {
        "SKILL.md": SKILL_MD.format(name=name),
        "scripts/rep.sh": SHIM,
        "scripts/rep/pyproject.toml": DEP_PYPROJECT,
        "scripts/rep/uv.lock": "version = 1\n",
        "scripts/rep/rep/__init__.py": "",
        "scripts/rep/rep/__main__.py": "print(1)\n",
    }
    files.update(extra or {})
    return files


def _git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True,
                   capture_output=True)


def _git_init(root, ignore: str = ".venv/\n", add: bool = True):
    _git(root, "init", "-q")
    (root / ".gitignore").write_text(ignore, encoding="utf-8")
    if add:
        _git(root, "add", "-A")


# --- SCR-5-1 -----------------------------------------------------------

def test_5_1_pyproject_without_dependencies(make_skill):
    skill = make_skill(_dep_skill({
        "scripts/rep/pyproject.toml":
            '[project]\nname = "rep"\nversion = "0.1.0"\n',
    }))
    assert "SCR-5-1" in codes(skill)


def test_5_1_pyproject_with_empty_dependencies(make_skill):
    skill = make_skill(_dep_skill({
        "scripts/rep/pyproject.toml":
            '[project]\nname = "rep"\ndependencies = []\n',
    }))
    assert "SCR-5-1" in codes(skill)


def test_5_1_multi_file_stdlib_dir_without_pyproject(make_skill):
    skill = make_skill({
        "SKILL.md": SKILL_MD.format(name="demo"),
        "scripts/audit/__init__.py": "",
        "scripts/audit/cli.py": "import json\n",
    })
    hits = findings_for(skill, "SCR-5-1")
    assert [f.filename for f in hits] == ["scripts/audit"]


def test_5_1_single_files_and_dep_package_comply(make_skill):
    skill = make_skill(_dep_skill({
        "scripts/classifier.py": "import json\n",
        "scripts/other.py": "import re\n",
    }))
    assert "SCR-5-1" not in codes(skill)


def test_5_1_venv_and_pycache_ignored(make_skill):
    skill = make_skill({
        "SKILL.md": SKILL_MD.format(name="demo"),
        "scripts/tool.py": "",
        "scripts/__pycache__/x.py": "",
        "scripts/.venv/lib/site.py": "",
    })
    assert "SCR-5-1" not in codes(skill)


# --- SCR-5-3 -----------------------------------------------------------

def test_5_3_dep_package_without_shim(make_skill):
    files = _dep_skill()
    del files["scripts/rep.sh"]
    skill = make_skill(files)
    assert "SCR-5-3" in codes(skill)


def test_5_3_shim_without_uv_project(make_skill):
    skill = make_skill(_dep_skill({
        "scripts/rep.sh": "#!/usr/bin/env bash\nexec python -m rep \"$@\"\n",
    }))
    assert "SCR-5-3" in codes(skill)


def test_5_3_shim_complies(make_skill):
    assert "SCR-5-3" not in codes(make_skill(_dep_skill()))


# --- SCR-5-5 -----------------------------------------------------------

def test_5_5_venv_not_ignored_in_git(make_skill):
    skill = make_skill(_dep_skill())
    _git_init(skill, ignore="__pycache__/\n")
    assert "SCR-5-5" in codes(skill)


def test_5_5_venv_ignored_in_git(make_skill):
    skill = make_skill(_dep_skill())
    _git_init(skill)
    assert "SCR-5-5" not in codes(skill)


def test_5_5_outside_git_no_finding(make_skill):
    assert "SCR-5-5" not in codes(make_skill(_dep_skill()))


# --- SCR-5-6 -----------------------------------------------------------

def test_5_6_missing_uv_lock(make_skill):
    files = _dep_skill()
    del files["scripts/rep/uv.lock"]
    assert "SCR-5-6" in codes(make_skill(files))


def test_5_6_uv_lock_untracked_in_committed_skill(make_skill):
    skill = make_skill(_dep_skill())
    _git_init(skill)
    _git(skill, "rm", "-q", "--cached", "scripts/rep/uv.lock")
    assert "SCR-5-6" in codes(skill)


def test_5_6_uv_lock_gitignored(make_skill):
    skill = make_skill(_dep_skill())
    _git_init(skill, ignore=".venv/\nuv.lock\n", add=False)
    assert "SCR-5-6" in codes(skill)


def test_5_6_uv_lock_tracked(make_skill):
    skill = make_skill(_dep_skill())
    _git_init(skill)
    assert "SCR-5-6" not in codes(skill)


def test_5_6_uv_lock_present_outside_git(make_skill):
    assert "SCR-5-6" not in codes(make_skill(_dep_skill()))


# --- SCR-6-1 -----------------------------------------------------------

def test_6_1_jinja2_dependency(make_skill):
    skill = make_skill(_dep_skill({
        "scripts/rep/pyproject.toml": (
            '[project]\nname = "rep"\n'
            'dependencies = ["Jinja2>=3.1", "pyyaml"]\n'),
    }))
    assert "SCR-6-1" in codes(skill)


def test_6_1_jinja2_import(make_skill):
    skill = make_skill(_dep_skill({
        "scripts/rep/rep/render.py": "from jinja2 import Template\n",
    }))
    hits = findings_for(skill, "SCR-6-1")
    assert [(f.filename, f.line) for f in hits] == [
        ("scripts/rep/rep/render.py", 1)]


def test_6_1_plain_import_jinja2(make_skill):
    skill = make_skill({
        "SKILL.md": SKILL_MD.format(name="demo"),
        "scripts/render.py": "import os\nimport jinja2\n",
    })
    assert "SCR-6-1" in codes(skill)


def test_6_1_template_skill_exempt(make_skill):
    skill = make_skill(_dep_skill({
        "scripts/rep/pyproject.toml":
            '[project]\nname = "rep"\ndependencies = ["jinja2"]\n',
        "scripts/rep/rep/render.py": "import jinja2\n",
    }, name="template"), name="template")
    assert "SCR-6-1" not in codes(skill)


def test_6_1_no_jinja_complies(make_skill):
    assert "SCR-6-1" not in codes(make_skill(_dep_skill()))
