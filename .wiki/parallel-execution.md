# Execution lanes

Each active phase holds its primary integration lock. Serialize phases that share a lock or whose exact write sets overlap.

| Plan | Phases | Primary lock |
| --- | --- | --- |
| [Midas CLI](features/midas-cli.md) | MID-02, MID-04 | Terminal image build |
| [Midas CLI](features/midas-cli.md) | MID-03 | dotfiles command distribution |
| [Midas CLI](features/midas-cli.md) | MID-05 | Gold image services |
| [Midas CLI](features/midas-cli.md) | MID-06, MID-07, MID-08, MID-09, MID-10 | midas crate |
| [Midas CLI](features/midas-cli.md) | MID-11, MID-17 | midas release build |
| [Midas CLI](features/midas-cli.md) | MID-12, MID-13, MID-14, MID-15, MID-16 | midas platform acceptance |
| [Midas CLI](features/midas-cli.md) | MID-18 | onboarding documentation |
| [Image build matrix](features/image-build-matrix.md) | IM-01, IM-02, IM-03, IM-04, IM-06 | image build verification |
| [Image build matrix](features/image-build-matrix.md) | IM-05 | dotfiles command distribution |
| [Root Notebook image](features/notebook-root-image.md) | NR-01 | Notebook image services |
| [Root Notebook image](features/notebook-root-image.md) | NR-02 | image build verification |

- Ready now: MID-02, MID-05, MID-06, IM-01, IM-05, and NR-01. MID-06, IM-05, and one image phase can run in parallel.
- Run MID-02, MID-05, and IM-01 one at a time on a host, preferably in that order: their builds replace the same local image tags, and MID-02 changes the image IM-01 verifies.
- MID-02, MID-04, MID-10, and MID-18 all edit `tools/midas/README.md`, and MID-05, MID-18, and NR-01 all edit `README.md`; do not overlap them.
- Image verification phases share one build record, so run them one at a time even across hosts.

Inspect the current diff in each affected repository before starting work.
