"""Automated checks for ``references/script-conventions.md``."""

from __future__ import annotations

import re
import subprocess
import tomllib
from pathlib import Path
from typing import List, Optional

from sifu.autochecks._helpers import Finding, parse_frontmatter, rule

# Build and cache directories that never hold skill-authored code.
_SKIP_DIRS = {".venv", "__pycache__", ".git"}
# 10s — git status queries on a local work tree answer in milliseconds;
# longer means a hung git (lock, network fs), not a slow repo.
_GIT_TIMEOUT = 10

@rule('SCR-3-2')
def rule_3_2_unique_aliases(
    lines: List[str], filename: str,
) -> List[Finding]:
    """Each script-alias env var MUST be declared once per file.

    Rule: SCR-3-2
    """
    findings: List[Finding] = []
    in_code = False
    decl_pattern = re.compile(
        r"^\s*([A-Z][A-Z0-9_]*)=[\S]*"
        r"~/\.kiro/skills/[^\s`]*/scripts/"
    )
    seen: dict[str, int] = {}
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            continue
        m = decl_pattern.match(line)
        if not m:
            continue
        name = m.group(1)
        if name in seen:
            findings.append(
                (filename, i + 1,
                 f"alias '{name}' declared again "
                 f"(first at line {seen[name]}); "
                 f"declare each alias once and reuse")
            )
        else:
            seen[name] = i + 1
    return findings


@rule('SCR-3-1')
def rule_3_1_named_aliases(
    lines: List[str], filename: str,
) -> List[Finding]:
    """Code-block script invocations MUST use named env vars, not
    hardcoded ``~/.kiro/skills/...`` paths.

    Rule: SCR-3-1
    """
    findings: List[Finding] = []
    in_code = False
    pattern = re.compile(r"~/\.kiro/skills/[^\s`]*/scripts/")
    decl_pattern = re.compile(r"^\s*[A-Z][A-Z0-9_]*=")
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            continue
        if not pattern.search(line):
            continue
        if decl_pattern.match(line):
            continue
        findings.append(
            (filename, i + 1,
             "script invocation uses hardcoded "
             "~/.kiro/skills/...; declare a named alias "
             "(e.g. NAME=~/.kiro/skills/.../scripts/foo.sh) "
             "and call $NAME — see script-conventions.md "
             "§ Script Invocation Paths")
        )
    return findings


@rule('SCR-4-2')
def rule_4_2_bash_size_limit(skill_dir: Path) -> List[Finding]:
    """Bash scripts >10 code lines MUST be converted to Python.

    Rule: SCR-4-2
    """
    findings: List[Finding] = []
    scripts_dir = skill_dir / "scripts"
    if not scripts_dir.is_dir():
        return findings
    for script in sorted(scripts_dir.iterdir()):
        if (not script.is_file()
                or script.suffix not in (".sh", ".bash")):
            continue
        text = script.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        # Skip shebang; count non-blank, non-comment lines.
        code_lines = [
            ln for ln in lines[1:]
            if ln.strip() and not ln.strip().startswith("#")
        ]
        if len(code_lines) > 10:
            findings.append(
                (f"scripts/{script.name}", 0,
                 f"bash script has {len(code_lines)} code lines "
                 f"(max 10) — convert to Python for better "
                 f"argument handling and maintainability")
            )
    return findings


@rule('SCR-5-2')
def rule_5_2_pyproject_per_package(skill_dir: Path) -> List[Finding]:
    """``pyproject.toml`` MUST live inside each dep-using package
    under ``scripts/``, not at the ``scripts/`` top level.

    Rule: SCR-5-2
    """
    findings: List[Finding] = []
    top_pp = skill_dir / "scripts" / "pyproject.toml"
    if top_pp.exists():
        findings.append(
            ("scripts/pyproject.toml", 0,
             "pyproject.toml at scripts/ top level — move it "
             "into the dep-using package directory (one "
             "pyproject per package; see script-conventions.md "
             "§ Python Scripts)")
        )
    return findings


# ---------------------------------------------------------------------------
# §5 Python Scripts / §6 Jinja — package helpers
# ---------------------------------------------------------------------------


def _skipped(path: Path, root: Path) -> bool:
    return any(part in _SKIP_DIRS for part in path.relative_to(root).parts)


def _pyprojects(skill_dir: Path) -> List[Path]:
    """Every ``pyproject.toml`` under ``scripts/`` (top level included)."""
    scripts = skill_dir / "scripts"
    if not scripts.is_dir():
        return []
    return sorted(p for p in scripts.rglob("pyproject.toml")
                  if not _skipped(p, skill_dir))


