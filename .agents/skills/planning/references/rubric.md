# Planning rubric

Rubric version: **2** (2026-12-20). Bump the version when a rule ID, check or severity changes; never reuse a retired ID.

Every checkable planning rule has one stable `PLN-*` ID, mirroring the Praxis `PRX-*` catalog. **Enforced by** names the checker. `ast-grep:<id>` is a Markdown rule in `rubric/<id>.yml`, run with the same pinned CLI as Praxis (`@ast-grep/cli` 0.51.4, which parses Markdown with tree-sitter-md). `python` is a check in `scripts/validate_wiki.py`. It covers rules that compare documents (prerequisites, Epic children, portfolio tables, links and indexes), and rules that need set membership a regular expression can't express (canonical `os:` labels). `validate_wiki.py` runs both and prints each finding as `path: severity[PLN-…] message`. `error` findings fail the run. `warning` findings are only reported, because their evidence is prose: a prerequisite field may mention a phase without depending on it. **State machine** names the invariant or rule in [states.md](states.md) that the check enforces.

tree-sitter-md parses front matter as one opaque `minus_metadata` node, so front-matter rules are regular expressions over that node. Phase rules match `list_item` nodes inside `## ID — title` sections at or after `# Execution phases`. ast-grep's own tests (`tests/rules/<id>-test.yml`) cover its rules. `tests/cases/<ID>.md` covers each Python rule with at least one `valid` and one `invalid` case.

## Running the rubric

```bash
python3 <planning-skill>/scripts/validate_wiki.py <repository-root>   # findings from ast-grep and Python; errors fail
ast-grep test --config <planning-skill>/sgconfig.yml --skip-snapshot-tests  # ast-grep rule tests
python3 -m unittest discover -s <planning-skill>/scripts -p 'test_*.py'  # rule cases, catalog linkage, validator tests
python3 <planning-skill>/scripts/state_machine.py                       # exhaustive model check of states.md
cd <planning-skill>/lean && lean Skill.lean                               # Lean proofs of states.md (needs elan; silent on success)
```

`test_rubric.py` checks that:

- the base wiki in `tests/base/wiki/` has no findings;
- every rule in the validator's `RULES` table has one catalog row with the same checker and severity;
- every ast-grep rule's `note` names its `PLN-*` ID, and the rule has a test file;
- `ast-grep test` passes;
- each Python rule's valid cases stay silent and its invalid cases fire.

The validator needs Node.js for `npx`, or `AST_GREP` set to an ast-grep 0.51.4 binary. Never weaken a rule or edit its cases to make a wiki pass: fix the wiki.

## Status

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-STAT-01 | A plan status is one of the plan statuses | `ast-grep:plan-status` | error | W1 | [plan-status-test](../tests/rules/plan-status-test.yml) |
| PLN-STAT-02 | A phase status is one of the phase statuses; `proposed` is a plan status only | `ast-grep:phase-status` | error | W1 | [phase-status-test](../tests/rules/phase-status-test.yml) |
| PLN-STAT-03 | A plan's status equals the status derived from its phases | `ast-grep:derived-status` | error | W2 | [derived-status-test](../tests/rules/derived-status-test.yml) |
| PLN-STAT-04 | A proposed plan has no ready, in-progress or waiting phase | `ast-grep:proposed-no-work` | error | W3 | [proposed-no-work-test](../tests/rules/proposed-no-work-test.yml) |

## Phases

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-PHASE-01 | A phased plan that is not proposed has at least one phase | `ast-grep:phase-required` | error | W4 | [phase-required-test](../tests/rules/phase-required-test.yml) |
| PLN-PHASE-02 | A phase of a plan that is not proposed has every required field | `ast-grep:phase-fields` | error | W4 | [phase-fields-test](../tests/rules/phase-fields-test.yml) |
| PLN-PHASE-03 | A phase budget is positive and at most five active hours | `ast-grep:phase-budget` | error | W4 | [phase-budget-test](../tests/rules/phase-budget-test.yml) |
| PLN-PHASE-04 | An exact write set is resolved and has no glob | `ast-grep:write-set` | error | W4 | [write-set-test](../tests/rules/write-set-test.yml) |
| PLN-PHASE-05 | Phase IDs are unique across the wiki | `python` | error | W8 | [PLN-PHASE-05](../tests/cases/PLN-PHASE-05.md) |

