# Project documentation and handoffs

## Keep one place to find project records

Use the repository's existing index, README or equivalent entry point. Link the records that govern the work the project actually has.

| Record | What belongs there |
| --- | --- |
| Roadmap and feature plans | Priorities, planned outcomes, dependencies, milestones and acceptance criteria. |
| Design standard | The governing design decisions and links to relevant assets, examples and visual baselines. |
| Architecture decisions | Technical decisions, their status and the reasoning a future maintainer needs. |
| Current work and history | Active owners and scope, task status, approvals, verification evidence and durable handoffs. |

Use the project's names and conventions. A ticket, status entry or worklog can serve as the task record. If any needed record is missing, add the smallest useful entry in the location allowed by the project. Keep each decision in its governing record and link to it elsewhere. Preserve historical checkpoints and any paths depended on by automations when reorganizing.

## Use the same task reference from dispatch to handoff

**Before starting.** The coordinator checks the current task record, active owners and existing results. Compare the actual outcome, affected files or resources, and acceptance evidence to find overlap. Reuse an accepted result when it covers the scope. Route an overlapping active unit to its owner and assign only the remaining independent work. Record the agreed outcome, single ticket owner, scope, starting revision or input identity, allowed actions, expected checks and applicable stop conditions. For each worker assignment, record the project and task, role, checkout, owned surface, shared resources and authority in that same record. Record the exact session before reusing an existing route. When an authorized launch returns a new temporary handle, bind it to the assignment before routing follow-ups. A single existing worker mapping remains usable when it identifies the assignment. The worker checks the record against the actual checkout or inputs before changing anything. If material facts differ, surface the mismatch to the coordinator through the same task reference.

**Before closing or handing off.** The worker updates that record with the delivered artifact or revision, checks actually run and their results, anything still open or unverified, and the next action and owner if needed. Preserve existing authority, retry and STOP information. The coordinator matches each receipt to its project, assignment, owner and pinned input before reconciling the result with the task's acceptance evidence and current project state. Resolve a stale or ambiguous receipt before using it for acceptance, resumption or retry.

Use the project's status labels with clear meanings. An assignment identifies the owner. Active work has current execution evidence. Ready for review means the worker has returned the artifacts and checks. Acceptance belongs to the designated decision owner after verification. A blocker names the action that cannot proceed and the condition needed to continue.

Keep each update proportionate to the unit. A short entry and evidence links can carry the entire handoff. Record material changes in scope, ownership, assumptions or evidence as they happen. For read-only work, use the permitted reporting path for the same information when the task bars record edits.

## Main, Epic and Sub-task ownership

For multiple substantial independently deliverable workstreams, use **Main -> Epic coordinator -> Sub-task worker**. Main is the user's primary contact. Name subordinate coordinators by their Epic, not another ambiguous "Root". These are coordination roles, not a claim that the app provides a native Jira hierarchy.

- **Main:** tracks user intent, agreed cross-Epic priorities/dependencies, shared resources, accepted milestones, blockers and next actions. Keep a compact map of chats, assigned roles, owners and branches/checkouts. Route product decisions to the user, prioritization to CTO, and architecture/technical acceptance to Claude SA when those roles are assigned. Main does not need every worker transcript.
- **Epic / Task owner:** uses the assigned chat for a coherent outcome; owns execution of the accepted plan, routine technical corrections, sub-task assignments, integration and acceptance checks. Receive worker results and continue authorized work without waiting for a pure acknowledgement from Main. Route architecture, ticket-scope and activation decisions to the assigned SA; escalate meaningful milestones, cross-Epic conflicts and authority gaps.
- **Sub-task worker:** receives a bounded outcome, files/resources, relevant interfaces, acceptance checks, evidence and retry state. Normally runs as a sub-agent under its Epic coordinator, with only the context needed for that assignment. Multiple engineering workers may own disjoint changes, and independent QA/test workers may examine a pinned artifact with separate execution identity and evidence. Return detailed evidence to the Epic owner. Worker completion is not automatically Epic completion.

Do not manufacture Epics for small tasks. Reuse suitable existing chats; create a separate user-owned Epic chat only when the user has requested or authorized that organization. Use sub-agent tools for execution subtasks rather than creating sidebar chats for each check. Record the user's authorized Main/Epic messaging route during setup; role labels or this skill alone do not grant cross-chat or external messaging authority.

### Git and shared-resource boundaries

Give concurrently developed Epics distinct primary development worktrees and branches. Reuse an appropriate isolated checkout; do not create a fresh one per file, check or sub-task. Workers normally share their Epic's checkout with non-overlapping write ownership. Serialize conflicting edits or use temporary isolated sub-task worktrees when concurrent work actually needs them. Keep shared schemas, exports, lockfiles and integration points with one named owner. For a multi-seat or other coupled live test, identify the shared runtime and resource owner, each participant's seat and evidence scope, and the common approved resource, cost and retry limits before dispatch. Additional participants do not renew those limits.

An Epic coordinator integrates explicit commits from another Epic after checking compatibility and relevant acceptance; do not bulk-merge merely to synchronize progress. A worktree isolates working files, not all Git metadata, databases, accounts, ports, processes or deployment targets. Main still arbitrates shared mutable resources and any exclusive operational queue. Preserve frozen releases and unrelated changes.

### Context, visibility and migration

Keep detailed commands, failures, decisions and evidence in the existing Epic canonical record; Main stores the current contract and pointers. Select relevant context for workers rather than automatically forwarding the full Main history. Preserve cumulative retries, consumed action allowances, unresolved ownership and STOP conditions across all layers.

Report actual execution state separately from role: implementing, reviewing, waiting, blocked or complete. A sidebar chat count is not a worker count; an active coordinator waiting on a worker is not another implementation lane. Claim parallel execution only with current evidence of independently active assignments.

Migrate existing work at a coherent checkpoint. Map current owners to the new roles, preserve ongoing Epic work and avoid interrupting it for a rename. Before transferring a writer, confirm its owned work has stopped and record commit/tree, clean or owned changes, tests and gaps, canonical evidence, permissions and next action. The receiving Epic verifies the handoff and its isolated workspace before writing, acknowledges ownership, and then continues within the existing contract. If the app cannot safely reattach the old checkout, preserve it and create the receiving Epic's checkout from the accepted commit; do not reset or move the original. Do not claim worker reparenting or chat/worktree migration succeeded until tools confirm it. Update existing routing/automation context rather than adding duplicate monitors. Organizational migration grants no new product, runtime or deployment authority.
