#!/usr/bin/env python3
"""Regression tests for the SigmaShake Guardrails plugin validator."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

SCRIPT_DIR = Path(__file__).resolve().parent
SOURCE_PLUGIN_ROOT = SCRIPT_DIR.parent
sys.dont_write_bytecode = True


def _load_validator() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "sigmashake_guardrails_validate_package", SCRIPT_DIR / "validate-package.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load validate-package.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


VALIDATOR = _load_validator()


class ValidatePackageTests(unittest.TestCase):
    def test_source_pack_passes(self) -> None:
        self.assertEqual(VALIDATOR.main(), 0)

    def test_wrong_display_name_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "plugin"
            shutil.copytree(SOURCE_PLUGIN_ROOT, dest, ignore=shutil.ignore_patterns("scripts"))
            (dest / "scripts").mkdir()
            shutil.copy2(SCRIPT_DIR / "validate-package.py", dest / "scripts" / "validate-package.py")
            manifest_path = dest / "plugin.json"
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            data["displayName"] = "SigmaShake Governance"
            manifest_path.write_text(json.dumps(data), encoding="utf-8")
            # Point ROOT at dest by monkeypatching
            original = VALIDATOR.ROOT
            VALIDATOR.ROOT = dest
            try:
                self.assertEqual(VALIDATOR.main(), 1)
            finally:
                VALIDATOR.ROOT = original

    def test_description_requires_three_phrases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "plugin"
            shutil.copytree(SOURCE_PLUGIN_ROOT, dest, ignore=shutil.ignore_patterns("scripts"))
            (dest / "scripts").mkdir()
            shutil.copy2(SCRIPT_DIR / "validate-package.py", dest / "scripts" / "validate-package.py")
            manifest_path = dest / "plugin.json"
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            data["description"] = "SigmaShake Guardrails for Grok Bot."
            manifest_path.write_text(json.dumps(data), encoding="utf-8")
            original = VALIDATOR.ROOT
            VALIDATOR.ROOT = dest
            try:
                self.assertEqual(VALIDATOR.main(), 1)
            finally:
                VALIDATOR.ROOT = original

    def test_stdio_mcp_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "plugin"
            shutil.copytree(SOURCE_PLUGIN_ROOT, dest, ignore=shutil.ignore_patterns("scripts"))
            (dest / "scripts").mkdir()
            shutil.copy2(SCRIPT_DIR / "validate-package.py", dest / "scripts" / "validate-package.py")
            (dest / "mcp.json").write_text(
                json.dumps(
                    {
                        "mcpServers": {
                            "sigmashake-guardrails": {
                                "command": "ssg",
                                "args": ["mcp-server", "--client=cursor"],
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            original = VALIDATOR.ROOT
            VALIDATOR.ROOT = dest
            try:
                self.assertEqual(VALIDATOR.main(), 1)
            finally:
                VALIDATOR.ROOT = original


if __name__ == "__main__":
    unittest.main()
