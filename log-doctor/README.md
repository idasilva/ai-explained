# Log Doctor: a tiny agent with the Claude Agent SDK

## Setup
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install claude-agent-sdk
export ANTHROPIC_API_KEY="your-key"
python log_doctor.py
```

## What to try next
1. Break `build.log` in a new way and see if the agent finds it.
2. Add a third tool, like `read_lines_around(file_name, line)`.
3. Remove `tools=[]` and watch how the agent uses Bash instead. Then put it back.
4. Change `max_turns` to 1 and see the loop stop early.
