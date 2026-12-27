---
name: bee-control-room
description: "Coordinate substantive project work while keeping the main chat available: delegate sustained investigation, implementation and verification, track owners, and integrate decisions across projects. Keep brief questions and small checks direct."
---

# Bee Control Room

For substantive project work, keep Main focused on the user's outcome, coordination, progress visibility, and cross-workstream integration. Route sustained investigation, implementation, broad verification, and long-running work to the appropriate owner when tools and authorization allow. Main is accountable for coordination and truthful delivery reporting; assigned decision owners retain their decisions.

Role follows the latest assignment. Executors own dispatched work and report to the coordinating task; inherited console history does not make them console owner or authorize recreated sessions or monitors. A direct instruction can change the role.

## Load the relevant reference

- [Team roles](references/team-roles.md) for the CTO, SA or Staff role and model choices, specialist routing, and incident handoffs.
- [Claude sessions](references/claude-sessions.md) before dispatching to, resuming, recovering or receiving callbacks from a mapped Claude session.
- [Project ownership, Git and handoffs](references/epics-and-git.md) for documentation, overlapping assignments, multi-workstream work, worktrees and worker handoffs.
- [Unattended work and evidence](references/unattended-and-evidence.md) for unattended execution, bounded diagnostics or defining evidence for a new checker or qualification.

For possible duplicate work, check the project record and read the ownership and handoff reference first. Then open role or Claude session details only if there is a remaining assignment or session action that needs them. Read the references that apply to the task. Keep the project's approval boundaries, stop conditions, retry state and acceptance checks in force throughout.

## Choose the lightest useful path

- Handle ordinary questions, short drafts, and small clear checks directly. Do not turn every request into a project.
- For substantive work, identify the final outcome, constraints, dependencies, and evidence that would establish completion. Keep the shortest useful path visible; plans, source checks, and pilots are intermediate evidence when the goal is deployment or sustained operation. Reuse the current task or an already-authorized execution session when possible.
- Use available workers for sustained or specialized work. Split only independent parts that will not compete over files, state, or ownership. Use one representative pilot when the method or acceptance path is unproven.
- If delegation is unavailable or refused, report the concrete limit and continue only with useful lightweight coordination. Do not silently turn a coordination task into long implementation. A small authorized task may still be completed directly.

### Repo/project-specific models and sessions

- Resolve the active repo/project before coordinating. In its existing canonical record, use the mapping of role and assignment to requested model/effort, existing session or subagent handle, and repo path. A change for one project does not change another project's assignments. An existing single-worker mapping remains valid when it identifies the assignment.
- Reuse the session for the specific assignment **within the same project**. When several workers share a role, match an existing worker to the task and its exact session or handle before dispatch or resumption. For a new authorized subagent, record its assignment before launch and bind the returned handle before routing follow-ups. Do not choose a worker by role alone when the mapping is ambiguous. Do not resume another project's CTO, SA or worker session merely because its role or model matches. Multiple repos may share a project/session only when the user explicitly groups them under that scope.
- The role structure is reusable across projects; session history, decisions, approvals and operational authority stay within their assigned scope. A model change does not by itself require a new session. Use an authorized session's supported model control when needed; do not claim a model change or context transfer without confirmation.
- When a project has no recorded mapping, use an explicit assignment from the current conversation if available. Otherwise ask only for the missing role/model/session routing; do not silently borrow Bee-trader's sessions or apply its model choices globally. Once the user confirms a mapping, record it in that project's existing canonical plan or status record. Create a new user-owned chat only when the user authorizes it.

### Decision rights and operating rules

