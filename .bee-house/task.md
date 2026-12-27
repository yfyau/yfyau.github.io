# Task flow (Bee House, trial v2)

One task, one record, run by Main. `task.py` records times, trees, results, fix rounds and launches; a hook runs the same script. The record exists to collect where errors happen and how they get fixed. Run commands from the repository root. They are written with `python`; where that is not Python 3, as on most macOS and Linux machines, type `python3`.

## Steps

1. **Define done first**, before changing anything. One `--done` per criterion; they are numbered in order.

   ```sh
   python .bee-house/task.py start <short-name> --goal "<goal>" --done "<criterion 1>" --done "<criterion 2>" --by "<writer model and effort>" --use <use> --size <size>
   ```

   Use `planning`, `research`, `coding`, `debugging`, `frontend`, `3d`, `computer-use`, `automation`, `overnight` or `chores`. Size is `large`, `medium` or `small`. These three flags are optional. If the writer changes, run `python .bee-house/task.py author "<model and effort>"` at the handover. Failed checks, findings and the fix rounds they trigger count against the writer at the time of the failure or finding.

2. **Build.** Existing project safety rules and `docs/agent-context/DECISIONS.md` still apply. Whenever you start or drive the app, here or in a later step, including through end-to-end or integration suites and setup scripts, first follow **Stay safe** in the `bee-verify` skill; unit tests are not covered. Otherwise test freely while building; only the commands below are recorded.

   **Log decisions as you make them.** When you choose between approaches, leave something out, judge a finding or stop short, add a row to `.bee-house/records/<record name>.decisions.md`, a Markdown table: time, step, decision, why, evidence, result. Evidence is a pointer (file and line, command, commit), not a story. Log decisions, not actions; a task with none needs no file.
3. **Check every criterion** through the script, on the final version. Run the tests, then run the real thing, where there is one to run, and read its real output as the owner would. Tests passing is not enough. Where `.bee-house/verify.md` lists journeys, run the ones the change affects (skill `bee-verify`).

   ```sh
   python .bee-house/task.py check -c 1,2 -- <command and arguments>
   python .bee-house/task.py check -c 3 --result pass --note "<what you looked at and saw>"
   python .bee-house/task.py check -c 4 --result skip --note "<why it was not run>"
   ```

   If a check command itself writes files, they count as part of the checked version and the script names them. `--result fail` records a problem you saw yourself. Anything you could not run or look at is `skip`, never `pass`. Files a check produces belong under `.local/`.

   One result stands for the whole criterion, because a later `pass` clears an earlier `fail`: it is `fail` if anything checked for it failed, otherwise `skip` if anything was not run, otherwise `pass`. Use `-- <command>` only when the command's exit code alone says that; a runner that skips tests and exits 0 does not.
4. **One read-only review by the other company**, of the final version:

   ```sh
   python .bee-house/task.py review --files <source files the reviewer needs> [--focus "<what to check>"]
   ```

   It sends only the named files, their change since `start`, and the done criteria, with memory off; name every changed file the reviewer should see. Local data and key files are refused, and a deleted file cannot be named. The reviewer is also given the names of the other files the task changed or deleted, so it does not report them as missing; local data and key files are left off that list. If you ran the reviewer yourself (skill `bee-control-room-models`), save its findings under `.local/` as `{"findings": [{"severity": "low|medium|high", "text": "..."}]}` and record them with `review --by "<reviewer: model and effort>" --findings-file <path>`; they count like `review`'s own, without another launch. If Main is Codex and you ran no reviewer yourself, this direction is not covered: `review --skip "<reason>"` and tell the owner.

   **Fix only** a finding that the reviewer rated `high`, or that breaks a done criterion or one of the project's own safety rules. Never lower the reviewer's rating. Reproduce it before fixing: run something that shows it, or point to the source line that proves it. For a broken criterion or safety rule, then record it with `check -c <n> --result fail --note "<finding>"` on the criterion it affects. List every other finding in the record and in the delivery, and let the owner choose. After fixing, check and review again, and apply the same rule to the new findings. If a second review finds another case of the same kind of defect, stop patching cases: remove the whole class by design, or ask the owner whether to accept the risk; only the owner accepts a risk.

   If you tried and could not reproduce a finding, whatever its rating, or a fact you checked shows it is false (for example, a file the review did not carry), keep its rating and do not fix it. Write what you ran or read under 錯誤 in the record, and list it in the delivery as `<rating>, not fixed: <evidence>` for the owner to judge. It ends with this task: no backlog, no follow-up. Disagreement is not evidence. If it could not be checked at all (no environment, data or permission), it is not disproved: list it as `<rating>, not verified: <what is missing>`.
5. **Close and deliver.** Write the errors (`無` if none) and why you stopped into the record, then run `python .bee-house/task.py end`; it refuses while either is blank. If a result is on an older version, `end` refuses and names the files changed since: check that criterion again; for the review, record `review --skip "<what changed and why it needs no new review>"` or review again. Only if neither is possible, `end --anyway "<reason>"`; it stays a missed step. Then report the outcome, each criterion, open findings and the missed steps it printed. Ask the owner to accept. Commit only when asked.

## Safety ceiling

Per task: **6 fix rounds** (a change after a recorded failure or `high` finding, then another check or review) and **16 launches** (sub-agents, T3 `delegate_task` and new threads, one per thread, reviews, headless CLI calls; headless browsers do not count). At the round ceiling, while a failure or finding is still unresolved, the hook refuses file edits and new sub-agents; at the launch ceiling it refuses sub-agents, headless CLI calls and `review`. It does not stop file changes made by shell commands. At a ceiling, stop and report what remains. Only a message from the owner that starts with 「加一輪」 or 「加啟動」 lifts it. Never edit the record's `.jsonl` log or the hook settings yourself.

Records are in `.bee-house/records/` and are committed: include a task's records when you commit its work, and in them write repository-relative paths, no keys, credentials or transcripts. The raw `.jsonl` logs stay in `.local/bee-house/`. When the owner accepts, copy their exact words and the date into 收貨 in the 擁有者 section; never write an acceptance the owner did not give. Look-backs are the weekly `bee-control-room-retro` (skill). A look-back is saved as `.bee-house/retro/<first day>_<end day>.md` (end day exclusive), one file per look-back.
