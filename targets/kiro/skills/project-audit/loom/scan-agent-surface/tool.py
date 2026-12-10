"""scan-agent-surface: stdlib scan of the agent-facing repository surface.

Writes <audit_dir>/surface.json with every output field plus detail the
output omits: per-file rule lines (`rules[]{ref, text}`) under each
instruction file, `per_language` / `markers[]` under comment_stats, and
`duplicate_script_names` (script basename -> skill dirs, 2+ only),
`facts` (raw counts score-guidelines turns into metrics), and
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

# 20: enough god-file candidates for GS07 without listing every source file.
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

# 1000 lines: above this a source file is a god-file candidate (GS07).
GOD_FILE_LINES = 1000

# Lint suppression comments (GS07).
SUPPRESSION_RE = re.compile(
    r"\bnoqa\b|eslint-disable|#\[allow\(|\bnolint\b|NOLINT|@SuppressWarnings|"
    r"type:\s*ignore|rubocop:disable|pylint:\s*disable")

# Files that grandfather lint violations (GS07).
BASELINE_GLOBS = ["*baseline*", "*allowlist*", ".eslint-todo*", ".rubocop_todo.yml"]

# Nuance-heavy API call sites per source extension (GS05): raw SQL execute,
# raw threads, manual locks, direct HTTP clients, wall clock, unseeded RNG.
_RAW_PY = (r"\bcursor\.execute\(|\bthreading\.(?:Thread|Lock|RLock)\(|"
           r"\brequests\.(?:get|post|put|patch|delete|request)\(|\burllib\.request\.|"
           r"\btime\.time\(|\bdatetime\.now\(|\brandom\.(?:random|randint|choice)\(")
_RAW_JS = (r"\bfetch\(|\bnew Worker\(|\bMath\.random\(|\bDate\.now\(|"
           r"\.query\(\s*[`'\"]\s*(?:SELECT|INSERT|UPDATE|DELETE)")
_RAW_GO = (r"\bgo func\(|\bsync\.(?:RW)?Mutex\b|\bhttp\.(?:Get|Post)\(|\btime\.Now\(|"
           r"\brand\.(?:Intn|Int|Float64)\(|\bdb\.(?:Exec|Query)\(")
_RAW_RS = (r"\bthread::spawn\(|\bMutex::new\(|\breqwest::|\bSystemTime::now\(|"
           r"\brand::random\(")
_RAW_JVM = (r"\bnew Thread\(|\bsynchronized\b|\bHttpURLConnection\b|"
            r"\bSystem\.currentTimeMillis\(|\bnew Random\(|\bcreateStatement\(")
_RAW_C = r"\bpthread_create\(|\bstd::thread\b|\bpthread_mutex_lock\(|\brand\(\)|\btime\(NULL\)"
RAW_API_RES = {
    ".py": re.compile(_RAW_PY),
    ".js": re.compile(_RAW_JS), ".jsx": re.compile(_RAW_JS),
    ".ts": re.compile(_RAW_JS), ".tsx": re.compile(_RAW_JS),
    ".go": re.compile(_RAW_GO), ".rs": re.compile(_RAW_RS),
    ".java": re.compile(_RAW_JVM), ".kt": re.compile(_RAW_JVM), ".scala": re.compile(_RAW_JVM),
    ".c": re.compile(_RAW_C), ".h": re.compile(_RAW_C), ".cc": re.compile(_RAW_C),
    ".cpp": re.compile(_RAW_C), ".hpp": re.compile(_RAW_C),
}

# Banned-API / restricted-import entries in lint or dependency configs (GS05).
RESTRICTED_IMPORT_RE = re.compile(
    r"no-restricted-imports|no-restricted-modules|banned-api|flake8-tidy-imports|"
    r"\bdepguard\b|forbiddenImports|disallowed-methods|disallowed-types|"
    r"^\s*type\s*=\s*forbidden", re.MULTILINE)

# Catch-all directory names (GS01).
CATCH_ALL_DIRS = {"utils", "util", "misc", "common", "helpers", "shared"}

# Issue id on a marker line: ABC-123, #123, or a URL (GS08).
ISSUE_ID_RE = re.compile(r"\b[A-Z][A-Z0-9]+-\d+\b|#\d+\b|https?://")

# Comment body that parses as code (GS08).
COMMENTED_CODE_RE = re.compile(
    r"[;{})]\s*$|^(?:if|for|while|return|def|class|import|from|function|const|let|"
    r"var|fn|func|public|private)\b")

# Lint rules that catch markers or commented-out code (GS08).
MARKER_CHECK_RE = re.compile(
    r"[\"']ERA\d*[\"']|[\"']FIX\d*[\"']|[\"']TD\d*[\"']|\bfixme\b|"
    r"no-warning-comments|\bgodox\b")

# 40 chars: long enough that a message prefix found in a test file is that
# message, short enough to survive f-string interpolation after it (GS06).
TESTED_MESSAGE_PREFIX_CHARS = 40

# 3 chars: shorter invocation spellings (`ci`, `t`) match unrelated CI words (GD02).
MIN_INVOCATION_CHARS = 3

# Directories whose files count as custom check scripts (GS06).
CHECK_DIRS = {"scripts", "tools", "lint", "ci", "hack"}

# 8 chars: shorter literals are format codes, flags, or keys (`%s: %d`, `--json`),
# too short to tell the user what failed or name a fix, so they are not check
# messages (GS06).
MIN_CHECK_MESSAGE_CHARS = 8

# A check error message: an error sink plus a string literal of
# MIN_CHECK_MESSAGE_CHARS+ chars (GS06).
CHECK_SINK_RE = re.compile(
    r">&2|sys\.stderr|console\.error|eprintln!|log\.Fatal|\bpanic\(|"
    r"raise \w*(?:Error|Exception)\(|sys\.exit\(\s*[\"'f]")
STRING_LITERAL_RE = re.compile(r"[\"']([^\"']{%d,})[\"']" % MIN_CHECK_MESSAGE_CHARS)

# A message that names its fix (GS06).
FIX_CUE_RE = re.compile(r"\buse\b|\brun\b|\binstead\b|\breplace\b|\bmove to\b|`[^`]+`",
                        re.IGNORECASE)

# A script that emits JSON (GD01, GD04).
JSON_OUT_RE = re.compile(r"json\.dumps?\(|--json|JSON\.stringify|\bjq\b|serde_json|encoding/json")

# Property-based or model-checking imports in a test file (GD03).
PROPERTY_IMPORT_RE = re.compile(
    r"\bhypothesis\b|fast-check|fast_check|\bproptest\b|quickcheck|\bjqwik\b|"
    r"pgregory\.net/rapid")

# Source-file stems that mark a risk module (GD03).
RISK_MODULE_RE = re.compile(
    r"pars|serial|codec|encod|decod|proto|state|lock|concurr|money|price|crypto|auth",
    re.IGNORECASE)

# CI commands that run tests (GD05).
CI_TEST_RE = re.compile(
    r"\btest\b|pytest|jest|vitest|cargo test|go test|\btox\b|\bnox\b|ctest|"
    r"gradle\S* test|mvn\S* (?:test|verify)")

# CI lines that publish artifacts, and lines that fail on a missing one (GD05).
ARTIFACT_RE = re.compile(
    r"upload-artifact|^\s*artifacts:|^\s*reports:|--junitxml|\bjunit\b|codecov|"
    r"coverage\S*\s+(?:upload|report)", re.MULTILINE)
ARTIFACT_REQUIRED_RE = re.compile(r"if-no-files-found:\s*error")

# CI path filters and approval gates (GS02).
CI_GATE_RE = re.compile(r"^\s*(?:paths|changes|environment):", re.MULTILINE)

# PR / MR templates and the evidence they ask for (GD05).
PR_TEMPLATE_GLOBS = [
    ".github/pull_request_template.md", ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/PULL_REQUEST_TEMPLATE/*", "PULL_REQUEST_TEMPLATE.md",
    "docs/pull_request_template.md", ".gitlab/merge_request_templates/*",
]
PR_EVIDENCE_RE = re.compile(r"test|screenshot|trace|benchmark|evidence", re.IGNORECASE)

# Backticked tokens and markdown link targets in instruction and map files.
BACKTICK_RE = re.compile(r"`([^`\s]+)`")
LINK_RE = re.compile(r"\]\(([^)\s#]+)")

# Instruction rules a linter, type, or test could enforce (GS04).
ENFORCEABLE_RE = re.compile(r"\b(?:always|never|must|do not|don't|avoid|only use)\b",
                            re.IGNORECASE)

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


def _comment_stats(root: Path, files: list[str]) -> tuple[dict, list[dict], dict]:
    """Comment stats, the LARGEST_FILES_TOP_N source files by line count, and
    per-source-file facts for the GS01, GS05, GS07, GS08 metrics."""
    per_lang: dict[str, dict] = {}
    markers = []
    sizes = []
    count = untracked = commented_out = 0
    suppressions: list[str] = []
    raw_api: dict[str, int] = {}
    for rel in files:
        ext = PurePosixPath(rel).suffix.lower()
        prefixes = COMMENT_PREFIXES.get(ext)
        if not prefixes:
            continue
        stats = per_lang.setdefault(ext, {"code_lines": 0, "comment_lines": 0})
        lines = _read(root, rel)
        sizes.append({"path": rel, "lines": len(lines)})
        raw_re = RAW_API_RES.get(ext)
        for n, line in enumerate(lines, 1):
            s = line.strip()
            if not s or (n == 1 and s.startswith("#!")):
                continue
            if s.startswith(prefixes):
                stats["comment_lines"] += 1
                body = s.lstrip("/#*-").strip()
                if body and COMMENTED_CODE_RE.search(body):
                    commented_out += 1
            else:
                stats["code_lines"] += 1
                if raw_re and raw_re.search(line):
                    raw_api[rel] = raw_api.get(rel, 0) + 1
            if SUPPRESSION_RE.search(line):
                suppressions.append(f"{rel}:{n}")
            if MARKER_RE.search(line):
                count += 1
                if not ISSUE_ID_RE.search(line):
                    untracked += 1
                if len(markers) < MAX_MARKER_REFS:
                    markers.append({"ref": f"{rel}:{n}", "text": s[:MAX_MARKER_TEXT_CHARS]})
    largest = sorted(sizes, key=lambda s: (-s["lines"], s["path"]))[:LARGEST_FILES_TOP_N]
    source = {
        "source_files": [s["path"] for s in sizes],
        "god_files": [s for s in sorted(sizes, key=lambda s: (-s["lines"], s["path"]))
                      if s["lines"] > GOD_FILE_LINES],
        "suppressions": {"count": len(suppressions), "refs": suppressions[:MAX_MARKER_REFS]},
        "raw_api": {"sites": sum(raw_api.values()), "files": sorted(raw_api)},
        "untracked_markers": untracked,
        "commented_out_lines": commented_out,
    }
    return {
        "code_lines": sum(v["code_lines"] for v in per_lang.values()),
        "comment_lines": sum(v["comment_lines"] for v in per_lang.values()),
        "workaround_markers": count,
        "per_language": per_lang,
        "markers": markers,
    }, largest, source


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


def _test_smells(root: Path, files: list[str]) -> tuple[dict, dict[str, str]]:
    """Test smells plus the text of every test file, keyed by path."""
    no_assert, snapshot_only = [], []
    texts: dict[str, str] = {}
    for rel in files:
        if not any(_match(rel, g) for g in TEST_FILE_GLOBS):
            continue
        text = "\n".join(_read(root, rel))
        texts[rel] = text
        if not ASSERT_RE.search(text):
            no_assert.append(rel)
            continue
        expects = len(EXPECT_RE.findall(text))
        if expects and len(SNAPSHOT_RE.findall(text)) >= expects:
            snapshot_only.append(rel)
    return {"no_assert_files": no_assert[:MAX_MARKER_REFS],
            "snapshot_only_files": snapshot_only[:MAX_MARKER_REFS]}, texts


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


def _top_dir(rel: str) -> str:
    parts = PurePosixPath(rel).parts
    return parts[0] if len(parts) > 1 else ""


def _invocations(cli: list[dict]) -> dict[str, str]:
    """Command spellings that invoke each CLI entrypoint, spelling -> entry name."""
    out: dict[str, str] = {}
    for entry in cli:
        name = entry["name"]
        if name.startswith("npm run "):
            forms = [name, name.removeprefix("npm run ")]
        elif ":" in name:
            tool, target = name.split(":", 1)
            forms = [f"{'just' if tool == 'justfile' else 'make'} {target}", target]
        elif ":" not in entry["source"] and "/" in entry["source"]:
            src = entry["source"]
            forms = [src, f"./{src}", name, PurePosixPath(name).stem]
        else:
            forms = [name]
        for form in forms:
            out.setdefault(form, name)
    return out


# CI lines that set up the job rather than run a check (GD02 parity).
CI_SETUP_RE = re.compile(
    r"^(?:uses:|git |cd |echo |export |source |set |pip install|python -m pip|"
    r"npm (?:ci|install)|yarn install|pnpm install|apt|sudo |brew |curl |wget |mkdir )")

# Entrypoint names that run the local checks, and fast variants (GD02).
LOCAL_CHECK_RE = re.compile(r"\b(?:check|ci|verify|test|lint)\b|^(?:check|ci|verify|test|lint)",
                            re.IGNORECASE)
FAST_TARGET_RE = re.compile(r"-fast\b|\bfast-|\bquick\b|\bunit\b", re.IGNORECASE)

# Verification entrypoints and benchmark entrypoints (GD04).
VERIFY_NAME_RE = re.compile(r"verify|smoke|e2e|bench|perf", re.IGNORECASE)
BENCH_NAME_RE = re.compile(r"bench|perf", re.IGNORECASE)


def _mentions(token: str, text: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(token)}(?![\w-])", text))


def _metric_facts(root: Path, files: list[str], ctx: dict) -> dict:
    """Raw facts score-guidelines turns into metrics; see references/guidelines/."""
    file_set = set(files)
    source, test_texts = ctx["source"], ctx["test_texts"]
    source_files = [f for f in source["source_files"] if f not in test_texts]
    source_dirs = sorted({_top_dir(f) for f in source_files} - {""})
    test_blob = "\n".join(test_texts.values())
    ci_cmds = [c for f in ctx["ci"] for c in f["commands"]]
    ci_texts = {f["path"]: "\n".join(_read(root, f["path"])) for f in ctx["ci"]}
    ci_blob = "\n".join(ci_texts.values()) + "\n" + "\n".join(ci_cmds)
    lint_text = "\n".join("\n".join(_read(root, p)) for p in sorted({c["path"] for c in ctx["lint"]}))
    dep_text = "\n".join("\n".join(_read(root, p)) for p in sorted({c["path"] for c in ctx["dep"]}))
    invocations = _invocations(ctx["cli"])

    def exists(token: str) -> bool:
        t = token.removeprefix("./").rstrip("/")
        return bool(t) and (t in file_set or any(f.startswith(f"{t}/") for f in files))

    def backed(token: str) -> bool:
        if exists(token) or token in invocations:
            return True
        if any(token.startswith(f"{inv} ") for inv in invocations):
            return True
        return _mentions(token, ci_blob) or _mentions(token, lint_text)

    rules, enforceable, unbacked = 0, 0, []
    for inst in ctx["instruction"]:
        for rule in inst["rules"]:
            rules += 1
            if not ENFORCEABLE_RE.search(rule["text"]):
                continue
            enforceable += 1
            if not any(backed(t) for t in re.findall(r"`([^`]+)`", rule["text"])):
                unbacked.append(rule["ref"])

    baseline_entries = 0
    for rel in files:
        if PurePosixPath(rel).suffix.lower() in COMMENT_PREFIXES:
            continue
        if any(_match(rel, g) for g in BASELINE_GLOBS):
            baseline_entries += sum(1 for line in _read(root, rel) if line.strip())

    checks = []
    for rel in files:
        path = PurePosixPath(rel)
        in_dir = len(path.parts) > 1 and path.parts[0] in CHECK_DIRS
        if not (in_dir or (path.name in ci_blob and len(path.parts) > 1)):
            continue
        if path.suffix.lower() not in ("", ".py", ".sh", ".bash", ".js", ".ts", ".rb", ".go", ".pl"):
            continue
        messages, named = [], 0
        for line in _read(root, rel):
            literals = STRING_LITERAL_RE.findall(line)
            if literals and CHECK_SINK_RE.search(line):
                messages.append(literals[0])
                named += bool(FIX_CUE_RE.search(line))
        if messages:
            checks.append({"path": rel, "messages": len(messages), "fix_named": named,
                           "tested": any(m[:TESTED_MESSAGE_PREFIX_CHARS] in test_blob for m in messages)})

    cli_flags = []
    for entry in ctx["cli"]:
        name = entry["name"]
        stem = name.removeprefix("npm run ").split(":")[-1]
        stem = PurePosixPath(stem).stem if "/" in entry["source"] and ":" not in entry["source"] else stem
        script = ":" not in entry["source"] and PurePosixPath(entry["source"]).parts[0] in CLI_DIRS
        structured = script and bool(JSON_OUT_RE.search("\n".join(_read(root, entry["source"]))))
        cli_flags.append({"name": name, "script": script, "structured": structured,
                          "tested": _mentions(stem, test_blob)})

    maps = []
    for rel in ctx["fmap"]:
        text = "\n".join(_read(root, rel))
        tokens = {t for t in BACKTICK_RE.findall(text) + LINK_RE.findall(text)
                  if ("/" in t or "." in t) and "://" not in t}
        maps.append({
            "path": rel,
            "listed_paths": len(tokens),
            "existing_paths": sum(1 for t in tokens if exists(t)),
            "named_dirs": [d for d in source_dirs if _mentions(d, text)],
            "checked": rel in ci_blob or rel in test_blob,
        })

    property_files = [p for p, t in test_texts.items() if PROPERTY_IMPORT_RE.search(t)]
    property_blob = "\n".join(test_texts[p] for p in property_files)
    risk_modules = [f for f in source_files if RISK_MODULE_RE.search(PurePosixPath(f).stem)]
    covered = [f for f in risk_modules if _mentions(PurePosixPath(f).stem, property_blob)]

    run_cmds = [c for c in ci_cmds if not CI_SETUP_RE.match(c)]
    run_flags = [{"command": c, "local": any(_mentions(inv, c) for inv in invocations if len(inv) >= MIN_INVOCATION_CHARS)}
                 for c in run_cmds]

    pr_templates = [f for f in files if any(_match(f, g) for g in PR_TEMPLATE_GLOBS)]
    zones = [z["path"] for z in ctx["risk_zones"] if z["kind"] != "owners"]
    patterns = []
    for z in ctx["risk_zones"]:
        if z["kind"] == "owners":
            for line in _read(root, z["path"]):
                s = line.strip()
                if s and not s.startswith("#"):
                    patterns.append(s.split()[0])

    def listed(zone: str) -> bool:
        for p in patterns:
            core = p.strip("/").removesuffix("**").removesuffix("*").rstrip("/")
            if not core or zone == core or zone.startswith(f"{core}/") or fnmatch.fnmatch(zone, p.strip("/")):
                return True
        return False

    gate_texts = [t for t in ci_texts.values() if CI_GATE_RE.search(t)]
    skill_entries = [{"name": PurePosixPath(s["path"]).name, "structured": any(
        JSON_OUT_RE.search("\n".join(_read(root, f)))
        for f in files if f.startswith(f"{s['path']}/scripts/"))} for s in ctx["skills"]]
    verify = [{"name": c["name"], "structured": c["structured"]} for c in cli_flags
              if VERIFY_NAME_RE.search(c["name"])]
    verify += [s for s in skill_entries if VERIFY_NAME_RE.search(s["name"])]

    return {
        "source_file_count": len(source_files),
        "source_dirs": source_dirs,
        "god_files": [g for g in source["god_files"] if g["path"] in set(source_files)],
        "suppressions": source["suppressions"],
        "baseline_entries": baseline_entries,
        "raw_api": {"sites": source["raw_api"]["sites"],
                    "files": [f for f in source["raw_api"]["files"] if f not in test_texts]},
        "restricted_import_rules": len(RESTRICTED_IMPORT_RE.findall(lint_text + "\n" + dep_text)),
        "catch_all_files": sum(1 for f in source_files
                               if CATCH_ALL_DIRS & set(PurePosixPath(f).parts[:-1])),
        "dep_rule_named_dirs": [d for d in source_dirs if _mentions(d, dep_text)],
        "untracked_markers": source["untracked_markers"],
        "commented_out_lines": source["commented_out_lines"],
        "marker_check": bool(MARKER_CHECK_RE.search(lint_text)),
        "instruction_rules": rules,
        "enforceable_rules": enforceable,
        "unbacked_enforceable_rules": unbacked,
        "custom_checks": checks,
        "cli_flags": cli_flags,
        "feature_maps": maps,
        "test_file_count": len(test_texts),
        "property_test_files": property_files,
        "risk_modules": risk_modules,
        "covered_risk_modules": covered,
        "ci_test_commands": sum(1 for c in ci_cmds if CI_TEST_RE.search(c)),
        "ci_run_commands": run_flags,
        "artifact_steps": len(ARTIFACT_RE.findall("\n".join(ci_texts.values()))),
        "artifact_required": any(ARTIFACT_REQUIRED_RE.search(t) for t in ci_texts.values()),
        "pr_template_evidence": any(PR_EVIDENCE_RE.search("\n".join(_read(root, f))) for f in pr_templates),
        "local_check_cmds": [c["name"] for c in cli_flags if LOCAL_CHECK_RE.search(c["name"])],
        "fast_targets": [c["name"] for c in cli_flags if FAST_TARGET_RE.search(c["name"])],
        "verification_entries": verify,
        "risk_zones": zones,
        "listed_risk_zones": [z for z in zones if listed(z)],
        "gated_risk_zones": [z for z in zones if any(z in t for t in gate_texts)],
    }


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
    stats, largest, source = _comment_stats(root, files)
    skills, duplicate_scripts = _skill_files(root, files)
    instruction_text = {f["path"]: "\n".join(_read(root, f["path"])) for f in instruction}
    intent_docs = [
        {"path": rel, "referenced_from": [p for p, text in instruction_text.items() if rel in text]}
        for rel in intent
    ]
    self_verification = [{"tool": t, "source": s} for t, s in sorted(self_verif.items())]
    test_smells, test_texts = _test_smells(root, files)
    risk_zones = _risk_zone_paths(files)
    facts = _metric_facts(root, files, {
        "source": source, "test_texts": test_texts, "instruction": instruction,
        "lint": lint, "dep": dep, "ci": ci, "cli": cli, "fmap": fmap,
        "skills": skills, "risk_zones": risk_zones,
    })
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
        "facts": facts,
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
