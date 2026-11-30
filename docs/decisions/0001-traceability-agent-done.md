# 0001 — The traceability check holds `agent_done` tasks to the same rule as `done`

- Status: `needs-owner-review`
- Date: 2026-11-30
- Task: T-1.1
- Affects: `tools/check_traceability.py`

## Question

`TEST-PLAN.md` §3 says the check fails when "a task marked `done`" maps to a requirement with no passing
test. It does not say how to treat `agent_done`, the status for a task whose agent part is finished while an
owner step remains.

## Options

1. Treat `agent_done` like `done`: its requirements need passing tests now.
2. Ignore `agent_done` until the owner marks the task `done`.

## Choice

Option 1. It is the more conservative choice: the agent's work is checked as soon as the agent says it is
finished, and an owner step cannot hide missing tests.

## Also decided here

- Build order for "the last mapped task" is the row order of `TASK-STATUS.md`, which lists tasks in the
  order of `FREE-TIER-PLAN.md` §11.
- A requirement with a failing test is always a problem, whatever the task statuses.
