"""scan-agent-surface: stdlib scan of the agent-facing repository surface.

Writes <audit_dir>/surface.json with every output field plus detail the
output omits: per-file rule lines (`rules[]{ref, text}`) under each
instruction file, `per_language` / `markers[]` under comment_stats, and
`duplicate_script_names` (script basename -> skill dirs, 2+ only), and
`scan_warnings` (files skipped as `too_large`, `unreadable`, or
`parse_error`). Absent categories are empty lists.
"""
from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath

from io_types import ScanAgentSurfaceInput, ScanAgentSurfaceOutput

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from workspace_fingerprint import walk_files  # noqa: E402

# 120s: `git ls-files` on a large monorepo; bounds a hung git only.
GIT_TIMEOUT_SECONDS = 120

# 2 MiB: larger files are generated or data, not hand-written source.
MAX_FILE_BYTES = 2 * 1024 * 1024

# 30: enough CI commands per file to show the pipeline, small enough for the report.
MAX_CI_COMMANDS = 30

# 1000: marker refs kept in surface.json; the count in the output is exact.
MAX_MARKER_REFS = 1000

# 200 chars: enough for auditors to read a TODO/FIXME line; longer lines are
# cut in surface.json, so cite the `ref` for the full text.
MAX_MARKER_TEXT_CHARS = 200

# Agent instruction files, matched on the workspace-relative path.
INSTRUCTION_GLOBS = [
    "AGENTS.md", "*/AGENTS.md", "CLAUDE.md", "*/CLAUDE.md", "GEMINI.md",
    ".kiro/steering/*.md", ".github/copilot-instructions.md",
    ".github/instructions/*.md", ".cursorrules", ".cursor/rules/*",
    ".windsurfrules", ".clinerules", ".clinerules/*",
]

# Lint, format, and type-check configs: (glob, tool).
LINT_GLOBS = [
    (".eslintrc*", "eslint"), ("eslint.config.*", "eslint"),
    ("ruff.toml", "ruff"), (".ruff.toml", "ruff"),
    ("clippy.toml", "clippy"), (".clippy.toml", "clippy"),
    (".golangci.*", "golangci-lint"), (".shellcheckrc", "shellcheck"),
    (".pre-commit-config.yaml", "pre-commit"), (".editorconfig", "editorconfig"),
    ("mypy.ini", "mypy"), (".mypy.ini", "mypy"), ("pyrightconfig.json", "pyright"),
    (".flake8", "flake8"), (".pylintrc", "pylint"), (".prettierrc*", "prettier"),
    ("biome.json", "biome"), ("rustfmt.toml", "rustfmt"), (".rustfmt.toml", "rustfmt"),
    (".clang-tidy", "clang-tidy"), (".clang-format", "clang-format"),
    ("tsconfig.json", "tsc"), (".markdownlint*", "markdownlint"),
]

# pyproject.toml / setup.cfg sections that configure a linter or type checker.
LINT_SECTIONS = {
    "[tool.ruff": "ruff", "[tool.mypy": "mypy", "[tool.pyright": "pyright",
    "[tool.pylint": "pylint", "[tool.black": "black", "[flake8]": "flake8",
    "[mypy]": "mypy",
}

# Dependency-rule (layering) configs: (glob, tool).
DEP_RULE_GLOBS = [
    (".importlinter", "import-linter"), (".dependency-cruiser.*", "dependency-cruiser"),
    ("deptrac.yaml", "deptrac"), ("deptrac.yml", "deptrac"),
    ("*ArchTest*.java", "archunit"), ("*ArchitectureTest*.java", "archunit"),
    ("*ArchTest*.kt", "archunit"), ("deny.toml", "cargo-deny"),
]

# Config sections that declare dependency rules.
DEP_RULE_SECTIONS = {"[tool.importlinter": "import-linter", "[importlinter": "import-linter"}

# CI pipeline definitions.
CI_GLOBS = [
    ".github/workflows/*.yml", ".github/workflows/*.yaml", ".gitlab-ci.yml",
    ".circleci/config.yml", "Jenkinsfile", "azure-pipelines.yml",
    ".buildkite/*.yml", ".buildkite/*.yaml", "buildspec.yml", ".travis.yml",
]

# Dependency manifests searched for verification libraries.
MANIFEST_NAMES = {
    "pyproject.toml", "setup.cfg", "package.json", "Cargo.toml", "go.mod",
    "build.gradle", "build.gradle.kts", "pom.xml", "Gemfile", "mix.exs",
}
MANIFEST_GLOBS = ["requirements*.txt", "*.cabal"]