## Dependencies

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-DEP-01 | A prerequisite phase ID names an existing phase | `python` | error | W6 | [PLN-DEP-01](../tests/cases/PLN-DEP-01.md) |
| PLN-DEP-02 | A prerequisite never names a phase of a proposed plan | `python` | error | W7 | [PLN-DEP-02](../tests/cases/PLN-DEP-02.md) |
| PLN-DEP-03 | A ready, in-progress or waiting phase names no remaining phase as a prerequisite | `python` | warning | W5 | [PLN-DEP-03](../tests/cases/PLN-DEP-03.md) |
| PLN-DEP-04 | Phase prerequisites are acyclic | `python` | warning | W6 | [PLN-DEP-04](../tests/cases/PLN-DEP-04.md) |

## Epics

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-EPIC-01 | An Epic uses coordination execution and has no phases or phase budget | `ast-grep:epic-shape` | error | — | [epic-shape-test](../tests/rules/epic-shape-test.yml) |
| PLN-EPIC-02 | An Epic has a `code` of `E-` and two to six uppercase letters; executable plans have none | `ast-grep:epic-code` | error | — | [epic-code-test](../tests/rules/epic-code-test.yml) |
| PLN-EPIC-03 | An Epic's status is derived from its executable child plans | `python` | error | E0 | [PLN-EPIC-03](../tests/cases/PLN-EPIC-03.md) |
| PLN-EPIC-04 | Epic codes are unique across the wiki | `python` | error | — | [PLN-EPIC-04](../tests/cases/PLN-EPIC-04.md) |

## Portfolio

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-PORT-01 | The portfolio count matches executable plans that are not proposed | `python` | error | P3 | [PLN-PORT-01](../tests/cases/PLN-PORT-01.md) |
| PLN-PORT-02 | Proposed plans follow every other plan in the Order table | `python` | error | P1 | [PLN-PORT-02](../tests/cases/PLN-PORT-02.md) |
| PLN-PORT-03 | The top 10 table lists no proposed plan or Epic | `python` | error | P2 | [PLN-PORT-03](../tests/cases/PLN-PORT-03.md) |

## Metadata

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-META-01 | Required front matter is present | `ast-grep:required-frontmatter` | error | — | [required-frontmatter-test](../tests/rules/required-frontmatter-test.yml) |
| PLN-META-02 | Difficulty, impact and execution use allowed values | `ast-grep:frontmatter-values` | error | — | [frontmatter-values-test](../tests/rules/frontmatter-values-test.yml) |
| PLN-META-03 | `package` is a non-empty list | `ast-grep:package-list` | error | — | [package-list-test](../tests/rules/package-list-test.yml) |
| PLN-META-04 | Operating-system tags use canonical `os:` labels | `python` | error | — | [PLN-META-04](../tests/cases/PLN-META-04.md) |
| PLN-META-05 | Phased plans set `phase_budget_hours: 5` | `ast-grep:phase-budget-hours` | error | — | [phase-budget-hours-test](../tests/rules/phase-budget-hours-test.yml) |

## Pruning

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-PRUNE-01 | No checked checklist items remain | `ast-grep:checked-task` | error | — | [checked-task-test](../tests/rules/checked-task-test.yml) |
| PLN-PRUNE-02 | No Completed or Done sections remain | `ast-grep:completed-section` | error | — | [completed-section-test](../tests/rules/completed-section-test.yml) |

## Wiki structure

| ID | Rule | Enforced by | Severity | State machine | Cases |
| --- | --- | --- | --- | --- | --- |
| PLN-WIKI-01 | Internal links resolve | `python` | error | — | [PLN-WIKI-01](../tests/cases/PLN-WIKI-01.md) |
| PLN-WIKI-02 | A plan is listed in its nearest index and in every portfolio guide | `python` | error | — | [PLN-WIKI-02](../tests/cases/PLN-WIKI-02.md) |
| PLN-WIKI-03 | Non-Markdown artifacts live in an adjacent `_assets` directory | `python` | error | — | [PLN-WIKI-03](../tests/cases/PLN-WIKI-03.md) |
| PLN-WIKI-04 | A folder-format plan has one entrypoint | `python` | error | — | [PLN-WIKI-04](../tests/cases/PLN-WIKI-04.md) |
