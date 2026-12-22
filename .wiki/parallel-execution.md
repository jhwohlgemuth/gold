# Execution lanes

Each active phase holds its primary integration lock. Serialize phases that share a lock or whose exact write sets overlap.

| Plan | Phases | Primary lock |
| --- | --- | --- |
| [Midas CLI](features/midas-cli.md) | MID-02, MID-04 | Terminal image build |
| [Midas CLI](features/midas-cli.md) | MID-03 | dotfiles command distribution |
| [Image build matrix](features/image-build-matrix.md) | IM-01, IM-02, IM-03, IM-04, IM-06 | image build verification |
| [Image build matrix](features/image-build-matrix.md) | IM-05 | dotfiles command distribution |

- MID-02 and IM-05 are ready and can run in parallel; they write to different repositories.
- Run MID-02 and IM-01 serially, preferably MID-02 first: both build the same local Terminal tags, and MID-02 changes the image IM-01 verifies.
- Image verification phases share one build record, so run them one at a time even across hosts.

Inspect the current diff in each affected repository before starting work.