# Property-based testing / model-checking / proof libraries: token -> tool.
VERIFICATION_TOKENS = {
    "hypothesis": "hypothesis", "fast-check": "fast-check", "proptest": "proptest",
    "quickcheck": "quickcheck", "jqwik": "jqwik", "pgregory.net/rapid": "rapid",
    "kani": "kani", "stateright": "stateright", "crosshair": "crosshair",
}

# Verification artefacts identified by file name: (glob, tool).
VERIFICATION_GLOBS = [
    ("*.tla", "tla+"), ("*.als", "alloy"), ("*.dfy", "dafny"), ("*.lean", "lean"),
    ("lakefile.*", "lean"), ("_CoqProject", "coq"), ("*.thy", "isabelle"),
]

# Directories whose direct children are CLI entrypoints.
CLI_DIRS = {"scripts", "bin"}

# Feature-map / architecture-vocabulary candidates.
FEATURE_MAP_GLOBS = [
    "*feature*map*", "FEATURES.md", "features.md", "features.y*ml",
    "ARCHITECTURE.md", "CODEMAP.md", "docs/architecture*", "docs/features*",
]

# Repo skills: SKILL.md under agent skill roots and plugin dirs.
SKILL_ROOT_GLOBS = [
    ".kiro/skills/**/SKILL.md", ".claude/skills/**/SKILL.md", ".cursor/skills/**/SKILL.md",
    "plugins/*/skills/**/SKILL.md", ".claude-plugin/**/SKILL.md",
]

# Fenced shell block openers in SKILL.md; many of them with no scripts/ means
# inline recipes that belong in a script.
SHELL_FENCE_RE = re.compile(r"^\s*```\s*(bash|sh|shell|zsh)\b")

# 20: enough god-file candidates for G02 without listing every source file.
LARGEST_FILES_TOP_N = 20

# Test files by name across the common frameworks.
TEST_FILE_GLOBS = [
    "test_*.py", "*_test.py", "*_test.go", "*.test.[jt]s*", "*.spec.[jt]s*",
    "*Test.java", "*Test.kt",
]

# A test file with none of these tokens asserts nothing.
ASSERT_RE = re.compile(
    r"\b[Aa]ssert|\bexpect\(|\brequire\.|\bt\.(?:Error|Fatal)|\bshould\b|\bverify\(")
EXPECT_RE = re.compile(r"\bexpect\(")
SNAPSHOT_RE = re.compile(r"\.toMatch(?:Inline)?Snapshot\(")

# Tools that let an agent drive an app like a user or score it: token -> tool.
# Matched in manifests the same way as VERIFICATION_TOKENS.
SELF_VERIFICATION_TOKENS = {
    "playwright": "playwright", "cypress": "cypress", "puppeteer": "puppeteer",
    "selenium": "selenium", "selenium-webdriver": "selenium", "webdriverio": "webdriverio",
    "chrome-remote-interface": "chrome-remote-interface", "detox": "detox",
    "appium": "appium", "pytest-benchmark": "pytest-benchmark", "asv": "asv",
    "criterion": "criterion", "hyperfine": "hyperfine", '"benchmark"': "benchmark.js",
    "tinybench": "tinybench", "py-spy": "py-spy", "pyinstrument": "pyinstrument",
}

# Self-verification artefacts identified by file name: (glob, tool).
SELF_VERIFICATION_GLOBS = [
    ("playwright.config.*", "playwright"), ("cypress.config.*", "cypress"),
    ("benches/*", "benches"), ("*/benches/*", "benches"), ("*.bench.*", "bench"),
]

# Intent docs: principles, non-goals, roadmap, deprecations, KPIs, PRDs, ADRs.
INTENT_DOC_GLOBS = [
    "PRINCIPLES*", "NON_GOALS*", "ROADMAP*", "DEPRECAT*", "KPI*", "docs/design*",
    "docs/prd*", "docs/rfc*", "docs/adr*/*", "docs/decisions/*",
]

# One-way-door paths: (glob, kind). A `<dir>/*` glob reports the directory,
# other globs report the file's directory (the file itself at the root).
RISK_ZONE_GLOBS = [
    ("CODEOWNERS", "owners"), (".github/CODEOWNERS", "owners"), ("docs/CODEOWNERS", "owners"),
    ("*/migrations/*", "migration"), ("migrations/*", "migration"), ("alembic/*", "migration"),
    ("db/migrate/*", "migration"), ("infra/*", "infra"), ("terraform/*", "infra"),
    ("cdk/*", "infra"), ("*.tf", "infra"), ("cdk.json", "infra"), ("Pulumi.yaml", "infra"),
    ("deploy/*", "deploy"), ("k8s/*", "deploy"), ("helm/*", "deploy"),
]

