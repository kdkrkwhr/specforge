#!/usr/bin/env python3
"""specforge context scanner.

Scans a project directory and emits a compact, deterministic context bundle that
an AI coding agent can ground a task specification on: stack identity, directory
topology, documentation / source-of-truth state, safety guardrails, verification
commands, and git metadata.

Zero third-party dependencies. Python 3.10+.

Usage:
    python scripts/scan_context.py --target . --format markdown
    python scripts/scan_context.py --target ../game --format json --max-depth 2

Exit codes:
    0  scan completed (degraded results are reported as warnings)
    1  invalid target or unrecoverable error
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

VERSION = Path(__file__).with_name("VERSION").read_text(encoding="ascii").strip()
SCHEMA_VERSION = "1.0"

# --------------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------------

EXCLUDED_DIRS = {
    # Brief-mandated exclusions
    "node_modules",
    ".git",
    "Library",
    "Temp",
    "Obj",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    "Builds",
    # Common build / cache / vendor outputs that would only add noise
    "target",
    "bin",
    "obj",
    "Logs",
    "Intermediate",
    "Saved",
    "DerivedDataCache",
    "DerivedData",
    "Pods",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".gradle",
    ".terraform",
    ".idea",
    ".vscode",
    "coverage",
    "htmlcov",
    ".cache",
}

EXT_LANG = {
    ".py": "Python",
    ".pyi": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".cs": "C#",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".c": "C",
    ".h": "C/C++ header",
    ".hpp": "C++",
    ".rs": "Rust",
    ".go": "Go",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".swift": "Swift",
    ".m": "Objective-C",
    ".rb": "Ruby",
    ".php": "PHP",
    ".dart": "Dart",
    ".lua": "Lua",
    ".gd": "GDScript",
    ".sh": "Shell",
    ".ps1": "PowerShell",
    ".sql": "SQL",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "CSS",
    ".md": "Markdown",
    ".zig": "Zig",
    ".ex": "Elixir",
    ".exs": "Elixir",
}

BINARY_ASSET_EXT = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".bmp",
    ".tga",
    ".psd",
    ".ai",
    ".fbx",
    ".obj",
    ".blend",
    ".max",
    ".ma",
    ".mb",
    ".glb",
    ".gltf",
    ".wav",
    ".mp3",
    ".ogg",
    ".flac",
    ".mp4",
    ".mov",
    ".webm",
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".uasset",
    ".umap",
    ".unity",
    ".prefab",
    ".asset",
    ".mat",
    ".resS",
    ".dll",
    ".so",
    ".dylib",
    ".exe",
    ".pdf",
}

LOCK_FILES = [
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "go.sum",
    "gradle.lockfile",
    "packages.lock.json",
    "composer.lock",
    "Gemfile.lock",
]

FRAMEWORK_HINTS = {
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "starlette": "Starlette",
    "tornado": "Tornado",
    "aiohttp": "aiohttp",
    "pydantic": "Pydantic",
    "sqlalchemy": "SQLAlchemy",
    "celery": "Celery",
    "pytest": "pytest",
    "react": "React",
    "react-dom": "React",
    "next": "Next.js",
    "vue": "Vue",
    "nuxt": "Nuxt",
    "svelte": "Svelte",
    "@angular/core": "Angular",
    "express": "Express",
    "@nestjs/core": "NestJS",
    "typescript": "TypeScript",
    "jest": "Jest",
    "vitest": "Vitest",
    "mocha": "Mocha",
    "electron": "Electron",
    "@tauri-apps/api": "Tauri",
    "spring-boot": "Spring Boot",
    "spring-boot-starter": "Spring Boot",
    "spring-webmvc": "Spring MVC",
    "junit": "JUnit",
    "actix-web": "Actix Web",
    "axum": "Axum",
    "rocket": "Rocket",
    "tokio": "Tokio",
    "gin-gonic": "Gin",
    "labstack/echo": "Echo",
    "gofiber": "Fiber",
    "flutter": "Flutter",
    "microsoft.entityframeworkcore": "EF Core",
    "newtonsoft.json": "Newtonsoft.Json",
    "prism": "Prism",
    "zenject": "Zenject",
    "unitaskctl": "UniTask",
    "dotween": "DOTween",
}

DOC_ROOT_FILES = [
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "README.md",
    "README.ko.md",
    "README.rst",
    "CONTRIBUTING.md",
    "ARCHITECTURE.md",
    "SPEC.md",
    "DESIGN.md",
]

DOC_DIR_NAMES = ["docs", "doc", "wiki", "ADR", "adr", "rfcs", "documentation"]

ROLE_HINTS = [
    ("tests", {"test", "tests", "__tests__", "spec", "specs", "e2e", "testing"}),
    ("docs", {"docs", "doc", "documentation", "wiki", "adr", "rfcs", "guides"}),
    ("source", {"src", "source", "lib", "app", "core", "pkg", "internal", "cmd", "Assets"}),
    ("tooling", {"scripts", "script", "tools", "tool", "bin", "ci", "hack"}),
    ("config", {"config", "configs", "settings", "conf", "env"}),
    ("assets", {"assets", "static", "public", "resources", "Content", "media", "images"}),
    ("data", {"data", "datasets", "fixtures", "migrations", "seeds", "db"}),
    ("infra", {"infra", "deploy", "deployment", "k8s", "terraform", "helm", "ops", "docker"}),
    ("monorepo", {"packages", "apps", "services", "modules"}),
    ("ci", {".github", ".gitlab", ".circleci"}),
]

ENTRY_CANDIDATES = [
    "main.py",
    "app.py",
    "manage.py",
    "src/main.py",
    "src/app.py",
    "src/index.ts",
    "src/index.tsx",
    "src/index.js",
    "src/main.ts",
    "index.js",
    "server.js",
    "server.ts",
    "cmd/server/main.go",
    "main.go",
    "Program.cs",
    "src/main.rs",
    "Assets/Scripts",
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


# --------------------------------------------------------------------------------------
# Stream / IO helpers
# --------------------------------------------------------------------------------------


def configure_streams() -> None:
    """Make stdout/stderr UTF-8 safe on Windows (cp1252 / cp949 consoles)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError, OSError):
            pass


