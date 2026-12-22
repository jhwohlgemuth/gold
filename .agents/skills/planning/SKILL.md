---
name: planning
description: |
  USE FOR: Create .wiki plans, review .wiki plans, update .wiki plans, execute phased implementation, prune completed .wiki work, retire completed .wiki plans, coordinate Epics, order the plan portfolio and top 10 priorities, write source-backed articles, review factual claims, resume article drafts from .wiki/progress.md.
  DO NOT USE FOR: Unrelated code explanations.
  FOR SINGLE OPERATIONS: Read the routed reference; validate the wiki.
---

# Planning

Keep `.wiki` aligned with the current repository and useful as a queue of remaining work. Plans are not historical ledgers: after preserving durable evidence in code, tests, documentation, release history, or a concise current-evidence statement, delete completed plans and prune completed sections, phases, and tasks.

Check the plans in scope for currency at the start of every `.wiki` planning session. While planning work is active, review the whole portfolio at least monthly, and now if the last review date is unknown; record its date, evidence scope, and blockers in the root index.

Plans are single files (`.wiki/some-plan.md`) or folders whose `index.md` is the entrypoint, with sibling Markdown and non-Markdown files under `_assets/`. Link with relative paths. Keep the progress note at `.wiki/progress.md`.

## Route the task

| Task | Read |
| --- | --- |
| Add, review, prune, or retire plans; size phases; plan templates; portfolio review; top 10 priorities; progress note; `os:` labels | [plans.md](references/plans.md) |
| Plan and phase statuses, `proposed` plans, promotion, Epic status, `PLN-*` rule IDs | [states.md](references/states.md) and [rubric.md](references/rubric.md) |
| Implement or resume a plan's phases | [execution.md](references/execution.md) and the five-hour slices in [plans.md](references/plans.md#five-hour-slices) |
| Write a source-backed article draft | [drafts.md](references/drafts.md), instead of the plan workflow below |
| Resume a draft | [drafts.md](references/drafts.md#resume-from-progress): read `.wiki/progress.md`, its draft and checks, then continue from the next action |
| Verify factual claims, including reviewing a draft without rewriting it | [drafts.md](references/drafts.md#evidence-reviewer) |

After changing `.wiki`, run `python3 <planning-skill>/scripts/validate_wiki.py <repository-root>`, resolving `<planning-skill>` to this skill's installed directory. Each finding names its `PLN-*` rule; `error` findings fail, `warning` findings are reported only.

## Evidence

Evidence is opened primary material supporting a specific claim within its scope and time; a citation, snippet, prior plan, or reviewer assertion alone is not verification. For repository claims use current code, tests, execution results, and history; a test's existence is not a passing run. Label inference separately and name missing evidence. Claim verdicts are `verified`, `incorrect`, or `unresolved`; they are not phase statuses.

## Required plan workflow

1. Check whether the portfolio review is due, then inspect the worktree, recent history, code, tests, and documentation before trusting plan evidence. Use the repository's required code-navigation tools.
2. Separate completed facts from remaining work. Prune completed sections, phases, checked tasks, and stale dependencies; delete a plan when no work remains.
3. Express every remaining executable outcome as a phase with at most five active hours, one exact write set or named external system, one primary integration lock, focused validation, and a mergeable handoff.
4. Update metadata, evidence, dependencies, acceptance criteria, nearest and root indexes, dependency network, and parallel lane together.
5. Preserve stable IDs for unfinished phases; never renumber to close gaps.
6. Validate the wiki and inspect the diff. Do not implement product work unless the user separately authorized it.

## Plan invariants

- Executable plans use `execution: phased` and `phase_budget_hours: 5`. Coordination records (Epics) use `execution: coordination` and a unique `code` ID (`E-` and two to six uppercase letters, such as `E-PAI`), omit `phase_budget_hours`, link their executable child plans, and never get placeholder phases.
- Phase statuses are `in-progress`, `ready`, `blocked`, `waiting-on-validation`, and `planned`, in that urgency order. A completed phase is removed, not marked `done`; never keep checked-off task lists.
- A plan's `status` is derived, never chosen: the most urgent status any of its phases holds (in-progress, then ready, blocked, waiting-on-validation, planned). An Epic's status is the most urgent status among its executable child plans. Rewrite it in the same change as any phase status change.
- `proposed` is a plan status only, for an idea that is not yet executable. A proposed plan's phases are optional sketches and only `planned` or `blocked`; it is excluded from executable counts, effort totals, the phase tracker and the top 10, is listed last, and never blocks: other plans may cite it as a consideration, but a real prerequisite stays `blocked` on committed work. Promotion is a status change to `planned` once every phase passes the [phase test](references/plans.md#phase-test); only then may a phase become `ready`.
- External waiting is a prerequisite, not active phase time. A validation defect becomes a new bounded repair phase.
- A finished plan is deleted with every index, network, and lane entry, after its durable information is preserved elsewhere.

## Top 10 priorities

The first ten rows of the root index's `| Order | Plan |` table are the portfolio's top 10 priorities, numbered 1 to 10 by that order. Ranks 1 to 3 are the highlighted priorities: the planning browser marks them with medal colour and impact emphasis. Ranks 4 to 10 show their priority number without that treatment. Rows after 10 carry their order only. Keep the top 10 to executable plans that are not `proposed`, list each one with its rank, next phase, and primary lock in the root index's `### Top 10 priorities` table, and refill or reorder it whenever a ranked plan is retired, blocked, or reprioritized by the owner. See [plans.md](references/plans.md#top-10-priorities).

## Example

"Prune finished work from `.wiki/cli-cleanup.md`": confirm CLI-02's behavior and tests landed on the current tree, delete the CLI-02 block, mark CLI-03 `ready` if its prerequisites now hold, keep its ID, update the indexes and lane, run the validator, and report the diff.

## Troubleshooting

- **Validator fails:** fix what the named `PLN-*` rule reports (front matter, link, status or `os:` label); never suppress or weaken the check. Single-file rules are ast-grep Markdown rules in `rubric/`; see [rubric.md](references/rubric.md).
- **Validator cannot run ast-grep:** install Node.js for `npx`, or set `AST_GREP` to an ast-grep 0.51.4 binary.
- **Plan evidence contradicts the tree:** trust inspected code and tests, correct the plan, and record what changed.
- **Phase exceeds five hours or has two locks:** split it before implementing, keeping existing IDs.
- **Progress note is stale or missing:** reconcile against the actual tree and artifacts rather than replaying its next action.
- **Legacy root `progress.md`:** migrate it as described in [plans.md](references/plans.md#progress-note).
