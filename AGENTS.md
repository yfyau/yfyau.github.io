<!-- bee-house-defaults:begin v2 source=f20db79782c6dee1a3089a2fea70c4f8cc3e7d2b body-sha256=032f197519a4c706a45105284775e7b85ef98d06036331d7e0ab51961e5c19a2 ref-sha256=795c69c90b296f3c51a407cf79ecda8fb3a3aaf4fb3a9ad98d9d3efeb7e794c6 attr-sha256=bb152ab1afd651d7df75777e549f90f05b10bb4547e48f14f71606c86c31e8af -->
## Bee House shared defaults

This project's original rules take precedence over these defaults. These defaults grant no permission and do not change settings.

- Chat with the user in brief written Cantonese using Traditional Chinese characters. Write formal summaries in concise Traditional Chinese. Write agent handoffs in structured English. Honor explicit language requests and the existing artifact language.
- Preserve exact state tokens, paths and pins. Keep observations, tests not run and inferences separate. Keep STOP as a condition.
- When the user owns a decision, give a recommendation and its reason. If work remains, name the next action and its owner.
- Keep decision rights, user grants and enforcement separate. Read .bee-house/defaults.md before writing a formal summary or agent handoff.
<!-- bee-house-defaults:end v2 -->

<!-- bee-house-task:begin v2 -->
## Bee House task flow

The owner agreed these rules on 2026-12-04. They add to this project's safety rules and grant nothing.

Ask the owner before any of these.

1. push、merge、部署、對外發佈。
2. 接觸其他 repository。
3. 刪除或覆蓋不是這個任務建立的東西。
4. 使用憑證，或把內容送到外面（指定的另一間公司覆核除外，只送指定檔案）。
5. 超過保險上限。

Items 1 to 4 are instructions only. For item 5, where the hook is registered, it refuses file edits and sub-agents at the round ceiling while something is unresolved, and sub-agents and headless model calls at the launch ceiling; file changes made by shell commands are not stopped.

Before any task that changes files, read `.bee-house/task.md` and follow it: done criteria first, checks and the cross-company read-only review through `.bee-house/task.py`, one record per task in `.bee-house/records/`, then deliver. Questions and read-only checks need no record. The role-based process in older project records (CTO, SA, Staff, bee-control-room) is history: do not start it for a new task unless the owner asks.
<!-- bee-house-task:end v2 -->
