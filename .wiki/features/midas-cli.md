---
type: Plan
title: Make Gold a one-command local application with midas
description: Grow the Rust midas CLI into a prebuilt helper that diagnoses the host and manages a Gold container, and replace the shell midas inside the images.
difficulty: high
impact: high
package: [midas, gold, my-shell-setup]
tags: [cli, onboarding, rust, configuration, distribution, dotfiles, migration, amd64, arm64, "os:windows", "os:linux", "os:macos"]
status: ready
created: "2026-10-24"
updated: "2026-12-22"
execution: phased
phase_budget_hours: 5
---

# Make Gold a one-command local application with midas

## Outcome

A user can install one prebuilt `midas` executable, run `midas setup` and
`midas start`, open VS Code or JupyterLab, inspect status or logs, and stop Gold
without knowing `docker run` flags, port mappings, container paths, or shell
syntax. Windows, Linux, and macOS use the same commands and configuration.
Platform limits appear in `midas doctor` and in JSON status, not as unexplained
subprocess failures.

The same command replaces the shell `midas` inside the Terminal, Notebook, and
Gold images, where it keeps updating dotfiles.

Portability is a first-order requirement: every dependency choice is subordinate
to the [portability contract](#portability-contract).

## Current evidence

Reviewed 2026-12-22 at `9c0e173`.

**Built and tested.** `tools/midas` implements only `update`, `gold` (an alias of
`update`), `opencode`, and `GOLD_DOTFILES`. It rejects a dirty checkout, pulls
with `--ff-only`, and reports Git or Stow failures. Its six integration tests
passed on Linux amd64; they are compiled only on Unix. Formatting and Clippy with
warnings denied passed on Windows. Its only direct dependency is `clap`. No host
lifecycle command, helper CI job, or release exists.

**Not in the images yet.** No Dockerfile references `midas`. `Dockerfile.terminal`
runs the hosted dotfiles installer; Rust is installed only later, in `Dockerfile`.
`.dockerignore` does not exclude `tools/midas/target`. At `my-shell-setup` commit
`a37773f`, the shell `gold/midas` still discards tracked edits with
`git checkout -- .`; its only other mention in tracked files is in `Makefile`.

**Published images block the advertised path.** Registry metadata was read on
2026-12-22; no image was run.

- Every `latest` image was built on 2026-10-23, before required credentials landed
  in `03de46e` and `5bfafd8`. The code-server start script of that period
  defaulted to the password `password`.
- Gold is published for amd64 only, at 5.8 GB compressed. Terminal and Notebook
  also list arm64.
- The published Gold image has `IMAGE=notebook`: `Dockerfile` declares
  `ARG IMAGE=gold` but no matching `ENV`. `/healthcheck` therefore takes the
  Notebook branch and never probes the Lean MCP service.
- Current source still starts Marimo with the password `password` when only
  `CODE_SERVER_PASSWORD_HASH` is supplied.

**The documented manual path** is one `docker run` with `--privileged`, ports
published on every interface, and no volume, so removing the container deletes the
user's work. The README says `--privileged` is needed for Apptainer inside the
container.

**Design source.** This plan adapts the INDIGO helper plan. That checkout holds a
helper in `crates/indigo-cli`, uncommitted on top of its `0abef08`. Its plan
records 61 passing tests; they were not rerun for this review.

## User contract

First run:

```text
midas doctor
midas setup
midas start
midas open
```

Routine operation:

```text
midas status
midas logs --follow
midas stop
```

| Command | Contract |
| --- | --- |
| `midas doctor [--format text\|json]` | Read-only diagnosis of the host, Docker, image availability, ports, and storage, with one recommended action per failure. |
| `midas setup [--image gold\|notebook] [--yes] [--force]` | Choose a qualified image and ports, write the configuration transactionally, and report what will run, including the download size. Start nothing. |
| `midas start [--wait DURATION] [--recreate]` | Create or restart the container and finish only after the container's health check passes. |
| `midas status [--format text\|json]` | Distinguish not created, stopped, starting, ready, degraded, and failed. |
| `midas logs [--follow]` | Show bounded recent container logs; follow only when requested. |
| `midas open [code\|jupyter\|marimo]` | Open a loopback service after verifying it is ready; default to `code`. |
| `midas stop` | Stop the container; keep it, its volume, and the configuration. |
| `midas completions SHELL` | Generate Bash, Fish, PowerShell, or Zsh completions from the Clap command tree. |
| `midas update` (alias `gold`), `midas opencode` | Unchanged dotfiles commands for a machine or container that has the checkout, Git, and Stow. |

Global options are `--config PATH`, `--offline`, `--quiet`, and `--verbose`. Docker
terms may appear under `--verbose`, not as the primary explanation. Lifecycle
commands refuse to run inside a Gold container and say to run them on the host.

Volume deletion, image publication, arbitrary Docker arguments, and automatic
repair are excluded from the first release.

## Configuration and credentials

Users need no Gold checkout, so configuration is per user and not discovered from
the working directory. `midas setup` writes one `gold.env` in the platform's
configuration folder: `%APPDATA%\gold`, `$XDG_CONFIG_HOME/gold` (default
`~/.config/gold`), or `~/Library/Application Support/gold`.

- It uses the image's `KEY=value` names, such as `CODE_SERVER_PORT` and
  `JUPYTER_PORT`, plus keys for image and tag. It is parsed as data into a typed
  configuration, never executed. Unknown or duplicate keys and invalid values fail
  before any subprocess starts.
- Precedence is command-line options, then `--config PATH` in place of the per-user
  file, then built-in defaults. Ambient variables cannot silently override
  settings; credentials are the only container settings read from the environment.
- Writes go to a sibling temporary file, are validated, then replace the original
  atomically. An existing file is kept unless `--force` is given.
- `CODE_SERVER_PASSWORD` and `JUPYTER_PASSWORD` come from the environment or a
  hidden prompt when a container is created. `midas` passes them to Docker by
  variable name, never as argument values, and never writes them to its
  configuration, output, or logs. Docker keeps them in the container's settings,
  readable by anyone who can use that Docker engine, so later starts need no
  prompt. Changing them requires `--recreate`.
- The first release does not accept password hashes. The documented `docker run`
  path still does.

## Container contract

- The container is named `gold` and labeled as managed by `midas`. An existing
  `gold` container without that label is reported and left alone.
- Ports are published on `127.0.0.1` only: code-server 1337, JupyterLab 13337,
  Marimo 13338, Verdaccio 4873, and, for the Gold image, Lean MCP 11005. The two
  passwords do not cover Verdaccio or Lean MCP.
- The named volume `gold-dev` is mounted at `/home/nonroot/dev`, so work there
  survives recreation. `--recreate` warns that other container files are lost and
  asks for confirmation.
- The container is not privileged. Apptainer users keep the documented manual path.
- Each `midas` release pins an image tag. `latest` is never the default.

## Portability contract

| Target | Linkage | Runs on |
| --- | --- | --- |
| `x86_64-unknown-linux-musl` | Fully static | x86_64 Linux of any libc, including Alpine and WSL2 |
| `aarch64-unknown-linux-musl` | Fully static | ARM64 Linux of any libc |
| `x86_64-pc-windows-gnu` | GNU runtime linked statically; Windows system DLLs only | x86_64 Windows without a redistributable |
| `aarch64-apple-darwin` | macOS system libraries only | Apple Silicon |
| `x86_64-apple-darwin` | macOS system libraries only | Intel Macs |

- Dependencies compile no C or C++, link no third-party native library, and bring
  no TLS stack. An exception requires an owner decision here.
- Code-server, JupyterLab, and Verdaccio use self-signed HTTPS, so `midas` does not
  probe them itself. Readiness runs `/healthcheck` through `docker exec` and uses
  its exit status. Image pulls stay in Docker.
- Operating-system differences live under `platform/`, selected by target OS. No
  command relies on a shell or Unix tools, except `update` and `opencode`, which
  need Git and Stow.
- CI builds all five targets and checks their linkage on every helper change.
- Windows ARM64, 32-bit, and BSD targets are outside the first release.

## Architecture

```mermaid
flowchart LR
    Main[Thin main.rs] --> Cli[Clap command model]
    Cli --> Dispatch[Command dispatch]
    Dispatch --> Config[Typed configuration]
    Dispatch --> Doctor[Read-only diagnostics]
    Dispatch --> Lifecycle[Lifecycle commands]
    Dispatch --> Dotfiles[update and opencode]
    Doctor --> Process[Bounded process runner]
    Lifecycle --> Process
    Dotfiles --> Process
    Process --> Docker[Docker CLI]
    Process --> Tools[Git and Stow]
    Lifecycle --> Platform[Windows / Linux / macOS adapter]
```

Keep the single `tools/midas` package with logic in `lib.rs` and a thin `main.rs`.
Put arguments in `cli.rs`, commands under `commands/`, and child processes in
`process.rs` behind a trait, so tests need no Docker, browser, or network. Keep
the crate's existing lints and follow the
[praxis skill](../../.agents/skills/praxis/SKILL.md).

| Source | Mode | midas use |
| --- | --- | --- |
| `acorn-cmd` 0.9.0 from crates.io | Leverage | Pin `=0.9.0` with default features off for bounded, cancellable child processes. |
| INDIGO `process.rs`, `error.rs`, `machine.rs`, `platform/` | Emulate | Runner trait, exit-code map, output control, and OS selection. |
| INDIGO `config.rs`, `commands/doctor.rs`, `commands/setup.rs` | Emulate | Env parsing, atomic writes, and typed findings. Drop project discovery, model, and accelerator logic. |
| INDIGO `.cargo/config.toml`, `scripts/check-cli-portability.sh`, `cli.yml`, packaging and installer scripts | Emulate | Same targets, linkage check, and release flow, renamed for `midas`. |
| INDIGO `compose.rs`, `model.rs`, `readiness.rs`; the `acorn` program | Not used | Gold has no Compose file or model, and readiness comes from `/healthcheck`. |

## Platform behavior

| Host | Default image | Required acceptance |
| --- | --- | --- |
| Windows x86_64 with Docker Desktop | Gold amd64 | Health check, browser open, stop/restart preservation |
| Linux x86_64 | Gold amd64 | Same, from the static binary |
| Linux ARM64 | Notebook arm64 | Same, with a clear notice that Gold's Rust, proof tools, and Lean MCP are absent |
| Apple Silicon macOS | Notebook arm64 | Same as Linux ARM64 |
| Intel macOS | Gold amd64 | Same as Linux x86_64 |

Select only an image that is published for the host's architecture and has recorded
acceptance. Otherwise `doctor` reports the gap and `start` refuses. Never build an
image locally or fall back to emulation. The first release supports Docker; Podman
users keep the documented manual path.

## Process, output, and failure policy

- Spawn programs with argument arrays, never a shell string. Give Docker discovery,
  image pull, start, health, and stop operations separate documented time limits.
- Ctrl-C cancels cooperatively and leaves the container inspectable.
- With `--format json`, standard output holds one document with a
  `schema_version`. Progress and errors go to standard error.
- Exit codes match INDIGO: 0 success, 2 usage, 69 missing prerequisite, 70 failed
  operation, 78 invalid configuration, 130 interrupted.
- Report container started, health check passed, and browser opened as separate
  facts. Succeed only when the requested outcome is true.

## Dotfiles boundaries

- Compile the image copy in a separate build stage and copy only the binary to
  `/usr/local/bin/midas`. Remove the stowed link first so the copy cannot write
  through it into the dotfiles checkout.
- `my-shell-setup/install.sh` stows `gold` into `/usr/local/bin`, while the Rust CLI
  restows it into `~/.local/bin`, which comes later on the image's `PATH`. Until
  MID-03 lands, rerunning that installer can conflict with the installed binary,
  and `midas update` can link the shell script into `~/.local/bin`. The hosted
  installer's bytes were not compared with `install.sh`.
- Retire the shell script only after the image exposes the Rust command on both
  architectures. Host installers must not overwrite a stowed `midas` link.

## Acceptance criteria

- A new user on each advertised platform installs `midas` without a Rust
  toolchain and reaches a healthy, password-protected Gold or Notebook container
  with `midas setup` and `midas start`.
- `setup` is transactional and keeps existing settings without `--force`. Files in
  the container's `~/dev` survive stop, restart, and `--recreate`.
- No Gold port is published beyond loopback, and no password appears in arguments,
  files written by `midas`, output, or logs.
- Help, text, JSON, exit codes, and completions are regression-tested. All five
  targets pass the linkage check.
- Releases carry checksums and provenance; installers verify them and need no
  administrator access.
- `update`, `gold`, and `opencode` keep their documented behavior. The Terminal
  image contains the CLI on amd64 and arm64 and runs it without a Rust toolchain.
  `my-shell-setup` no longer installs the shell `midas`.
- The README's primary path is install, `midas setup`, and `midas start`; the
  `docker run` path remains available for advanced use.

# Execution phases

## MID-02 — Package the CLI in the Terminal image

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `Dockerfile.terminal`, `.dockerignore`, `tools/midas/README.md`
- Primary integration lock: Terminal image build
- Outcome: The Terminal image builds the CLI in a separate stage and replaces the stowed command after dotfiles setup.
- Focused validation: `hadolint Dockerfile.terminal` and `make terminal-image-amd64`; in the image, confirm `/usr/local/bin/midas` is a regular file, `command -v midas` resolves to it, and `midas --help` succeeds.
- Handoff: Record the installed path and amd64 image ID in `tools/midas/README.md`; MID-04 then needs only an arm64 host.

## MID-04 — Verify the packaged CLI on arm64

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: MID-02; a reachable arm64 Docker host (none was confirmed on 2026-12-22)
- Exact write set: `tools/midas/README.md`
- Primary integration lock: Terminal image build
- Outcome: Record that the arm64 Terminal image contains and runs the CLI.
- Focused validation: `make terminal-image-arm64` on the arm64 host, then repeat the MID-02 image checks there.
- Handoff: Record the arm64 image ID and make MID-03 ready.

## MID-03 — Retire the shell script

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-02 and MID-04
- Exact write set: `my-shell-setup/gold/midas`, `my-shell-setup/Makefile`
- Primary integration lock: dotfiles command distribution
- Outcome: Remove the shell implementation and its formatting-list entry.
- Focused validation: Run `make check` in `my-shell-setup`; stow `gold` into temporary directories and confirm that no `midas` link is created.
- Handoff: Record the Gold commit supplying the replacement in the `my-shell-setup` change.

## MID-05 — Make Gold's health and password contract reliable

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `Dockerfile`, `config/marimo/service/run`, `README.md`
- Primary integration lock: Gold image services
- Outcome: The Gold image identifies itself as `gold`, so `/healthcheck` covers Lean MCP, and Marimo refuses to start without `CODE_SERVER_PASSWORD` instead of using a default.
- Focused validation: `hadolint Dockerfile`; `shellcheck --shell=bash config/marimo/service/run`; `make gold-image-amd64`; `/healthcheck` passes with throwaway passwords and fails when Lean MCP is stopped; Marimo does not listen when only hashes are supplied.
- Handoff: Record the image ID. Publishing a corrected image needs separate owner authorization.

## MID-06 — Split midas into a testable command structure

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `tools/midas/Cargo.toml`, `tools/midas/Cargo.lock`, `tools/midas/src/main.rs`, `tools/midas/src/lib.rs`, `tools/midas/src/cli.rs`, `tools/midas/src/error.rs`, `tools/midas/src/process.rs`, `tools/midas/src/commands/mod.rs`, `tools/midas/src/commands/update.rs`, `tools/midas/tests/cli.rs`, `tools/midas/tests/process.rs`
- Primary integration lock: midas crate
- Outcome: Existing commands run through one bounded process runner with the documented exit codes and otherwise unchanged behavior.
- Focused validation: `cargo test --locked --manifest-path tools/midas/Cargo.toml` on Linux and Windows, formatting, and Clippy with warnings denied; the existing dotfiles tests still pass on Linux.
- Handoff: Record the runner interface and dependency list; make MID-07 ready.

## MID-07 — Add configuration and setup

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-06
- Exact write set: `tools/midas/Cargo.toml`, `tools/midas/Cargo.lock`, `tools/midas/src/lib.rs`, `tools/midas/src/cli.rs`, `tools/midas/src/config.rs`, `tools/midas/src/commands/mod.rs`, `tools/midas/src/commands/setup.rs`, `tools/midas/tests/config.rs`, `tools/midas/tests/setup.rs`
- Primary integration lock: midas crate
- Outcome: `midas setup` writes a validated per-user `gold.env` transactionally and starts nothing.
- Focused validation: Tests for parsing, precedence, invalid keys, interrupted writes, `--force`, and per-OS paths; confirm that no password is written.
- Handoff: Record the accepted keys and defaults; make MID-08 ready.

## MID-08 — Add doctor and platform detection

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-07
- Exact write set: `tools/midas/Cargo.toml`, `tools/midas/Cargo.lock`, `tools/midas/src/lib.rs`, `tools/midas/src/cli.rs`, `tools/midas/src/platform/mod.rs`, `tools/midas/src/platform/linux.rs`, `tools/midas/src/platform/macos.rs`, `tools/midas/src/platform/windows.rs`, `tools/midas/src/commands/mod.rs`, `tools/midas/src/commands/doctor.rs`, `tools/midas/src/commands/setup.rs`, `tools/midas/tests/doctor.rs`, `tools/midas/tests/platform.rs`
- Primary integration lock: midas crate
- Outcome: `midas doctor` reports typed findings as text or JSON without changing the host, and setup selects only qualified images.
- Focused validation: Fake-runner tests for missing or stopped Docker, busy ports, low storage, an unlabeled `gold` container, every platform row, and the JSON schema; run it on the current Windows host.
- Handoff: Record the finding vocabulary; make MID-09 ready when MID-05 is also complete.

## MID-09 — Add start, status, and stop

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-05 and MID-08
- Exact write set: `tools/midas/Cargo.toml`, `tools/midas/Cargo.lock`, `tools/midas/src/lib.rs`, `tools/midas/src/cli.rs`, `tools/midas/src/container.rs`, `tools/midas/src/commands/mod.rs`, `tools/midas/src/commands/start.rs`, `tools/midas/src/commands/status.rs`, `tools/midas/src/commands/stop.rs`, `tools/midas/tests/lifecycle.rs`
- Primary integration lock: midas crate
- Outcome: The three commands implement the container contract and report each lifecycle state accurately.
- Focused validation: Fake-runner tests for every state, cancellation, mismatched settings, and the unlabeled container; assert that passwords never appear in arguments; run one start, restart, `--recreate`, and stop cycle against the MID-05 image.
- Handoff: Record the state vocabulary and run evidence; make MID-10 ready.

## MID-10 — Add logs, open, and completions

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-09
- Exact write set: `tools/midas/Cargo.toml`, `tools/midas/Cargo.lock`, `tools/midas/src/cli.rs`, `tools/midas/src/commands/mod.rs`, `tools/midas/src/commands/logs.rs`, `tools/midas/src/commands/open.rs`, `tools/midas/src/commands/completions.rs`, `tools/midas/tests/help.rs`, `tools/midas/tests/open.rs`, `tools/midas/README.md`
- Primary integration lock: midas crate
- Outcome: The first-release command set is complete and its help is regression-tested.
- Focused validation: Contract tests for help and completions; fake-runner tests that `open` refuses an unready service and explains the self-signed certificate warning; one real `logs --follow` interrupted with Ctrl-C.
- Handoff: Document the commands in `tools/midas/README.md`.

## MID-11 — Build and check every portable target in CI

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-06; owner authorization to push the branch so hosted runners can run
- Exact write set: `.cargo/config.toml`, `.github/workflows/midas.yml`, `Makefile`, `scripts/check-midas-portability.sh`
- Primary integration lock: midas release build
- Outcome: Each helper change runs the tests, builds all five targets, and fails on a linkage or dependency violation.
- Focused validation: Run the linkage check locally on the Linux and Windows builds and on a rejected dynamic fixture; a hosted run passes on Linux, Windows, and macOS, including `midas --version` in Alpine and an old-glibc container.
- Handoff: Record the run URL, linkage reports, and binary sizes.

## MID-12 — Qualify Windows x86_64

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: MID-05, MID-10, and MID-11; owner authorization to publish a corrected Gold amd64 image
- Exact write set: `tools/midas/src/platform/windows.rs`, `tools/midas/tests/platform.rs`, `docs/midas-acceptance.md`
- Primary integration lock: midas platform acceptance
- Outcome: The CI-built Windows binary completes doctor, setup, start, open, status, and stop, and preserves the container's `~/dev` across restart and recreation.
- Focused validation: Run that sequence with the published image on the current Windows Docker Desktop host; confirm loopback-only ports.
- Handoff: Record binary, image, and host identities, timings, and preserved-file hashes.

## MID-13 — Qualify Linux x86_64

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: MID-05, MID-10, and MID-11; a Linux x86_64 host with Docker; owner authorization to publish a corrected Gold amd64 image
- Exact write set: `tools/midas/src/platform/linux.rs`, `tools/midas/tests/platform.rs`, `docs/midas-acceptance.md`
- Primary integration lock: midas platform acceptance
- Outcome: The static x86_64 binary completes the MID-12 sequence on Linux.
- Focused validation: Run the sequence there with the published image, including volume ownership under a native Docker engine.
- Handoff: Record the same identities and results as MID-12.

## MID-14 — Qualify Linux ARM64

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: MID-05, MID-10, MID-11, and IM-06; a Linux ARM64 host with Docker; owner authorization to publish a corrected Notebook arm64 image
- Exact write set: `tools/midas/src/platform/linux.rs`, `tools/midas/tests/platform.rs`, `docs/midas-acceptance.md`
- Primary integration lock: midas platform acceptance
- Outcome: The static ARM64 binary selects Notebook, explains what it lacks, and completes the MID-12 sequence.
- Focused validation: Run the sequence there with the published Notebook arm64 image.
- Handoff: Record the same identities and results as MID-12.

## MID-15 — Qualify Apple Silicon macOS

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: MID-05, MID-10, MID-11, and IM-06; an Apple Silicon Mac with Docker Desktop; owner authorization to publish a corrected Notebook arm64 image
- Exact write set: `tools/midas/src/platform/macos.rs`, `tools/midas/tests/platform.rs`, `docs/midas-acceptance.md`
- Primary integration lock: midas platform acceptance
- Outcome: The Apple Silicon binary selects Notebook and completes the MID-12 sequence.
- Focused validation: Run the sequence there with the published Notebook arm64 image.
- Handoff: Record the same identities and results as MID-12.

## MID-16 — Qualify Intel macOS

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: MID-05, MID-10, and MID-11; an Intel Mac with Docker Desktop; owner authorization to publish a corrected Gold amd64 image
- Exact write set: `tools/midas/src/platform/macos.rs`, `tools/midas/tests/platform.rs`, `docs/midas-acceptance.md`
- Primary integration lock: midas platform acceptance
- Outcome: The Intel binary selects Gold amd64 and completes the MID-12 sequence.
- Focused validation: Run the sequence there with the published image.
- Handoff: Record the same identities and results as MID-12.

## MID-17 — Publish verified binaries and per-user installers

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-12, MID-13, MID-14, MID-15, and MID-16; owner authorization to publish a release
- Exact write set: `.github/workflows/midas.yml`, `Makefile`, `scripts/package-midas.sh`, `scripts/install-midas.ps1`, `scripts/install-midas.sh`, `scripts/test-install-midas.ps1`, `scripts/test-install-midas.sh`, `docs/midas-release.md`
- Primary integration lock: midas release build
- Outcome: A tagged release publishes the five checked binaries with checksums, SBOM, and provenance, plus per-user installers that verify them.
- Focused validation: Test-tag dry run; linkage check on the archives; clean install, upgrade, and uninstall; rejection of a tampered archive and of a destination that is a stowed link.
- Handoff: Record artifact names, digests, provenance, the pinned image tag, and rollback steps.

## MID-18 — Make midas the primary documented path

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: MID-17
- Exact write set: `README.md`, `ARCHITECTURE.md`, `tools/midas/README.md`
- Primary integration lock: onboarding documentation
- Outcome: The README leads with install, `midas setup`, and `midas start`, and keeps `docker run` as the advanced path with loopback ports and a volume.
- Focused validation: Follow the README from clean state on Windows, Linux, and macOS; check links and commands.
- Handoff: Keep acceptance evidence in `docs/midas-acceptance.md`; retire this plan when every criterion passes.
