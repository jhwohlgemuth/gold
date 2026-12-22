# Praxis rubric

Rubric version: **2** (2026-12-19). Bump the version when a rule ID, enforcement or severity changes; never reuse a retired ID.

Each rule has one stable `PRX-*` ID. **Enforced by** names the tool that checks it: `ast-grep:<id>` is a rule in `rubric/` (run with `make rubric-check`), `rustc`/`clippy` are workspace lints, and `prose` means it is judgment, checked only in review. The ast-grep rules cannot infer authorship or intent: `error` findings fail only on changed lines, and full scans compare against the per-rule legacy baseline (`baseline.json`).

Severity is the ast-grep severity. `hint` rules are report-only candidates; they never fail a check.

## Running the rubric

The ast-grep rules enforce the catalog's structural entries with the pinned CLI (`@ast-grep/cli` 0.51.4):

```bash
make rubric-check      # findings on Rust lines changed against main; error findings fail
make rubric-baseline   # full scan; fails when any rule's count rises above baseline.json
make rubric-test       # rule unit tests, fixture expectations and rule-to-catalog linkage
```

Configuration is `sgconfig.yml`, rules are in `rubric/`, shared matchers in `utils/`, and rule tests in `tests/`. Every rule's `note` names its `PRX-*` ID. To suppress a deliberate exception, put `// ast-grep-ignore: <rule-id>` on the line above and say why in the same comment.

## Safety and errors

| ID | Rule | Enforced by | Severity | Autofix | Fixture |
| --- | --- | --- | --- | --- | --- |
| PRX-SAFE-01 | No `unsafe` | `rustc:unsafe_code` (forbid), `ast-grep:no-unsafe` | error | no | `no-unsafe` |
| PRX-ERR-01 | No `?` operator | `ast-grep:no-question-mark` | error | no | `no-question-mark` |
| PRX-ERR-02 | No bare `.unwrap()` outside tests | `clippy:unwrap_used`, `ast-grep:no-bare-unwrap` | warning | no | `no-bare-unwrap` |
| PRX-ERR-03 | Errors use `color-eyre`; user-facing JSON entry points use `eserde::json::from_str` | prose | — | — | — |

## Control flow and shape

| ID | Rule | Enforced by | Severity | Autofix | Fixture |
| --- | --- | --- | --- | --- | --- |
| PRX-FLOW-01 | No early returns | `ast-grep:no-early-return` | error | no | `no-early-return` |
| PRX-FLOW-02 | One-line conditions, scrutinees, guards and arms | `ast-grep:one-line-conditions` | warning | no | `one-line-conditions` |
| PRX-FLOW-03 | `Err` arms last | `ast-grep:err-arm-last` | warning | no | `err-arm-last` |
| PRX-SHAPE-01 | Prefer a method or trait impl over a free function on a local type | `ast-grep:prefer-impl-method` | hint | no | `prefer-impl-method` |
| PRX-SHAPE-02 | No thin wrapper functions | `ast-grep:no-wrapper-fn` | hint | no | `no-wrapper-fn` |

## Rust-specific principles

| ID | Rule | Enforced by | Severity | Autofix | Fixture |
| --- | --- | --- | --- | --- | --- |
| PRX-RUST-01 | Import at the top of the file | prose | — | — | — |
| PRX-RUST-02 | Avoid `mut` | prose | — | — | — |
| PRX-RUST-03 | Iterators and combinators over loops | prose | — | — | — |
| PRX-RUST-04 | Types carry state, not flags or sentinels | prose | — | — | — |
| PRX-RUST-05 | `core` before `std` | prose | — | — | — |
| PRX-RUST-06 | Named exit codes (`exitcode`) | `ast-grep:exit-code-literal` | warning | no | `exit-code-literal` |
| PRX-RUST-07 | Functional style | prose | — | — | — |

## Sorting

| ID | Rule | Enforced by | Severity | Autofix | Fixture |
| --- | --- | --- | --- | --- | --- |
| PRX-SORT-01 | Case-insensitive alphabetical order | prose | — | — | — |
| PRX-SORT-02 | Keep behavior-bearing order | prose | — | — | — |
| PRX-SORT-03 | Docs and attributes move with their item | prose | — | — | — |
| PRX-SORT-04 | Group like constructs | prose | — | — | — |
| PRX-SORT-05 | Rust group order | prose | — | — | — |
| PRX-SORT-06 | `impl` blocks by target type | prose | — | — | — |
| PRX-SORT-07 | `#[cfg(test)] mod tests;` is the module's last item | `ast-grep:test-module-last` | warning | no | `test-module-last` |
| PRX-SORT-08 | `test_*` names, alphabetical, no blank lines, `proptest!` first | prose | — | — | — |
| PRX-SORT-09 | No blank lines between items except after imports, before the `#[cfg(test)]` module and before the first test | prose | — | — | — |

