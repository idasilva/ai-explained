"""Mini "Bot Mode": two agents that talk to each other.

A teaching version of the idea behind Hermes Bot Mode, built with the
Claude Agent SDK. It is NOT Hermes's real code. It shows the core trick:

  - Each bot = a profile: its own instructions (soul) and its own tools.
  - Bots talk through a tool called message_agent. When the curator calls it,
    our code starts the reviewer agent, waits for its answer, and gives that
    answer back to the curator as the tool result.
"""
import asyncio
import json
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    ToolUseBlock,
    create_sdk_mcp_server,
    query,
    tool,
)

MAX_HOPS = 2  # Guardrail: stops bots from messaging each other forever

# Fake data: this draft does NOT balance (1000 != 600 + 350), so the reviewer should catch it
DRAFT = {"total_assets": 1000.0, "total_liabilities": 600.0, "total_equity": 350.0}


# --- Tools that only the curator has --------------------------------------
@tool("get_draft", "Get the curated balance sheet draft as JSON.", {})
async def get_draft(args: dict[str, Any]) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(DRAFT)}]}


# --- Tools that only the reviewer has -------------------------------------
@tool(
    "check_balance",
    "Check that total_assets = total_liabilities + total_equity.",
    {"total_assets": float, "total_liabilities": float, "total_equity": float},
)
async def check_balance(args: dict[str, Any]) -> dict[str, Any]:
    diff = args["total_assets"] - (args["total_liabilities"] + args["total_equity"])
    text = "OK: it balances." if abs(diff) < 0.01 else f"Does NOT balance. Difference: {diff:.2f}"
    return {"content": [{"type": "text", "text": text}]}


# --- Profiles: one entry = one bot (like ~/.hermes/profiles/<name>/) -------
PROFILES = {
    "curator": {
        "soul": (
            "You are Curator. Get the draft with get_draft. Then ask the reviewer to "
            "check it with message_agent (send the totals). Report the reviewer's verdict "
            "in 2 short lines."
        ),
        "tools": [get_draft],
    },
    "reviewer": {
        "soul": (
            "You are Reviewer. Check the totals you receive with check_balance. "
            "Answer in one line: APPROVED or REJECTED, plus the reason."
        ),
        "tools": [check_balance],
    },
}


def make_message_tool(sender: str, hops: int):
    """Build the message_agent tool for one bot. This is the '@reviewer' of Bot Mode."""
    others = [name for name in PROFILES if name != sender]

    @tool(
        "message_agent",
        f"Send a message to another agent and wait for its reply. Agents: {', '.join(others)}.",
        {"to": str, "message": str},
    )
    async def message_agent(args: dict[str, Any]) -> dict[str, Any]:
        to = args["to"]
        if to not in others:
            return {
                "content": [{"type": "text", "text": f"Unknown agent '{to}'. Use one of: {others}"}],
                "is_error": True,
            }
        print(f"{'  ' * hops}[{sender} -> {to}] {args['message']}")
        reply = await run_agent(to, f"Message from {sender}: {args['message']}", hops + 1)
        return {"content": [{"type": "text", "text": reply}]}

    return message_agent


async def run_agent(name: str, prompt: str, hops: int = 0) -> str:
    """Run one bot: its own soul, its own tools, its own agent loop."""
    profile = PROFILES[name]
    tools = list(profile["tools"])
    if hops < MAX_HOPS:
        tools.append(make_message_tool(name, hops))

    server = create_sdk_mcp_server(name=name, version="1.0.0", tools=tools)
    options = ClaudeAgentOptions(
        system_prompt=profile["soul"],
        mcp_servers={name: server},
        tools=[],  # No built-in tools: each bot only gets its own tools
        allowed_tools=[f"mcp__{name}__*"],
        max_turns=6,
    )

    result = ""
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"{'  ' * hops}[{name} tool call] {block.name} {block.input}")
        elif isinstance(message, ResultMessage):
            result = message.result or ""
    print(f"{'  ' * hops}[{name} answer] {result}")
    return result


if __name__ == "__main__":
    asyncio.run(run_agent("curator", "Curate the draft and get it reviewed."))
