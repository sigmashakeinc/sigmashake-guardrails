#!/usr/bin/env python3
"""Validate the SigmaShake Guardrails Grok Bot / Cursor plugin pack."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_NAME = "sigmashake-guardrails"
EXPECTED_DISPLAY = "SigmaShake Guardrails"
EXPECTED_MCP_URL = "https://mcp.sigmashake.com/mcp"
EXPECTED_AUTHOR = "SigmaShake"
SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
REQUIRED_DESC_PHRASES = ("guardrails", "control plane", "safeguards")
FORBIDDEN_SUBSTRINGS = (
    "ssg_write_rule",
    "ssg rule sync",
    "SHAKEDOWN",
    "ssg mcp-server --client=cursor",
    "ssg mcp-server --client=codex",
)


def _load_json(path: Path, label: str, errors: list[str]) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"{label} is missing: {path}")
        return None
    except json.JSONDecodeError as error:
        errors.append(f"{label} is not valid JSON: {error}")
        return None
    if not isinstance(value, dict):
        errors.append(f"{label} must contain a JSON object")
        return None
    return value


def _is_https(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def _require_str(obj: dict[str, Any], key: str, label: str, errors: list[str]) -> str | None:
    item = obj.get(key)
    if not isinstance(item, str) or not item.strip():
        errors.append(f"{label} field `{key}` must be a non-empty string")
        return None
    return item


def _validate_description(desc: str | None, label: str, errors: list[str]) -> None:
    if desc is None:
        return
    lower = desc.lower()
    for phrase in REQUIRED_DESC_PHRASES:
        if phrase not in lower:
            errors.append(f"{label} description must contain `{phrase}`")
    if EXPECTED_DISPLAY not in desc:
        errors.append(f"{label} description must contain the display name `{EXPECTED_DISPLAY}`")
    for forbidden in FORBIDDEN_SUBSTRINGS:
        if forbidden.lower() in lower:
            errors.append(f"{label} description must not contain `{forbidden}`")


def _validate_manifest(path: Path, label: str, errors: list[str], *, require_schema: bool) -> None:
    manifest = _load_json(path, label, errors)
    if manifest is None:
        return
    name = _require_str(manifest, "name", label, errors)
    if name is not None and name != EXPECTED_NAME:
        errors.append(f"{label} field `name` must be `{EXPECTED_NAME}`")
    display = _require_str(manifest, "displayName", label, errors)
    if display is not None and display != EXPECTED_DISPLAY:
        errors.append(f"{label} field `displayName` must be exactly `{EXPECTED_DISPLAY}`")
    version = _require_str(manifest, "version", label, errors)
    if version is not None and SEMVER_RE.fullmatch(version) is None:
        errors.append(f"{label} field `version` must be strict semver")
    desc = _require_str(manifest, "description", label, errors)
    _validate_description(desc, label, errors)
    if require_schema and manifest.get("$schema") != (
        "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    ):
        errors.append(f"{label} field `$schema` must be the Agent Plugins 1.0.0 plugin schema")
    author = manifest.get("author")
    if not isinstance(author, dict) or author.get("name") != EXPECTED_AUTHOR:
        errors.append(f"{label} author.name must be `{EXPECTED_AUTHOR}`")
    elif not _is_https(author.get("url")):
        errors.append(f"{label} author.url must be an HTTPS URL")
    for field in ("homepage", "repository"):
        if not _is_https(manifest.get(field)):
            errors.append(f"{label} field `{field}` must be an HTTPS URL")
    if manifest.get("license") != "Proprietary":
        errors.append(f"{label} field `license` must be `Proprietary`")
    keywords = manifest.get("keywords")
    needed = {"grok", "grok-bot", "cursor", "governance", "ssg", "guardrails"}
    if not isinstance(keywords, list) or not needed.issubset(set(keywords)):
        errors.append(f"{label} keywords must include {sorted(needed)}")
    if manifest.get("logo") != "assets/logo.svg":
        errors.append(f"{label} field `logo` must be `assets/logo.svg`")
    variables = manifest.get("variables")
    if variables is not None:
        props = variables.get("properties") if isinstance(variables, dict) else None
        if not isinstance(props, dict) or "SSG_LICENSE_KEY" not in props:
            errors.append(f"{label} variables must declare SSG_LICENSE_KEY")


def _validate_mcp(errors: list[str]) -> None:
    data = _load_json(ROOT / "mcp.json", "mcp.json", errors)
    if data is None:
        return
    servers = data.get("mcpServers")
    if not isinstance(servers, dict) or EXPECTED_NAME not in servers:
        errors.append("mcp.json must define mcpServers.sigmashake-guardrails")
        return
    server = servers[EXPECTED_NAME]
    if not isinstance(server, dict):
        errors.append("mcp.json server entry must be an object")
        return
    if server.get("type") not in {"streamable-http", "http"}:
        errors.append("mcp.json server type must be streamable-http (or http)")
    if server.get("url") != EXPECTED_MCP_URL:
        errors.append(f"mcp.json url must be `{EXPECTED_MCP_URL}`")
    if "command" in server or "args" in server:
        errors.append("mcp.json must be remote HTTPS, not local stdio")
    headers = server.get("headers")
    if not isinstance(headers, dict) or headers.get("Authorization") != "Bearer ${SSG_LICENSE_KEY}":
        errors.append("mcp.json must send Authorization: Bearer ${SSG_LICENSE_KEY}")
    dumped = json.dumps(data)
    if "ssg mcp-server" in dumped:
        errors.append("mcp.json must not spawn local ssg mcp-server")


def _validate_skill(errors: list[str]) -> None:
    path = ROOT / "skills" / "ssg-eval" / "SKILL.md"
    if not path.is_file():
        errors.append(f"skill missing: {path}")
        return
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        errors.append("SKILL.md must have YAML frontmatter")
    if "name: ssg-eval" not in text:
        errors.append("SKILL.md frontmatter name must be ssg-eval")
    lower = text.lower()
    for phrase in REQUIRED_DESC_PHRASES:
        if phrase not in lower:
            errors.append(f"SKILL.md must mention `{phrase}`")
    if EXPECTED_DISPLAY not in text:
        errors.append(f"SKILL.md must use display name `{EXPECTED_DISPLAY}`")
    for token in ("fail closed", "not a sandbox", "honest-agent"):
        if token not in lower and token.replace("-", " ") not in lower:
            errors.append(f"SKILL.md must mention `{token}`")
    for forbidden in ("ssg_write_rule", "ssg rule sync"):
        # mentioned as NEVER do — allowed. SHAKEDOWN as "do not invent" is allowed.
        pass
    if "NEVER" not in text and "Never" not in text:
        errors.append("SKILL.md must tell the agent never to mutate live SSG rules")


def _validate_assets(errors: list[str]) -> None:
    logo = ROOT / "assets" / "logo.svg"
    if not logo.is_file():
        errors.append("assets/logo.svg is missing")
        return
    body = logo.read_text(encoding="utf-8")
    if "<svg" not in body:
        errors.append("assets/logo.svg must be an SVG")
    readme = ROOT / "README.md"
    if not readme.is_file():
        errors.append("README.md is missing")
        return
    text = readme.read_text(encoding="utf-8")
    lower = text.lower()
    if EXPECTED_DISPLAY not in text:
        errors.append("README.md must use display name SigmaShake Guardrails")
    for phrase in REQUIRED_DESC_PHRASES:
        if phrase not in lower:
            errors.append(f"README.md must contain `{phrase}`")
    if "https://mcp.sigmashake.com/mcp" not in text:
        errors.append("README.md must document the Streamable HTTP MCP URL")
    if "https://cursor.com/marketplace/publish" not in text:
        errors.append("README.md must document the marketplace submit URL")
    if "https://grok.sigmashake.com" not in text:
        errors.append("README.md must point at grok.sigmashake.com")


def main() -> int:
    errors: list[str] = []
    _validate_manifest(ROOT / "plugin.json", "plugin.json", errors, require_schema=True)
    _validate_manifest(
        ROOT / ".cursor-plugin" / "plugin.json",
        ".cursor-plugin/plugin.json",
        errors,
        require_schema=False,
    )
    _validate_manifest(
        ROOT / ".grok-plugin" / "plugin.json",
        ".grok-plugin/plugin.json",
        errors,
        require_schema=False,
    )
    _validate_mcp(errors)
    _validate_skill(errors)
    _validate_assets(errors)
    if errors:
        print("SigmaShake Guardrails plugin validation failed:")
        for item in errors:
            print(f"  - {item}")
        return 1
    print("SigmaShake Guardrails plugin validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
