# Dataset growth delivery

[Release downloads](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-growth-20261204) · [Results and media](README.md) · [Three-release collection index](collection_index.json) · [Archive catalog](release_catalog.json) · [Release checksums](release_SHA256SUMS)

This incremental release contributes **9 uniquely identified development/train sequences and 4,039 selected frames**. Download all `dataset-*` archives, including `dataset-index`, for the canonical new cohort. Extract every part at the repository/extraction root; paths under `outputs/generation_growth_dataset_20261204/` are retained.

The [collection index](collection_index.json) also references the previous diversity and camera releases. It contains **34 unique sequence IDs and 15,429 frames** across those three cohorts. Download each listed release's `dataset-*` archives and resolve each index entry's `path` relative to the common extraction root. The new release does not duplicate the previous datasets. Frames and clips are related observations, not independent statistical samples; retain the `parent_group_id` and `conservative_motion_family` fields when creating future splits.

Each canonical sample contains RGB-D, masks, calibration/robot observations, privileged labels, models, original qualification reports, camera and controller audits, and review videos. Observations and original acceptance reports are byte-identical to their accepted source; canonical delivery assigns unique sequence IDs and repeats delivery verification. All samples remain development/train; no held-out set or training result is created here.

Other capture archives preserve accepted simulation provenance. `run-evidence` retains metadata and failed-attempt diagnostics; rejected RGB-D recordings are not packaged as training samples. The supplement archive contains the analysis/media snapshot prepared before publication. These are not additional canonical sequences. Simulator dependencies and installed robot-asset caches are omitted; re-simulation requires the configured Isaac environment and assets.

Every archive is streamed back and verified against its per-file SHA-256 manifest. The release includes `SHA256SUMS`, per-archive file manifests, a catalog and coverage ledger. Remote assets are checked again before publication; the [publication receipt](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/feat/data-generation-pipeline-v1/docs/generation/growth-20261204/publication.json) records all 37 verified remote assets and the exact release commit. Earlier datasets remain unchanged.

## Reproduce the selected physical cases

Use the recorded implementation commit in [source parity](evidence/source_parity.json), the installed simulator environment, and fresh output directories. The plan includes more candidates than this selected batch. A nonzero exit after completed captures may report a rejected case; inspect each status report rather than promoting it into the dataset.

```bash
OMNI_KIT_ACCEPT_EULA=YES python scripts/run_generation.py \
  --plan configs/generation/omy_growth_20261204.json \
  --mode capture --capture-config configs/generation/omy_diversity_capture.json \
  --episode-file configs/generation/omy_growth_20261204_selection.json \
  --output outputs/my_growth_omy

OMNI_KIT_ACCEPT_EULA=YES python scripts/run_generation.py \
  --plan configs/generation/franka_growth_20261204.json \
  --mode capture --capture-config configs/generation/franka_capture.json \
  --episode-file configs/generation/franka_growth_20261204_selection.json \
  --output outputs/my_growth_franka
```

Appearance variants listed in the plans are targets only. This batch captures baseline illumination; it does not generate or accept the planned lighting derivatives.
