# Dependency network

- [Midas CLI](features/midas-cli.md):
  - In-image replacement: MID-02 → MID-04 → MID-03. MID-04 also needs an arm64 Docker host.
  - Helper: MID-06 → MID-07 → MID-08 → MID-09 → MID-10. MID-09 also needs MID-05. MID-11 follows MID-06.
  - Platform acceptance: MID-12 to MID-16 each need MID-05, MID-10, MID-11, a matching host, and a corrected published image. MID-14 and MID-15 also need IM-06.
  - Release: MID-12 to MID-16 → MID-17 → MID-18.
- [Image build matrix](features/image-build-matrix.md):
  - amd64: IM-01 → IM-02 → IM-03.
  - arm64: IM-04 and IM-05 → IM-06. IM-04 needs an arm64 Docker host; IM-06 also needs the IM-05 change on `my-shell-setup` `main`.
- [Root Notebook image](features/notebook-root-image.md): NR-01 → NR-02. NR-02 also needs IM-02.

Two prerequisites cross plans. Midas offers the Notebook arm64 image only after IM-06 verifies it, and NR-02 verifies the root image on the Notebook base that IM-02 records. Landing MID-02 before IM-01 and MID-05 before IM-02 avoids repeating image verification, but those are preferences, not gates. See [execution lanes](parallel-execution.md) for shared locks.
