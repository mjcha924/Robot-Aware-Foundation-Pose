# 2026-12-08 tracking data request: download

[Release `data-generation-request-20261208`](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-request-20261208) · [Progress, deviations and tuning log](README.md) · [Request](../../requests/TRACKING_DATA_REQUEST_20261208.md) · [Clip list](tally.md)

## Contents

| split | clips | frames | lighting variants (weak_diffuse, side) | variant frames |
|---|---:|---:|---:|---:|
| train | 76 | 42,627 | 152 | 85,254 |
| test2 (held-out) | 30 | 14,270 | 60 | 28,540 |

- **train:** OMY relative motion 25, full occlusion 17, hidden grasp 8. Franka relative motion 14, full occlusion 8, hidden grasp 4.
- **test2:** OMY 20 (4 each of grasp-transport, partial occlusion, full occlusion, relative motion, release-retreat) and Franka 10 (2 each). No test2 parent group appears in train.
- A lighting variant re-renders its parent clip under new light: same motion, depth, masks and poses, same split and parent group. It is not a new physical episode.
- Deviations from the request (Franka short full occlusion, Franka test2 marker partial occlusion, and others) are listed in the [README](README.md#deviations-from-the-request).

## Verified publication

Published on 2026-12-11 as a pre-release by **mjcha924**. All **335 assets** match GitHub's reported SHA-256: **166 archives** (44.4 GB compressed, 41.3 GiB), their 166 `.files.json` manifests, `collection_index.json`, `release_catalog.json` and `SHA256SUMS`. The asset hashes are in the [publication receipt](publication.json). The release's [`collection_index.json`](collection_index.json), [`release_catalog.json`](release_catalog.json) and [`SHA256SUMS`](release_SHA256SUMS) are also copied here.

The tag points at commit `019603f811efe6cb387938f55aabb61a599afba3`, which contains the packager that built the archives (`scripts/package_request_release.py`). This receipt and these doc updates were committed on the branch afterward. The release assets did not change.

## IDs: use `release_key`

test2 reuses four training episode names for **different** clips (own seed and parent group). A `sequence_id` is unique only within its split:

- `franka_panda_asymmetric_relative_motion_push_00_compact_workbench_view_baseline`
- `franka_panda_box_relative_motion_twist_01_compact_desk_view_baseline`
- `omy_box_relative_motion_slip_00_compact_workbench_view_baseline`
- `omy_cylinder_full_occlusion_long_00_compact_workbench_view_overhead`

Their lighting variants share the name too. Every entry in `collection_index.json` has a `release_key` (`split/sequence_id`) and a `path`; both are unique across the release. Key caches, feature stores and lookups by one of them, never by `sequence_id` alone.

## Archives

`collection_index.json` is the entry point: one entry per clip or lighting variant, with its `path`, `split`, `role`, `factors`, `parent_group_id`, `conservative_motion_family` and `lighting`.

| archive | contents |
|---|---|
| `physical-<split>-<robot>-<object>-<scenario>` | delivered clips (`outputs/request_20261208_delivery_<split>/...`) |
| `lighting-<split>-<robot>-<object>-<scenario>-<lighting>` | lighting variants (`outputs/request_20261208_lighting_<split>/dataset/...`) |
| `cohort-index` | cohort reports, split files, lighting plans and both per-split indexes |
| `replay-evidence` | lighting replay reports and logs |
| `capture-evidence-part-NN` | per-attempt reports, logs and settings for every capture batch, including rejected attempts and their preview videos |

Groups over about 1.5 GB are split into `-part-NN` archives; download every part. Each archive has a `.files.json` listing every member's size and SHA-256, and `SHA256SUMS` covers every asset. [`release_catalog.json`](release_catalog.json) lists every archive.

## Download, verify, extract

```bash
mkdir -p release-downloads
gh release download data-generation-request-20261208 \
  --repo mjcha924/Robot-Aware-Foundation-Pose --dir release-downloads
(cd release-downloads && sha256sum -c SHA256SUMS)
for archive in release-downloads/*.tar.gz; do tar -xzf "$archive" -C .; done
```

To fetch only part of it, for example test2, add `-p 'physical-test2-*' -p 'lighting-test2-*' -p collection_index.json -p SHA256SUMS`, then check with `sha256sum -c --ignore-missing SHA256SUMS`.

Extract into one common root; archive members keep their `outputs/...` paths and every index `path` resolves from that root.

## Reading a clip

Each clip folder is a self-contained tracking sample, readable with `scripts/read_tracking_sample.py`:

| file / folder | role |
|---|---|
| `rgb/`, `depth/` | observations: RGB PNG and uint16 millimetre depth, 0 = invalid |
| `cam_K.txt`, `manifest.json` | intrinsics, frame rate, IDs, lineage |
| `robot_observations.jsonl`, `previous_robot_state.json`, `robot/` | measured joints, base and camera transforms, robot meshes |
| `mesh/` | object model |
| `frames.jsonl`, `masks/` | privileged truth (object pose, visibility) and masks; not tracker inputs |
| `validation/` | gate reports; `relative_motion.json` for failed-grasp and push clips. Lighting variants add `validation/parent` (the parent's evidence) and `lighting_status.json` |
| `review.mp4` | review video |

Not included: the simulator and its assets, and the RGB-D of rejected attempts (deleted to free disk space; their reports, logs and previews are in `capture-evidence`). Reports keep the original workstation paths as provenance.