# Line-comment prefixes per source extension.
COMMENT_PREFIXES = {
    ".py": ("#",), ".sh": ("#",), ".bash": ("#",), ".rb": ("#",), ".pl": ("#",),
    ".r": ("#",), ".ex": ("#",), ".exs": ("#",),
    ".js": ("//", "/*", "*"), ".jsx": ("//", "/*", "*"), ".ts": ("//", "/*", "*"),
    ".tsx": ("//", "/*", "*"), ".java": ("//", "/*", "*"), ".kt": ("//", "/*", "*"),
    ".go": ("//", "/*", "*"), ".rs": ("//", "/*", "*"), ".c": ("//", "/*", "*"),
    ".h": ("//", "/*", "*"), ".cc": ("//", "/*", "*"), ".cpp": ("//", "/*", "*"),
    ".hpp": ("//", "/*", "*"), ".cs": ("//", "/*", "*"), ".swift": ("//", "/*", "*"),
    ".scala": ("//", "/*", "*"), ".php": ("//", "#", "/*", "*"),
    ".lua": ("--",), ".sql": ("--",), ".hs": ("--",),
}

RULE_LINE_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\S")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
MARKER_RE = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b|workaround", re.IGNORECASE)
MAKE_TARGET_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)\s*:(?!=)")
CI_RUN_RE = re.compile(r"^\s*-?\s*run:\s*[|>]?\s*(.*)$")
CI_SCRIPT_RE = re.compile(r"^(\s*)script:\s*$")
CI_ITEM_RE = re.compile(r"^(\s*)-\s+(.+)$")


def _list_files(root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-co", "--exclude-standard"],
        capture_output=True, text=True, errors="replace", timeout=GIT_TIMEOUT_SECONDS,
    )
    if proc.returncode == 0:
        return sorted(line for line in proc.stdout.splitlines() if line)
    return sorted(str(PurePosixPath(p.relative_to(root))) for p in walk_files(root))


def _match(rel: str, pattern: str) -> bool:
    if "/" in pattern:
        return fnmatch.fnmatch(rel, pattern)
    return fnmatch.fnmatch(PurePosixPath(rel).name, pattern)


# Files the scan skipped, path -> reason; reset per scan, written to surface.json.
_scan_warnings: dict[str, str] = {}


def _read(root: Path, rel: str) -> list[str]:
    p = root / rel
    try:
        if not p.is_file():
            _scan_warnings.setdefault(rel, "unreadable")
            return []
        if p.stat().st_size > MAX_FILE_BYTES:
            _scan_warnings.setdefault(rel, "too_large")
            return []
        return p.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        _scan_warnings.setdefault(rel, "unreadable")
        return []