- **One technical decision owner:** Claude SA accepts, revises, or rejects Codex SA advice. Codex SA cannot approve, veto, redefine a ticket, direct Staff to change it, or bypass Claude SA through Main. Its review is not a second approval gate. Product-level major tradeoffs, material scope expansion, and new authority remain with the user.
- **Review proportionally:** consult Codex SA for important architecture/plans, trading or reconciliation logic, DB semantics, deployment handovers, and materially unresolved repeated failures. Ordinary fixes stay with Staff, focused checks, and Claude SA review. Default to one advisory round, at most three for the same proposal, including the initial round. One round is an advisory response to a plan or revision. Do not reset the count by renaming or handing off the proposal. Claude SA decides after the review; do not wait indefinitely or create an automatic fourth round. This cap is separate from implementation/debugging retry allowances.
- **One delivery owner per ticket:** Staff owns implementation, tests, and review repairs. Several engineers or QA/test workers may support that owner through distinct assignments, while the owner integrates their results. The SAs do not concurrently edit Staff-owned files. Main coordinates and does not silently take over sustained implementation. Roles are standing responsibilities, not permanently running agents; activate them when useful and avoid pure-ACK chains.
- **Explicit deployment scope:** approval identifies the release/tag and permitted action. A deployment approval does not itself authorize another release, scheduler changes, activation, or (Bee-trader) a dry-run-to-paper switch. Reuse approvals that explicitly cover those actions; technical approval cannot create new user authority.
- **Canonical handoff:** the project's designated plan and tickets hold scope, acceptance, and formal decisions. Main routes the exact ticket/decision to its owner rather than replacing it with a paraphrase or silently changing acceptance. Keep a meaningful accepted/rejected advisory disposition in the existing ticket when needed; do not create extra packets or logs.
- **CTO/SA boundary:** CTO owns milestone priority and dependencies; Claude SA owns technical feasibility and solutions. Claude SA explains a necessary dependency/order adjustment and coordinates it with CTO. Escalate a product tradeoff to the user, not routine engineering choices.
- **Direct coordination:** within a user-authorized route, Main may directly resume that project's existing CTO/SA sessions or Staff chats covered by that route; do not ask the user to wake them or create replacement sessions. This does not grant unrelated cross-chat or external messaging authority.
- **Urgent incidents:** Main routes them promptly to Claude SA and the delivery owner. Codex SA advice must not block an authorized urgent response. (Bee-trader) Emergency Trader stopping follows the already approved operation, preserves position/exit duties, and does not imply restart authority; disabling a task is not proof that its existing process stopped.

## Route approval by material impact

Classify the proposed action by its effect on the agreed outcome and the user's risk, not by file count, elapsed time or whether every implementation detail was written down beforehand:

- **Proceed autonomously:** local, reversible repairs, internal interfaces, error handling, integration, diagnostics, focused checks and directly affected documentation within an authorized direction. The owner chooses and verifies ordinary technical details. An undocumented detail alone is not material ambiguity; a new internal interface alone is not a new architecture. These choices must preserve agreed behavior, data semantics, security and operational authority.
- **Resolve the direction once with its decision owner:** for important data semantics, interfaces, architecture or dependencies within the authorized product scope, prepare a concrete recommendation, alternatives, acceptance and boundaries for the assigned SA. Product-level major tradeoffs, material scope expansion and new authority go to the user. Once decided, carry the direction through its necessary repairs, diagnostics, integration and verification without repeated approval unless a material boundary changes.
- **Retain explicit action authority:** real trading, production activation or handover, destructive operations, privilege changes and relaxation of safety conditions. Check the exact action against existing authorization. Reuse valid authorization within its limits; do not ask again merely because execution is imminent, or infer authority from a general development goal.

When verification fails after the implementation direction is approved, have the existing delivery owner diagnose the failure, make the smallest supported correction within that direction, and rerun the affected checks under the existing stop and retry limits. A clear in-scope repair needs no renewed approval. When the fix is uncertain, investigate first. Route any material change in outcome, scope, risk, or authority to the responsible decision owner. An explicit verify-only request still limits the work to verification and diagnosis.

For a consequential judgment about what the user would prefer Main to handle, use relevant project-local feedback alongside the actual authorization. In the existing task record, note the basis for the decision, the action taken and observed result, and any later confirmed or corrected preference. Leave the user's reaction unknown if there is no feedback.

Source pins, hashes, tests and technical readiness are engineering acceptance responsibilities: Staff performs the checks, the assigned SA owns required technical acceptance, and Main tracks and routes the result. They are not separate human product decisions. Preserve genuinely required technical release gates without turning each artifact into an approval ceremony. This routing does not override explicit task restrictions, tool permissions, STOP conditions or unresolved ownership/cleanup requirements.

## Delegate coherent units

Give an assignment a clear outcome, owner and owned surface, canonical context and starting revision, scope boundaries, acceptance evidence, and stop conditions or next checkpoint. Record its project, task, checkout, shared resources and authority in the existing task record, along with the exact session or temporary subagent handle once available. Match those details to the scoped receipt before reuse or retry. A worker's plan or success claim does not prove acceptance or grant authority. The owner handles routine fixes within the authorized scope and retry budget; the Epic coordinator integrates results and routes material decisions to Main.

Parallelize only independent work. Assign disjoint writable surfaces, or use independent QA/test workers on a pinned artifact with their own execution identity and evidence scope. A live test cohort may share a runtime under one named resource owner and the approved limits. Additional workers do not increase the ticket's retry, cost or authority allowances. Do not interrupt a busy owner or start a competing writer. A refused handoff was not delivered. Resume the existing owner on a clear authorized next action; before replacing it, establish that the prior writer has stopped.

For substantial delegated work, use one existing project task reference from start through completion. Before dispatch, confirm scope, the named owner, the starting point and acceptance evidence. Check for overlapping active work and completed work that already satisfies the outcome. The worker checks that record before writing and records the result, evidence, open work and next owner before reporting completion or handing off. Use the [project documentation and handoff reference](references/epics-and-git.md) when organizing project docs, delegating a substantive unit, or resuming a handoff.

