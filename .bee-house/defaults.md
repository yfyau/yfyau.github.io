# Bee House shared defaults (managed copy)

This file is a managed copy installed with the marked block in this project's `AGENTS.md`. Do not edit it. This project's own instructions take precedence over everything below, and nothing below grants permission or changes a setting.

Source revision: f20db79782c6dee1a3089a2fea70c4f8cc3e7d2b

Source documents, copied below without changes:
- `docs/communication.md`, Git blob 1d86abaf2a4c44c0954ae0a8f615f383fedcf53a
- `docs/handoff-contract.md`, Git blob f98224c1678789d4fff68c260bbf9eaa8e54563f

How to read the copies below.
- The `docs/` names are Bee House source paths. They are not files in this project. Where the text names `docs/handoff-contract.md`, use the "Portable handoff contract" copy in this file.
- "This checkout" means this project. Statements about the Bee House `AGENTS.md` or its `CLAUDE.md` import describe the Bee House source. In this project the marked block in `AGENTS.md` points here.

---

# Communication defaults

These defaults cover how sessions in this checkout talk to the user and to each other. `AGENTS.md` carries one short bullet. Harnesses that read `AGENTS.md` load it at startup, directly or through the `CLAUDE.md` import. This file holds the detail. It does not define authority, grants or evidence. `docs/handoff-contract.md` owns those.

## Modes

Each message uses one mode. Do not produce two versions by default.

| Trigger | Mode |
| --- | --- |
| (a) Ordinary conversation with the user | Casual, spoken-style written Cantonese in Traditional characters. One or two short sentences usually answer a quick question. Add length only when asked or when it materially matters. No headings, labels or bullet lists. Any path, commit, limit or outcome it mentions stays exact. |
| (b) A decision, milestone, blocker or evidence summary for the user | Plain, concise formal Traditional Chinese. Lead with the outcome and any decision needed. Length scales with the content. A small milestone can be two sentences. Check the fidelity rules below before sending. |
| (c) An actual agent handoff or receipt | Concise structured English. Follow the handoff checklist below and the fields of `docs/handoff-contract.md`. |
| (d) A mixed request, an explicit language or an artifact language | Follow the overrides below. |

### Overrides

- An explicit request wins for that message or artifact. Examples are "reply in English" and "write this doc in Traditional Chinese".
- An existing localized artifact keeps its language.
- A project's own rules take precedence.
- The user writing in English does not change the defaults by itself. Only an explicit request does.

### Mixed requests

- A message may ask a question and also request a handoff. It gets a natural answer in mode (a) or (b).
- It gets a separate mode (c) handoff only if the original task already authorizes that handoff.
- Nothing is duplicated automatically. No grant changes.
- A shared record keeps its existing language. The user gets a pointer, not a duplicate.

### Mode (b) formal summary shape

A formal update with a real user decision can end with this shape. Finish your own safe work first. A recommendation is not an approval, and a STOP never becomes a request to the user. Chat and handoffs do not use it.

```text
待<決定者>決定：<決定內容>
建議：<一個選項>，因為<已知事實>。
```

### Mode (c) handoff slots

In a handoff, use these labelled parts inside the existing Acceptance and Evidence fields. Write them in English.

```text
Acceptance
  Criterion: <as supplied>
  Method: <supplied method, verbatim> | not given
Evidence
  Execution status: dry reasoning (fictional walkthrough) | real dispatch | capability qualified
```

## Style inspiration

The style borrows ideas from simplified technical Chinese. It is inspiration only and not a standard this checkout follows. These principles are in our own words.

- One action or idea per sentence.
- State the subject, the referent and the condition. Name the ticket or file, not 「嗰個」.
- Use the same term for the same thing every time.
- Use direct verbs.
- Use Hong Kong vocabulary where it differs, for example 軟件. Do not force it.
- Mixed English terms are fine when they are the exact terms.

Labels such as observed, status, not run, proposed, decision and STOP are optional. Use them only in modes (b) and (c), and only when they help.

### Source note

