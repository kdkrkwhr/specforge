#!/usr/bin/env python3
"""Compatibility entry point for the original repository CLI."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    script = Path(__file__).resolve().parents[1] / "skills/specforge/scripts/eval_spec_quality.py"
    runpy.run_path(str(script), run_name="__main__")
