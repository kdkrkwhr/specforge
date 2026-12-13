"""Tests for scripts/scan_context.py (standard library only)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "specforge" / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

import scan_context  # noqa: E402


class ScanContextFixtureTests(unittest.TestCase):
    def test_workspace_keeps_each_command_in_its_own_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURES / "zero_doc_py", root / "services/api")
            shutil.copytree(FIXTURES / "repo_docs_node", root / "apps/웹 client")
            shutil.copytree(FIXTURES / "repo_docs_node", root / "apps/admin")
            shutil.copytree(FIXTURES / "repo_docs_node", root / "node_modules/ignored")
            for path, content in (("go/go.mod", "module example.test/svc\ngo 1.22"),
                                  ("tools/tool/Cargo.toml", '[package]\nname = "demo"'),
                                  ("server/pom.xml", "<project/>"),
                                  ("desktop/Desk.csproj", "<Project/>")):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(content, encoding="utf-8")
            ctx = scan_context.build_context(root)
            pairs = {(c.get("cwd", "."), c["command"]) for c in ctx["verification"]["commands"]}
            for expected in [("apps/웹 client", "npm test"), ("apps/admin", "npm test"),
                             ("services/api", "python -m unittest discover -s tests -v"),
                             ("go", "go test ./..."), ("tools/tool", "cargo test"),
                             ("server", "mvn -q test"), ("desktop", "dotnet build")]:
                self.assertIn(expected, pairs)
            self.assertNotIn((".", "npm test"), pairs)
            self.assertNotIn(("node_modules/ignored", "npm test"), pairs)
            self.assertIn("apps/웹 client/AGENTS.md", ctx["docs"]["agent_instructions"])
            self.assertIn("services/api/pyproject.toml", [m["path"] for m in ctx["identity"]["manifests"]])
            self.assertIn("apps/admin/package-lock.json", [m["path"] for m in ctx["guardrails"]["lock_files"]])
            self.assertIn("apps/웹 client", scan_context.render_markdown(ctx))
            self.assertEqual(ctx["summary"]["verification_command_count"], len(pairs))

    def test_python_commands_match_the_discovered_test_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").touch()
            self.assertFalse(scan_context.build_context(root)["verification"]["commands"])
            (root / "test").mkdir()
            (root / "test/test_app.py").touch()
            ctx = scan_context.build_context(root)
            self.assertEqual(ctx["verification"]["commands"][0]["command"], "python -m unittest discover -s test -v")

    @unittest.skipUnless(shutil.which("npm"), "npm is optional")
    def test_python_and_node_checks_run_from_the_scanned_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURES / "zero_doc_py", root / "services/api")
            web = root / "apps/web client"
            web.mkdir(parents=True)
            (web / "package.json").write_text('{"private":true,"scripts":{"test":"node check.js"}}', encoding="utf-8")
            (web / "check.js").write_text(
                "require('node:assert/strict').equal(process.cwd().split(require('node:path').sep).pop(), 'web client');"
                "console.log('client passed');", encoding="utf-8"
            )
            ctx = scan_context.build_context(root)
            # Run only these two known fixture commands, never arbitrary scan output.
            by_command = {row["command"]: row["cwd"] for row in ctx["verification"]["commands"]}
            py = ["-m", "unittest", "discover", "-s", "tests", "-v"]
            for key, argv, marker in (
                ("python " + " ".join(py), [sys.executable, *py], "Ran 3 tests"),
                ("npm test", [shutil.which("npm"), "test"], "client passed"),
            ):
                result = subprocess.run(argv, cwd=root / by_command[key], capture_output=True, timeout=45)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(marker.encode(), result.stdout + result.stderr)

    def test_zero_doc_python_project(self):
        context = scan_context.build_context(FIXTURES / "zero_doc_py")

        self.assertEqual(context["docs"]["mode"], "ZERO_DOC")
        self.assertEqual(context["docs"]["recommended_branch"], "ZERO_DOC")
        self.assertEqual(context["identity"]["primary_language"], "Python")
        self.assertEqual(context["identity"]["name"], "ledger-service")
        frameworks = {fw["name"] for fw in context["identity"]["frameworks"]}
        self.assertIn("FastAPI", frameworks)
        self.assertEqual(context["identity"]["package_manager"], "pip")
        self.assertTrue(context["identity"]["has_tests"])
        commands = " ".join(c["command"] for c in context["verification"]["commands"])
        self.assertIn("unittest", commands)
        self.assertIn("pytest", commands)
        self.assertIsInstance(context["git"]["is_repo"], bool)
        self.assertTrue(any("ZERO_DOC" in w for w in context["warnings"]))

    def test_repo_docs_node_typescript_project(self):
        context = scan_context.build_context(FIXTURES / "repo_docs_node")

        self.assertEqual(context["docs"]["mode"], "REPO_DOCS")
        self.assertEqual(context["docs"]["recommended_branch"], "REPO_DOCS")
        self.assertEqual(context["identity"]["primary_language"], "TypeScript")
        self.assertEqual(context["identity"]["package_manager"], "npm")
        frameworks = {fw["name"] for fw in context["identity"]["frameworks"]}
        self.assertIn("Express", frameworks)
        self.assertIn("TypeScript", frameworks)
        doc_paths = {source["path"] for source in context["docs"]["sources"]}
        self.assertIn("README.md", doc_paths)
        self.assertIn("AGENTS.md", doc_paths)
        self.assertIn("docs/architecture.md", doc_paths)
        self.assertIn("AGENTS.md", context["docs"]["agent_instructions"])
        self.assertGreaterEqual(context["docs"]["heading_count"], 5)
        commands = {c["command"] for c in context["verification"]["commands"]}
        self.assertIn("npm test", commands)
        self.assertIn("npm run build", commands)
        self.assertIn("npx tsc --noEmit", commands)
        self.assertIn("package-lock.json", [lock["path"] for lock in context["guardrails"]["lock_files"]])
        self.assertNotIn(
            "python -m unittest discover -s tests -v",
            commands,
            "a Node project must not inherit Python verification commands",
        )

    def test_unity_project_guardrails(self):
        context = scan_context.build_context(FIXTURES / "unity_project")

        engine = context["identity"]["game_engine"]
        self.assertIsNotNone(engine)
        self.assertEqual(engine["name"], "Unity")
        self.assertEqual(engine["version"], "2022.3.16f1")
        self.assertEqual(context["identity"]["primary_language"], "C#")
        rules = " ".join(context["guardrails"]["rules"]).lower()
        for token in (".unity", ".prefab", ".mat", ".asset", ".meta"):
            self.assertIn(token, rules)
        self.assertIn("runtime c# scripts", rules)
        self.assertIn("injected", rules)
        for pattern in (".unity", ".prefab", ".mat", ".asset", ".meta"):
            self.assertIn(pattern, context["guardrails"]["protected_patterns"])
        commands = " ".join(c["command"] for c in context["verification"]["commands"])
        self.assertIn("Unity -batchmode", commands)

    def test_nested_unity_preserves_host_and_uses_repo_relative_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURES / "zero_doc_py", root, dirs_exist_ok=True)
            project = root / "unity"
            shutil.copytree(FIXTURES / "unity_project", project)
            (project / "Packages/packages-lock.json").write_text("{}", encoding="utf-8")
            (project / "README.md").write_text("# Editor", encoding="utf-8")
            ctx = scan_context.build_context(root, max_depth=1)
            self.assertEqual(ctx["identity"]["name"], "ledger-service")
            engine = ctx["identity"]["game_engine"]
            self.assertIsNotNone(engine)
            self.assertEqual(engine["project_path"], "unity")
            self.assertEqual(engine["version"], "2022.3.16f1")
            self.assertEqual(engine["evidence"], ["unity/ProjectSettings/ProjectVersion.txt"])
            self.assertIn("unity/Assets/Scripts", ctx["identity"]["entry_points"])
            self.assertIn("unity/README.md", [s["path"] for s in ctx["docs"]["sources"]])
            self.assertEqual(ctx["docs"]["recommended_branch"], "REPO_DOCS")
            self.assertIn(".prefab", ctx["guardrails"]["protected_patterns"])
            self.assertIn("unity/Packages/packages-lock.json", [s["path"] for s in ctx["guardrails"]["lock_files"]])
            commands = ctx["verification"]["commands"]
            self.assertTrue(any("unittest" in c["command"] for c in commands))
            compile_cmd = next(c for c in commands if c["kind"] == "compile")
            self.assertIn("-projectPath unity ", compile_cmd["command"])
            self.assertEqual(compile_cmd["source"], engine["evidence"][0])

    def test_unity_discovery_ignores_caches_and_does_not_guess_between_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("Library", "My Game", ".backup"):
                shutil.copytree(FIXTURES / "unity_project", root / name)
            ctx = scan_context.build_context(root)
            self.assertIn('-projectPath "My Game"', ctx["verification"]["commands"][0]["command"])
            shutil.copytree(FIXTURES / "unity_project", root / "Second")
            ctx = scan_context.build_context(root)
            self.assertTrue(any("Multiple Unity" in w for w in ctx["warnings"]))
            self.assertFalse(any("-projectPath" in c["command"] for c in ctx["verification"]["commands"]))
            shutil.copytree(FIXTURES / "unity_project", root, dirs_exist_ok=True)
            ctx = scan_context.build_context(root)
            self.assertEqual(ctx["identity"]["name"], "SkyRunner")
            self.assertIn("-projectPath . ", ctx["verification"]["commands"][0]["command"])

    def test_unsafe_unity_directory_is_not_interpolated_into_a_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURES / "unity_project", root / "game$example")
            ctx = scan_context.build_context(root)
            self.assertFalse(any("-projectPath" in c["command"] for c in ctx["verification"]["commands"]))
            self.assertIn(".meta", ctx["guardrails"]["protected_patterns"])

    def test_topology_excludes_noise_directories(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "proj"
            (root / "src").mkdir(parents=True)
            (root / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8")
            for noise in ("node_modules", ".git", "Library", "Temp", "Obj", "__pycache__", ".venv", "build"):
                (root / noise).mkdir()
                (root / noise / "junk.py").write_text("x = 1\n", encoding="utf-8")

            context = scan_context.build_context(root)

            listed = {directory["path"] for directory in context["topology"]["directories"]}
            self.assertIn("src", listed)
            for noise in ("node_modules", ".git", "Library", "Temp", "Obj", "__pycache__", ".venv", "build"):
                self.assertNotIn(noise, listed)
                self.assertIn(noise, context["topology"]["excluded_dirs"])
            self.assertEqual(context["topology"]["total_files"], 1)

    def test_max_depth_limits_listing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            deep = root / "a" / "b" / "c"
            deep.mkdir(parents=True)
            (deep / "deep.py").write_text("x = 1\n", encoding="utf-8")

            shallow = scan_context.build_context(root, max_depth=1)
            shallow_paths = {d["path"] for d in shallow["topology"]["directories"]}
            self.assertEqual(shallow_paths, {"a"})

            deeper = scan_context.build_context(root, max_depth=3)
            deeper_paths = {d["path"] for d in deeper["topology"]["directories"]}
            self.assertEqual(deeper_paths, {"a", "a/b", "a/b/c"})

    def test_corrupted_manifests_do_not_crash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "package.json").write_text('{"name": "broken", ', encoding="utf-8")
            (root / "pyproject.toml").write_text("[project\nname = ", encoding="utf-8")
            (root / "README.md").write_bytes(b"\xff\xfe\x00# broken \xff")
            (root / "main.py").write_text("print('ok')\n", encoding="utf-8")

            context = scan_context.build_context(root)

            warnings = " ".join(context["warnings"])
            self.assertIn("package.json", warnings)
            self.assertIn("pyproject.toml", warnings)
            self.assertIsInstance(context["identity"]["languages"], list)
            self.assertEqual(context["docs"]["mode"], "REPO_DOCS")

    def test_invalid_utf8_files_are_read_with_replacement(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "docs").mkdir()
            (root / "docs" / "notes.md").write_bytes(b"# Title\n\xff\xfe broken bytes\n## Section\n")
            (root / "app.py").write_text("x = 1\n", encoding="utf-8")

            context = scan_context.build_context(root)

            self.assertEqual(context["docs"]["mode"], "REPO_DOCS")
            headings = context["docs"]["sources"][0]["headings"]
            self.assertGreaterEqual(len(headings), 2)

    def test_non_git_and_git_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "plain"
            root.mkdir()
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            context = scan_context.build_context(root)
            self.assertFalse(context["git"]["is_repo"])
            self.assertIsNone(context["git"]["branch"])

        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            root.mkdir()
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "test@example.com",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "test@example.com",
            }

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(root), *args],
                    capture_output=True,
                    text=True,
                    env=env,
                    check=False,
                )

            if git("init", "-b", "main").returncode != 0:
                self.skipTest("git init failed in this environment")
            git("add", ".")
            if git("commit", "-m", "feat: initial fixture").returncode != 0:
                self.skipTest("git commit failed in this environment")

            context = scan_context.build_context(root)
            self.assertTrue(context["git"]["is_repo"])
            self.assertEqual(context["git"]["branch"], "main")
            self.assertEqual(len(context["git"]["recent_commits"]), 1)
            commit = context["git"]["recent_commits"][0]
            self.assertEqual(commit["sha"], context["git"]["head"])
            self.assertRegex(commit["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertEqual(commit["subject"], "")
            self.assertNotIn("initial fixture", json.dumps(context))
            self.assertNotIn("initial fixture", scan_context.render_markdown(context))


class ScanContextCliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "scan_context.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            check=False,
        )

    def test_help_exits_zero(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--target", result.stdout)
        self.assertIn("--max-depth", result.stdout)

    def test_json_output_is_valid(self):
        result = self.run_cli("--target", str(FIXTURES / "repo_docs_node"), "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(payload["docs"]["mode"], "REPO_DOCS")

    def test_markdown_output_has_sections(self):
        result = self.run_cli("--target", str(FIXTURES / "zero_doc_py"), "--format", "markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        for heading in (
            "## 1. Project Identity & Stack",
            "## 2. Directory Topology",
            "## 3. Source of Truth / Documentation",
            "## 4. Safety Guardrails",
            "## 5. Verification Commands",
            "## 6. Git Metadata",
        ):
            self.assertIn(heading, result.stdout)

    def test_missing_target_exits_one(self):
        result = self.run_cli("--target", str(FIXTURES / "does-not-exist"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not exist", result.stderr)

    def test_target_that_is_a_file_exits_one(self):
        result = self.run_cli("--target", str(FIXTURES / "zero_doc_py" / "pyproject.toml"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a directory", result.stderr)

    def test_negative_max_depth_is_clamped(self):
        result = self.run_cli("--target", str(FIXTURES / "zero_doc_py"), "--max-depth", "-1", "--format", "json")
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["topology"]["max_depth"], 0)


if __name__ == "__main__":
    unittest.main()
