---
name: bee-verify
description: "Set up, run and maintain a project's real-app check: how to start the app, walk its main user journeys and prove what they produce, kept in .bee-house/verify.md. Use when a change affects what a user sees or gets, when setting up Bee House in a project that has no .bee-house/verify.md, or when that file no longer matches the app."
---

# Bee verify

Tests show that code does what its tests ask. This shows that the app does what its user needs: start it, do what a user would do, and look at what comes out.

Everything specific to the project is in `.bee-house/verify.md`. This skill says how to write it, use it and keep it true. It grants nothing: the project's own rules and the approvals they require still apply.

## Which part

- No `.bee-house/verify.md`: **Set up**, as a task of its own. Do not slip it into an unrelated task.
- A change affects what a user sees or gets: **Run**.
- A change affects how the app starts or how a journey goes, or the file no longer matches the app: **Update**.

## Stay safe

These apply to every command that starts or drives the app, end-to-end and integration suites and setup scripts included, with or without `.bee-house/verify.md`. Unit tests are not covered.

- Local or test data only. Never drive a production system, send a real message, place a real order or payment, or create a real booking or account.
- **Before you start anything**, find out what starting it will reach: which env files the command loads, which database and services their hosts point to, which outside services it can send to (payment, email, SMS, webhooks), and what runs on start (migrations, queued jobs, notifications). Read names and hosts without printing secret values. A local database does not make the rest local: work queued in it can reach real people. If you cannot show that all of it is local, test or off, do not start it.
- **Before each journey**, check what its actions reach in the same way. If one of those cannot be shown to be local, test or off, do not trigger the journey.
- Credentials: test ones only, and only after the owner allows it. Never production credentials, and never a session already signed in to a real account.
- A journey that cannot run within these limits is written down as `not run` with the reason. Ask the owner rather than work around it.
- Before trusting a test, dry-run or mock mode, look at what it really skips: network, database, files, messages.
- Stop only what you started, by the process or container you launched, never by name. Do not reset or delete data you did not create. If the app is already running, use a separate port and data, or ask.

## Set up

1. Read the project's instructions, README, scripts and existing end-to-end tests. Ask the owner only what they cannot answer. Reuse the test harness the project has. Adding a tool or a dependency is the owner's decision.
2. If there is nothing to run (documents, rules, or a library that only has tests), write that one reason in `.bee-house/verify.md`; set up ends there.
3. Write `.bee-house/verify.md`:

   ```markdown
   # How to verify <app>

   ## Start and stop
   Exact commands, what data and services they reach and how you know those are local or test, how to tell the app is ready to use (not merely answering), and how to stop it.

   ## Check first
   One read-only look showing that what you are about to drive is this app at this version, on test data.

   ## Journeys

   ### 1. <what the user gets done>
   - Steps: what the user does, in their words.
   - Drive: the commands, routes or selectors that do it.
   - Proof: the end state you must see, and every side effect (row, file, message) read where it lands.
   - Status: `proven <date> (<commit>, plus uncommitted changes if any)`, `failed <date> (<commit>): <what was seen>`, or `not run: <reason>`.
   - Watch out: what went wrong while proving it.
   ```

   Pick the three journeys that matter most to the app's user. They are your draft: show the owner the three and let them correct the choice.
4. Prove the file by following it from a stopped app: start, check first, walk every journey, read what came out, stop. Correct the file wherever it was wrong. Mark a journey `proven` only after its proof was seen.
5. Never weaken a journey to make it pass. A journey that fails because the app is broken is a finding: report it and leave product code alone.

Commands must work on Windows, macOS and Linux. Prefer the project's own scripts, mark any command that works on one system only, and write no machine-specific paths, credentials or personal data into the file.

## Run

1. Pick the journeys the change can affect. If none, say so.
2. Follow **Stay safe**, start, check first, and walk them the way a user would, not through internal setters or test-only endpoints.
3. Keep the evidence (output, screenshots, the rows or files produced) under `.local/verify/<date>-<name>/`. It is never committed.
4. Stop what you started, also when a journey failed or you were interrupted. The evidence stays.
5. In a task, a later `pass` for a criterion clears an earlier `fail`. So record one result per criterion that covers everything checked for it, journeys and tests together, all run on the same final version: `fail` if any part failed, otherwise `skip` if any part was not run, otherwise `pass`. Use `python .bee-house/task.py check -c <n> --result pass|fail|skip --note "<what you ran and saw, where the evidence is>"` (`python3` where `python` is not Python 3). Use `check -c <n> -- <command>` only when that command's exit code alone says all of that: a runner that skips tests and exits 0 does not.

## Update

In the same task, correct whatever stopped being true: how to start, check or stop the app, a journey, or the status of a journey that now fails and stays failing. Do it before the final checks: an edit to the file after them makes their results out of date. A run that finds the file still true leaves it alone; its result is in the task record. Tell the owner when you add or remove a journey.
