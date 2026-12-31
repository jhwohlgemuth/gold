---
type: Plan
title: Verify the root variant of the Notebook image
description: Prove the separately tagged root Notebook image starts on the real Notebook base.
difficulty: low
impact: medium
package: [notebook]
tags: [docker, root, release, "os:linux"]
status: planned
created: "2026-12-31"
updated: "2026-12-31"
execution: phased
phase_budget_hours: 5
---

# Goal

Offer `ghcr.io/jhwohlgemuth/notebook:<version>-root` and `:latest-root`, which run the shell and every service as root. `<version>` and `latest` keep running as `nonroot`.

# Current evidence

- `Dockerfile.notebook-root` derives from the matching Notebook image, sets `HOME=/home/nonroot`, and ends as root. [ARCHITECTURE.md](../../ARCHITECTURE.md#build-targets) lists its build and publishing targets.
- The Jupyter service passes `--allow-root` only when it already runs as root. Credentials stay required.
- On 2026-12-31 the root image was built and started on a stand-in amd64 base: Debian trixie with s6-overlay 3.1.5.0, JupyterLab, Marimo, Verdaccio, code-server 4.106.3, and this repository's service files. It ran as uid 0, all four `/healthcheck` probes passed, and the base still ran and passed as `nonroot`.
- The stand-in used stubs for Homebrew and Conda. The published Notebook image could not be downloaded in that environment, so nothing has run on the real base, and the interactive zsh setup is untested as root.

# Boundaries and decisions

- The root image is a tag suffix on the `notebook` package, not a new package.
- Gold builds from the nonroot Notebook image. Root variants of Terminal and Gold are out of scope, as is publishing.

# Validation and acceptance criteria

- The root image reports uid 0 with `HOME=/home/nonroot`; the default Notebook image still reports `nonroot`.
- In the root image, code-server, Jupyter, Marimo, and Verdaccio pass `/healthcheck`.

# Execution phases

## NR-02 — Verify the root image on amd64

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: IM-02
- Exact write set: `docs/image-build-matrix.md`
- Primary integration lock: image build verification
- Outcome: Record the root image build and startup result on the real Notebook base.
- Focused validation: `make notebook-root-image-amd64`; start `notebook:latest-root` with throwaway `CODE_SERVER_PASSWORD` and `JUPYTER_PASSWORD` values, then run `id -u`, `/healthcheck`, and an interactive `zsh`; confirm `notebook:latest` still runs as `nonroot`.
- Handoff: Save the result and retire this plan when it passes.
