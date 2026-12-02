# Agent Protocol

This repository is the single source of truth and shared memory for all AI agents working on Revenue OS. No agent has memory of previous sessions. The repo is your memory. Follow this protocol exactly on every session.

## 1. Session start (do this before anything else)

1. Read `STATE.md`. It tells you the current phase, what is done, what is in progress, and what is next.
2. Read `docs/REDESIGN_BRIEF.md` if the task touches architecture, stack, or phases.
3. Read `docs/INSTANCE_NOTES.md` if the task touches n8n workflows.
4. Read the last 20 lines of `BUILD_LOG.md` for recent context.
5. Check open GitHub Issues for tasks assigned or claimed by others. Never work on a task someone else claimed and has not closed.

## 2. Claiming work

1. Pick the highest-priority task from `STATE.md` section "Next tasks", or the issue you were given.
2. Claim it by updating `STATE.md` section "In progress" (task, agent name, date) and, if GitHub Issues are in use, assigning the issue to yourself or commenting "claimed". Commit this claim before starting work.
3. One agent owns one task. If you find another agent's claim is stale (no commit for 3 days), you may take it over: note the takeover in `BUILD_LOG.md`.

## 3. Working rules

1. Work in small commits with clear messages. Never force-push. Never rewrite history.
2. If you cannot open pull requests, commit directly to `main` but pull the latest state immediately before each commit to avoid clobbering another agent's work.
3. Every change must be verified. "It should work" is not done. Evidence: test output, a query result, a screenshot reference, a log line. Put the evidence in the commit message or PR description.
4. Never store secrets in the repo. Credentials live outside; refer to them by name only (for example "HETZNER_VPS_SSH_KEY").
5. Stay inside your task's phase. If you see something important outside your scope, write it into `STATE.md` under "Open decisions" or open an issue. Do not build it.
6. If a phase gate (defined in `docs/REDESIGN_BRIEF.md` section 7) must pass before your task, stop and ask the human. Gates are human-approved.

## 4. Session end (never skip)

1. Update `STATE.md`: move your task from "In progress" to "Done" or describe exactly where you stopped and what remains.
2. Append one entry to `BUILD_LOG.md`: date, agent name, task, what was done, evidence, what is next.
3. Commit both files with message format: `state: <task> <done|blocked|partial>`.
4. If blocked, say precisely what unblocks it (missing access, missing decision, missing credential) so the human can act without reading code.

## 5. Conflict handling

- If a push fails because the branch moved, pull, re-apply your change on top of the new state, and push again. Never overwrite files wholesale; edit only your sections of `STATE.md` and append to `BUILD_LOG.md`.
- If two agents changed the same file, the later agent re-reads the file and merges meaning, not lines. When in doubt, leave the earlier agent's content and flag the conflict in `BUILD_LOG.md`.

## 6. Prohibited for every agent

- Deploying to production VPS without explicit human instruction for that phase.
- Sending any real email outside the warmup and gate rules.
- Storing secrets, client data, or lead personal data in the repo.
- Editing `docs/REDESIGN_BRIEF.md` constraints without a human decision recorded in `BUILD_LOG.md`.