## Repository conventions

| ID | Rule | Enforced by | Severity | Autofix | Fixture |
| --- | --- | --- | --- | --- | --- |
| PRX-DOC-01 | `///` docs on every public item; intra-doc links resolve | `rustc:missing_docs`, `rustdoc:broken_intra_doc_links` | — | — | — |
| PRX-TEST-01 | Dedicated test files over inline test bodies | `ast-grep:inline-test-module` | hint | no | `inline-test-module` |
| PRX-TEST-02 | Dedicated test submodules use `name/mod.rs` plus `name/tests.rs` or `name/tests/mod.rs`, not `name.rs` | `ast-grep:dedicated-test-submodule-layout` | warning | no | `dedicated-test-submodule-layout` |
| PRX-OUT-01 | CLI status uses `Label::*()` with `tracing`, never `println!`/`dbg!` | `ast-grep:no-println` | hint | no | `no-println` |
| PRX-NET-01 | Network code respects `offline` and uses `acorn-lib` I/O | prose | — | — | — |
| PRX-PORT-01 | Host-only code is feature-gated; `make check-wasm` passes | `make check-wasm` | — | — | — |
| PRX-TRUST-01 | `Untrusted` leaves only via `verify`, a rendering view or an `#[expect]`-annotated `into_unreviewed`/`as_unreviewed` | `clippy:disallowed_methods` | — | — | — |
| PRX-SCHEMA-01 | Public structs use `deny_unknown_fields`, `#[validate(...)]` and `#[validate(nested)]` where they apply | prose | — | — | — |

## Not enforced by tools