def _packages(skill_dir: Path) -> List[Path]:
    """Package dirs: directories strictly under ``scripts/`` holding a
    ``pyproject.toml`` (the top-level one is SCR-5-2's finding)."""
    scripts = skill_dir / "scripts"
    return [p.parent for p in _pyprojects(skill_dir) if p.parent != scripts]


def _dependencies(pyproject: Path) -> Optional[List[str]]:
    """``[project].dependencies`` (empty when missing); None if the
    file is not valid TOML."""
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return None
    deps = data.get("project", {}).get("dependencies") or []
    return [str(d) for d in deps]


def _rel(path: Path, skill_dir: Path) -> str:
    return str(path.relative_to(skill_dir))


def _git(args: List[str], cwd: Path) -> Optional[int]:
    """Return code of ``git <args>`` run in ``cwd``; None on timeout or
    missing git."""
    try:
        proc = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, check=False,
            timeout=_GIT_TIMEOUT,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    return proc.returncode


def _in_git(skill_dir: Path) -> bool:
    return _git(["rev-parse", "--is-inside-work-tree"], skill_dir) == 0


@rule('SCR-5-1')
def rule_5_1_stdlib_single_file(skill_dir: Path) -> List[Finding]:
    """Stdlib-only scripts MUST be a single file without
    ``pyproject.toml``, invoked directly via ``python3``.

    Rule: SCR-5-1
    """
    findings: List[Finding] = []
    for pp in _pyprojects(skill_dir):
        if _dependencies(pp) == []:
            findings.append(
                (_rel(pp, skill_dir), 0,
                 "pyproject.toml declares no [project].dependencies — "
                 "stdlib-only code must be a single .py file without "
                 "pyproject.toml, run via python3")
            )
    scripts = skill_dir / "scripts"
    if not scripts.is_dir():
        return findings
    py_dirs = sorted({py.parent for py in scripts.rglob("*.py")
                      if not _skipped(py, skill_dir)})
    for d in py_dirs:
        if d == scripts:
            continue
        covered = any((a / "pyproject.toml").is_file()
                      for a in [d, *d.parents]
                      if a == scripts or scripts in a.parents)
        if not covered:
            findings.append(
                (_rel(d, skill_dir), 0,
                 "directory of .py files with no pyproject.toml — "
                 "stdlib-only code must be one file in scripts/; "
                 "dep-using code needs a package with pyproject.toml")
            )
    return findings


@rule('SCR-5-3')
def rule_5_3_dep_package_shim(skill_dir: Path) -> List[Finding]:
    """Each dependency-using package MUST be invoked through a ``.sh``
    shim in ``scripts/`` that runs ``uv run --project ... python -m``.

    Rule: SCR-5-3
    """
    findings: List[Finding] = []
    shims = [p.read_text(encoding="utf-8", errors="replace")
             for p in sorted((skill_dir / "scripts").glob("*.sh"))]
    for pkg in _packages(skill_dir):
        if not _dependencies(pkg / "pyproject.toml"):
            continue
        if any("uv run" in t and "--project" in t and pkg.name in t
               and "python -m" in t for t in shims):
            continue
        findings.append(
            (_rel(pkg, skill_dir), 0,
             f"dep-using package '{pkg.name}' has no scripts/*.sh shim "
             f"running `uv run --project .../{pkg.name} python -m ...` "
             f"— add one")
        )
    return findings


def _caller_files(skill_dir: Path) -> List[Path]:
    files = [skill_dir / "SKILL.md"]
    for loom_dir in sorted(skill_dir.glob("loom*/")):
        if not loom_dir.is_dir():
            continue
        files.extend(sorted(p for p in loom_dir.rglob("*")
                            if p.is_file()
                            and (p.name.endswith(".md.j2")
                                 or p.name == "tool.sh")
                            and not _skipped(p, skill_dir)))
    return [f for f in files if f.is_file()]


def _module_names(pkg: Path) -> List[str]:
    """Names ``python -m`` takes for a package: the package dir itself
    and each subdir that is an importable package."""
    def importable(d: Path) -> bool:
        return ((d / "__init__.py").is_file()
                or (d / "__main__.py").is_file())
    names = [pkg.name] if importable(pkg) else []
    names += [d.name for d in sorted(pkg.iterdir())
              if d.is_dir() and d.name not in _SKIP_DIRS and importable(d)]
    return names


def _logical_lines(lines: List[str]):
    """Yield ``(first line number, joined text)`` with backslash
    continuations merged."""
    i = 0
    while i < len(lines):
        start, text = i, lines[i]
        while text.rstrip().endswith("\\") and i + 1 < len(lines):
            i += 1
            text = text.rstrip()[:-1] + " " + lines[i]
        yield start + 1, text
        i += 1


