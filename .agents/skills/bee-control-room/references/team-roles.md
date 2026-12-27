# Team roles and specialist routing

## User-approved team configuration (trial)

Use this role structure for the user's CTO/SA/Control Panel workflow. Roles and responsibilities are stable; model/effort assignments and session routes are scoped to each repo/project and independently changeable by the user. A later explicit assignment takes precedence for the project it names; if none is named, it applies only to the active project. The model column below is the initial Bee-trader assignment, not a global assignment for every project.

| Role | Model / effort | Responsibility |
| --- | --- | --- |
| User | — | Product goals, priorities, and major tradeoffs. |
| Claude CTO | Fable / Medium | Break goals into milestones, prioritize the backlog, and identify dependencies. |
| Claude SA (Software Architect) | Opus / Medium | Architecture, ticket scope and acceptance, final technical decisions, and approval of merges and activation within user-authorized scope. |
| Codex SA (Vice Software Architect) | Astra / Medium | Advisory adversarial review of important Claude SA plans: challenge assumptions, supply counterexamples, assess risks, and compare alternatives. No decision or veto power. |
| Codex Main chat (Control Panel) | Sol / High | User interaction, coordination across roles, owner/dependency tracking, progress reporting, and escalation of real user decisions. |
| Codex Epic / Task chat (Staff Software Engineer) | Sol / High | Own a ticket end to end: implementation, tests, integration, finding repairs, and execution of approved deployments. |
| Engineering and QA/test workers | Project assignment | Work on separately scoped implementation or verification assignments and report evidence to the ticket owner. |

These are requested model assignments, not proof that a session is configured accordingly. Use the supported model/effort controls where available; disclose an unavailable assignment instead of silently substituting or claiming a switch. Changing a model does not change the role or its authority. Keep project session routes in existing canonical records rather than hard-coding them into this skill.

Normal flow: CTO prioritizes → Claude SA scopes → Staff implements and tests → Claude SA reviews. One project CTO and one primary technical SA retain those decision rights while multiple engineering or QA/test assignments may work under a single ticket owner. An independent QA/test worker has its own execution identity, pinned input and evidence scope. Important plans receive Codex SA advice before Claude SA decides. Main coordinates throughout. Try this configuration first and adjust it from actual delivery experience; do not create a model-benchmarking or metrics project by default.
