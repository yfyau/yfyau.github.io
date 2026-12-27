---
name: bee-control-room-agents
description: Show the active project's Bee Control Room agent profiles, current assignments, and each agent's duty. Use when asked who is handling work or what the project's assigned agents do.
---

# Bee Control Room agents

Give the user a read-only roster for the active project. Use its communication rules for the report.

1. Identify the active project from the current checkout and conversation. Open its canonical role or task record, starting with the project index if present. Use current, project-bound assignments and any read-only runtime status the harness exposes. Follow links to a local roster when needed. If the project is clear and its roster is missing, report the gap and list only the assignments you can verify in this conversation.
2. Use each assignment's recorded duty and scope. For standing duties or decision rights, consult the sibling [Bee Control Room role reference](../bee-control-room/references/team-roles.md) if present. Use its model examples only for the project they name. A named harness profile and a project role are separate fields. Preserve the exact profile name when present and report model/effort only when relevant, marking a requested setting as requested.
3. Return only a compact table with **Role / profile**, **Assignment**, **Duty**, and **Status**. Give each current assignment its own row, including multiple workers with the same role. Use live status only when observed for that exact assignment. For a binding without live evidence, say it is assigned and current activity is unverified. Put any relevant conflict in the affected row and leave an unknown profile or duty unspecified. If there are no verified assignments to list, give one sentence identifying the missing evidence.

Use role names, profile names, and assignment labels. Keep session IDs, private routing details, credentials, and raw transcripts out of the report. Read only the project sources and status needed for the roster and leave the underlying state intact.