def _instruction_file(root: Path, rel: str) -> dict:
    lines = _read(root, rel)
    rules, in_fence = [], False
    for n, line in enumerate(lines, 1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence and RULE_LINE_RE.match(line):
            rules.append({"ref": f"{rel}:{n}", "text": line.strip()})
    return {"path": rel, "lines": len(lines), "rule_count": len(rules), "rules": rules}


def _section_tools(root: Path, rel: str, table: dict) -> list[str]:
    text = "\n".join(_read(root, rel))
    return sorted({tool for marker, tool in table.items() if marker in text})


def _ci_commands(lines: list[str]) -> list[str]:
    cmds, script_indent = [], None
    for line in lines:
        run = CI_RUN_RE.match(line)
        if run and run.group(1).strip():
            cmds.append(run.group(1).strip())
        script = CI_SCRIPT_RE.match(line)
        if script:
            script_indent = len(script.group(1))
            continue
        item = CI_ITEM_RE.match(line)
        if script_indent is not None and item and len(item.group(1)) >= script_indent:
            cmds.append(item.group(2).strip())
        elif script_indent is not None and line.strip() and not item:
            script_indent = None
    return cmds[:MAX_CI_COMMANDS]


def _cli_entrypoints(root: Path, rel: str) -> list[dict]:
    path = PurePosixPath(rel)
    out = []
    if len(path.parts) == 2 and path.parts[0] in CLI_DIRS:
        out.append({"name": path.name, "source": rel})
    if path.name in ("Makefile", "GNUmakefile", "justfile"):
        for n, line in enumerate(_read(root, rel), 1):
            m = MAKE_TARGET_RE.match(line)
            if m and not m.group(1).startswith("."):
                out.append({"name": f"{path.name}:{m.group(1)}", "source": f"{rel}:{n}"})
    if path.name == "package.json":
        try:
            scripts = json.loads("\n".join(_read(root, rel))).get("scripts", {})
        except (ValueError, AttributeError):
            _scan_warnings.setdefault(rel, "parse_error")
            scripts = {}
        for name in scripts:
            out.append({"name": f"npm run {name}", "source": rel})
    if path.name == "pyproject.toml":
        try:
            data = tomllib.loads("\n".join(_read(root, rel)))
        except tomllib.TOMLDecodeError:
            _scan_warnings.setdefault(rel, "parse_error")
            data = {}
        for name in data.get("project", {}).get("scripts", {}):
            out.append({"name": name, "source": rel})
    return out


def _comment_stats(root: Path, files: list[str]) -> tuple[dict, list[dict]]:
    """Comment stats plus the LARGEST_FILES_TOP_N source files by line count."""
    per_lang: dict[str, dict] = {}
    markers = []
    sizes = []
    count = 0
    for rel in files:
        ext = PurePosixPath(rel).suffix.lower()
        prefixes = COMMENT_PREFIXES.get(ext)
        if not prefixes:
            continue
        stats = per_lang.setdefault(ext, {"code_lines": 0, "comment_lines": 0})
        lines = _read(root, rel)
        sizes.append({"path": rel, "lines": len(lines)})
        for n, line in enumerate(lines, 1):
            s = line.strip()
            if not s or (n == 1 and s.startswith("#!")):
                continue
            if s.startswith(prefixes):
                stats["comment_lines"] += 1
            else:
                stats["code_lines"] += 1
            if MARKER_RE.search(line):
                count += 1
                if len(markers) < MAX_MARKER_REFS:
                    markers.append({"ref": f"{rel}:{n}", "text": s[:MAX_MARKER_TEXT_CHARS]})
    largest = sorted(sizes, key=lambda s: (-s["lines"], s["path"]))[:LARGEST_FILES_TOP_N]
    return {
        "code_lines": sum(v["code_lines"] for v in per_lang.values()),
        "comment_lines": sum(v["comment_lines"] for v in per_lang.values()),
        "workaround_markers": count,
        "per_language": per_lang,
        "markers": markers,
    }, largest


def _skill_files(root: Path, files: list[str]) -> tuple[list[dict], dict[str, list[str]]]:
    skills = []
    owners: dict[str, list[str]] = {}
    for rel in files:
        if not any(_match(rel, g) for g in SKILL_ROOT_GLOBS):
            continue
        skill_dir = str(PurePosixPath(rel).parent)
        scripts = [f for f in files if f.startswith(f"{skill_dir}/scripts/")]
        lines = _read(root, rel)
        skills.append({
            "path": skill_dir,
            "skill_md_lines": len(lines),
            "script_count": len(scripts),
            "inline_command_blocks": sum(1 for line in lines if SHELL_FENCE_RE.match(line)),
        })
        for name in {PurePosixPath(s).name for s in scripts}:
            owners.setdefault(name, []).append(skill_dir)
    return skills, {name: dirs for name, dirs in sorted(owners.items()) if len(dirs) > 1}


def _test_smells(root: Path, files: list[str]) -> dict:
    no_assert, snapshot_only = [], []
    for rel in files:
        if not any(_match(rel, g) for g in TEST_FILE_GLOBS):
            continue
        text = "\n".join(_read(root, rel))
        if not ASSERT_RE.search(text):
            no_assert.append(rel)
            continue
        expects = len(EXPECT_RE.findall(text))
        if expects and len(SNAPSHOT_RE.findall(text)) >= expects:
            snapshot_only.append(rel)
    return {"no_assert_files": no_assert[:MAX_MARKER_REFS],
            "snapshot_only_files": snapshot_only[:MAX_MARKER_REFS]}


def _risk_zone(rel: str, glob: str, kind: str) -> str:
    if kind == "owners":
        return rel
    if glob.endswith("/*"):
        anchor = PurePosixPath(glob[:-2].removeprefix("*/")).parts
        parts = PurePosixPath(rel).parts
        for i in range(len(parts) - len(anchor)):
            if parts[i:i + len(anchor)] == anchor:
                return str(PurePosixPath(*parts[:i + len(anchor)]))
    parent = str(PurePosixPath(rel).parent)
    return rel if parent == "." else parent


def _risk_zone_paths(files: list[str]) -> list[dict]:
    zones: dict[str, str] = {}
    for rel in files:
        for glob, kind in RISK_ZONE_GLOBS:
            if _match(rel, glob):
                zones.setdefault(_risk_zone(rel, glob, kind), kind)
                break
    top = [p for p in sorted(zones)
           if not any(p != q and p.startswith(f"{q}/") for q in zones)]
    return [{"path": p, "kind": zones[p]} for p in top]


def scan_agent_surface(inp: ScanAgentSurfaceInput) -> ScanAgentSurfaceOutput:
    root = Path(inp.workspace_abs)
    _scan_warnings.clear()
    files = _list_files(root)
    instruction, lint, dep, ci, verif, cli, fmap = [], [], [], [], {}, [], []
    self_verif: dict[str, str] = {}
    intent = []
    for rel in files:
        name = PurePosixPath(rel).name
        if any(_match(rel, g) for g in INSTRUCTION_GLOBS):
            instruction.append(_instruction_file(root, rel))
        lint += [{"path": rel, "tool": t} for g, t in LINT_GLOBS if _match(rel, g)]
        dep += [{"path": rel, "tool": t} for g, t in DEP_RULE_GLOBS if _match(rel, g)]
        if name in ("pyproject.toml", "setup.cfg"):
            lint += [{"path": rel, "tool": t} for t in _section_tools(root, rel, LINT_SECTIONS)]
            dep += [{"path": rel, "tool": t} for t in _section_tools(root, rel, DEP_RULE_SECTIONS)]
        if any(_match(rel, g) for g in CI_GLOBS):
            ci.append({"path": rel, "commands": _ci_commands(_read(root, rel))})
        if name in MANIFEST_NAMES or any(_match(rel, g) for g in MANIFEST_GLOBS):
            text = "\n".join(_read(root, rel)).lower()
            for token, tool in VERIFICATION_TOKENS.items():
                if re.search(rf"(?<![\w-]){re.escape(token)}(?![\w-])", text):
                    verif.setdefault(tool, rel)
            for token, tool in SELF_VERIFICATION_TOKENS.items():
                if re.search(rf"(?<![\w-]){re.escape(token)}(?![\w-])", text):
                    self_verif.setdefault(tool, rel)
        for g, tool in VERIFICATION_GLOBS:
            if _match(rel, g):
                verif.setdefault(tool, rel)
        for g, tool in SELF_VERIFICATION_GLOBS:
            if _match(rel, g):
                self_verif.setdefault(tool, rel)
        if any(_match(rel, g) for g in INTENT_DOC_GLOBS):
            intent.append(rel)
        cli += _cli_entrypoints(root, rel)
        if any(_match(rel, g) for g in FEATURE_MAP_GLOBS):
            fmap.append(rel)
    stats, largest = _comment_stats(root, files)
    skills, duplicate_scripts = _skill_files(root, files)
    instruction_text = {f["path"]: "\n".join(_read(root, f["path"])) for f in instruction}
    intent_docs = [
        {"path": rel, "referenced_from": [p for p, text in instruction_text.items() if rel in text]}
        for rel in intent
    ]
    self_verification = [{"tool": t, "source": s} for t, s in sorted(self_verif.items())]
    test_smells = _test_smells(root, files)
    risk_zones = _risk_zone_paths(files)
    surface = {
        "workspace_abs": str(root),
        "instruction_files": instruction,
        "lint_configs": lint,
        "dep_rule_configs": dep,
        "ci_files": ci,
        "verification_tools": [{"tool": t, "source": s} for t, s in sorted(verif.items())],
        "cli_entrypoints": cli,
        "feature_map_paths": fmap,
        "comment_stats": stats,
        "skill_files": skills,
        "duplicate_script_names": duplicate_scripts,
        "largest_files": largest,
        "test_smells": test_smells,
        "self_verification_tools": self_verification,
        "intent_doc_paths": intent_docs,
        "risk_zone_paths": risk_zones,
        "scan_warnings": [{"path": p, "reason": r} for p, r in sorted(_scan_warnings.items())],
    }
    surface_path = Path(inp.audit_dir) / "surface.json"
    surface_path.parent.mkdir(parents=True, exist_ok=True)
    surface_path.write_text(json.dumps(surface, indent=2) + "\n", encoding="utf-8")
    return ScanAgentSurfaceOutput(
        surface_path=str(surface_path),
        instruction_files=[{k: f[k] for k in ("path", "lines", "rule_count")} for f in instruction],
        lint_configs=lint,
        dep_rule_configs=dep,
        ci_files=ci,
        verification_tools=surface["verification_tools"],
        cli_entrypoints=cli,
        feature_map_paths=fmap,
        comment_stats={k: stats[k] for k in ("code_lines", "comment_lines", "workaround_markers")},
        skill_files=skills,
        largest_files=largest,
        test_smells=test_smells,
        self_verification_tools=self_verification,
        intent_doc_paths=intent_docs,
        risk_zone_paths=risk_zones,
    )
