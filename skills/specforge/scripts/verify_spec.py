#!/usr/bin/env python3
"""specforge spec verifier.

Checks a generated task specification for hallucinated file paths, instructions
that would touch protected files, missing/weak acceptance criteria, absent
executable verification commands, and vague wording that an autonomous agent
cannot act on.

Zero third-party dependencies. Python 3.10+.

Usage:
    python scripts/verify_spec.py --spec spec.md --target .
    python scripts/verify_spec.py --spec spec.md --target . --strict --format json

Exit codes:
    0  passed (warnings allowed unless --strict)
    1  failed verification
    2  usage error (missing spec / target)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import NamedTuple

VERSION = Path(__file__).with_name("VERSION").read_text(encoding="ascii").strip()

# --------------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------------

PROTECTED_TOKENS = [
    ".unity",
    ".prefab",
    ".mat",
    ".asset",
    ".meta",
    ".uasset",
    ".umap",
    "packages-lock.json",
    "packages.lock.json",
    "gradle.lockfile",
    "composer.lock",
    "Gemfile.lock",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "go.sum",
]

NEGATION_WORDS = [
    "금지",
    "하지 마",
    "하지마",
    "하지 말",
    "말 것",
    "말고",
    "수정하지",
    "편집하지",
    "변경하지",
    "건드리지",
    "읽기 전용",
    "read-only",
    "readonly",
    "never",
    "do not",
    "don't",
    "must not",
    "should not",
    "avoid",
    "no direct",
    "no changes",
    "unchanged",
    "without changing",
    "do not touch",
    "don't touch",
    "변경 없",
    "수정 없",
    "손대지",
    "refrain",
    "forbidden",
    "prohibit",
]

MUTATION_WORDS = [
    "수정",
    "편집",
    "변경",
    "고치",
    "바꾸",
    "갱신",
    "업데이트",
    "재생성",
    "덮어쓰",
    "교체",
    "삭제",
    "rewrite",
    "modify",
    "modifies",
    "edit",
    "update",
    "patch",
    "change",
    "regenerate",
    "bump",
    "replace",
    "delete",
    "alter",
    "hand-edit",
    "overwrite",
]

VAGUE_TERMS = [
    "적절히",
    "적당히",
    "알맞게",
    "필요에 따라",
    "필요시",
    "상황에 따라",
    "대충",
    "알아서",
    "기타 등등",
    "등등",
    "나중에",
    "추후",
    "TBD",
    "TODO",
    "FIXME",
    "as needed",
    "appropriately",
    "if necessary",
    "etc.",
]

COMMAND_RE = re.compile(
    r"("
    r"pytest|python3?\s+-m\s+(?:pytest|unittest)|"
    r"npm\s+(?:test|run\s+[\w:.-]+)|yarn\s+(?:test|build)|pnpm\s+(?:test|build)|"
    r"cargo\s+(?:test|build|clippy|fmt)|go\s+(?:test|build|vet)|"
    r"dotnet\s+(?:test|build)|mvn\w*|\./gradlew|gradlew\.bat|"
    r"make\s+[\w:.-]+|npx\s+(?:tsc|eslint|vitest|jest)|"
    r"ruff\s+check|mypy|flutter\s+test|swift\s+test|"
    r'(?:Unity(?:\.exe)?|&\s+\$env:UNITY_EDITOR|"\$UNITY_EDITOR")\s+-batchmode|'
    r"godot\s+--headless|phpunit|ctest|cmake\s+--build|"
    r"bash\s+\S+\.sh|pwsh\s+\S+\.ps1|node\s+(?:--test|\S+\.m?js)"
    r")(?=\s|$)"
)

COMMAND_STARTS = {
    "python",
    "python3",
    "pip",
    "pip3",
    "npm",
    "npx",
    "node",
    "yarn",
    "pnpm",
    "bun",
    "cargo",
    "rustc",
    "go",
    "mvn",
    "gradle",
    "gradlew",
    "dotnet",
    "git",
    "gh",
    "bash",
    "sh",
    "zsh",
    "pwsh",
    "powershell",
    "make",
    "docker",
    "kubectl",
    "pytest",
    "ruff",
    "mypy",
    "unity",
    "godot",
    "cat",
    "ls",
    "cd",
    "cp",
    "mv",
    "rm",
    "curl",
    "wget",
    "echo",
    "set",
    "export",
    "source",
    "chmod",
    "open",
}

EXEMPT_PATH_NAMES = {
    ".env",
    ".env.local",
    ".env.development",
    ".env.production",
    ".env.test",
    ".DS_Store",
    # Lockfiles are referenced as "do not touch" targets far more often than as
    # files the spec promises exist; the protected-files check covers misuse.
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "go.sum",
}

EXEMPT_PATH_PREFIXES = (
    "node_modules/",
    "dist/",
    "build/",
    "target/",
    "__pycache__/",
    ".venv/",
    "venv/",
    "~",
    "http://",
    "https://",
)

DOC_CANDIDATES = ("README.md", "README.ko.md", "AGENTS.md", "CLAUDE.md", "docs", "wiki", "ADR")

KNOWN_EXT = {
    ".py", ".pyi", ".pyx", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte",
    ".cs", ".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".rs", ".go", ".java", ".kt", ".kts",
    ".swift", ".m", ".mm", ".rb", ".php", ".dart", ".lua", ".gd", ".sh", ".bash", ".ps1",
    ".sql", ".csv", ".tsv", ".toml", ".ini", ".cfg", ".conf", ".env", ".json", ".jsonc", ".yaml", ".yml",
    ".xml", ".gradle", ".properties", ".lock", ".mod", ".sum", ".txt", ".md", ".mdx", ".rst",
    ".html", ".css", ".scss", ".sass", ".proto", ".graphql", ".gql", ".tf", ".tfvars", ".mk",
    ".csproj", ".sln", ".vbproj", ".fsproj", ".editorconfig", ".dockerfile", ".gitignore",
    ".unity", ".prefab", ".mat", ".asset", ".meta", ".uasset", ".umap", ".tscn", ".tres",
}

ABSENCE_RE = re.compile(
    r"(\bno\b|\bnone\b|\bwithout\b|\bmissing\b|not found|not present|does not exist|"
    r"\bnever\b|없|미존재|부재)",
    re.I,
)


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------


def configure_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError, OSError):
            pass


def read_text(path: Path) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except (OSError, UnicodeError, ValueError):
        return ""
    return text[1:] if text.startswith("\ufeff") else text


def normalize_path(raw: str) -> str:
    path = raw.strip().strip("'\"`").replace("\\", "/")
    path = re.sub(r"^(\./)+", "", path)
    # The skill asks for file:line and file:start-end citations.
    path = re.sub(r"(?<=\w):\d+(?:-\d+)?$", "", path)
    return path


def looks_like_path(token: str) -> bool:
    token = normalize_path(token.split("#", 1)[0])
    if not token or "\t" in token:
        return False
    if any(ch in token for ch in "<>*?${}%|"):
        return False
    if token.startswith(("-", "http://", "https://", "www.", "mailto:", "#")):
        return False
    lowered = token.lower()
    # A slash starts a path component, even for directories named unity or go.
    # Accept paths with spaces without treating common shell commands as filenames.
    if " " in token:
        if lowered.split()[0] in COMMAND_STARTS or COMMAND_RE.match(token) or " -" in token:
            return False
        return "/" in token and Path(token).suffix.lower() in KNOWN_EXT
    if token in EXEMPT_PATH_NAMES:
        return True
    if re.fullmatch(r"v?\d+(?:\.\d+)+(?:[-+][\w.]+)?", token):
        return False
    if lowered.endswith((".e.g", ".i.e", "e.g.", "i.e.")):
        return False
    if token.endswith("/"):
        return len(token.strip("/")) > 0
    if "/" in token:
        return any(ch.isalpha() for ch in token)
    suffix = Path(token).suffix.lower()
    return suffix in KNOWN_EXT


def line_of_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def heading_matches(text: str, pattern: str) -> re.Match | None:
    return re.search(rf"(?im)^#{{1,6}}[ \t]*.*?({pattern}).*$", text)


def section_body(text: str, match: re.Match) -> str:
    start = match.end()
    rest = text[start:]
    level = len(match.group(0)) - len(match.group(0).lstrip("#"))
    body_lines = []
    for line in rest.splitlines():
        heading = re.match(r"^(#{1,6})[ \t]+", line)
        if heading and len(heading.group(1)) <= level:
            break
        body_lines.append(line)
    return "\n".join(body_lines).strip()


# --------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------


def check_spec_readable(spec_path: Path, text: str) -> dict:
    if not text.strip():
        return {
            "id": "spec-readable",
            "status": "fail",
            "summary": "Spec file is empty or unreadable.",
            "details": [f"path: {spec_path}"],
        }
    return {
        "id": "spec-readable",
        "status": "pass",
        "summary": f"Spec read ({len(text):,} chars, {text.count(chr(10)) + 1:,} lines).",
        "details": [],
    }


def _file_index(root: Path, limit: int = 50_000) -> dict[str, list[str]]:
    """Map lowercased file name -> relative paths, for bare-filename resolution."""
    index: dict[str, list[str]] = {}
    count = 0
    for current, dirnames, filenames in os.walk(root, onerror=lambda _e: None):
        dirnames[:] = [d for d in dirnames if d not in scan_excluded()]
        for filename in filenames:
            count += 1
            if count > limit:
                return index
            rel = os.path.relpath(os.path.join(current, filename), root).replace(os.sep, "/")
            index.setdefault(filename.lower(), []).append(rel)
    return index


def scan_excluded() -> set[str]:
    return {
        "node_modules", ".git", "Library", "Temp", "Obj", "__pycache__", ".venv", "venv",
        "dist", "build", "Builds", "target", "bin", "obj", "Logs", "Intermediate", "Saved",
        ".next", ".nuxt", ".mypy_cache", ".pytest_cache", ".idea", ".vscode",
    }


NEW_TOKEN = re.compile(r"^(?:\[NEW\]|\(new\)|🆕)\s*", re.I)
NEW_PREFIX = re.compile(r"(?:\[NEW\]|\(new\)|🆕|신규|new file|new:|\bcreate[sd]?)\s*:?\s*$", re.I)
NEW_ACTION = re.compile(r"^\s*\|\s*(?:create\b|(?:\[NEW\]|신규)\s*(?:\||$))", re.I)
NEW_SECTION = re.compile(r"new files?|files? to (?:be )?create[d]?|create[d]? files?|신규|생성할 파일|새 파일", re.I)


class PathReference(NamedTuple):
    line: int
    path: str
    is_new: bool
    is_target: bool
    describes_absence: bool


def path_references(text: str):
    new_section = False
    for number, line in enumerate(text.splitlines(), start=1):
        if re.match(r"^#{1,6}\s", line):
            new_section = bool(NEW_SECTION.search(line))
        prose = re.sub(r"`[^`]*`", "", line)
        for match in re.finditer(r"`([^`]+)`", line):
            token = match.group(1).strip()
            raw = NEW_TOKEN.sub("", token)
            if not looks_like_path(raw):
                continue
            path = normalize_path(raw.split("#", 1)[0])
            if path.lower().startswith(EXEMPT_PATH_PREFIXES) or path in EXEMPT_PATH_NAMES or path.startswith(".env."):
                continue

            before, after = line[:match.start()], line[match.end():]
            # A creation marker applies to its own token or the path column of a CREATE row.
            is_new = (
                token != raw
                or new_section
                or NEW_PREFIX.search(before)
                or NEW_ACTION.match(after)
                or re.match(r"^\s*(?:\[NEW\]|\(new\)|🆕)\s*(?:[|.,;]|$)", after, re.I)
            )
            is_target = before.startswith(">") and before.rstrip().endswith("target:")
            yield PathReference(number, path, bool(is_new), is_target, bool(ABSENCE_RE.search(prose)))


def check_paths(text: str, target: Path, spec_dir: Path) -> dict:
    target = target.resolve()
    references = list(path_references(text))
    declared_new = {ref.path for ref in references if ref.is_new}
    missing: list[str] = []
    checked = 0
    new_marked = 0
    unresolved: list[str] = []
    resolved = 0
    bare_index: dict[str, list[str]] | None = None

    for ref in references:
        path = ref.path
        if PurePosixPath(path).is_absolute() or PureWindowsPath(path).is_absolute():
            unresolved.append(f"L{ref.line}: absolute path not checked: `{path}`")
            continue
        checked += 1
        # The template header names the project itself. Every file reference is target-relative.
        candidate = target / path
        try:
            if ref.is_target and (target.match(path) or (spec_dir / path).resolve() == target):
                resolved += 1
                continue
            inside_target = candidate.resolve().is_relative_to(target)
        except (OSError, RuntimeError, ValueError):
            inside_target = False
        if not inside_target:
            missing.append(f"L{ref.line}: `{path}` points outside the target or cannot be resolved")
            continue
        if candidate.exists():
            resolved += 1
            continue
        if path in declared_new:
            new_marked += 1
            continue
        if "/" not in path:
            if bare_index is None:
                bare_index = _file_index(target)
            if bare_index.get(path.lower()):
                resolved += 1
                continue
        if ref.describes_absence:
            resolved += 1
            continue
        missing.append(f"L{ref.line}: `{path}` does not exist in target (mark new files with [NEW])")

    if missing:
        status = "fail"
        summary = f"{len(missing)} referenced path(s) do not exist and are not marked [NEW]."
    elif checked:
        status = "pass"
        summary = f"{checked} referenced path(s) checked; all resolve ({new_marked} marked [NEW], {resolved} verified)."
    else:
        status = "warn"
        summary = "No concrete file path was referenced; the spec may be too abstract to execute."

    return {
        "id": "path-existence",
        "status": status,
        "summary": summary,
        "details": missing[:40] + unresolved[:5],
        "metrics": {"checked": checked, "missing": len(missing), "new_marked": new_marked},
    }


def check_protected_files(text: str) -> dict:
    violations: list[str] = []
    warnings: list[str] = []
    safe_mentions = 0

    for index, line in enumerate(text.splitlines(), start=1):
        lowered = line.lower()
        hits = []
        for token in PROTECTED_TOKENS:
            if re.search(rf"{re.escape(token)}(?![A-Za-z0-9_])", lowered):
                hits.append(token)
        if not hits:
            continue
        if any(word.lower() in lowered for word in NEGATION_WORDS):
            safe_mentions += 1
            continue
        if any(word.lower() in lowered for word in MUTATION_WORDS):
            violations.append(
                f"L{index}: direct edit instruction for protected file ({', '.join(hits)}): {line.strip()[:160]}"
            )
            continue
        warnings.append(f"L{index}: mentions protected file ({', '.join(hits)}) without saying it is read-only: {line.strip()[:140]}")

    if violations:
        status = "fail"
        summary = f"{len(violations)} line(s) instruct direct edits to protected files."
    elif warnings:
        status = "warn"
        summary = f"Protected files are mentioned {len(warnings)} time(s) without an explicit read-only rule."
    else:
        status = "pass"
        summary = f"No unsafe protected-file instruction ({safe_mentions} explicit read-only mention(s))."

    return {
        "id": "protected-files",
        "status": status,
        "summary": summary,
        "details": violations[:20] + warnings[:10],
        "metrics": {"violations": len(violations), "warnings": len(warnings)},
    }


def check_done_criteria(text: str) -> dict:
    match = heading_matches(
        text, r"done criteria|acceptance criteria|definition of done|완료 기준|완료 조건|검수 기준|수용 기준"
    )
    if not match:
        return {
            "id": "done-criteria",
            "status": "fail",
            "summary": "No 'Done Criteria' / 'Acceptance Criteria' section found.",
            "details": ["Add a measurable checklist so the agent knows exactly when the task is complete."],
        }
    body = section_body(text, match)
    bullets = len(re.findall(r"(?m)^\s*(?:[-*+]|\d+\.)\s+\S", body))
    if len(body) < 40 and bullets < 2:
        return {
            "id": "done-criteria",
            "status": "fail",
            "summary": "Done Criteria section is empty or too thin to verify.",
            "details": [f"Section body: {body[:120]!r}"],
        }
    status = "pass"
    summary = f"Done Criteria present ({len(body)} chars, {bullets} checklist item(s))."
    if bullets < 2:
        status = "warn"
        summary = "Done Criteria exists but has fewer than 2 checkable items."
    return {"id": "done-criteria", "status": status, "summary": summary, "details": []}


def looks_like_test_argument(arg: str) -> bool:
    return (
        arg.startswith(("-", ".", "/", '"', "'"))
        or "/" in arg
        or "\\" in arg
        or arg.endswith(".py")
        or ".py::" in arg
        or arg in {"test", "tests"}
    )


def verification_commands(text: str):
    # Match the start of a command, never a tool name buried in a sentence.
    for line in text.splitlines():
        stripped = re.sub(r"^\s*(?:[-*+]\s+(?:\[[ xX]\]\s+)?|\d+\.\s+)?", "", line)
        if stripped.startswith("#"):
            continue
        candidates = []
        if "`" not in stripped:
            candidates.append(stripped)
        for code in re.finditer(r"`([^`]+)`", stripped):
            prefix = stripped[:code.start()].strip()
            if re.search(r"\b(?:not|never|don't|avoid)\b[^`]*$", prefix, re.I):
                continue
            snippet = code.group(1).strip()
            # A framework name in prose is not an instruction to run it.
            if snippet == "pytest" and prefix and not re.search(r"(?:\brun|\bexecute|실행|[:|])$", prefix, re.I):
                continue
            candidates.append(snippet)
        for candidate in candidates:
            command = re.sub(r"^(?:\$\s+|run\s+)", "", candidate.strip(), flags=re.I)
            match = COMMAND_RE.match(command)
            if not match:
                continue
            # A bare tool name is valid on its own or with options and test paths.
            args = command[match.end():].split(maxsplit=1)
            if match.group() == "pytest" and args and not looks_like_test_argument(args[0]):
                continue
            yield command


def check_verification_commands(text: str) -> dict:
    commands = sorted(set(verification_commands(text)))
    placeholder_commands = [command for command in commands if re.search(r"[<>{}]", command)]
    commands = [command for command in commands if not re.search(r"[<>{}]", command)]

    if not commands:
        return {
            "id": "verification-commands",
            "status": "fail",
            "summary": "No executable verification command found.",
            "details": [
                "Include at least one runnable command such as `pytest -q`, `npm test`, `cargo test`, or `go test ./...`.",
                *[f"Placeholder-only command: {c}" for c in placeholder_commands[:3]],
            ],
        }
    status = "pass"
    summary = f"{len(commands)} executable verification command(s) found."
    if placeholder_commands:
        status = "warn"
        summary += f" {len(placeholder_commands)} command(s) still contain placeholders."
    return {
        "id": "verification-commands",
        "status": status,
        "summary": summary,
        "details": [f"`{command}`" for command in commands[:10]]
        + [f"placeholder: `{command}`" for command in placeholder_commands[:3]],
    }


def check_vagueness(text: str) -> dict:
    hits: list[str] = []
    for index, line in enumerate(text.splitlines(), start=1):
        lowered = line.lower()
        for term in VAGUE_TERMS:
            term_l = term.lower()
            if term_l in lowered:
                hits.append(f"L{index}: '{term}' — {line.strip()[:120]}")
                break
    if not hits:
        return {"id": "vagueness", "status": "pass", "summary": "No vague wording detected.", "details": []}
    return {
        "id": "vagueness",
        "status": "warn",
        "summary": f"{len(hits)} vague expression(s) — replace them with concrete requirements.",
        "details": hits[:15],
        "metrics": {"count": len(hits)},
    }


def check_placeholders(text: str) -> dict:
    patterns = [
        (r"\{\{[^}\n]{1,60}\}\}", "mustache placeholder"),
        (r"<[A-Z][A-Z0-9_ \-]{2,40}>", "angle-bracket placeholder"),
        (r"\[INSERT[^\]\n]*\]", "INSERT marker"),
        (r"\bYOUR_[A-Z_]{2,}\b", "YOUR_ placeholder"),
    ]
    hits: list[str] = []
    for pattern, label in patterns:
        for match in re.finditer(pattern, text):
            hits.append(f"L{line_of_offset(text, match.start())}: {label}: {match.group(0)[:60]}")
            if len(hits) >= 20:
                break
    if not hits:
        return {"id": "placeholders", "status": "pass", "summary": "No unresolved placeholders.", "details": []}
    return {
        "id": "placeholders",
        "status": "warn",
        "summary": f"{len(hits)} unresolved placeholder(s) remain.",
        "details": hits[:15],
    }


def check_structure(text: str, target: Path) -> dict:
    missing: list[str] = []
    if not heading_matches(text, r"objective|goal|목표|요약|summary"):
        missing.append("Objective / Goal section")
    if not heading_matches(text, r"scope|범위|in scope|out of scope"):
        missing.append("Scope section (in / out of scope)")
    if not heading_matches(text, r"assumption|가정|unknown|미확인|open question"):
        missing.append("Assumptions / Unknowns section")
    if not re.search(r"(?im)^#{1,6}[ \t]*.*(files?|changes?|변경|수정 대상|대상 파일).*$", text):
        missing.append("Target files / changes section")

    has_docs = any((target / candidate).exists() for candidate in DOC_CANDIDATES)
    details = [f"Missing: {item}" for item in missing]
    status = "warn" if missing else "pass"
    summary = (
        f"{len(missing)} recommended section(s) missing."
        if missing
        else "Recommended spec sections present."
    )
    if not has_docs:
        if any("Assumption" in item for item in missing):
            summary += " Target is doc-less and assumptions are not stated."
        else:
            summary += " Target is doc-less; assumptions section carries the intent."
    return {"id": "structure", "status": status, "summary": summary, "details": details}


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------


def run_checks(spec_path: Path, target: Path, text: str) -> list[dict]:
    return [
        check_spec_readable(spec_path, text),
        check_paths(text, target, spec_path.parent),
        check_protected_files(text),
        check_done_criteria(text),
        check_verification_commands(text),
        check_vagueness(text),
        check_placeholders(text),
        check_structure(text, target),
    ]


def summarize(checks: list[dict], strict: bool) -> dict:
    errors = [check for check in checks if check["status"] == "fail"]
    warnings = [check for check in checks if check["status"] == "warn"]
    passed = not errors and (not strict or not warnings)
    score = max(0, 100 - 12 * len(errors) - 4 * len(warnings))
    return {
        "passed": passed,
        "strict": strict,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "score": score if passed else min(score, 89),
        "verdict": "PASS" if passed else "FAIL",
    }


def render_markdown(spec_path: Path, target: Path, checks: list[dict], summary: dict) -> str:
    lines = [f"# specforge verification — {summary['verdict']}", ""]
    lines.append(f"- spec: `{spec_path}`")
    lines.append(f"- target: `{target}`")
    lines.append(
        f"- errors: **{summary['error_count']}** · warnings: **{summary['warning_count']}** · "
        f"score: **{summary['score']}/100** · strict: {summary['strict']}"
    )
    lines.append("")
    lines.append("| Check | Status | Summary |")
    lines.append("|---|---|---|")
    icon = {"pass": "✅ pass", "warn": "⚠️ warn", "fail": "❌ fail"}
    for check in checks:
        lines.append(f"| {check['id']} | {icon.get(check['status'], check['status'])} | {check['summary']} |")
    lines.append("")

    problems = [check for check in checks if check["status"] != "pass"]
    if not problems:
        lines.append("No issues found. The spec is grounded and executable.")
        lines.append("")
        return "\n".join(lines)

    for check in problems:
        label = "Errors" if check["status"] == "fail" else "Warnings"
        lines.append(f"## {label} — {check['id']}")
        lines.append("")
        if check["summary"]:
            lines.append(check["summary"])
            lines.append("")
        for detail in check.get("details", [])[:20]:
            lines.append(f"- {detail}")
        lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="verify_spec.py",
        description="Verify a specforge task specification against the real project before handing it to an agent.",
        epilog=(
            "Example: python scripts/verify_spec.py --spec spec.md --target . --strict\n"
            "Exit codes: 0 pass, 1 fail, 2 usage error."
        ),
    )
    parser.add_argument("--spec", required=True, help="Markdown specification file to verify.")
    parser.add_argument("--target", required=True, help="Project directory the spec targets.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument(
        "--format", choices=["json", "markdown"], default="markdown", help="Output format (default: markdown)."
    )
    parser.add_argument("--version", action="version", version=f"specforge verify_spec {VERSION}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    configure_streams()
    args = parse_args(argv)
    spec_path = Path(args.spec).expanduser().resolve()
    target = Path(args.target).expanduser().resolve()

    if not spec_path.is_file():
        print(f"error: spec file not found: {spec_path}", file=sys.stderr)
        return 2
    if not target.is_dir():
        print(f"error: target directory not found: {target}", file=sys.stderr)
        return 2

    text = read_text(spec_path)
    checks = run_checks(spec_path, target, text)
    summary = summarize(checks, args.strict)

    result = {
        "tool": "specforge-verify",
        "version": VERSION,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "spec": str(spec_path.resolve()),
        "target": str(target.resolve()),
        "strict": summary["strict"],
        "passed": summary["passed"],
        "verdict": summary["verdict"],
        "score": summary["score"],
        "error_count": summary["error_count"],
        "warning_count": summary["warning_count"],
        "checks": [
            {
                "id": check["id"],
                "status": check["status"],
                "summary": check["summary"],
                "details": check.get("details", []),
                "metrics": check.get("metrics", {}),
            }
            for check in checks
        ],
    }

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(spec_path, target, checks, summary))

    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
