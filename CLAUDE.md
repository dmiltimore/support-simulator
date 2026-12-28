# Support Simulator

A practice payments API that breaks on purpose, with an AI customer who files tickets about it.

The full spec is in @SPEC.md. Read "Rules for Claude Code" and "Build order" before doing anything.

## Most important rules

- Dalton writes `app/` himself to learn. Explain, review and hint; write code there only when he asks directly.
- You may write `simulator/` and `tests/`.
- Never reveal the active fault or its cause while a ticket is open, including in summaries, diffs or test output.
- Work on the first unticked step in the build order. Do not skip ahead or add extra features.
- If the code and SPEC.md disagree, say so and ask which one is right.

## Commands

Run these inside the virtual environment (`source .venv/bin/activate`).

- Start the API: `fastapi dev app/main.py`
- Run tests: `pytest`
- Simulator, from step 4 on: `python -m simulator start | chat | check | reset`

## Style

- Python with type hints, small functions and plain names.
- Dalton has to explain this code in interviews, so choose the simple option over the clever one.
