# Camera pilot data

[Release downloads](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-cameras-20261203) · [Accepted/rejected matrix](README.md) · [Archive catalog](release_catalog.json) · [Release checksums](release_SHA256SUMS)

The canonical delivery contains **6 uniquely identified development/train sequences and 2,954 selected frames**. Use the `dataset-*` archives, including `dataset-index`; together they contain 0.82 GiB compressed. Extract all parts of each selected group at the repository root. Paths under `outputs/generation_camera_dataset_20261203/` are retained.

The complete release has 12 archives (2.19 GiB compressed) plus per-file manifests, a coverage ledger, catalog and SHA256SUMS. Capture archives preserve original qualification staging and diagnostic history, not extra canonical samples. Supplement archives contain the sparse matched-state camera screen and review evidence; those renders do not add physical executions or accepted training frames. Rejected attempts remain rejected and are represented by their diagnostic reports, not complete rejected RGB-D streams.

Each canonical sample contains RGB-D, masks, calibrated camera/robot observations, privileged labels, meshes, original acceptance reports, camera-pose and controller-Jacobian audits, and review videos. Observation payloads and original acceptance reports are byte-identical to their source; the manifest sequence ID is made unique and the delivery audit is repeated. The original datasets and splits are unchanged.

All new samples remain development/train. Keep related robot/object/motion families and their camera/context/lighting siblings together for future splits. The selected pilot does not establish unseen-camera generalization or balanced training exposure.

Every archive was streamed back and verified against its per-file SHA-256 manifest. Use the release checksums to verify downloaded archives. The [publication receipt](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/feat/data-generation-pipeline-v1/docs/generation/cameras-20261203/publication.json) records all 27 verified remote assets and the exact release commit. Installed Isaac dependencies and robot USD caches are omitted; the canonical observation delivery is self-contained for its existing readers, while re-simulation needs the configured simulator/assets.