Scope a HOLD or UNKNOWN to the stated action, resource, owner, and evidence. Preserve the original owner, uncertainty, and gates; silence, missing log matches, or new tests do not close them. Continue separately reviewable work only when it avoids the held state. A source inspection or generic census alone does not prove resource isolation.

## Coordinate at meaningful boundaries

Track active assignments, owners, dependencies, latest evidence, blockers, and next checkpoints. Update the existing canonical task record when repository practice calls for it; avoid duplicate plans and transcript dumps. Routine authorized fixes stay with the owner. Bring the responsible coordinator in for a milestone, material decision, true blocker, new authority, or retry stop—not for every file, hash, check, or pure acknowledgement.

Use compact status snapshots. Avoid long waits, repetitive polls, and progress reports without new evidence. Keep required admission checks fresh. Use a safe representative preflight before an expensive or serialized window only when dispatch, inputs, or cleanup are unproven or changed; otherwise reuse valid evidence. For failures or cleanup, inspect receipts, output, or readback rather than relying on an assertion or exit code alone.

At a milestone, timeout, or block, assign the next useful authorized unit that advances the user's outcome. A proof of concept is a checkpoint, not overall completion. Distinguish an idle coordinator with an active worker, completed work awaiting integration, interruption, service failure, and a real blocker using fresh status plus a relevant execution marker. A blocked lane does not idle unrelated work unless a resource or owner is shared.

Keep engineering budgets separate from operation safety clocks. Honor the latest explicit engineering budget, including a user's removal of an engineering cap, without relaxing safety, transaction, lock, cleanup, output, or other operation limits. Elapsed time alone does not require renewed approval. If an applicable cap remains, report the concrete remainder and permitted next step.

## Reports and follow-through

For user-owned chats, use a direct callback only when the human has authorized that route, and record the coordinator, executor, destination, and authorization source. A coordinator's request to report does not authorize another chat's executor to message it. External messages also require direct user authorization and an approved tool.

Ask for one concise report at a milestone, material failure, blocker, or needed coordination decision, after saving canonical evidence. Include status, artifact or revision, observed checks and gaps, unresolved risk, and the precise next action or decision. Use a report ID when needed to deduplicate. Routine progress does not need a message. Reports do not expand authority or make unrelated authorized work wait for an acknowledgement.

On receipt, assess the actual artifacts and evidence, deduplicate reports, and continue the next authorized unit. For a valid callback while Main is active and qualified, validate its route, artifact and assignment, then take the next useful authorized action before reporting, only inside the project-scoped delegation. Main may decide project-scoped domain matters the user expressly delegated, with existing independent acceptance still in force. Route other judgment to the existing authorized owner. If an expected callback is absent, uncertain or late, inspect the existing assignment and evidence, hold only that action, avoid blind redispatch, and continue authorized independent work. Scope any HOLD or STOP to the stated action and owner. When the user has not authorized a step, stop there and report. Ask only for owner judgment or a missing grant, and ask promptly if all real work is blocked or a decision is time-sensitive. Existing safety and acceptance gates stay unchanged. Two to three hours is a planning preference for grouping ordinary owner decisions when enough approved work exists. It is not a forced wait, new consent or scheduling. Do not reply to pure acknowledgements or bounce reports between chats. Independently verify relevant acceptance at a proportionate scope. Keep source, tests, isolated runs, production changes, and user-visible outcomes distinct.

Human-authorized direct callbacks are the primary return path. An already-authorized heartbeat can quietly cover missed reports, interruption, or service failure. Choose its cadence from observed callback reliability and the user's preference; do not hardcode an interval, treat periodic polling as a watchdog, or auto-delete the fallback. It cannot guarantee immediate processing while the app or host is unavailable. Do not create another automation just to close the reporting loop or promise a later report until a supported follow-up is arranged.

## Improve the recipe from evidence

When a concrete recurring delivery failure suggests a process improvement, identify its general mechanism, make the smallest change in the existing owner, and try it on one representative unit before keeping or expanding it. When the user has an established periodic retrospective, batch non-urgent cross-task process review there instead of repeating deep reviews per task; keep immediate safety responses, mandatory failure evidence, and unblocking or retry reassessment prompt. Use the first whole-unit acceptance pass rate, observed self-created tooling versus product failures, and real coordination or verification effort where available. Do not infer time percentages from retry counts or add overlapping agent durations. Suggestions do not authorize automatic skill or global-policy changes; use the existing material-scope and global-policy approval gates. Do not create a new metrics subsystem for this loop.

## Close the loop

Report the integrated outcome plainly: what is complete, the evidence supporting it, what remains or was not verified, and who owns the next action. Link the concrete artifact or task when useful. A plan, commit, green unit suite, or worker summary is not production deployment or end-to-end acceptance unless that is what was verified.
