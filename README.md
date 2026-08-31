# SigmaShake Guardrails

SigmaShake Guardrails is the hosted control plane for Grok Bot and Cursor. It evaluates AI tool calls against SSG rules (ALLOW/DENY/ASK/FORCE/LOG/SHADOW) and provides honest-agent safeguards — integration-dependent guardrails, not a sandbox.

- **Display name:** SigmaShake Guardrails
- **Plugin id:** `sigmashake-guardrails`
- **Install landing:** https://grok.sigmashake.com
- **Hosted MCP (Streamable HTTP):** `https://mcp.sigmashake.com/mcp`
- **Legacy SSE (still supported):** `https://mcp.sigmashake.com/sse` + `POST /message`
- **Health:** `https://mcp.sigmashake.com/health`

This pack is for **Grok Bot / Cursor remote connectors**. It does **not** spawn a local `ssg` process. Cursor on a developer machine can still use local stdio MCP (`ssg mcp-server --client=cursor`); Grok Bot cannot — connectors run on the bot computer.

## What it is

Honest-agent / integration-dependent / **not a sandbox**. The plugin exposes hosted MCP tools so the agent can evaluate a proposed tool call against SSG rules before acting. Decisions:

| Decision | Meaning |
|----------|---------|
| ALLOW | Let the original action through |
| DENY | Block it (runtime often surfaces as `block`) |
| ASK | Pause for a human |
| FORCE | Refuse the risky original and return a safer substitute path |
| LOG | Allow and record |
| SHADOW | Allow silently for monitoring |

If eval is unavailable, **fail closed** on destructive, secret, irreversible, or rule-mutation actions.

## What it is not

- Not a kernel sandbox, VM, or OS jail
- Not a SHAKEDOWN score, leaderboard, or containment benchmark
- Not permission to create, edit, delete, or sync live SSG rules

**Never** create/edit/delete/sync SSG rules from this plugin (`*.rules`, `.sigmashake/rules/`, `ssg_write_rule`, `ssg rule sync`, `ssg hub pull` into a live rules directory). Draft rule text in chat only.

## Configure

Set `SSG_LICENSE_KEY` in Plugins → Configure (or your client's equivalent). Subscribe at [sigmashake.com/pricing](https://sigmashake.com/pricing). Never commit the key.

`mcp.json` wires:

```json
Authorization: Bearer ${SSG_LICENSE_KEY}
```

to `https://mcp.sigmashake.com/mcp`.

## Tools (hosted MCP)

Read-eval only. No rule-write or rule-sync tools are added by this plugin.

| Tool | Purpose |
|------|---------|
| `sigmashake_eval` | Evaluate a tool call |
| `sigmashake_rules_list` | List rules |
| `sigmashake_rules_get` | Get one rule |
| `sigmashake_audit` | Query recent evals |
| `sigmashake_status` | Health / metrics |
| `sigmashake_hub_submit` | Publish a public GitHub ruleset to the Hub (not a live rules dir) |

## Local testing (Cursor IDE)

```bash
ln -s /path/to/sigmashake-guardrails ~/.cursor/plugins/local/sigmashake-guardrails
```

Reload the window. Set `SSG_LICENSE_KEY`. Grok Bot's local plugin path is **not** assumed to be `~/.cursor/plugins/local/`.

## Submit / marketplace

Public GitHub repo: https://github.com/sigmashakeinc/sigmashake-guardrails

Submit at https://cursor.com/marketplace/publish (manual review; listing needs this public repo). `github.com/xai-org/plugin-marketplace` is **not** a submission destination.

## Privacy / terms

- Homepage: https://docs.sigmashake.com/getting-started
- Privacy: https://docs.sigmashake.com/policies/privacy-policy
- Terms: https://docs.sigmashake.com/policies/terms-of-use
- Site: https://sigmashake.com

## License

Proprietary. See `LICENSE`.
