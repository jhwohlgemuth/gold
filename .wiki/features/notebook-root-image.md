---
type: Plan
title: Publish a root variant of the Notebook image
description: Add a separately tagged Notebook image that runs as root while nonroot stays the default.
difficulty: low
impact: medium
package: [notebook]
tags: [docker, root, release, "os:linux"]
status: ready
created: "2026-12-31"
updated: "2026-12-31"
execution: phased
phase_budget_hours: 5
---

# Goal

Offer `ghcr.io/jhwohlgemuth/notebook:<version>-root` and `:latest-root`, which run the shell and every service as root. `<version>` and `latest` keep running as `nonroot`.

# Current evidence

- `Dockerfile.notebook` ends with `USER nonroot`, and Terminal, Notebook, and Gold have no root variant.
- Conda, Jupyter settings, certificates, and Verdaccio live under `/home/nonroot`. The service scripts find them through `$HOME`, which Docker sets to `/root` for a root user unless the image declares it. Running the current image with `--user root` therefore cannot start Jupyter or Marimo.
- Jupyter refuses to run as root without `--allow-root`.
- Hadolint DL3002 and Checkov CKV_DOCKER_8 reject a final root user, and both checks are required on `main`.

# Boundaries and decisions

- Build a thin `Dockerfile.notebook-root` from the matching Notebook image, so the two share layers and cannot drift.
- Use a tag suffix on the existing `notebook` package, not a new package.
- Declare `HOME=/home/nonroot` in the root image instead of moving files to `/root`.
- Pass `--allow-root` in the Jupyter service only when it already runs as root. Credentials stay required.
- Suppress the two root-user rules inline in the new Dockerfile only, with a reason.
- Gold continues to build from the nonroot Notebook image. Root variants of Terminal and Gold are out of scope, as is publishing.

# Validation and acceptance criteria

- The root image reports uid 0 with `HOME=/home/nonroot`; the default Notebook image still reports `nonroot`.
- In the root image, code-server, Jupyter, Marimo, and Verdaccio pass `/healthcheck`.
- Local, multiarch, ORNL, and push targets exist, and `make push-all` includes the root tags.
- The three required CI checks pass.

# Execution phases

## NR-01 — Add the root image and its targets

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `Dockerfile.notebook-root`, `config/jupyter/service/run`, `Makefile`, `.github/workflows/validate.yml`, `.github/agents/release.yml`, `.github/CONTRIBUTING.md`, `README.md`, `ARCHITECTURE.md`, `AGENTS.md`
- Primary integration lock: Notebook image services
- Outcome: The root image can be built, tagged, and pushed separately, with nonroot tags unchanged.
- Focused validation: Hadolint, ShellCheck, and Checkov as CI runs them; `make --dry-run` for each new target; start the root image on a base with s6 and Jupyter.
- Handoff: Record the results and leave NR-02 waiting for a verified Notebook image.

## NR-02 — Verify the root image on amd64

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: NR-01, IM-02
- Exact write set: `docs/image-build-matrix.md`
- Primary integration lock: image build verification
- Outcome: Record the root image build and startup result on the real Notebook base.
- Focused validation: `make notebook-root-image-amd64`; start `notebook:latest-root` with throwaway `CODE_SERVER_PASSWORD` and `JUPYTER_PASSWORD` values, then run `id -u` and `/healthcheck`; confirm `notebook:latest` still runs as `nonroot`.
- Handoff: Save the result and retire this plan when it passes.
