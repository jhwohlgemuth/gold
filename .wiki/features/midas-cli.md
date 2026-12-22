---
type: Plan
title: Replace midas with a Gold Rust CLI
description: Package Gold's Rust midas CLI in images and retire the shell script.
difficulty: medium
impact: high
package: [gold, my-shell-setup]
tags: [rust, cli, dotfiles, migration, "os:linux", amd64, arm64]
status: ready
created: "2026-10-24"
updated: "2026-12-22"
execution: phased
phase_budget_hours: 5
---

# Goal

Ship the Rust `midas` in the Terminal image, then remove the shell implementation from `my-shell-setup`.

# Current evidence

- The standalone `tools/midas` crate implements `update`, `gold`, `opencode`, and `GOLD_DOTFILES`. It rejects a dirty checkout, pulls with `--ff-only`, and reports Git or Stow failures. On 2026-12-22 at `98d26d8`, its six integration tests passed on Linux amd64 in a `rustlang/rust:nightly` container; `cargo fmt --check` and Clippy with warnings denied passed on Windows.
- No Dockerfile references `midas`. `Dockerfile.terminal` runs the hosted dotfiles installer; Rust is installed only later, in `Dockerfile`. `.dockerignore` does not exclude `tools/midas/target`.
- At `my-shell-setup` commit `a37773f`, `gold/midas` still discards tracked edits with `git checkout -- .`. Its only other mention in tracked files is the formatting list in `Makefile`; no README documents the command.
- That repository's `install.sh` stows `gold` into `/usr/local/bin`, while the Rust CLI restows it into `~/.local/bin`. The Terminal image puts `~/.local/bin` after `/usr/local/bin` on `PATH`. The bytes of the hosted installer were not compared with `install.sh`.

# Boundaries and decisions

- Compile in a separate build stage for the target platform and copy only the binary to `/usr/local/bin/midas`. Remove the stowed link first so the copy cannot write through it into the dotfiles checkout.
- Until MID-03 lands, restowing `gold` into `/usr/local/bin` can conflict with the installed binary, and `midas update` can link the shell script into `~/.local/bin`, where the binary still takes precedence.
- Retire the shell script only after the image exposes the Rust command on both architectures.

# Validation and acceptance criteria

- The installed CLI updates a clean checkout, refuses a dirty checkout without changing it, reports Git or Stow failure, and preserves the command arguments documented in `tools/midas/README.md`.
- The Terminal image contains the CLI on amd64 and arm64 and runs it without a Rust toolchain.
- `my-shell-setup` no longer installs the shell `midas`.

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
- Handoff: Record the Gold commit supplying the replacement in the `my-shell-setup` change, then retire this plan.
