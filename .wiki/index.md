# Gold planning portfolio

This portfolio contains 3 executable plans.

| Order | Plan | Status | Impact | Remaining outcome |
| ---: | --- | --- | --- | --- |
| 1 | [Make Gold a one-command local application with midas](features/midas-cli.md) | ready | high | Ship a host helper that sets up and runs Gold, and replace the shell command in images |
| 2 | [Verify image architecture builds](features/image-build-matrix.md) | ready | high | Establish Terminal, Notebook, and Gold build and smoke evidence |
| 3 | [Verify the root variant of the Notebook image](features/notebook-root-image.md) | planned | medium | Record build and startup evidence on the real Notebook base |

## Portfolio review

- Last full review: 2026-12-22 at `98d26d8`, against planning rubric version 2. The midas plan was expanded the same day at `9c0e173`, at the owner's request, using the INDIGO helper plan as its model.
- Evidence scope: both plans, the Dockerfiles, Makefile, provisioning scripts, `tools/midas` checks, local Docker contexts, `my-shell-setup` at `a37773f`, the INDIGO helper source, and published image metadata. No image was built or run. Live GitHub state was not checked because `gh` authentication failed.
- Unresolved blockers:
  - No reachable arm64 Docker host is confirmed. This blocks MID-04 and IM-04 and, through them, MID-03, IM-06, MID-14, and MID-15.
  - Published images predate required credentials. MID-12 to MID-16 need owner authorization to publish corrected ones; MID-13, MID-15, and MID-16 also need hosts that are not confirmed.

### Top 10 priorities

| Rank | Plan | Next phase | Primary lock |
| ---: | --- | --- | --- |
| **1** | [Make Gold a one-command local application with midas](features/midas-cli.md) | MID-02 (ready) | Terminal image build |
| **2** | [Verify image architecture builds](features/image-build-matrix.md) | IM-01 (ready) | image build verification |
| **3** | [Verify the root variant of the Notebook image](features/notebook-root-image.md) | NR-02 (planned; needs IM-02) | image build verification |

## Guides

The [feature index](features/index.md) is the nearest index. The [dependency network](plan-network.md) records actual gates, [execution lanes](parallel-execution.md) record write collisions, and the [progress note](progress.md) holds the latest execution handoff. After any wiki edit, run `python3 .agents/skills/planning/scripts/validate_wiki.py .`.
