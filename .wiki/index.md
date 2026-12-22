# Gold planning portfolio

This portfolio contains 2 executable plans.

| Order | Plan | Status | Impact | Remaining outcome |
| ---: | --- | --- | --- | --- |
| 1 | [Replace midas with a Gold Rust CLI](features/midas-cli.md) | ready | high | Install the Rust command in Terminal images, then retire the shell script |
| 2 | [Verify image architecture builds](features/image-build-matrix.md) | ready | high | Establish Terminal, Notebook, and Gold build and smoke evidence |

## Portfolio review

- Last full review: 2026-12-22 at `98d26d8`, against planning rubric version 2.
- Evidence scope: both plans, the Dockerfiles, Makefile, provisioning scripts, `tools/midas` checks, local Docker contexts, and `my-shell-setup` at `a37773f`. No image was built. Live GitHub state was not checked because `gh` authentication failed.
- Unresolved blocker: no reachable arm64 Docker host is confirmed. This blocks MID-04 and IM-04 and, through them, MID-03 and IM-06.

### Top 10 priorities

| Rank | Plan | Next phase | Primary lock |
| ---: | --- | --- | --- |
| **1** | [Replace midas with a Gold Rust CLI](features/midas-cli.md) | MID-02 (ready) | Terminal image build |
| **2** | [Verify image architecture builds](features/image-build-matrix.md) | IM-01 (ready) | image build verification |

## Guides

The [feature index](features/index.md) is the nearest index. The [dependency network](plan-network.md) records actual gates, [execution lanes](parallel-execution.md) record write collisions, and the [progress note](progress.md) holds the latest execution handoff. After any wiki edit, run `python3 .agents/skills/planning/scripts/validate_wiki.py .`.
