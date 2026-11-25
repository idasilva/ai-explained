"""Log Doctor: a tiny agent built with the Claude Agent SDK.

The SDK is the harness: it runs the loop, calls the model, and runs our tools.
We only give it instructions and two tools.
"""
import asyncio
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    create_sdk_mcp_server,
    query,
    tool,
)

LOG_DIR = Path(__file__).parent  # Guardrail: the agent can only read logs in this folder


# --- Tool 1: list the log files -------------------------------------------
@tool("list_logs", "List the log files the agent is allowed to read.", {})
async def list_logs(args: dict[str, Any]) -> dict[str, Any]:
    files = sorted(p.name for p in LOG_DIR.glob("*.log"))
    return {"content": [{"type": "text", "text": "\n".join(files) or "No log files."}]}


# --- Tool 2: read only the error lines of one log -------------------------
@tool(
    "read_errors",
    "Read only the ERROR lines of one log file. Use list_logs first to get the file name.",
    {"file_name": str},
)
async def read_errors(args: dict[str, Any]) -> dict[str, Any]:
    path = (LOG_DIR / args["file_name"]).resolve()
    if path.parent != LOG_DIR.resolve() or not path.exists():
        # Helpful error, so the model can fix its own mistake
        return {
            "content": [{"type": "text", "text": f"'{args['file_name']}' not found. Call list_logs first."}],
            "is_error": True,
        }
    errors = [line for line in path.read_text().splitlines() if " ERROR " in line]
    return {"content": [{"type": "text", "text": "\n".join(errors) or "No errors found."}]}


log_server = create_sdk_mcp_server(name="logs", version="1.0.0", tools=[list_logs, read_errors])


async def main() -> None:
    options = ClaudeAgentOptions(
        system_prompt=(
            "You are Log Doctor, a DevOps assistant. Find why the pipeline failed. "
            "Answer in 3 short lines: Cause, Evidence, Fix. Never guess: use the tools."
        ),
        mcp_servers={"logs": log_server},
        tools=[],  # No built-in tools (no Bash, no file edits): only our two tools
        allowed_tools=["mcp__logs__list_logs", "mcp__logs__read_errors"],
        max_turns=6,  # Guardrail: stop the loop after 6 turns
    )

    async for message in query(prompt="Why did the last pipeline fail?", options=options):
        # This is the trace: every step the loop takes
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"[tool call] {block.name} {block.input}")
                elif isinstance(block, TextBlock):
                    print(f"[model] {block.text}")
        elif isinstance(message, ResultMessage):
            print(f"\n[done] turns={message.num_turns} cost=${message.total_cost_usd or 0:.4f}")


if __name__ == "__main__":
    asyncio.run(main())
