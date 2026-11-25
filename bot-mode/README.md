# Mini Bot Mode: two agents that talk to each other

A teaching version of the idea behind Hermes Bot Mode, built with the Claude Agent SDK.
It is not Hermes's real code.

## Run it
```bash
pip install claude-agent-sdk
python bot_mode.py
```
Sign in to Claude Code first (uses your plan limits), or set `ANTHROPIC_API_KEY`.

## What happens
1. `curator` calls `get_draft`.
2. `curator` calls `message_agent(to="reviewer", ...)`. This is the "@reviewer" of Bot Mode.
3. Our code starts the `reviewer` agent, which calls `check_balance`.
4. The reviewer's answer goes back to the curator as the tool result.
5. The curator reports: REJECTED, the draft is off by 50.

## Map to Hermes
| This code | Hermes |
|---|---|
| `PROFILES` entry | a profile folder (`SOUL.md`, skills, config) |
| `message_agent` tool | `@mention` / the `message_agent` tool |
| `MAX_HOPS` | a guardrail against endless bot loops |
| printed lines | session transcripts |

Hermes adds what this skips: saved memory and sessions, async replies as notifications, group rooms, and schedules.
