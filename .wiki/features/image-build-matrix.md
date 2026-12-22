---
type: Plan
title: Verify image architecture builds
description: Prove the current architecture work builds and starts in the intended terminal, notebook, and Gold matrix.
difficulty: high
impact: high
package: [terminal, notebook, gold, my-shell-setup]
tags: [docker, arm64, amd64, release, "os:linux"]
status: ready
created: "2026-10-24"
updated: "2026-12-22"
execution: phased
phase_budget_hours: 5
---

# Goal

Record reproducible build and startup evidence before advertising the new architecture paths as publishable.

# Current evidence

- Commit `4235e12` added Terminal and Notebook amd64/arm64 targets, Gold amd64, architecture-specific s6 selection, Miniforge installation, and ARM64 .NET/PowerShell support. [ARCHITECTURE.md](../../ARCHITECTURE.md) lists the targets. No build or runtime pass of the current source is recorded, and `docs/image-build-matrix.md` does not exist yet.
- The registry lists `latest` images built on 2026-10-23: Terminal and Notebook for amd64 and arm64, and Gold for amd64. They predate `4235e12` and the credential requirement, so they are not evidence for current source. The code-server installer of that period downloaded the amd64 archive on every architecture, so the published arm64 Notebook probably contains an unusable code-server; it was not run.
- On 2026-12-22 the local `desktop-linux` context answered with an amd64 Docker 28.3.0 server, so amd64 work can start. Its builder also advertises arm64, but the host is x86-64 and no arm64 build was attempted.
- No arm64 host was confirmed. The configured `hawaii` context timed out and `kronk` rejected SSH authentication; their architectures are unknown. The `dante` and `vergil` builders seen on 2026-11-11 are not configured on this machine.
- Notebook arm64 cannot build as written: `Dockerfile.notebook` runs `install_code_server`, which since `my-shell-setup` commit `bd58345` exits with an error unless `uname -m` is `x86_64`, and which downloads only the amd64 archive.
- The Gold image reports `IMAGE=notebook`, so its `/healthcheck` skips Lean MCP until MID-05 lands. IM-03 must probe Lean MCP separately.
- Code-server and Jupyter refuse to start without supplied credentials, so Notebook and Gold health checks need them.

# Boundaries and decisions

- Verify the committed architecture changes. Record failures before proposing repairs; a failure requiring product edits becomes a separate bounded repair phase with an exact write set. Publishing is outside this plan.
- Run each image on a host of its target platform. An advertised or emulated platform is not runtime evidence.
- Each `make` target rebuilds its base images without cache, and both architectures share local tags. Record image IDs before building the other platform on the same host.
- Changes to `Dockerfile.terminal`, including MID-02, make earlier Terminal, Notebook, and Gold results stale; MID-05 does the same for Notebook and Gold. Prefer landing both first; they are not prerequisites.

# Validation and acceptance criteria

- Each documented architecture target produces an image for its named platform.
- Terminal and Notebook start on amd64 and arm64; Gold starts on amd64; service health and one representative tool command are recorded for each.
- `docs/image-build-matrix.md` records builder, command, digest or local image ID, result, and any limitation. A failed row remains explicit.

# Execution phases

## IM-01 — Verify Terminal on amd64

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `docs/image-build-matrix.md`
- Primary integration lock: image build verification
- Outcome: Record the Terminal amd64 build and shell smoke result, including s6 and PowerShell availability.
- Focused validation: `make terminal-image-amd64`, then start the image and run `pwsh --version`.
- Handoff: Save command, builder, image ID, and result; make IM-02 ready only when the image passes.

## IM-02 — Verify Notebook on amd64

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: IM-01
- Exact write set: `docs/image-build-matrix.md`
- Primary integration lock: image build verification
- Outcome: Record Notebook amd64 build, service startup, and Miniforge installation results.
- Focused validation: `make notebook-image-amd64`; start the image with throwaway `CODE_SERVER_PASSWORD` and `JUPYTER_PASSWORD` values, then run `/healthcheck` and `~/miniconda3/bin/mamba --version`.
- Handoff: Save the result and make IM-03 ready when the image passes.

## IM-03 — Verify Gold amd64 inheritance

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: IM-02
- Exact write set: `docs/image-build-matrix.md`
- Primary integration lock: image build verification
- Outcome: Record whether Gold builds from the Notebook image and starts its Lean MCP service on amd64.
- Focused validation: `make gold-image-amd64`; start the image with throwaway service credentials, then run `/healthcheck` plus a Lean MCP endpoint probe.
- Handoff: Save the result. Retire this plan only when every required row passes, including arm64.

## IM-04 — Verify Terminal on arm64

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: a reachable arm64 Docker host (none was confirmed on 2026-12-22)
- Exact write set: `docs/image-build-matrix.md`
- Primary integration lock: image build verification
- Outcome: Record the Terminal arm64 build and shell smoke result, including s6 and PowerShell availability.
- Focused validation: `make terminal-image-arm64` on the arm64 host, then start the image and run `pwsh --version`.
- Handoff: Save command, builder, image ID, and result.

## IM-05 — Support arm64 in the code-server installer

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `my-shell-setup/gold/install_code_server`, `my-shell-setup/gold/README.md`
- Primary integration lock: dotfiles command distribution
- Outcome: The installer selects the code-server archive matching Linux x86-64 or arm64 and still rejects other hosts.
- Focused validation: Run `make check-gold` in `my-shell-setup`; exercise both architectures and one rejected host with a stubbed `uname`, and confirm each extracted binary's architecture.
- Handoff: Record the `my-shell-setup` commit. Images use it only once it is on that repository's `main`.

## IM-06 — Verify Notebook on arm64

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: IM-04 and IM-05, with the IM-05 change on `my-shell-setup` `main`
- Exact write set: `docs/image-build-matrix.md`
- Primary integration lock: image build verification
- Outcome: Record Notebook arm64 build, service startup, and Miniforge installation results.
- Focused validation: `make notebook-image-arm64` on the arm64 host, then repeat the IM-02 startup checks there.
- Handoff: Save the result. Retire this plan only when every required row passes.
