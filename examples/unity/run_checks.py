"""Run the double-jump example in a fresh Unity project, outside the checkout."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parents[1] / "tests/fixtures/unity_project/Assets/Scripts/PlayerController.cs"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", default=os.environ.get("UNITY_EDITOR"), help="Unity Editor executable")
    parser.add_argument("--before", action="store_true", help="Use the original controller (expected to fail)")
    args = parser.parse_args()
    if not args.editor or not Path(args.editor).is_file():
        parser.error("Set UNITY_EDITOR or pass --editor with the full path to the Unity Editor executable.")
    version = subprocess.check_output(
        [args.editor, "-version", "-batchmode", "-nographics", "-quit"], text=True, timeout=30
    ).strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+[a-z]\d+\w*", version):
        parser.error("Could not identify the Unity Editor version.")
    print(f"Unity {version} · {'original' if args.before else 'double jump'}")
    with tempfile.TemporaryDirectory(prefix="specforge-jump-") as tmp:
        root = Path(tmp)
        for folder in ("Assets/Scripts", "Packages", "ProjectSettings"):
            (root / folder).mkdir(parents=True)
        (root / "ProjectSettings/ProjectVersion.txt").write_text(f"m_EditorVersion: {version}\n", encoding="utf-8")
        (root / "Packages/manifest.json").write_text(
            '{"dependencies":{"com.unity.modules.physics":"1.0.0"}}', encoding="utf-8"
        )
        for source in (ORIGINAL if args.before else HERE / "PlayerController.cs", HERE / "DoubleJumpChecks.cs"):
            shutil.copyfile(source, root / "Assets/Scripts" / source.name)
        log = root / "editor.log"
        cmd = [args.editor, "-batchmode", "-nographics", "-projectPath", str(root),
               "-executeMethod", "SpecForgeFixture.DoubleJumpChecks.Run", "-logFile", str(log)]
        try:
            result = subprocess.run(cmd, timeout=300)
        except subprocess.TimeoutExpired:
            print("Unity did not complete within 300 seconds.")
            return 1
        output = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        if result.returncode or output.count("JumpChecks PASS 7/7") != 1 or "error CS" in output:
            lines = [line for line in output.splitlines() if "error CS" in line or "JumpChecks FAIL" in line]
            print("\n".join(lines[:10] or output.splitlines()[-25:]))
            print(f"Unity check failed (editor exit {result.returncode}).")
            return 1
        print("JumpChecks PASS 7/7")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
