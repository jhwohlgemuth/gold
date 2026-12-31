# Implementation — root Notebook image (NR-01)

- Plan: [root Notebook image](features/notebook-root-image.md); active phase: none; state: NR-01 complete, NR-02 waiting for IM-02.
- Verified state: Hadolint 2.15.1, ShellCheck 0.11.0, and Checkov 3.2.471 pass as CI runs them; `make --dry-run` shows the expected tags; the root image starts on a stand-in base, as the plan records.
- Next action: after IM-02 passes, run NR-02 on the same host.

# Implementation — required-check enforcement (CI-03)

- Plan: retired; active phase: none; state: complete.
- Authorized scope: update GitHub ruleset 1365542 while preserving its other settings, verify enforcement, and reconcile contributor documentation and the portfolio.
- Local work: committed in `dd127ce` and merged to `main` through [PR #10](https://github.com/jhwohlgemuth/gold/pull/10) as `afafe24`.
- Budget: estimated less than one active hour of the two-hour maximum.

## Verified state

Contributor-facing evidence and maintenance steps are in [CONTRIBUTING.md](../.github/CONTRIBUTING.md#required-checks-on-main). The results below were recorded on 2026-11-12 UTC and have not been rechecked since.

- The active [main ruleset 1365542](https://github.com/jhwohlgemuth/gold/rules/1365542) gained one `required_status_checks` rule for `Shell validation`, `Dockerfile validation`, and `Configuration validation`, each from GitHub Actions integration ID 15368.
- `strict_required_status_checks_policy` is false, so branches need not be up to date before merging. GitHub returned `do_not_enforce_on_create: false`.
- A before/after comparison confirmed that the name, `~DEFAULT_BRANCH` targeting, empty exclude list, Active enforcement, CodeQL thresholds (`high_or_higher` / `errors`), deletion and non-fast-forward protections, and always-bypass entry for repository role ID 5 were unchanged.
- The effective rules for `main` listed exactly the three checks. GraphQL returned `isRequired: true` for each on [PR #9](https://github.com/jhwohlgemuth/gold/pull/9), and each concluded `SUCCESS` at `ad6d089`. No merge or bypass attempt was performed.

## Next action

None for CI-03. The next executable work is [MID-02](features/midas-cli.md); no later phase has been started or scheduled.
