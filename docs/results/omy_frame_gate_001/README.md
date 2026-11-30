# omy_frame_gate_001 (superseded before main training)

Smoke attempt only. Two problems found, no main training was started under this ID:
1. The worktree had an uninitialised FoundationPose submodule (`No module named 'learning'`); fixed by
   initialising the submodule from the local checkout at the pinned commit a1b694b and linking the
   existing pretrained weights directory (no download, no copy).
2. Runner bug: smoke checkpoints were written to `smoke/geometry-*` while smoke evaluation read
   `smoke/training/geometry-*`; fixed in the runner.
The 001 outputs and failed log are kept under `outputs/omy_frame_gate_001/`. The experiment continues
as omy_frame_gate_002 with a freshly resolved plan on the fixed commit.
