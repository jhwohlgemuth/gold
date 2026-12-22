---
name: praxis
description: |
  USE FOR: Write, refactor, sort or review Rust in sustainable scientific software (no `?`, no early returns, one-line conditions); pre-commit checks; PRX rubric rules; unwrap, eserde, logging, feature flags; schema, CLI, analyzer and export recipes; finding code or fixtures; ACORN's acorn-* crates; commit messages.
  DO NOT USE FOR: Non-Rust code.
  FOR SINGLE OPERATIONS: Read only the topic's section.
license: MIT
compatibility: Any Agent Skills harness. Needs git; the rubric checks need make, Python 3 and either Node.js (npx) or an ast-grep 0.51.4 binary named in AST_GREP.
metadata:
  topics: "none (pre-commit check), sort, rust, review, rubric, tasks, errors, conventions, crates, git, oneline"
---

# Praxis

Load only the reference section the task needs. The root `AGENTS.md` holds the always-on rules; every checkable rule has a `PRX-*` ID in the [rubric](references/rubric.md).

## Operating contract

These hold for every topic.

- **Never get a pass by weakening a check**, unless the user asked you to. That covers loosening or deleting an assertion, adding `#[ignore]` to a test, narrowing a test's input until it passes, adding `#[expect]`, `#[allow]` or `// ast-grep-ignore` just to quiet a finding in new code, raising a count in `baseline.json`, and editing a rule or its test case. If something can't be fixed, say which check still fails and why.
- **Done means the gates pass**, not that the code looks right. Follow [the loop](references/rust.md#the-loop).
- **Never guess a name: copy it** from the compiler's output, the rubric's output or a `grep` of the code.

## Topics

The topic is the word after the skill's name, however the harness invokes skills: `/praxis sort` (Claude Code), `$praxis sort` (Codex), or "use praxis sort". Harnesses that substitute arguments fill it in here: $ARGUMENTS

If that is blank or a placeholder, take the topic from the user's message. With a topic, read only its section and apply it to [the change](#the-change) unless the user names other files or code. With no topic, run the [pre-commit check](#pre-commit-check). When the skill was loaded for a task rather than invoked by name (no topic and no request to check or commit), pick the section by task instead of running the pre-commit check. For an unknown topic, say so and list the topics.

| Topic | Read | Do |
| --- | --- | --- |
| (none) | [Review](references/rubric.md#review), [Sorting](references/rust.md#sorting) | Run the pre-commit check |
| `rust` | [rust.md](references/rust.md) | Write or refactor Rust: control flow and shape, ownership, naming, types, idioms, concurrency, performance |
| `sort` | [Sorting](references/rust.md#sorting) | Order declarations, `impl` blocks and tests; remove blank lines between items except after imports, before the `#[cfg(test)]` module and before the first test |
| `errors` | [Errors](references/rust.md#errors-unwrap-and-eserde) | Fix `unwrap`, `color-eyre` and `eserde` issues |
| `conventions` | [Conventions](references/rust.md#conventions) | Logging and `Label` output, `Untrusted`, feature flags, `rayon`, `bon`, docs, pitfalls |
| `review` | [Review](references/rubric.md#review) | Review Rust in priority order, citing `PRX-*` IDs; run `make rubric-check` first |
| `rubric` | [rubric.md](references/rubric.md) | Look up a rule's ID, severity or enforcing tool; run the `make rubric-*` checks |
| `git` | [Commit messages](references/rubric.md#commit-messages) | Draft a Conventional Commits message for all uncommitted changes, every file, not only Rust |
| `oneline` | [One-line messages](references/rubric.md#one-line-messages) | `git`, subject line only |
| `tasks` | [tasks.md](references/tasks.md) | Follow a recipe: schema field, CLI command, analyzer, export or PowerPoint fix, test commands, debugging, finding code |
| `crates` | [Building on ACORN crates](references/tasks.md#building-on-acorn-crates) | Use `MimeType`, `cmd!`, `args!`, `Diagnostic`, `Untrusted`, `Label`, schema validation and diffs from ACORN's published crates |

### The change

Every topic except `git` and `oneline` works on Rust lines that differ from the merge base with `main`, committed, uncommitted or untracked:

```bash
git diff --name-only --diff-filter=d $(git merge-base main HEAD) -- '*.rs'
git ls-files --others --exclude-standard -- '*.rs'
```

Leave out `tests/fixtures/praxis-rubric/`, whose violations are deliberate. Apply edits such as sorting only within the changed scope, not to whole untouched files.

## Pre-commit check

Checks [the change](#the-change) before it is committed. Report findings; don't edit code unless asked.

1. **Rubric:** run `make rubric-check`. Every `error` on a changed line blocks the commit; list `warning` and `hint` findings too.
2. **Scope:** list the changed Rust files. With none, say so and stop after step 1.
3. **Format and lint:** per affected crate, run `cargo fmt -p <crate> --check` and `cargo clippy -p <crate> --no-deps --all-targets`. Never format the whole workspace.
4. **Review:** read the changed lines with enough context to judge them against [Review](references/rubric.md#review) in its priority order, [Sorting](references/rust.md#sorting) within the changed scope, and the rubric's `prose` rules that tools cannot check. Flag any check the change weakens, as the [operating contract](#operating-contract) defines it, as **Must fix**.
5. **Report:** a one-line verdict (**ready to commit**, or **not ready** with the blocking count) and command results, then **Must fix** (rubric errors, clippy or fmt failures, bugs, reachable panics), **Should fix** and **Consider**, each with `file:line`, the `PRX-*` ID or lint, and the smallest fix as code. End with two or three strengths.

## Building on ACORN

Reuse ACORN's crates published on crates.io instead of re-implementing their types; keep every `acorn-*` dependency on one version. Inside the ACORN repository they are workspace crates; follow its root `AGENTS.md`.

## Example

`/praxis oneline`: read the diff of every changed file, not only Rust, and return one Conventional Commits subject line such as `fix(cmd): Preserve empty arguments in cmd! splats`.

## Troubleshooting

- **`make rubric-check` cannot find ast-grep:** install Node.js for `npx`, or set `AST_GREP` to an ast-grep 0.51.4 binary.
- **A finding is a deliberate exception:** add `// ast-grep-ignore: <rule-id>` above the line with the reason; never weaken the rule.
- **No changed Rust files:** check the merge base with `main`; report that the scope is empty instead of reviewing untouched code.
- **References missing:** install the whole skill folder, not only `SKILL.md`.
