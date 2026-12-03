# Diversity data: download and interpretation

[Release assets](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-diversity-20261202) · [Gallery and measured results](README.md) · [Overall rationale](../DIVERSITY.md) · [Rebuild reports](../DIVERSITY_BUILD.md)

The canonical delivery contains **19 accepted development/train sequences / 8,436 frames**: 18 OMY captures (7,592 frames; box and cylinder across the balanced nine-cell selection) plus one native Franka compact/desk box capture. Every selected source passed all eleven stages. The older OMY pilot, expansion, and December 1–2 releases and their splits remain unchanged.

## Choose the right archives

Use the `dataset-*` archives below for the collection with unique sequence IDs. Extract all of them, including `dataset-index`, for the complete cohort. The index supplies `cohort.json`, `splits.json`, and `payload_checksums.json`.

| Dataset archive | Compressed size | Files |
| --- | --- | --- |
| [dataset-omy-box-grasp_transport.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-omy-box-grasp_transport.tar.gz) | 613.5 MiB | 6,525 |
| [dataset-omy-box-partial_occlusion.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-omy-box-partial_occlusion.tar.gz) | 217.6 MiB | 2,274 |
| [dataset-omy-cylinder-release_retreat.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-omy-cylinder-release_retreat.tar.gz) | 279.6 MiB | 3,000 |
| [dataset-omy-cylinder-grasp_transport.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-omy-cylinder-grasp_transport.tar.gz) | 588.2 MiB | 6,405 |
| [dataset-omy-box-release_retreat.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-omy-box-release_retreat.tar.gz) | 288.5 MiB | 2,982 |
| [dataset-omy-cylinder-partial_occlusion.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-omy-cylinder-partial_occlusion.tar.gz) | 211.3 MiB | 2,274 |
| [dataset-franka_panda-box-grasp_transport.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-franka_panda-box-grasp_transport.tar.gz) | 260.0 MiB | 2,570 |
| [dataset-index.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-diversity-20261202/dataset-index.tar.gz) | 0.9 MiB | 3 |

The canonical dataset archives total **2.40 GiB**. The catalog also lists 81 planned targets (54 OMY + 27 Franka); those are plan targets, not completed capture counts.

The complete release has 29 archives totaling 9.64 GiB compressed. [The catalog](release_catalog.json) records every archive's exact size, SHA-256, file manifest, and verification result. [SHA256SUMS](SHA256SUMS) also covers the JSON manifests and catalog. Files are partitioned at file boundaries to stay below GitHub's asset limit; extract every part of a chosen group.

| Other archive group | Purpose |
| --- | --- |
| `omy-*`, `franka_panda-*` | Original accepted captures, raw RGB-D/states, staging packages, geometry/behavior reports and videos. Earlier accepted retries are included as evidence; these are not additional canonical dataset sequences. |
| `run-evidence` | Plans, selections, source/configuration hashes, commands and rejection/interruption diagnostics. Complete rejected RGB-D imagery is omitted. |
| `supplement-01` | Filtered scientific evidence, software-test logs, repeat samples, source-parity report and applied-drive probe. |
| `supplement-02`, `supplement-03` | Side and weak lighting replays, respectively. These are appearance derivatives, not accepted training samples or independent physical executions. |
| `supplement-04` | Aligned baseline/weak/side lighting figures and video. |
| `supplement-05`–`supplement-07` | Short numerical Jacobian probes before/after the control-point correction. |
| `supplement-08` | Original final RGB frame from the failed cylinder workspace trial, used by the comparison figure. |

## Download and verify

Download the full evidence release:

```bash
mkdir -p diversity-downloads
gh release download data-generation-diversity-20261202 \
  --repo mjcha924/Robot-Aware-Foundation-Pose --dir diversity-downloads
(cd diversity-downloads && sha256sum -c SHA256SUMS)
for archive in diversity-downloads/*.tar.gz; do
  tar -xzf "$archive" -C .
done
```

For only the canonical dataset, use `--pattern 'dataset-*'` plus `--pattern SHA256SUMS`, then `sha256sum --ignore-missing -c SHA256SUMS` inside the download directory. Check that every `dataset-*` archive and its `.files.json` manifest in the catalog was downloaded before extracting. Use a fresh checkout/workspace so historical paths do not overwrite local attempts.

The canonical collection is at:

```text
outputs/generation_diversity_dataset_20261202/
  cohort.json
  payload_checksums.json
  splits.json
  omy_box_partial_occlusion_00_compact_workbench/
  ...18 other uniquely named sample directories...
```

Each sample contains RGB, uint16 millimetre optical-axis depth, measured joint/base/camera observations, local models/calibration, and privileged masks/object truth/validation reports. Use the shared reader with the previous **estimated** object pose; truth and contact labels remain analysis/supervision, not ordinary tracking inputs. See the [data contract and relocation notes](../DATA.md#reading-the-omy-samples).

Canonical delivery changes only the source manifest's sequence ID, preserving all original observation/label/model payloads and acceptance reports byte-for-byte. It additionally includes the sampled numerical controller-Jacobian report and a read-only collection delivery audit. Original staging packages use the historical generic ID `sample`; do not concatenate those manifests directly into a dataset.

## Scope and dependencies

All new sequences are development/train data. Capture count is balanced within each OMY object, but frame counts and visibility are not. Use the [coverage CSV](evidence/captures.csv), configuration hashes, and conservative motion families when sampling or defining future splits. Keep related context/lighting/retry and B/C motion-family siblings together. No new tracking model was trained or evaluated for this release.

The release does not bundle installed Isaac extensions/assets, weights, the earlier pilot/expansion datasets, or previous release payloads. Rebuilding historical comparison plots also requires the December 1 reference release. Sample observation/model paths are local, while provenance and captured scene references can retain original machine paths. Resimulation requires the recorded assets and an explicitly adapted capture configuration; extracting RGB-D alone does not recreate those installations.
