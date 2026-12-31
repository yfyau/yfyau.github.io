---
name: bee-control-room-models
description: "Pick the model, effort and reviewer by use and size. Use before starting any sub-agent, delegate or reviewer, and before any review of a plan, a result or code."
---

# Who does what

The table is in [models.md](models.md). Main is only a coordinator: it classifies, dispatches and reports, and does not overrule a stronger model.

## Pick a model

1. **Order of authority:** what the owner assigned for this work or this project (including a mapping recorded in the project) comes first, then the table, then its Claude fallback. A mapping recorded for another project never applies.
2. **Size the work.** Large: planning or design across several tasks or milestones, a decision that is costly to reverse, or work whose mistakes would be hard to see. Medium: one ticket or module end to end with tests. Small: a bounded edit, lookup, summary or mechanical check. When the size is hard to tell, take the larger one. A review takes the size of the work it checks.
3. **Pick the row.** When work fits two rows, the narrower one wins (front-end over coding); between two narrow rows, take the one that carries the main risk.
4. **Say the size, model and effort before you start it.** Mark a setting as requested unless the harness confirms it.
5. **No silent substitution.** If the listed model cannot be started (no login, limit reached, or a Codex Main whose agent profiles fix another model), say so and ask. Reviews follow the Review section instead.
6. **Astra is `gpt-6.3-astra`.** Name it explicitly; never start an older Astra.

## Review

### Who reviews

- The reviewer is a different model from the author whenever credit and weekly limits allow. Code written by Claude: Astra. Code written by any other model: a fresh Opus session.
- If Astra is unavailable for a single review, a fresh Opus session may review instead. Say so each time, record the model that ran, and if Claude wrote the work, say it was not a cross-company review.
- **Work that is cheap to read gets three reviewers:** plans, designs, and results the owner will act on (test-case runs, latency and other performance figures, trading strategy return and risk). Use Opus, Astra and Neon, each in its own session. The ordinary delivery report of a task is not one of these, and code gets one review.
- For plans, look for gaps, unconfirmed edge cases, weak error handling and over-engineering.
- A missing reviewer among the three is not filled: run the others and say so. If fewer than two finish, stop and ask.
- **Every reviewer starts with clean context:** give it the work and its done criteria, not the author's conversation. The Claude reviewer stays Opus even when Opus wrote the plan.

Effort: Large work is reviewed at High; Medium and Small at Medium.

### When it goes wrong

- **Check which model ran before accepting a review.** Where the harness reports the executed model, compare it with the requested one. A different model means that review did not happen: say so and run it again on the right one. Where nothing reports it, record the model as requested, unconfirmed.
- A review fails (error, timeout, wrong material, unusable answer): retry once, then treat that reviewer as unavailable and say so.
- A verifiable defect from any one reviewer must be handled and cannot be outvoted.
- Judgment calls go by majority of the reviewers that ran; one that did not raise a point has not voted for it.
- A tie, no majority, or Main thinks a finding is wrong: a fresh Fable session at Medium judges it, given the work, the done criteria, the findings and Main's counter-evidence. If the judge fails twice, or the trade-off is costly or hard to reverse, ask the owner.
- Overnight work hits a limit: stop, write down where it got to, and do not switch model.
- Before starting work, count the model starts it will need, reviews and retries included. If quota or the task's limit will not cover them, say so first.

## In the task flow

`.bee-house/task.md` still applies.

- **Code review:** step 4's rules decide what to fix, and a finding you disproved goes to the owner, not to a judge. This skill picks the reviewer and the effort.
- **A plan or design as the deliverable:** the three reviewers replace step 4's single review.
- `task.py review` runs `codex exec` with this machine's settings. If you cannot confirm it will run the reviewer and effort above (also when Main is Codex and Claude wrote the code), start the review yourself and record it with `review --by "<reviewer: model and effort>" --findings-file <path>`, the findings saved under `.local/` in the shape step 4 gives. Use `review --skip "<reason>"` only for a review that was not run.
- A review you start yourself gets what `task.py review` would send: the named files, their change since `start`, the done criteria and the names of the other changed files. Never keys or local data files.
- Each reviewer and judge is one of the task's 16 launches.

## How to start them

- **Claude:** the harness's own sub-agent, or its delegation to Claude when Main is another company's model, naming the model and effort.
- **Astra, as reviewer:** `codex exec -m gpt-6.3-astra -c model_reasoning_effort=<medium|high> --sandbox read-only --disable memories --skip-git-repo-check`, in a folder holding only the files to review.
- **Astra, as writer:** the harness's delegation to Codex, or the same command with `--sandbox workspace-write` in the worktree.
- **Neon and Hydrogen:** the harness's delegation to Antigravity (for example T3 `delegate_task`) or the Antigravity command line.
- A reviewer from another company is read-only by instruction. Note the tree state before it starts and compare afterwards. If it changed a file, discard its review, do not retry, and tell the owner which files.

## Data

Sending project content to the models named here is the owner's standing approval (2026-12-13), including under the Bee House task block's item 4 (送內容出去), and Google may read project content. Never put keys or credentials in a task. A project's other rules still apply.

## Changing the table

Only the owner changes it: edit it in Bee House, then install the skill again.
