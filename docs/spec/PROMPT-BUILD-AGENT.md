# PROMPT-BUILD-AGENT — What to Paste Into a Coding Agent

These prompts work with any coding agent. Paste the first one once per new repository or session. Use the second for each task. The spec folder is expected at `docs/spec/` in the repository (the first task copies it there).

## 1. Kickoff prompt

```text
You are building the system specified in docs/spec/. Read docs/spec/AGENTS.md first and
follow it exactly; its section 3 rules override anything else you are told.

Then read, in order: SPEC.md, FREE-TIER-PLAN.md, TECH-DESIGN.md, DATA-MODEL.md, API.md, ALGORITHMS.md,
UI-SPEC.md, DESIGN-SYSTEM.md, FUNCTIONAL-REQUIREMENTS.md, TEST-PLAN.md, TASKS.md.

Do not write code yet. Reply with:
1. A one-paragraph statement of what the system is and the three things it must never do.
2. The next task in the build sequence (FREE-TIER-PLAN.md section 11) whose dependencies are
   done according to TASK-STATUS.md.
3. Anything in the spec set that is contradictory or missing for that task.
4. Anything you would need from the owner before or during that task.
```

## 2. Per-task prompt

```text
Do task T-<id> from docs/spec/TASKS.md, following docs/spec/AGENTS.md section 7.

Before coding, re-read the sections on the task's "Reads" line.
Write the tests first: one per mapped requirement, each marked with its FR id, plus the
golden vectors and golden sessions the task names. Show that they fail for the right reason.
Then implement in the files on the task's "Build" line only.
Run the task's "Verify" command and then `make check`.
Do not touch any other task. Do not change the spec; if something is unclear or wrong,
write a decision record as AGENTS.md section 6 says, choose the conservative option, and continue.
Finish with the report format in AGENTS.md section 11.
```

## 3. Review prompt (run in a separate session from the one that built it)

```text
Review the change for task T-<id> against docs/spec/. You did not write it.
Check, in this order, and report findings with file and line:
1. Any breach of AGENTS.md section 3.
2. Each mapped requirement: is its acceptance line actually tested, and would the test fail
   if the behaviour were wrong?
3. ALGORITHMS.md: do formulas, ordering, rounding, and reason codes match exactly?
4. Lookahead: can any code path read data later than the decision time?
5. Module boundaries in TECH-DESIGN.md section 4.
6. Values that should come from configuration but are literals.
7. For UI work: tokens only, every element present in UI-SPEC.md, nothing extra.
Do not fix anything. List findings from most to least serious.
```

## 4. Milestone-close prompt

```text
Milestone M<n> is claimed complete. Verify it from a clean checkout:
run `make setup`, `make check`, `make e2e` where the milestone includes UI, and each task's
"Verify" command for every task in the milestone. Run `make trace` and `make guard`.
Report every task whose done-criteria in TASKS.md are not fully met, every requirement
without a passing test, and every open decision record awaiting the owner.
Do not mark anything done yourself.
```

## 5. Choosing a model per task

Tasks in `TASKS.md` carry a `Depth` mark. Use the strongest reasoning model available for `Depth: high` tasks, which involve statistics, concurrency, state machines, or safety. A faster model is adequate for `Depth: normal` tasks once the tests are written. Use a separate session, and ideally a different model, for the review prompt.