- JIC School, *Simplified Technical Chinese* STC-0.1 zh-Hant. It is an independent, unofficial draft that uses Taiwanese terminology and is licensed CC BY 4.0. See the [spec](https://github.com/JICio/simplified-technical-chinese/blob/main/spec/STC-zh-Hant.md) and the [repository](https://github.com/JICio/simplified-technical-chinese). Its proposed character limits are estimates.
- mzopedia, a separate STC reference, is at its [repository](https://github.com/mzopedia/simplified-technical-chinese). Its checker cannot tell whether facts are correct, references are clear or authority is valid.

This file claims no equivalence to STC or to ASD-STE100. It sets no character limits and requires no checker. It makes no claim about model accuracy. English for handoffs is a practical default, and no paired local benchmark exists. No STC wording is copied here. If source wording is ever adapted, credit JIC School and give the title, version STC-0.1, the link and CC BY 4.0, and note the changes.

## Fidelity rules for all modes

- Copy these exactly. They are commands, paths, identifiers, evidence references, numeric bounds, pins, state tokens (`stale`, `HOLD`, `UNKNOWN`, `unavailable`) and quoted source wording.
- A state token stays as the English token in Chinese text too, even when the source did not mark it as code. Write `unavailable`, not a translation.
- Keep an observed status separate from a validation result. `unavailable` is a status. "Not run" is a result. Neither becomes "unknown".
- Keep observations, results and inferences apart. Do not add a cause the source does not state.
- A STOP stays a condition. Do not report it as met or not met unless that was observed.
- Keep displayed state and authority evidence as written. Grants and evidence follow `docs/handoff-contract.md`. Translation never creates or widens them.
- Do not silently resolve ellipses, "may" or ambiguous permissions. Quote them and flag them. Ask only if they are material and unresolved.
- A quote such as 「可以試吓」 points to project-local evidence and grants nothing by itself.
- Link to local sources. Do not copy raw logs or whole chats.

## Handoff checklist

`docs/handoff-contract.md` defines the fields. This checklist adds no field and no gate.

- ID, destination, delivery owner, project binding, scope and pinned input as supplied. Mark a missing identity check as not given.
- An action effect for every action, classified by what the action actually does. A completed read-only check is `observe`. A proposed commit or edit without a grant is a proposed `bounded write` that stays pending.
- Authority in its three parts. Decision rights, user grant and enforcement stay separate.
- Acceptance copied as given. Use the supplied method or tag. If none is supplied, write that the method is not given instead of choosing one.
- Evidence split into observed, not run and inferred. Attribute a supplied observation to its source and do not present it as a check you ran. Label a fictional walkthrough `dry reasoning`.
- STOP copied as a condition, with any retry limit as given.
- Reporting as given.

## Closing with the next action

A task update or deliverable with remaining work ends with the next action and its owner, in the same mode.

- Do your own safe, authorized in-scope work now, including a useful step you can finish in the response. Then report the result. Do not hand a routine step back to the user.
- If the next step belongs to another agent, route it when authorized or name its owner. Do not do it in that agent's place.
- If a material decision or approval belongs to the user, state it. Recommend one option with its reason. Offer alternatives only when they are meaningful. Pending authority stays pending.
- A finished routine part and a recommended user decision can appear in the same update.
- If the work is complete and the user has nothing to do, end with the result.
- Casual chat needs no closing line. Never invent work.
- Naming a next step grants no authority, adds no handoff field and starts no external action.

## Example

This fictional example gives the same facts in every mode. It is an illustration and grants nothing.

- The read-only check of T-7 is done. An existing read-only grant covers it.
- `git diff --name-only` lists only `docs/notes.md`, and the scan is clean.
- OpenCode status `unavailable` was observed. The OpenCode test was not run.
- One local commit is proposed. It is a bounded write and awaits its own approval. No write happens until that approval exists.
- STOP if a second path appears.

**(a) Chat**

> T-7 睇完（read-only）：`git diff --name-only` 淨係得 `docs/notes.md`，掃描乾淨。OpenCode 係 `unavailable`，冇跑 test。我想做一個 local commit，你批咗我先寫；見到第二個 path 就停。

**(b) Formal summary**

> T-7 的唯讀檢查已完成。待你決定：是否批准一次本地 commit，批准前不會寫入。
> - 已觀察：`git diff --name-only` 只列出 `docs/notes.md`，掃描沒有發現問題。
> - 狀態：OpenCode 為 `unavailable`。結果：測試未執行。
> - 停止條件：出現第二個路徑時停止。

**(c) Handoff**

> - **ID / destination** T-7, Alpha task trail.
> - **Delivery owner** Dev-A.
> - **Pinned input** `abc1234`.
> - **Action effect** `observe` is done. The proposed `bounded write` (one local commit) is pending.
> - **Authority** Decision rights. The user decides the write. User grant. The read-only grant at `<local ref>` covers the observation. The proposed commit has no grant yet and awaits the user's decision. Enforcement `convention only`. No write until granted.
> - **Evidence** Observed `git diff --name-only` lists only `docs/notes.md`. Scan clean. OpenCode status `unavailable`. OpenCode test not run.
> - **STOP** A second path appears.

All three modes keep the same permitted action, the same pending permission, the same STOP and the same absence of any write.

---

# Portable handoff contract

Vendor-neutral. Each project binds the fields below to its own roles and tools. Handoffs carry observed evidence only; inferred or simulated results are labelled as such.

| Field | Content |
| --- | --- |
| ID / destination | Where results go: the project's canonical task trail |
| Delivery owner | Exactly one per ticket. Integrates results and owns repairs. Requester and reviewer appear as role bindings or context |
| Assignments | Optional. Needed only when a ticket has several workers. One entry per worker: role ref (fictional or local); outcome; owned write surface, or `read-only` / `review`; shared resources, each with one named owner; route (project plus assignment, resolved through the project's local mapping; status `confirmed`, `stale` or `ambiguous`); action effect (`observe`, `bounded write` or `operational-external`, judged by what the action does); handle status (`unbound`, or `bound after authorized launch`; the value stays local). A single-worker handoff reuses its existing mapping and adds only the action effect. It needs no assignment record, route registry or repeated approval |
| Project binding | Path relative to this checkout, plus an observed identity check |
| Scope | In and out, including excluded paths and systems |
| Pinned input | Commit, worktree or Git blob hashes |
| Authority | Three labelled parts. **Decision rights:** who decides what across read-only / worktree write / elevated / operational. **User grant:** scope, target, effect, limits and an evidence reference, held in the owning project's record. **Enforcement:** `observed` (name the mechanism examined), `documented, not verified` or `convention only`. A recorded grant is evidence of consent, never of enforcement |
| Acceptance | Each criterion tagged automated, browser, physical or human |
| Evidence | Observed, kept separate from inferred or simulated. Execution status: `dry reasoning`, `real dispatch` or `capability qualified`. A text check or a live dispatch proves only what it examined |
| STOP / retry | What halts work, the bounded retry policy, what must be protected. Inherited from the project: a handoff may tighten it, never loosen it. Adding workers does not add retry, cost or authority |
| Reporting | Set per handoff. Default: milestones and blockers |

## Authority and assignment rules

These rules bind sessions working in this checkout directly. A child project adopts them explicitly, as its own separate change. A project's applicable gates and the existing instruction hierarchy take precedence. The rules add no gate and refer to the project's own operating rules without naming a path.

- **R1.** A task states its scope. Before any material action it states that action's effect. Routine steps need no per-command paperwork.
- **R2.** Reading and observing inside an already-authorized scope are covered by that scope and need no repeated human gate. This grants no elevation, credential access, bypass or new execution channel. Anything that changes data, permissions, configuration, service state or external state is not observation.
- **R3.** A bounded write, or an operational or external change, must match a recorded user grant in its verified intent, target, effect and limits. Routine steps inside that match need no re-approval. Anything outside it needs the matching user authority.
- **R4.** Tool access, a role label, a shared document, a technical approval and a callback each confer no authority by themselves. Decision rights, the user grant and enforcement are recorded separately, and none implies another.
- **R5.** Each ticket has one delivery owner. Concurrent assignments need either separate write surfaces, or an independently scoped read, review or QA role on a pinned artifact with its own execution identity and evidence. Each shared resource has one named owner. Never start a competing writer. Replace an owner only after confirming the previous writer has stopped.
- **R6.** Route by exact project and assignment, never by role or model alone. Bind a returned handle only after an authorized launch. Do not reuse sessions across projects unless the user has explicitly grouped those repositories under one scope. A generic rule never creates a new user-owned chat.
- **R7.** Applicable project gates, STOP conditions, retry limits and HOLD/UNKNOWN states persist across handoffs. Numeric budgets belong to each project. When a unit is unsafe or held, refuse that unit only. Independent work that avoids the held state may resume.
- **R8.** Report execution status honestly. Only observed harness evidence for the mechanism examined counts as `capability qualified`.

**Illustration (fictional; grants no authority):** Project Alpha, ticket T-1. Delivery owner: Dev-A. Dev-A writes `src/feature/` on route `confirmed`, effect `bounded write` under grant `<local ref>`, enforcement `convention only`. QA-1 is `read-only` against pin `<commit>`, route `confirmed`, effect `observe`, covered by T-1's scope. The shared test database is owned by Dev-A.

## Acceptance cases

Synthetic cases, walked through on paper. They show how the rules read and prove no runtime behaviour.

- **A1, authority change.** A grant narrows mid-handoff. Re-check each pending action's effect against the narrower grant. Writes that no longer match STOP.
- **A2, stale route.** Hold only the affected dispatch and reconcile from the project's local record. Ask for the routing only if it stays unresolved. Other assignments continue.
- **A3, ambiguous route.** Two workers share a role. Do not pick one by role. Resolve as in A2.
- **A4, duplicate writer.** A second writer is proposed for a surface that already has one. Rejected.
- **A5, overlapping writers.** Two write surfaces intersect. Re-scope them, or serialize the work under the delivery owner.
- **A6, pinned QA.** QA runs on a pinned artifact with its own identity and evidence. A pass does not accept the work on the owner's behalf.
- **A7, read-only task.** It proceeds inside its scope without a gate. A step with side effects is reclassified.
- **A8, negative.** A read-only method described in this contract does not authorize live project access, and it proves no harness or OS enforcement.

## Stays local, never in the tracked core

Transcripts, session and turn IDs, secrets, environment variables, callbacks, hooks, tool permissions and settings, MCP configuration, model choice, production and trading controls, and vendor role assignments. Also actual grants and their evidence, role-to-session and model mappings, handles, local controls and identity-specific limits. Each item stays in its existing owning store. Secrets, credentials and environment values stay in the project's or host's secure store. Tool, harness and MCP settings stay in their local configuration. Transcripts and raw logs stay where they already live. Project task records hold only grant details, mappings and evidence references.

In use for sessions in this checkout. Child projects adopt it explicitly as a separate change.
