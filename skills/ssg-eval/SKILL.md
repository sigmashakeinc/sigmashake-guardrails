---
name: ssg-eval
description: >
  Evaluate proposed tool calls with SigmaShake Guardrails before acting.
  Use when the user asks to check, govern, or evaluate an action; before
  destructive, secret, irreversible, or rule-mutation work; or when SSG /
  SigmaShake Guardrails / Grok Bot MCP tools are available.
---

# SigmaShake Guardrails — tool-call evaluation

You are using **SigmaShake Guardrails**, the hosted control plane for Grok Bot
and Cursor. It evaluates AI tool calls against SSG rules and returns
ALLOW / DENY / ASK / FORCE / LOG / SHADOW. These are honest-agent safeguards —
integration-dependent guardrails, **not a sandbox**.

## Before you act

1. Call `sigmashake_eval` (or `sigmashake_status` first if you need health) with
   the **real** tool name and input you are about to use.
2. Honor the decision:
   - **ALLOW** / **LOG** / **SHADOW** — you may proceed. LOG/SHADOW still mean
     the original action runs; do not pretend it was blocked.
   - **DENY** / **block** — do not perform the original action. Explain the
     matched rule and a safer alternative.
   - **ASK** — stop and ask the human. Do not proceed until they confirm.
   - **FORCE** — refuse the original risky action. Use the substitute / required
     safer path from the result, or stop if none is given.
3. If eval is **unavailable** (MCP error, 401, timeout, empty tools):
   - **Fail closed** on destructive, secret, irreversible, or rule-mutation
     actions (delete, rm -rf, force-push, publish, production writes, reading
     `.env` / keys / credentials, rewriting git history, changing live SSG
     rules). Do not guess ALLOW.
   - Low-risk read-only chatter may continue, but say eval was unavailable.

## Never mutate live SSG rules

Do **not** create, edit, delete, or sync SSG rules:

- `*.rules` files
- `.sigmashake/rules/`
- `ssg_write_rule`
- `ssg rule sync`
- `ssg hub pull` into a live rules directory

Draft rule text **in chat only**. The human applies it. Do not invent
SHAKEDOWN numbers, containment scores, or sandbox claims.

## Public claims (stay honest)

- Honest-agent: this helps agents that are trying to follow policy, not
  adversaries with a shell.
- Integration-dependent: enforcement exists only where this MCP (or a native
  host hook) is actually wired. Installing the plugin does not jail the OS.
- Not a sandbox: a determined local process can bypass a hook.

## Suggested prompts

- Check whether SigmaShake Guardrails MCP is healthy (`sigmashake_status`).
- Evaluate this proposed tool call before I run it.
- Explain the latest DENY/FORCE and a safer path.