Everything in [rust.md](rust.md) after "Rust-specific principles" is judgment and has no rule ID: review it with [Review](#review).

## Review

What to look for when reviewing sustainable scientific software written in Rust, in priority order. The first two groups are where real bugs live. Cite rule IDs from the [rule catalog](rubric.md) where one applies, and let `make rubric-check` find the structural ones (`PRX-ERR-01`, `PRX-FLOW-*`, `PRX-SHAPE-*` and others marked ast-grep) before you read.

### Correctness and soundness

- Any `unsafe` at all (PRX-SAFE-01).
- Panics on reachable paths: `unwrap()`, `expect()`, indexing, `as` casts that wrap, or integer overflow, wherever input from outside can reach them (PRX-ERR-02).
- Trait contracts: a hand-written `Ord` with a derived `PartialEq`, or `Hash` that disagrees with `Eq`. These silently corrupt `BTreeMap`, `HashMap`, `sort` and `dedup`.
- Lock hazards: a `MutexGuard` held across `.await` or returned to a caller, user closures called under a lock, or a poisoned lock recovered with `into_inner`.
- Destructors that panic, block or can fail.
- Trust boundary: model output or fix text leaving `Untrusted` other than through `verify`, a rendering view or an `#[expect]`-annotated `into_unreviewed`/`as_unreviewed` (see [Untrusted model output](rust.md#untrusted-model-output)).

### Error handling

- New `?` or early returns (PRX-ERR-01, PRX-FLOW-01).
- Errors that lose information: `map_err(|_| ...)`, or messages without the path, line or value that failed.
- Errors callers can't use: a library's public error that is `()` or `String`, or an error enum without `Display` and `std::error::Error`.
- Panics used for expected failures, or `catch_unwind` used as control flow.
- User-facing JSON entry points not using `eserde::json::from_str` (see [the errors section of rust.md](rust.md#eserde-multi-error-deserialization)).

### API design

Strict for library crates.

- Parameters: `&String`, `&Vec<T>` or `&Box<T>` instead of `&str`, `&[T]` or `&T`; a `bool` parameter in a public signature; ownership taken and then cloned, or a borrow cloned internally to get ownership.
- Visibility: public fields that should be private, `Rc`, `RefCell` or `Arc` in public signatures, or third-party types leaking into the API.
- Missing standard traits: `Debug` on public types, `Display` on errors, `Default` next to a zero-argument `new()`, and `FromStr` instead of an ad-hoc `from_str` method.
- Naming: `get_` prefixes on getters, `as_`/`to_`/`into_` that don't match their cost and ownership, and `Manager`/`Service`/`Util` names.
- Shape: free functions that should be methods (PRX-SHAPE-01) and thin wrappers (PRX-SHAPE-02).
- Evolution: public enums or structs crossing crate boundaries that should be `#[non_exhaustive]`, or traits that should be sealed.
- Public structs missing `#[serde(deny_unknown_fields)]`, `#[validate(...)]` or `#[validate(nested)]` where they apply.

### Idiom and clarity

- Clones that exist only to satisfy the borrow checker.
- Check-then-unwrap (`if x.is_some() { x.unwrap() }`), and `match` where a combinator is clearer, or the reverse.
- String building with `+`, hand loops that are clearer as iterators, or iterator chains long enough to need a name (PRX-RUST-03).
- Multi-line conditions, scrutinees, guards or arms (PRX-FLOW-02) and misplaced `Err` arms (PRX-FLOW-03).
- `HashMap` iteration order leaking into output or tests.
- `#![deny(warnings)]` in source, `#[allow]` without a reason, and glob imports of external crates.
- Declaration order that breaks the [sorting rules](rust.md#sorting) within the changed scope.

### Documentation and tests

- Public items without `///` docs, and docs that restate the name.
- Missing `# Errors` or `# Panics` sections where they apply.
- Logic with no tests, tests that only restate constants, or inline test bodies where a dedicated test file belongs.

### Attribution

Adapted from the BeautifulRust `rust-review` skill (<https://github.com/morganlinton/BeautifulRust>, MIT; see [BeautifulRust-LICENSE](../BeautifulRust-LICENSE)), edited to follow this skill's rules.

## Commit messages

Draft one commit message covering **all uncommitted changes**: staged, unstaged and untracked files in every language, not only Rust. Draft only; don't stage, commit or push unless the user asks.

### Gather

```bash
git status --short
git diff HEAD --stat
git diff HEAD
git ls-files --others --exclude-standard
git log --format=%s -15
```

Read the diff, not just file names. Read untracked files that matter. Use `.wiki` plan IDs (such as `PWB-10A`) when the change completes or advances a plan phase.

### Subject line

`<type>(<optional scope>): <description>`

- **type** is exactly one of:

  | Type | Use for |
  | --- | --- |
  | `build` | Build system, dependencies, packaging |
  | `chore` | Maintenance that changes no product, test, doc or build behavior |
  | `ci` | CI configuration and scripts |
  | `docs` | Documentation, plans and skills prose only |
  | `feat` | A new capability or user-visible addition |
  | `fix` | A bug fix |
  | `perf` | A performance improvement |
  | `refactor` | A code change that neither fixes a bug nor adds a feature |
  | `revert` | Reverting an earlier commit (name it in the body) |
  | `test` | Adding or correcting tests only |

  When a change spans types, pick the one that describes its main purpose; mention the rest in the body.
- **scope** is optional: the area changed, such as a crate without its `acorn-` prefix (`web`, `schema`, `cli`) or a skill (`praxis`). Leave it out when the change spans many areas.
- **description** uses the imperative mood ("Add", "Rename", "Fix"; not "Added", "Adds" or "Adding"), says what the commit does, and does **not** end with a period. Follow the capitalization recent `git log` subjects use for the same type.
- Keep the subject to about 72 characters. A subject that needs a list of five things belongs in the body.

### Body

Optional, after one blank line. Wrap at about 72 characters. Explain what changed and why, in a few lines or short `- ` bullets grouped by area. Don't restate the diff line by line. Call out anything a reviewer must know: breaking changes (also add a `BREAKING CHANGE:` footer), renamed or removed paths, and checks run or skipped.

Append any trailers the session or repository requires (for example `Co-Authored-By:`) after the body.

### One-line messages

For `/praxis oneline`, gather and choose the type, scope and description exactly as above, but return only the subject line: no body, no trailers, no blank line. It must stand alone, so name the main change and keep it within about 72 characters. If the changes are too varied for one line to describe honestly, say so and offer one subject line per group, listing each group's files.

### Output

Return the message in one fenced `text` block, ready to paste or pass to `git commit -F -` (for a one-line message, `git commit -m`). If the changes are unrelated enough to deserve separate commits, say so and offer one message per group, listing each group's files.
