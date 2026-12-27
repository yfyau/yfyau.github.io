---
name: bee-control-room-retro
description: Run a project development retrospective, weekly by default. Review task records, coding sessions, and user corrections, then save evidence-backed improvement proposals in the project's existing record.
---

# Bee Control Room retrospective

Review one active project. When a project spans several repositories, use its canonical project record and only the sources authorized for that project. Follow its instructions, evidence access, and communication rules.

## Bound the review

- Use the requested date range when given. Otherwise review the seven completed calendar days before today in the project's timezone, from the first day's midnight up to today's midnight, exclusive. Use the user's stated timezone if the project has none, then the local timezone if known. State the dates and timezone used. If a required date or timezone cannot be determined, ask for it.
- Start with the project's task index, worklog, and handoffs where available, and its task records and decision logs in `.bee-house/records/`. Use those records or the user's supplied sources to locate relevant, authorized project sessions or excerpts. Use only the bound project sources. A global memory or transcript store is not a discovery source unless it offers an authorized, project-scoped read for this review. Use event timestamps to place work and feedback in the period. A file timestamp or session title alone cannot establish when an event happened.
- State which task records, sessions, and user feedback were actually available and which were missing or partial. If a session cannot be read through an authorized source, continue with the other sources and state the gap. Use local source references or safe labels. Keep raw transcripts, credentials, private identifiers, and unrelated project data out of the report.

## Find improvements

- Run `python .bee-house/task.py stats` where available. It covers completed records. For the review period, use the records' completion times and metrics to report task counts, zero-fix share and mean fix rounds, failed checks and findings by severity per task, by author family, family/use, family/size, provider lean and lean/family. Count each family once per task if a writer in it had a counted edit, check or review while current. Exclude handovers alone. Check size, provider lean and coverage before comparing. Treat fewer than five tasks or unlike samples as inconclusive. With an older engine, use the available records and state which comparisons are unavailable. Only propose model-table changes for the owner to consider. Never apply them.

- Summarize completed work, unresolved work, and the outcomes supported by the records. Keep any relevant earlier background separate from the reviewed events. For user pushback, say what the user corrected or rejected, what happened next, and what source supports that account. Distinguish mistakes and missed standing requirements from new preferences, changed requirements, and ordinary clarification. Label secondhand accounts and suspected causes. If the record does not say why an agent missed a rule, leave the cause unknown.
- Count independent occurrences. A forwarded message, duplicated task note, retry, or follow-up about the same incident adds corroboration but no new occurrence. Call a pattern recurring only when separate incidents support it. A single consequential incident can still justify a narrowly scoped proposal. Include observed counterexamples if they change the recommendation.
- Review consequential decisions to proceed with a repair, keep investigating, or ask the user. Capture the task type, approved direction and limits, what Main expected the user would prefer and why if recorded, action taken, and observed verification result. Link later user feedback to the original decision and date the feedback separately. Preserve missing facts as unknown. A passing check is evidence about the repair. The user's reaction stays unknown until the record shows confirmation or correction.
- Refine the project-local preference using comparable cases and any explicit guidance from the user. Note where it applies and where prior decisions differ. Avoid inferring a fixed confidence threshold or expanding authority from those observations.
- Recommend the smallest change that would prevent the observed error or reduce repeat work. Add an instruction for a missing decision rule, an example for a misunderstood rule, or a documentation edit for hard-to-find information. For a mistake that happened more than once, propose the strongest fix that fits, in this order: remove the way to make it (one owner, one supported way, delete the old one); a type, lint or test that fails with a message naming the fix, shown to fail on the past case; written instructions only for judgment calls, since nothing fails when they are skipped. Propose a skill when there is a repeatable workflow worth invoking. State the proposed change, evidence, where it belongs, and how to tell if it helped.
- Treat every finding as project-local. If an improvement might transfer, record the general problem and the practice to compare later. Leave cross-project comparison and promotion to a separate Bee House review of actual project reports.

## Make the report comparable

Fit these fields into the project's existing format and language. Keep the facts and the same fields even when the headings differ.

- **Project and period** — project label, ISO start date, ISO exclusive end date, and timezone. Preserve exact times for a user-supplied partial-day range.
- **Coverage and work** — source references, gaps, completed work, and unresolved work with its recorded status.
- **User feedback and patterns** — describe each relevant correction, preference, or clarification, and record the basis, outcome, and user feedback for relevant follow-through decisions. For a pattern, include the independent occurrence count and source references.
- **Improvement proposals** — priority, specific change, evidence, next action and owner, and a check for whether it helped. Capture a possible reusable practice when justified, marked as a candidate. If the evidence supports no improvement, record that outcome. Keep operational follow-ups with the underlying task.

## Save to the existing project record

1. Use the record the project designates for retrospectives, or its canonical worklog or engineering record if project instructions say it holds this kind of review. Follow the established location and format. A user-specified authorized local destination takes precedence. If the destination is missing, ambiguous, read-only, or outside the authorized scope, return the report in chat with the reason. Avoid creating a parallel record or a new folder.
2. Before saving, look for the same project and exact review window (start, exclusive end, and timezone) in the destination. If an entry already exists, return its location without saving a duplicate. For a requested correction, follow the project's correction rules and preserve the earlier record. If the expected destination changed after you read it, stop the write and report the conflict.
3. Save one entry using the record's established append or insertion convention. Preserve earlier content and verify the saved entry. In chat, give the saved location and the main finding. If a save cannot be verified, report what is known and check the record before any retry.

The report proposes improvements for review. Leave implementation, instructions, skills, permissions, other records, and scheduler settings untouched.
