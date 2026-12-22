# Plans

Authoring, maintenance, phase sizing, portfolio review, and templates for `.wiki` plans.

## Lifecycle

### Add

Create one Markdown concept for one atomic outcome. Use either `some-plan.md` or `some-plan/index.md` as the Plan entrypoint. A folder-format plan may contain any number of adjacent Markdown files for supporting material. Keep non-Markdown plan assets in `some-plan/_assets/` and wiki-wide assets in `.wiki/_assets/`; use relative links from the file that contains them. Add the required Plan frontmatter, current evidence, boundaries, dependencies, decisions, validation, acceptance criteria, and five-hour execution phases. Link the entrypoint from the root and nearest indexes plus any existing dependency-network or parallel-scheduling guide.

### Propose and promote

Record an idea that is not yet executable as a plan with `status: proposed`. Give it the normal front matter, an outcome, and whatever evidence and decisions exist; execution phases are optional and may be sketches without every field, but each is `planned` or `blocked`. List it in the indexes like any plan, after every other row of the Order table. A proposed plan never appears in the top 10, executable counts, effort totals, or the phase tracker, and no phase may name its phases as prerequisites: link it from another plan as a consideration instead.

Promote it by changing `status: proposed` to its derived status (normally `planned`) once it has at least one phase and every phase passes the [phase test](#phase-test). Promotion changes only the status; the document stays a Plan. Mark a phase `ready` only after promotion. Withdraw a proposal that will not be pursued by deleting it with its index entries. The [state machine](states.md) defines these transitions and proves they keep the wiki consistent.

### Review and maintain

At each planning session, check the plans in scope for currency. Follow the monthly portfolio-wide cadence in [portfolio review](#portfolio-review), including when no last-review date is known.

Verify claims against current code and tests before editing. Reconcile all affected surfaces in one change:

- metadata and status;
- current and implementation evidence;
- remaining phases and prerequisites;
- validation and acceptance criteria;
- directory and portfolio indexes;
- dependency-network edges, when the repository maintains them;
- parallel lanes and integration locks, when the repository maintains them.

Prune aggressively. Remove completed sections, phases, tasks, obsolete alternatives, satisfied prerequisites, and stale risk text. Do not retain `done` phases or checked task lists. Condense a completed fact into current evidence only when it still constrains remaining work. Preserve the stable IDs of unfinished phases even when earlier IDs disappear.

### Execute and hand off

Before starting a phase, recheck its prerequisites, exact write set, primary lock, and current code evidence. Mark only that phase `in-progress`; the plan's derived status becomes `in-progress`. When only external acceptance remains, mark the phase `waiting-on-validation`. At completion, run focused validation, preserve durable implementation knowledge, remove the phase from the plan, and update the next phase to `ready` when its prerequisites are satisfied. After every phase status change, rewrite the plan's `status` to its [derived value](states.md#derived-status) and refresh any parent Epic's status the same way.

If work stops incomplete, keep the phase and record a concise handoff with the verified state, changed files, commands run, failures, and exact next action. Do not claim completion.

### Retire

When no work remains, move durable material to code, tests, documentation, architecture records, or release history. Delete the plan entrypoint and its plan-specific sibling documents and `_assets` when no longer needed, and remove every index, dependency-network, and parallel-lane reference in the same change. Recalculate any maintained portfolio count and ranking rather than retaining a completed stub.

## Five-hour slices

### Budget

Treat five hours as active agent time:

- 30 minutes: verify baseline, prerequisites, ownership, and acceptance evidence;
- 3 hours: implement one outcome;
- 1 hour: run focused validation and repair defects within scope;
- 30 minutes: reconcile evidence, prune completed work, and write the handoff.

At four hours, start no new behavior. Use the reserve to reach a safe, reviewable checkpoint and report any unfinished work accurately.

### Phase test

A phase is small enough only when it has:

- one independently useful outcome;
- no unresolved product or architecture decision;
- an exact file write set or specifically named external systems;
- at most one primary integration lock;
- focused validation that can normally complete within the window;
- a result that can merge or be externally verified without a later phase making it coherent.

Split by provider, command, platform, data transformation, public interface, or validation matrix row when a proposed phase crosses these boundaries. Put broad workspace validation in its own final integration phase when focused validation already makes each implementation phase safe.

### Blocking and repair

External approvals, host availability, CI queues, downloads, and human review are prerequisites and do not consume the phase budget while waiting. A blocked phase names the missing evidence and performs no speculative implementation.

If validation reveals an unexpected defect, finish the current phase only when its stated outcome still passes. Otherwise keep it open and create a new repair phase with a fresh budget, write set, and validation. Never hide overrun by broadening the original outcome.

## Portfolio review

### Currency cadence

At the start of each `.wiki` planning session, check the selected plans and their affected dependencies against current evidence. While planning work is active, review the entire portfolio at least once per calendar month. If the most recent portfolio review date is missing or unknown, run the full review now. Also run it after substantial repository changes that may satisfy several plans. Record the review date, evidence scope, and unresolved blockers concisely in the root portfolio index. A review date alone does not establish that a plan is current; verify the underlying evidence.

### Evidence pass

1. Record `git status`, current commit, and recent commits that overlap active plans.
2. Use any code-index or navigation tool required by the repository before falling back to text search.
3. Compare every plan's current evidence, status, remaining work, validation, and acceptance criteria with the tree.
4. Remove completed plans and prune completed sections, phases, tasks, dependencies, and risks.
5. Do not turn adjacent file changes into plan progress unless the required behavior and tests landed.

### Portfolio pass

- Derive the executable count from `execution: phased` plans that are not `proposed`; never hard-code it in tooling.
- Keep coordination records only when they organize multiple executable plans without duplicating their work.
- Rank by impact, remaining difficulty, value, readiness, and evidence quality. Owner priority overrides the derived order; record the date and reason.
- Maintain the [top 10 priorities](#top-10-priorities) after every ranking change.
- Ensure the dependency network names only genuine blockers and the parallel guide assigns one primary lock per ready phase.
- Keep blocked external validation separate from implementation-ready work.

### Top 10 priorities

The root index's `| Order | Plan |` table is the authoritative queue. Its first ten rows are the top 10 priorities.

| Rank | Meaning | Planning browser treatment |
| --- | --- | --- |
| 1–3 | Highlighted priorities: the work to pick up first. | Medal-coloured rank badge and flag, coloured plan border, impact emphasis. |
| 4–10 | Ranked priorities: next in line once a highlighted plan is blocked or done. | Neutral `#N Priority` badge and flag; no colour or impact emphasis. |
| 11+ | Remaining queue. | Order only; no priority badge. |

Rules:

- Rank only executable plans (`execution: phased`) that are not `proposed` in the top 10. Proposed plans follow every other row of the Order table. Epics and plans that only wait on external acceptance belong lower in the order unless the owner explicitly ranks them.
- Each top-10 plan has at least one `ready` or `in-progress` phase, or its row names the prerequisite that blocks it.
- Keep a `### Top 10 priorities` table in the root index's portfolio review with columns `Rank | Plan | Next phase | Primary lock`, rows 1 to 10 in Order-table order, and the same plan links as the Order table. Bold ranks 1 to 3. This table replaces any separate "next implementation slices" list.
- When a ranked plan is retired, blocked, or demoted, promote the next row, renumber the Order table, and refresh both tables in the same change. Ranks are positions, not stable IDs; phase IDs stay stable.
- A plan's own `priority:` front matter only orders plans the index does not list; it never overrides the Order table.

### Completion pass

Delete a plan as soon as its acceptance criteria are satisfied and durable evidence exists. Remove its nearest-index, root-index, network, and lane references in the same change. Recalculate any maintained ranks and counts, including the [top 10 priorities](#top-10-priorities). Completed plan text, checked boxes, and phase logs do not remain in `.wiki`.

## Templates

### Plan layout

```text
.wiki/
  index.md                 # portfolio index
  _assets/                 # wiki-wide non-Markdown artifacts
  some-plan.md             # single-file option
  another-plan/
    index.md               # folder-format Plan entrypoint
    notes.md               # any number of adjacent Markdown documents
    _assets/               # this plan's images and other non-Markdown artifacts
```

When moving `some-plan.md` to `some-plan/index.md`, update inbound links and index, network, and lane references. Link from `index.md` to `notes.md` or `_assets/image.png` with paths relative to `index.md`.

### Executable plan metadata

```yaml
---
type: Plan
title: Short outcome
description: One-sentence remaining outcome.
difficulty: low | medium | high | mixed | not-assessed
impact: low | medium | high | critical | not-assessed  # `mixed` is a difficulty value only
package: [non-empty, owners]
tags: [focused, terms, os:linux]
status: proposed | planned | ready | blocked | waiting-on-validation | in-progress  # derived; see below
created: "YYYY-MM-DD"
updated: "YYYY-MM-DD"
execution: phased
phase_budget_hours: 5
---
```

Set `created` and `updated` together when creating a Plan or Epic; keep `created` and refresh `updated` after every change to the plan or its supporting files.

`status` is derived from the phases: the most urgent status any phase holds, in the order `in-progress`, `ready`, `blocked`, `waiting-on-validation`, `planned`. The only declared value is `proposed`. A phase's status is one of those five; `proposed` never appears on a phase.

Use canonical `os:<name>` tags only when work or validation is platform-conditioned. The supported
labels are listed under [Operating-system labels](#operating-system-labels); architecture and package formats remain ordinary tags.

### Coordination metadata

An Epic is a non-executable plan of plans. Use `execution: coordination`, omit `phase_budget_hours`, and include no execution phases. State the shared outcome, what the linked plans cover, current decisions and blockers, and how completion will be recognized. Give every Epic a unique `code` ID: `E-` and two to six uppercase letters, such as `E-PAI`. The `E-` prefix keeps Epic IDs apart from plan IDs, which come from phase prefixes (`ACK`, `WDS`), so executable plans never declare `code`. Keep a code once assigned. Link to atomic executable child plans with relative `.md` links. The browser also displays older plans with zero parsed phases as Epics; add coordination metadata when maintaining those files. Epic time is excluded from portfolio effort totals so child estimates are not counted twice. An Epic's `status` is derived from its linked executable child plans: the most urgent child status, ignoring proposed children, or `proposed` when it has no other child.

```yaml
---
type: Plan
title: Shared outcome
code: E-ABC
description: One-sentence outcome across linked plans.
status: planned  # derived from the child plans
created: "YYYY-MM-DD"
updated: "YYYY-MM-DD"
execution: coordination
---
```

```markdown
# Outcome

What this Epic coordinates and the completion condition.

# Child plans

- [First executable plan](./first-plan.md) — what it delivers.
- [Second executable plan](./second-plan.md) — what it delivers.

# Current coordination

Decisions, dependencies, and blockers that affect more than one child plan.
```

### Execution phase

```markdown
# Execution phases

## EXP-01 — Single mergeable outcome

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `path/to/file.rs`, `path/to/tests.rs`
- Primary integration lock: library API
- Outcome: One observable result.
- Focused validation: `cargo test -p package focused_test`
- Handoff: Evidence to record and the next eligible phase.
```

Use a named external system instead of paths for operational validation. Remove this entire block after completion; do not change its status to `done`.

### Incomplete handoff

```markdown
## Handoff

- Verified baseline: commit and relevant evidence.
- Changed files: exact paths.
- Validation run: commands and outcomes.
- Remaining defect: precise failure or missing prerequisite.
- Next action: one executable step.
```

## Progress note

Keep the progress note at `.wiki/progress.md`, beside the plans it tracks; create `.wiki/` if needed. It holds labeled sections, such as one for implementation and one per draft, so preserve sections you are not working on. It has no plan frontmatter and is not a plan, so it needs no index, network, or lane entry. If a legacy `progress.md` exists at the repository root, move its content into `.wiki/progress.md` without dropping sections, rebase its relative links to the new folder, delete the root file, and update repository instructions that point to the old path.

## Operating-system labels

Use canonical `os:<name>` tags when a plan's outcome, prerequisite, validation matrix, or supported artifact is specific to an operating system. Supported canonical labels are `os:windows`, `os:macos`, `os:ios`, `os:ipados`, `os:linux`, `os:android`, `os:ubuntu`, `os:debian`, `os:fedora`, `os:red-hat`, and `os:freebsd`. Multiple OS labels are appropriate for a real cross-platform matrix; do not add every platform merely because the repository can build there.

The OKF browser gives these labels dedicated names, colors, and platform logos while preserving ordinary tag filtering. Legacy bare tags such as `windows`, `macos`, `linux`, `ubuntu`, and `debian` remain visually recognized, but new and maintained plans should use the canonical `os:` form. Keep architecture or packaging constraints separate, for example `x86_64`, `arm64`, `msi`, or `appimage`.
