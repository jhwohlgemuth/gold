# Dependency network

- [Midas CLI](features/midas-cli.md): MID-02 → MID-04 → MID-03. MID-04 also needs an arm64 Docker host.
- [Image build matrix](features/image-build-matrix.md):
  - amd64: IM-01 → IM-02 → IM-03.
  - arm64: IM-04 and IM-05 → IM-06. IM-04 needs an arm64 Docker host; IM-06 also needs the IM-05 change on `my-shell-setup` `main`.

No phase in one plan is a prerequisite of a phase in the other. Landing MID-02 before IM-01 avoids repeating image verification, but it is a preference, not a gate. See [execution lanes](parallel-execution.md) for shared locks.