def read_text(path: Path, limit: int = 250_000) -> str:
    """Read a text file without ever raising on encoding or permission errors."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read(limit)
    except (OSError, UnicodeError, ValueError):
        return ""
    if text.startswith("\ufeff"):
        text = text[1:]
    return text


def rel_posix(path: Path, root: Path) -> str:
    try:
        rel = os.path.relpath(str(path), str(root))
    except (OSError, ValueError):
        return str(path)
    return rel.replace(os.sep, "/")


def add_warning(warnings: list, message: str) -> None:
    if message not in warnings:
        warnings.append(message)


# --------------------------------------------------------------------------------------
# Manifest parsing
# --------------------------------------------------------------------------------------


def _parse_toml(text: str):
    try:
        import tomllib  # Python 3.11+

        return tomllib.loads(text)
    except ImportError:
        return None
    except Exception:  # noqa: BLE001 - corrupted TOML must never crash the scan
        return None


def _toml_invalid(text: str) -> bool:
    """Return True when tomllib is available and rejects the document."""
    try:
        import tomllib  # noqa: F401
    except ImportError:
        return False
    try:
        import tomllib as _t

        _t.loads(text)
        return False
    except Exception:  # noqa: BLE001
        return True


def _looks_broken_toml(text: str) -> bool:
    """Cheap structural check used when tomllib is unavailable (Python 3.10)."""
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped and stripped.startswith("[") and not stripped.endswith("]"):
            return True
        if stripped.endswith("="):
            return True
    return False


def _dep_name(raw: str) -> str:
    raw = raw.strip().strip("'\"")
    if not raw or raw.startswith("#") or raw.startswith("-"):
        return ""
    raw = raw.split(";")[0].strip()
    raw = re.split(r"[<>=!~\[\s@]", raw, maxsplit=1)[0]
    return raw.strip().lower()


def scan_pyproject(path: Path, warnings: list) -> dict:
    text = read_text(path)
    info = {"kind": "python", "path": path.name, "name": None, "deps": [], "requires_python": None}
    data = _parse_toml(text)
    if data is None:
        if _toml_invalid(text) or _looks_broken_toml(text):
            add_warning(warnings, "pyproject.toml is not valid TOML; used regex heuristics instead.")
        project = {}
        match = re.search(r'(?ms)^\[project\].*?^(?=\[|\Z)', text)
        if match:
            name = re.search(r'^name\s*=\s*["\']([^"\']+)', match.group(0), re.M)
            if name:
                info["name"] = name.group(1)
        for dep in re.findall(r'^\s*["\']([A-Za-z0-9_.\-]+)', text, re.M):
            info["deps"].append(dep.lower())
        rp = re.search(r'requires-python\s*=\s*["\']([^"\']+)', text)
        if rp:
            info["requires_python"] = rp.group(1)
        return info

    project = data.get("project", {}) if isinstance(data.get("project"), dict) else {}
    poetry = data.get("tool", {}).get("poetry", {}) if isinstance(data.get("tool"), dict) else {}
    if isinstance(project, dict):
        info["name"] = project.get("name") or info["name"]
        info["requires_python"] = project.get("requires-python")
        for dep in project.get("dependencies", []) or []:
            if isinstance(dep, str):
                name = _dep_name(dep)
                if name:
                    info["deps"].append(name)
        for group in (project.get("optional-dependencies") or {}).values():
            for dep in group or []:
                if isinstance(dep, str):
                    name = _dep_name(dep)
                    if name:
                        info["deps"].append(name)
    if isinstance(poetry, dict):
        info["name"] = info["name"] or poetry.get("name")
        for key in ("dependencies", "dev-dependencies"):
            deps = poetry.get(key)
            if isinstance(deps, dict):
                info["deps"].extend(str(k).lower() for k in deps if k.lower() != "python")
    return info


def scan_requirements(path: Path, warnings: list) -> dict:
    info = {"kind": "python", "path": path.name, "name": None, "deps": [], "requires_python": None}
    for line in read_text(path).splitlines():
        line = line.split("#")[0].strip()
        if not line or line.startswith("-"):
            continue
        name = _dep_name(line)
        if name:
            info["deps"].append(name)
    return info


def scan_package_json(path: Path, warnings: list) -> dict:
    info = {
        "kind": "node",
        "path": path.name,
        "name": None,
        "deps": [],
        "scripts": {},
        "engines": {},
        "corrupted": False,
    }
    text = read_text(path)
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, ValueError):
        info["corrupted"] = True
        add_warning(warnings, "package.json is not valid JSON; dependency detection was skipped.")
        return info
    if not isinstance(data, dict):
        info["corrupted"] = True
        add_warning(warnings, "package.json does not contain a JSON object.")
        return info
    info["name"] = data.get("name")
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps = data.get(section)
        if isinstance(deps, dict):
            info["deps"].extend(str(k).lower() for k in deps)
    scripts = data.get("scripts")
    if isinstance(scripts, dict):
        info["scripts"] = {str(k): str(v) for k, v in scripts.items()}
    engines = data.get("engines")
    if isinstance(engines, dict):
        info["engines"] = {str(k): str(v) for k, v in engines.items()}
    return info


def scan_cargo(path: Path, warnings: list) -> dict:
    text = read_text(path)
    info = {"kind": "rust", "path": path.name, "name": None, "deps": [], "edition": None}
    name = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', text)
    if name:
        info["name"] = name.group(1)
    edition = re.search(r'(?m)^\s*edition\s*=\s*"([^"]+)"', text)
    if edition:
        info["edition"] = edition.group(1)
    in_deps = False
    for line in text.splitlines():
        header = re.match(r"^\s*\[([^\]]+)\]", line)
        if header:
            in_deps = "dependencies" in header.group(1)
            continue
        if in_deps:
            dep = re.match(r'^\s*([A-Za-z0-9_\-]+)\s*=', line)
            if dep:
                info["deps"].append(dep.group(1).lower())
    return info


def scan_go_mod(path: Path, warnings: list) -> dict:
    text = read_text(path)
    info = {"kind": "go", "path": path.name, "name": None, "deps": [], "go_version": None}
    module = re.search(r"(?m)^module\s+(\S+)", text)
    if module:
        info["name"] = module.group(1)
    gov = re.search(r"(?m)^go\s+([0-9.]+)", text)
    if gov:
        info["go_version"] = gov.group(1)
    for dep in re.findall(r"(?m)^\s*(?:require\s+)?([a-z0-9.\-]+\.[a-z]{2,}/[^\s]+)\s+v", text):
        info["deps"].append(dep.lower())
    return info


def scan_pom(path: Path, warnings: list) -> dict:
    text = read_text(path)
    info = {"kind": "java", "path": path.name, "name": None, "deps": [], "java_version": None}
    artifact = re.search(r"<artifactId>([^<]+)</artifactId>", text)
    if artifact:
        info["name"] = artifact.group(1).strip()
    jv = re.search(r"<java\.version>([^<]+)</java\.version>", text)
    if jv:
        info["java_version"] = jv.group(1).strip()
    for group in re.findall(r"<groupId>([^<]+)</groupId>", text):
        info["deps"].append(group.strip().lower())
    for artifact in re.findall(r"<artifactId>([^<]+)</artifactId>", text):
        info["deps"].append(artifact.strip().lower())
    return info


def scan_gradle(path: Path, warnings: list) -> dict:
    text = read_text(path)
    info = {"kind": "java", "path": path.name, "name": None, "deps": [], "plugins": []}
    info["plugins"] = [p.lower() for p in re.findall(r"id\s*\(?\s*[\"']([\w.\-]+)[\"']", text)]
    for dep in re.findall(r"(?:implementation|api|compileOnly|testImplementation|kapt)\s*\(?\s*[\"']([^\"']+)[\"']", text):
        info["deps"].append(dep.lower())
    info["deps"].extend(info["plugins"])
    return info


def scan_unity_version(path: Path, warnings: list, project_path: str = ".") -> dict:
    text = read_text(path)
    version = re.search(r"m_EditorVersion:\s*(\S+)", text)
    revision = re.search(r"m_EditorVersionWithRevision:\s*(\S+)", text)
    return {
        "name": "Unity",
        "version": version.group(1) if version else None,
        "revision": revision.group(1) if revision else None,
        "project_path": project_path,
        "evidence": [(Path(project_path) / "ProjectSettings/ProjectVersion.txt").as_posix()],
    }


def nested_unity(root: Path, projects: list[Path], warnings: list) -> dict | None:
    if not projects:
        return None
    if len(projects) > 1:
        add_warning(warnings, "Multiple Unity projects found. Scan each with --target to select its editor and compile command.")
        return {"name": "Unity", "version": None, "project_path": None,
                "evidence": [rel_posix(p / "ProjectSettings/ProjectVersion.txt", root) for p in projects]}
    project = projects[0]
    return scan_unity_version(project / "ProjectSettings/ProjectVersion.txt", warnings, rel_posix(project, root))


def scan_unreal(path: Path, warnings: list) -> dict:
    text = read_text(path)
    version = None
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            version = data.get("EngineAssociation")
    except (json.JSONDecodeError, ValueError):
        add_warning(warnings, f"{path.name} is not valid JSON; Unreal engine version was not read.")
        match = re.search(r'"EngineAssociation"\s*:\s*"([^"]+)"', text)
        version = match.group(1) if match else None
    return {"name": "Unreal Engine", "version": version, "evidence": [path.name]}


def scan_godot(path: Path, warnings: list) -> dict:
    text = read_text(path)
    version = None
    features = re.search(r'config/features=PackedStringArray\(([^)]*)\)', text)
    if features:
        versions = re.findall(r'"([0-9]+\.[0-9]+[^"]*)"', features.group(1))
        if versions:
            version = versions[0]
    if not version:
        cfg = re.search(r'config_version\s*=\s*(\d+)', text)
        version = f"config_version {cfg.group(1)}" if cfg else None
    return {"name": "Godot", "version": version, "evidence": [path.name]}


# --------------------------------------------------------------------------------------
# Directory topology
# --------------------------------------------------------------------------------------


def _role_for(name: str, parent: str = "") -> str:
    lowered = name.lower()
    if parent.lower() == "assets" and lowered in ("scripts", "editor", "shaders"):
        return "source"
    if parent.lower() == "assets":
        return "assets"
    for role, names in ROLE_HINTS:
        if lowered in names:
            return role
    return "other"


def walk_topology(root: Path, max_depth: int, warnings: list) -> dict:
    dirs: dict[str, dict] = {}
    excluded_found: list[str] = []
    truncated = False
    limit = 400

    stack: list[tuple[Path, int]] = [(root, 0)]
    while stack:
        current, depth = stack.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name.lower())
        except OSError as exc:
            add_warning(warnings, f"Could not read directory '{rel_posix(current, root)}': {exc.__class__.__name__}.")
            continue
        for entry in entries:
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
            except OSError:
                continue
            entry_path = Path(entry.path)
            rel = rel_posix(entry_path, root)
            if is_dir:
                if entry.name in EXCLUDED_DIRS:
                    if rel not in excluded_found:
                        excluded_found.append(rel)
                    continue
                if len(dirs) >= limit:
                    truncated = True
                    continue
                dirs[rel] = {
                    "path": rel,
                    "depth": depth + 1,
                    "role": _role_for(entry.name, Path(current).name if depth else ""),
                    "files": 0,
                    "dirs": 0,
                }
                if depth + 1 < max_depth:
                    stack.append((entry_path, depth + 1))
            else:
                parent_rel = "" if depth == 0 else rel.rsplit("/", 1)[0]
                if parent_rel in dirs:
                    dirs[parent_rel]["files"] += 1

    for rel in sorted(dirs, key=lambda p: p.count("/"), reverse=True):
        parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
        if parent in dirs:
            dirs[parent]["dirs"] += 1

    # Sort by path so a child directory is always rendered right below its parent.
    ordered = sorted(dirs.values(), key=lambda d: d["path"].lower())
    return {
        "max_depth": max_depth,
        "directories": ordered,
        "excluded_dirs": sorted(excluded_found),
        "truncated": truncated,
    }


def count_files(root: Path, warnings: list) -> dict:
    ext_counts: Counter = Counter()
    binary_counts: Counter = Counter()
    total = 0
    cap = 200_000
    truncated = False
    for current, dirnames, filenames in os.walk(root, topdown=True, onerror=None, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS)
        for filename in filenames:
            if total >= cap:
                truncated = True
                break
            total += 1
            suffix = os.path.splitext(filename)[1].lower()
            if suffix:
                ext_counts[suffix] += 1
            if suffix in BINARY_ASSET_EXT:
                binary_counts[suffix] += 1
        if truncated:
            break
    if truncated:
        add_warning(warnings, f"File count stopped at {cap:,} files; topology counts are partial.")
    return {
        "total_files": total,
        "by_extension": dict(ext_counts.most_common(25)),
        "binary_assets": dict(binary_counts.most_common(20)),
        "truncated": truncated,
    }


def detect_languages(ext_counts: dict, manifests: list, engine: dict | None) -> list:
    languages: dict[str, int] = {}
    evidence: dict[str, list[str]] = {}
    for ext, count in ext_counts.items():
        lang = EXT_LANG.get(ext)
        if lang:
            languages[lang] = languages.get(lang, 0) + count
            evidence.setdefault(lang, []).append(f"{count}x{ext}")
    for manifest in manifests:
        kind = manifest.get("kind")
        mapped = {
            "python": "Python",
            "node": "TypeScript" if any(d in ("typescript",) for d in manifest.get("deps", [])) else "JavaScript",
            "rust": "Rust",
            "go": "Go",
            "java": "Java",
        }.get(kind)
        if mapped:
            languages.setdefault(mapped, 0)
            evidence.setdefault(mapped, []).insert(0, manifest["path"])
    if engine:
        name = engine.get("name")
        if name == "Unity":
            languages.setdefault("C#", 0)
            evidence["C#"] = engine["evidence"] + evidence.get("C#", [])
        elif name == "Unreal Engine":
            languages.setdefault("C++", 0)
            evidence.setdefault("C++", []).insert(0, "*.uproject")
        elif name == "Godot":
            languages.setdefault("GDScript", 0)
            evidence.setdefault("GDScript", []).insert(0, "project.godot")
    ranked = sorted(languages.items(), key=lambda kv: (-kv[1], kv[0]))
    return [{"name": name, "files": count, "evidence": evidence.get(name, [])[:4]} for name, count in ranked]


def detect_frameworks(deps: list) -> list:
    found: dict[str, str] = {}
    for dep in deps:
        lowered = dep.lower()
        for key, label in FRAMEWORK_HINTS.items():
            if key in lowered and label not in found:
                found[label] = dep
    return [{"name": label, "evidence": dep} for label, dep in sorted(found.items())]


def detect_package_manager(root: Path, manifests: list) -> str | None:
    names = {m["path"] for m in manifests}
    kinds = {m["kind"] for m in manifests}
    if (root / "pnpm-lock.yaml").exists():
        return "pnpm"
    if (root / "yarn.lock").exists():
        return "yarn"
    if (root / "package-lock.json").exists():
        return "npm"
    if (root / "bun.lockb").exists() or (root / "bun.lock").exists():
        return "bun"
    if "uv.lock" in names:
        return "uv"
    if "poetry.lock" in names:
        return "poetry"
    if "Pipfile.lock" in names:
        return "pipenv"
    if "Cargo.lock" in names:
        return "cargo"
    if "go.sum" in names:
        return "go modules"
    if "pom.xml" in names:
        return "maven"
    if "build.gradle" in names or "build.gradle.kts" in names:
        return "gradle"
    if "node" in kinds:
        return "npm"
    if "python" in kinds:
        return "pip"
    return None


def detect_entry_points(root: Path) -> list:
    found = []
    for candidate in ENTRY_CANDIDATES:
        if (root / candidate).exists() and candidate not in found:
            found.append(candidate)
        if len(found) >= 8:
            break
    if not found:
        for pattern in ("src/*/main.py", "src/*/__main__.py", "app/main.py"):
            for path in sorted(root.glob(pattern))[:2]:
                rel = rel_posix(path, root)
                if rel not in found:
                    found.append(rel)
    return found


# --------------------------------------------------------------------------------------
# Documentation / SSoT detection
# --------------------------------------------------------------------------------------


def extract_headings(text: str, limit: int = 20) -> list:
    headings = []
    in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^(#{1,6})[ \t]+(.+?)[ \t#]*$", line)
        if match:
            headings.append({"level": len(match.group(1)), "text": match.group(2).strip()[:160]})
            if len(headings) >= limit:
                break
    return headings


def scan_docs(root: Path, warnings: list, projects: tuple[Path, ...] = ()) -> dict:
    sources: list[dict] = []
    agent_instructions: list[str] = []
    total_headings = 0
    external_links = 0
    content_chars = 0

    def add_source(path: Path, kind: str) -> None:
        nonlocal total_headings, external_links, content_chars
        text = read_text(path, limit=120_000)
        if text is None:
            return
        headings = extract_headings(text)
        total_headings += len(headings)
        external_links += len(re.findall(r"\]\((https?://[^)]+)\)", text))
        content_chars += len(re.sub(r"\s+", "", text))
        sources.append(
            {
                "path": rel_posix(path, root),
                "kind": kind,
                "bytes": len(text),
                "headings": headings,
                "heading_count": len(headings),
            }
        )
        if path.name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
            agent_instructions.append(rel_posix(path, root))

    for name in DOC_ROOT_FILES:
        candidate = root / name
        if candidate.is_file():
            add_source(candidate, "root-doc")
    for project in projects:
        for name in DOC_ROOT_FILES:
            candidate = project / name
            if candidate.is_file() and not candidate.is_symlink():
                add_source(candidate, "project-doc")

    for dirname in DOC_DIR_NAMES:
        directory = root / dirname
        if not directory.is_dir():
            continue
        counted = 0
        for current, dirnames, filenames in os.walk(directory):
            dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS)
            depth = rel_posix(Path(current), directory).count("/")
            if depth >= 2:
                dirnames[:] = []
            for filename in sorted(filenames):
                if not filename.lower().endswith((".md", ".mdx", ".rst", ".txt")):
                    continue
                if counted >= 30:
                    break
                add_source(Path(current) / filename, "doc-dir")
                counted += 1
            if counted >= 30:
                break
        if counted >= 30:
            add_warning(warnings, f"Documentation listing capped at 30 files in '{dirname}'.")

    github = root / ".github"
    if github.is_dir():
        counted = 0
        for current, dirnames, filenames in os.walk(github):
            dirnames[:] = sorted(dirnames)
            depth = rel_posix(Path(current), github).count("/")
            if depth >= 2:
                dirnames[:] = []
            for filename in sorted(filenames):
                if not filename.lower().endswith((".md", ".mdx")):
                    continue
                if counted >= 10:
                    break
                add_source(Path(current) / filename, "github-doc")
                counted += 1

    # Deduplicate (root README could also appear in a docs dir scan — it does not, but be safe)
    seen = set()
    unique = []
    for source in sources:
        if source["path"] in seen:
            continue
        seen.add(source["path"])
        unique.append(source)

    mode = "ZERO_DOC" if not unique else "REPO_DOCS"
    pointer_only = bool(unique) and total_headings <= 2 and external_links >= 2 and content_chars < 1500

    if mode == "ZERO_DOC":
        add_warning(warnings, "No repository documentation found (ZERO_DOC): the spec must state its assumptions explicitly.")
    elif total_headings < 3:
        add_warning(warnings, "Documentation exists but is very thin; treat it as a hint, not a source of truth.")
    if pointer_only:
        add_warning(warnings, "Docs look like pointers to an external source of truth; prefer the External-SSoT branch.")

    recommended = "ZERO_DOC" if mode == "ZERO_DOC" else ("EXTERNAL_SSOT" if pointer_only else "REPO_DOCS")

    return {
        "mode": mode,
        "recommended_branch": recommended,
        "sources": unique,
        "source_count": len(unique),
        "heading_count": total_headings,
        "agent_instructions": agent_instructions,
        "doc_dirs_found": [d for d in DOC_DIR_NAMES if (root / d).is_dir()],
        "external_links": external_links,
        "external_reference_only": pointer_only,
    }


# --------------------------------------------------------------------------------------
# Guardrails
# --------------------------------------------------------------------------------------


def build_guardrails(root: Path, engine: dict | None, file_stats: dict, warnings: list,
                     projects: tuple[Path, ...] = ()) -> dict:
    lock_files = []
    lock_candidates = [rel_posix(p / name, root) for p in (root, *projects) for name in LOCK_FILES]
    if engine and engine.get("name") == "Unity":
        for source in engine["evidence"]:
            lock_candidates.append((Path(source).parent.parent / "Packages/packages-lock.json").as_posix())
    for name in lock_candidates:
        if (root / name).is_file():
            lock_files.append({"path": name, "rule": f"Do not hand-edit {name}; regenerate it with the package manager."})

    rules: list[str] = [
        "Never hand-edit dependency lockfiles. Regenerate them with the project's package manager instead.",
        "Treat binary and generated assets as read-only unless the task explicitly targets them.",
        "Prefer additive changes; do not delete or rewrite files outside the task's stated scope.",
    ]

    protected_patterns: list[str] = []
    binary_assets = file_stats.get("binary_assets", {})
    if binary_assets:
        rules.append(
            "Binary assets detected ("
            + ", ".join(f"{ext} x{count}" for ext, count in list(binary_assets.items())[:6])
            + "): do not patch them; regenerate or replace through their source tool."
        )

    engine_name = (engine or {}).get("name")
    if engine_name == "Unity":
        protected_patterns = [".unity", ".prefab", ".mat", ".asset", ".meta"]
        project_path = engine.get("project_path")
        scripts = (Path(project_path) / "Assets/Scripts").as_posix() if project_path else "the project's scripts folder"
        rules.extend(
            [
                "Unity project: never edit .unity, .prefab, .mat, .asset, or .meta YAML files directly. "
                "Serialized YAML carries fileIDs/guids that corrupt the project when hand-patched.",
                "Implement behaviour through runtime C# scripts injected or attached at runtime "
                f"(e.g. a bootstrap component under {scripts}) instead of editing scene or prefab YAML.",
                "Scenes, prefabs, and materials should only be changed through the Unity Editor or a dedicated Editor script.",
                "Respect .meta files: they must stay paired 1:1 with their assets; never delete or regenerate them by hand.",
            ]
        )
    elif engine_name == "Unreal Engine":
        protected_patterns = [".uasset", ".umap"]
        rules.extend(
            [
                "Unreal project: .uasset and .umap are binary cooked assets; never edit or patch them directly.",
                "Change gameplay through C++ modules or Blueprint assets created in the Unreal Editor.",
            ]
        )
    elif engine_name == "Godot":
        protected_patterns = [".tscn", ".tres", ".import"]
        rules.extend(
            [
                "Godot project: treat .tscn/.tres resources and .import files as tool-owned; prefer script changes.",
                "Do not delete .import files; they are regenerated by the editor and can break resource UIDs.",
            ]
        )

    if (root / ".env").exists() or any(root.glob(".env.*")):
        rules.append("Secrets: never print, commit, or inline values from .env* files; reference variable names only.")

    return {
        "lock_files": lock_files,
        "protected_patterns": protected_patterns,
        "rules": rules,
        "engine": engine_name,
    }


# --------------------------------------------------------------------------------------
# Verification commands
# --------------------------------------------------------------------------------------


def build_verification(root: Path, manifests: list, engine: dict | None, warnings: list) -> dict:
    commands: list[dict] = []
    notes: list[str] = []
    kinds = {m["kind"] for m in manifests}
    by_path = {m["path"]: m for m in manifests}
    scripts = by_path.get("package.json", {}).get("scripts", {}) if "package.json" in by_path else {}

    def add(command: str, kind: str, source: str, note: str = "") -> None:
        if any(c["command"] == command for c in commands):
            return
        commands.append({"command": command, "kind": kind, "source": source, "note": note, "cwd": "."})

    py_test_dirs = [d for d in ("tests", "test") if any((root / d).glob("*.py"))]
    python_detected = "python" in kinds or any(root.glob("*.py")) or bool(py_test_dirs)
    if python_detected:
        for directory in py_test_dirs:
            add(f"python -m unittest discover -s {directory} -v", "test", f"{directory}/ directory",
                "Check the discovered test count as well as the exit code.")
        pyproject_text = read_text(root / "pyproject.toml", limit=20_000) if (root / "pyproject.toml").is_file() else ""
        pytest_hint = "pytest" in " ".join(by_path.get("pyproject.toml", {}).get("deps", []))
        pytest_hint = pytest_hint or "[tool.pytest" in pyproject_text
        if pytest_hint or (root / "pytest.ini").exists() or (root / "conftest.py").exists():
            add("python -m pytest -q", "test", "pytest configuration", "Install dev dependencies first.")
        if (root / "requirements.txt").is_file():
            notes.append("pip install -r requirements.txt")
    if "node" in kinds:
        if "test" in scripts:
            add("npm test", "test", "package.json scripts.test", scripts.get("test", ""))
        if "build" in scripts:
            add("npm run build", "build", "package.json scripts.build", scripts.get("build", ""))
        if (root / "tsconfig.json").is_file():
            add("npx tsc --noEmit", "typecheck", "tsconfig.json", "Type-check without emitting files.")
    if "rust" in kinds:
        add("cargo test", "test", "Cargo.toml")
        add("cargo build", "build", "Cargo.toml")
    if "go" in kinds:
        add("go test ./...", "test", "go.mod")
        add("go vet ./...", "lint", "go.mod")
    if "dotnet" in kinds and not engine:
        project = next(m for m in manifests if m["kind"] == "dotnet")
        if project["unambiguous"]:
            add("dotnet build", "build", project["path"])
    if "java" in kinds:
        if (root / "gradlew").exists() or (root / "gradlew.bat").exists():
            add("./gradlew test", "test", "Gradle wrapper", "On Windows use: gradlew.bat test")
        elif (root / "pom.xml").is_file():
            add("mvn -q test", "test", "pom.xml")
    if engine and engine.get("name") == "Unity" and engine.get("project_path"):
        project = engine["project_path"]
        # Avoid shell expansion in commands copied from untrusted repository names.
        if project == "." or re.fullmatch(r"\w[\w .-]*(?:/\w[\w .-]*)*", project):
            argument = f'"{project}"' if " " in project else project
            add(
                f"Unity -batchmode -nographics -quit -projectPath {argument} -logFile -",
                "compile", engine["evidence"][0],
                "Use the Unity Editor version in the version file. Expect exit code 0 and no 'error CS' lines.",
            )
        else:
            add_warning(warnings, "Unity folder needs shell-specific quoting. Scan the project directly with --target.")
    if engine and engine.get("name") == "Godot":
        add("godot --headless --quit", "compile", "project.godot", "Fails on script parse errors.")
    if engine and engine.get("name") == "Unreal Engine":
        add(
            "UnrealBuildTool -projectfiles -project=<PROJECT>.uproject -game -rocket -progress",
            "build",
            "*.uproject",
            "Generate project files, then build the target with your IDE/UBT.",
        )
    if (root / "Makefile").is_file():
        text = read_text(root / "Makefile", limit=20_000)
        for target in ("test", "check", "lint"):
            if re.search(rf"(?m)^{target}\s*:", text):
                add(f"make {target}", "test" if target != "lint" else "lint", "Makefile")

    return {"commands": commands, "notes": notes}


# --------------------------------------------------------------------------------------
# Git metadata
# --------------------------------------------------------------------------------------


def _git(root: Path, args: list[str], timeout: float = 5.0) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root)] + args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, (proc.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        return 127, ""


def scan_git(root: Path, warnings: list) -> dict:
    code, out = _git(root, ["rev-parse", "--is-inside-work-tree"])
    if code != 0 or out != "true":
        return {"is_repo": False, "branch": None, "head": None, "recent_commits": [], "dirty_files": None}
    _, branch = _git(root, ["rev-parse", "--abbrev-ref", "HEAD"])
    _, head = _git(root, ["rev-parse", "--short", "HEAD"])
    _, toplevel = _git(root, ["rev-parse", "--show-toplevel"])
    # Keep contributor-supplied commit messages out of the agent's context.
    _, log = _git(root, ["log", "-5", "--pretty=%h%x1f%ad", "--date=short"])
    _, status = _git(root, ["status", "--porcelain"])
    commits = []
    for line in log.splitlines():
        parts = line.split("\x1f")
        if len(parts) == 2:
            # Preserve the string field for existing JSON consumers.
            commits.append({"sha": parts[0], "date": parts[1], "subject": ""})
    repo_root = rel_posix(Path(toplevel), root) if toplevel else "."
    return {
        "is_repo": True,
        "branch": branch or None,
        "head": head or None,
        "repo_root": repo_root,
        "recent_commits": commits,
        "dirty_files": len([l for l in status.splitlines() if l.strip()]),
    }


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------


MANIFEST_PARSERS = {
    "pyproject.toml": scan_pyproject,
    "requirements.txt": scan_requirements,
    "package.json": scan_package_json,
    "Cargo.toml": scan_cargo,
    "go.mod": scan_go_mod,
    "pom.xml": scan_pom,
    "build.gradle": scan_gradle,
    "build.gradle.kts": scan_gradle,
}


def read_manifests(target: Path, warnings: list) -> list[dict]:
    manifests = []
    for filename, parser in MANIFEST_PARSERS.items():
        path = target / filename
        if path.is_file() and not path.is_symlink():
            try:
                manifests.append(parser(path, warnings))
            except Exception as exc:  # noqa: BLE001 - a broken manifest must not abort the scan
                add_warning(warnings, f"Failed to parse {filename}: {exc.__class__.__name__}.")

    solutions = sorted(target.glob("*.sln"))
    projects = sorted(target.glob("*.csproj"))
    if solutions or projects:
        selected = (solutions or projects)[0]
        manifests.append({"kind": "dotnet", "path": selected.name, "name": selected.stem, "deps": [],
                          "unambiguous": len(solutions) + len(projects) == 1})
    return manifests


def discover_projects(root: Path, topology: dict, warnings: list) -> tuple[dict, list]:
    """Reuse the bounded directory walk. Keep child commands separate from root commands."""
    children = {}
    unity = []
    base = root.resolve()
    for item in topology["directories"]:
        rel = Path(item["path"])
        if item["depth"] > 2 or any(part.startswith(".") for part in rel.parts):
            continue
        child = root / rel
        try:
            if child.resolve() != base / rel:
                continue
            with os.scandir(child) as entries:
                names = {e.name for e in entries if e.name in MANIFEST_PARSERS
                         or e.name.endswith((".csproj", ".sln")) or e.name in ("ProjectSettings", "Assets")}
            if not names:
                continue
            if len(children) >= 32:
                add_warning(warnings, "Project discovery capped at 32 folders. Use --target to scan a specific project.")
                break
            version = child / "ProjectSettings/ProjectVersion.txt"
            if {"ProjectSettings", "Assets"} <= names and version.is_file() and (child / "Assets").is_dir():
                if version.resolve() == base / rel / "ProjectSettings/ProjectVersion.txt":
                    unity.append(child)
                    children[child] = []
                    continue
            manifests = read_manifests(child, warnings)
            if manifests:
                children[child] = manifests
        except (OSError, RuntimeError) as exc:
            add_warning(warnings, f"Skipped project {rel.as_posix()}: {exc.__class__.__name__}.")
    return children, unity


def build_context(target: Path, max_depth: int = 3) -> dict:
    warnings: list[str] = []
    manifests = read_manifests(target, warnings)
    topology = walk_topology(target, max_depth, warnings)
    children, unity_projects = discover_projects(target, topology, warnings)
    engine = None
    unity_version = target / "ProjectSettings" / "ProjectVersion.txt"
    if unity_version.is_file():
        engine = scan_unity_version(unity_version, warnings)
    else:
        uprojects = sorted(p for p in target.glob("*.uproject") if p.is_file())
        if uprojects:
            engine = scan_unreal(uprojects[0], warnings)
        elif (target / "project.godot").is_file():
            engine = scan_godot(target / "project.godot", warnings)
        else:
            engine = nested_unity(target, unity_projects, warnings)

    all_manifests = list(manifests)
    for child, child_manifests in children.items():
        cwd = rel_posix(child, target)
        all_manifests.extend({**m, "path": f"{cwd}/{m['path']}"} for m in child_manifests)
    deps = [dep for manifest in all_manifests for dep in manifest.get("deps", [])]

    runtime = {}
    for manifest in manifests:
        if manifest.get("requires_python"):
            runtime["python"] = manifest["requires_python"]
        if manifest.get("engines"):
            for key, value in manifest["engines"].items():
                runtime["node" if key == "node" else f"node-{key}"] = value
        if manifest.get("go_version"):
            runtime["go"] = manifest["go_version"]
        if manifest.get("java_version"):
            runtime["java"] = manifest["java_version"]
        if manifest.get("edition"):
            runtime["rust-edition"] = manifest["edition"]
    if engine and engine.get("version"):
        runtime[engine["name"].lower().replace(" ", "-")] = engine["version"]
    py_version = target / ".python-version"
    if py_version.is_file():
        runtime.setdefault("python-pin", read_text(py_version).strip()[:40])
    node_version = target / ".nvmrc"
    if node_version.is_file():
        runtime.setdefault("node-pin", read_text(node_version).strip()[:40])

    file_stats = count_files(target, warnings)
    topology.update(
        {
            "total_files": file_stats["total_files"],
            "by_extension": file_stats["by_extension"],
            "binary_assets": file_stats["binary_assets"],
            "counts_truncated": file_stats["truncated"],
        }
    )

    languages = detect_languages(file_stats["by_extension"], all_manifests, engine)
    primary = None
    for language in languages:
        if language["name"] not in ("Markdown", "HTML", "CSS"):
            primary = language["name"]
            break
    if primary is None and languages:
        primary = languages[0]["name"]

    name = None
    for manifest in manifests:
        if manifest.get("name"):
            name = manifest["name"]
            break
    entry_points = detect_entry_points(target)
    if engine and engine.get("name") == "Unity" and engine.get("project_path"):
        project = target / engine["project_path"]
        scripts = project / "Assets/Scripts"
        if project != target and scripts.is_dir():
            entry_points.append(rel_posix(scripts, target))
        settings_asset = project / "ProjectSettings" / "ProjectSettings.asset"
        if settings_asset.is_file() and project == target:
            product = re.search(r"(?m)^\s*productName:\s*(.+)$", read_text(settings_asset, limit=40_000))
            if product:
                name = product.group(1).strip().strip("'\"")
    name = name or target.name

    docs = scan_docs(target, warnings, tuple(children))
    guardrails = build_guardrails(target, engine, file_stats, warnings, tuple(children))
    verification = build_verification(target, manifests, engine, warnings)
    git_info = scan_git(target, warnings)

    test_dirs = [rel_posix(p / d, target) for p in (target, *children)
                 for d in ("tests", "test", "__tests__", "spec", "e2e") if (p / d).is_dir()]
    for child, child_manifests in children.items():
        if not child_manifests:
            continue
        cwd = rel_posix(child, target)
        entry_points.extend(f"{cwd}/{path}" for path in detect_entry_points(child))
        checks = build_verification(child, child_manifests, None, warnings)
        for command in checks["commands"]:
            verification["commands"].append({**command, "cwd": cwd})
        verification["notes"].extend(f"{cwd}: {note}" for note in checks["notes"])
    if not verification["commands"]:
        add_warning(warnings, "No verification command could be derived from the stack; define one in the spec.")
        verification["notes"].append("Define an executable verification command manually before handing the task to an agent.")

    context = {
        "schema_version": SCHEMA_VERSION,
        "specforge_version": VERSION,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "target": {
            "path": str(target.resolve()),
            "name": target.name,
        },
        "identity": {
            "name": name,
            "primary_language": primary,
            "languages": languages[:8],
            "frameworks": detect_frameworks(deps)[:12],
            "package_manager": detect_package_manager(target, manifests),
            "manifests": [{"path": m["path"], "kind": m["kind"]} for m in all_manifests],
            "runtime": runtime,
            "game_engine": engine,
            "entry_points": entry_points,
            "has_tests": bool(test_dirs),
            "test_dirs": test_dirs,
        },
        "topology": topology,
        "docs": docs,
        "guardrails": guardrails,
        "verification": verification,
        "git": git_info,
        "warnings": warnings,
        "summary": {
            "docs_mode": docs["mode"],
            "recommended_branch": docs["recommended_branch"],
            "template": {
                "ZERO_DOC": "templates/zero_doc_spec.md",
                "REPO_DOCS": "templates/wiki_grounded_spec.md",
                "EXTERNAL_SSOT": "templates/wiki_grounded_spec.md",
            }[docs["recommended_branch"]],
            "engine": (engine or {}).get("name"),
            "verification_command_count": len(verification["commands"]),
            "warning_count": len(warnings),
        },
    }
    return context


# --------------------------------------------------------------------------------------
# Markdown rendering
# --------------------------------------------------------------------------------------


def render_markdown(context: dict) -> str:
    identity = context["identity"]
    topology = context["topology"]
    docs = context["docs"]
    git_info = context["git"]
    lines: list[str] = []
    lines.append(f"# specforge context — {identity['name']}")
    lines.append("")
    summary = context["summary"]
    lines.append(
        f"> target: `{context['target']['path']}` · mode: **{docs['mode']}** · branch: **{summary['recommended_branch']}**"
    )
    engine = identity.get("game_engine")
    if engine:
        lines.append(f"> engine: **{engine['name']} {engine.get('version') or ''}**".rstrip())
    lines.append(f"> primary language: **{identity.get('primary_language') or 'unknown'}** · files: {topology['total_files']:,}")
    lines.append("")

    lines.append("## 1. Project Identity & Stack")
    lines.append("")
    lines.append(f"- Name: `{identity['name']}`")
    lines.append(f"- Primary language: {identity.get('primary_language') or 'unknown'}")
    if identity["languages"]:
        rendered = ", ".join(
            f"{lang['name']} ({lang['files']} files)" if lang["files"] else lang["name"]
            for lang in identity["languages"][:6]
        )
        lines.append(f"- Languages: {rendered}")
    if identity["frameworks"]:
        lines.append("- Frameworks / libraries: " + ", ".join(f"{fw['name']}" for fw in identity["frameworks"][:8]))
    if identity["package_manager"]:
        lines.append(f"- Package manager: {identity['package_manager']}")
    if identity["manifests"]:
        lines.append("- Manifests: " + ", ".join(f"`{m['path']}`" for m in identity["manifests"]))
    for key, value in identity["runtime"].items():
        lines.append(f"- Runtime `{key}`: {value}")
    if engine:
        lines.append(f"- Game engine: {engine['name']} {engine.get('version') or '(version unknown)'}")
    if identity["entry_points"]:
        lines.append("- Entry points: " + ", ".join(f"`{p}`" for p in identity["entry_points"]))
    lines.append(f"- Tests: {'yes — ' + ', '.join(identity['test_dirs']) if identity['has_tests'] else 'none detected'}")
    lines.append("")

    lines.append(f"## 2. Directory Topology (depth {topology['max_depth']})")
    lines.append("")
    lines.append(f"{topology['total_files']:,} files outside excluded directories.")
    if topology["excluded_dirs"]:
        lines.append("Excluded: " + ", ".join(f"`{d}`" for d in topology["excluded_dirs"][:14]))
    lines.append("")
    if topology["directories"]:
        lines.append("```text")
        for directory in topology["directories"][:70]:
            indent = "  " * max(0, directory["depth"] - 1)
            suffix = f"  [{directory['role']}]"
            lines.append(f"{indent}{directory['path'].rsplit('/', 1)[-1]}/  ({directory['files']} files){suffix}")
        if topology["truncated"] or len(topology["directories"]) > 70:
            lines.append("... (truncated)")
        lines.append("```")
        lines.append("")
    if topology.get("by_extension"):
        top_ext = ", ".join(f"`{ext}` ×{count}" for ext, count in list(topology["by_extension"].items())[:10])
        lines.append(f"Extensions: {top_ext}")
        lines.append("")

    lines.append("## 3. Source of Truth / Documentation")
    lines.append("")
    lines.append(f"- Mode: **{docs['mode']}** → recommended branch: **{docs['recommended_branch']}**")
    lines.append(f"- Template: `{summary['template']}`")
    if docs["agent_instructions"]:
        lines.append("- Agent instruction files: " + ", ".join(f"`{p}`" for p in docs["agent_instructions"]))
    if docs["sources"]:
        lines.append(f"- Documents found: {docs['source_count']} (headings: {docs['heading_count']})")
        for source in docs["sources"][:12]:
            heading_preview = "; ".join(f"H{h['level']} {h['text']}" for h in source["headings"][:3])
            lines.append(f"  - `{source['path']}` ({source['heading_count']} headings) {heading_preview}".rstrip())
    else:
        lines.append("- No README / docs / AGENTS.md / CLAUDE.md was found.")
        lines.append("- The spec must reconstruct intent from code and label every assumption.")
    if docs.get("external_reference_only"):
        lines.append("- ⚠️ Docs are link-only pointers to an external source of truth; ask for or cite that source.")
    lines.append("")

    lines.append("## 4. Safety Guardrails")
    lines.append("")
    for rule in context["guardrails"]["rules"]:
        lines.append(f"- {rule}")
    if context["guardrails"]["protected_patterns"]:
        lines.append("- Protected patterns: " + ", ".join(f"`*{p}`" for p in context["guardrails"]["protected_patterns"]))
    if context["guardrails"]["lock_files"]:
        lines.append("- Lockfiles: " + ", ".join(f"`{l['path']}`" for l in context["guardrails"]["lock_files"]))
    lines.append("")

    lines.append("## 5. Verification Commands")
    lines.append("")
    if context["verification"]["commands"]:
        lines.append("| Run from | Kind | Command | Source |")
        lines.append("|---|---|---|---|")
        for command in context["verification"]["commands"]:
            note = f"<br>{command['note']}" if command.get("note") else ""
            lines.append(f"| `{command.get('cwd', '.')}` | {command['kind']} | `{command['command']}` | {command['source']}{note} |")
        if context["verification"]["notes"]:
            lines.append("")
            lines.append("Before running: " + " · ".join(f"`{note}`" for note in context["verification"]["notes"]))
    else:
        lines.append("_None derived — define one explicitly in the spec._")
    lines.append("")

    lines.append("## 6. Git Metadata")
    lines.append("")
    if git_info["is_repo"]:
        lines.append(f"- Branch: `{git_info['branch']}` · HEAD: `{git_info['head']}` · dirty files: {git_info['dirty_files']}")
        for commit in git_info["recent_commits"]:
            lines.append(f"  - `{commit['sha']}` {commit['date']}")
    else:
        lines.append("- Not a git repository (or git is unavailable); no history to ground against.")
    lines.append("")

    if context["warnings"]:
        lines.append("## 7. Warnings")
        lines.append("")
        for warning in context["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")

    lines.append("---")
    lines.append("Next: pick the template above, write the spec, then run `python scripts/verify_spec.py --spec <spec>.md --target <path>`.")
    lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="scan_context.py",
        description="Scan a project and emit the context bundle specforge needs to write a grounded task specification.",
        epilog="Example: python scripts/scan_context.py --target . --format markdown --max-depth 3",
    )
    parser.add_argument("--target", required=True, help="Project directory to scan.")
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="markdown",
        help="Output format (default: markdown).",
    )
    parser.add_argument("--max-depth", type=int, default=3, help="Maximum directory depth to list (default: 3).")
    parser.add_argument("--version", action="version", version=f"specforge scan_context {VERSION}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    configure_streams()
    args = parse_args(argv)
    target = Path(args.target).expanduser()
    if not target.exists():
        print(f"error: target does not exist: {target}", file=sys.stderr)
        return 1
    if not target.is_dir():
        print(f"error: target is not a directory: {target}", file=sys.stderr)
        return 1

    max_depth = args.max_depth
    if max_depth < 0:
        print("warning: --max-depth < 0 is treated as 0", file=sys.stderr)
        max_depth = 0
    if max_depth > 12:
        print("warning: --max-depth capped at 12", file=sys.stderr)
        max_depth = 12

    try:
        context = build_context(target, max_depth=max_depth)
    except Exception as exc:  # noqa: BLE001 - final safety net, never traceback on the user
        print(f"error: scan failed: {exc.__class__.__name__}: {exc}", file=sys.stderr)
        return 1

    if args.format == "json":
        print(json.dumps(context, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(context))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