@rule('SCR-5-4')
def rule_5_4_callers_use_shim(skill_dir: Path) -> List[Finding]:
    """Callers MUST invoke the ``.sh`` shim, not the package internals.

    Rule: SCR-5-4
    """
    findings: List[Finding] = []
    patterns = [
        (re.compile(r"\buv run\b.*--project\b"), "`uv run --project`"),
        (re.compile(r"\.venv/bin/"), "`.venv/bin/`"),
    ]
    for pkg in _packages(skill_dir):
        for mod in _module_names(pkg):
            patterns.append(
                (re.compile(rf"\bpython3?\s+-m\s+{re.escape(mod)}\b"),
                 f"`python -m {mod}`"))
            patterns.append(
                (re.compile(rf"scripts/{re.escape(pkg.name)}/"
                            rf"{re.escape(mod)}/"),
                 f"path into scripts/{pkg.name}/{mod}/"))
    for path in _caller_files(skill_dir):
        lines = path.read_text(encoding="utf-8",
                               errors="replace").splitlines()
        for lineno, text in _logical_lines(lines):
            for pat, label in patterns:
                if pat.search(text):
                    findings.append(
                        (_rel(path, skill_dir), lineno,
                         f"invokes package internals ({label}) — call "
                         f"the scripts/*.sh shim instead")
                    )
                    break
    return findings


@rule('SCR-5-5')
def rule_5_5_venv_gitignored(skill_dir: Path) -> List[Finding]:
    """``.venv/`` MUST be gitignored at any depth.

    Rule: SCR-5-5
    """
    packages = _packages(skill_dir)
    if not packages or not _in_git(skill_dir):
        return []
    findings: List[Finding] = []
    for pkg in packages:
        # Trailing slash: git matches a `.venv/` pattern only against
        # directories, and the venv may not exist yet.
        if _git(["check-ignore", "-q", ".venv/"], pkg) != 0:
            findings.append(
                (_rel(pkg, skill_dir), 0,
                 f"{_rel(pkg, skill_dir)}/.venv/ is not gitignored — "
                 f"add `.venv/` to a .gitignore")
            )
    return findings


@rule('SCR-5-6')
def rule_5_6_uv_lock_committed(skill_dir: Path) -> List[Finding]:
    """``uv.lock`` MUST be committed, because installs MUST be
    reproducible.

    Rule: SCR-5-6
    """
    findings: List[Finding] = []
    in_git = None
    for pp in _pyprojects(skill_dir):
        lock = pp.parent / "uv.lock"
        rel = _rel(lock, skill_dir)
        if not lock.is_file():
            findings.append(
                (_rel(pp, skill_dir), 0,
                 f"no {rel} next to pyproject.toml — run `uv lock` and "
                 f"commit it")
            )
            continue
        if in_git is None:
            in_git = _in_git(skill_dir)
        if in_git and _git(["ls-files", "--error-unmatch", "uv.lock"],
                           pp.parent) != 0:
            findings.append(
                (rel, 0, f"{rel} is not tracked by git — commit it")
            )
    return findings


_JINJA_IMPORT = re.compile(r"^\s*(import\s+jinja2\b|from\s+jinja2\b)")
_JINJA_DEP = re.compile(r"^\s*jinja2\b", re.IGNORECASE)


@rule('SCR-6-1')
def rule_6_1_no_vendored_jinja(skill_dir: Path) -> List[Finding]:
    """Skills rendering Jinja templates MUST use the ``template`` skill
    rather than vendoring ``jinja2``.

    Rule: SCR-6-1
    """
    skill_md = skill_dir / "SKILL.md"
    fields, _ = parse_frontmatter(
        skill_md.read_text(encoding="utf-8").splitlines())
    if fields.get("name", ("",))[0] == "template":
        return []
    findings: List[Finding] = []
    for pp in _pyprojects(skill_dir):
        if any(_JINJA_DEP.match(d) for d in _dependencies(pp) or []):
            findings.append(
                (_rel(pp, skill_dir), 0,
                 "jinja2 in dependencies — render through the template "
                 "skill's shim instead of vendoring jinja2")
            )
    for py in sorted(skill_dir.rglob("*.py")):
        if _skipped(py, skill_dir):
            continue
        text = py.read_text(encoding="utf-8", errors="replace")
        for i, line in enumerate(text.splitlines()):
            if _JINJA_IMPORT.match(line):
                findings.append(
                    (_rel(py, skill_dir), i + 1,
                     "imports jinja2 — render through the template "
                     "skill's shim instead of vendoring jinja2")
                )
    return findings
