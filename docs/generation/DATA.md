# Downloadable qualification data

**December 11 request release:** [2026-12-08 tracking data request: 106 clips (train 76, held-out test2 30) and 212 lighting variants](request-20261208/DATA.md). In this release a `sequence_id` is unique only within its split; use `release_key`.

**December 2–3 diversity release:** [19 uniquely identified development sequences / 8,436 frames, verified archives and extraction instructions](diversity-20261202/DATA.md) · [Media and analysis](diversity-20261202/README.md). This additional cohort includes OMY box/cylinder coverage and one new Franka trial. The historical snapshot below remains unchanged.

**December 2 follow-up:** [Franka three-condition data release](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-franka-20261202) · [contents and qualification scope](franka-20261202/README.md).

The archive table below describes the unchanged December 1 snapshot.

Release: [data-generation-v1-20261201](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-v1-20261201).

The source branch contains code, documentation, compact evidence, images, and
review videos. Full RGB-D/label captures are release assets so ordinary Git clones
do not include the raw data. This is a **development qualification snapshot**,
not a new accepted training cohort or a held-out tracking benchmark.

## Archives

| Archive | Contents |
| --- | --- |
| [omy-three-conditions.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-v1-20261201/omy-three-conditions.tar.gz) | Complete `generation_omy_qualification_004`: three accepted box attempts, raw RGB/depth/masks, measured states, privileged truth/contacts, packaged samples, meshes, calibration, plans, source hashes, stage logs, geometry reports, and videos |
| [lighting-replays.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-v1-20261201/lighting-replays.tar.gz) | Original accepted occlusion parent `_002`, baseline replay, four weak/side replay attempts, their RGB-D/masks/reports, and aligned comparison media; replays `_003`/`_004` reference the corrected parent in the OMY archive |
| [franka-pick-place.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-v1-20261201/franka-pick-place.tar.gz) | Successful physical trial `_003`, 1,258 raw RGB-D/mask frames and recorded states, 11 exported link meshes, corrected 853-frame geometry audit, review video, actuation/static reports, and the cached asset dependency/hash manifest |
| [validation-evidence.tar.gz](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/data-generation-v1-20261201/validation-evidence.tar.gz) | Rejected-attempt diagnostics/reports and selected fault images, existing OMY regression, software checks, capture-clock and legacy-geometry compatibility checks |

[Archive sizes and SHA-256 hashes](release_catalog.json) ·
[SHA256SUMS](SHA256SUMS)

Each archive also has a matching `.files.json` release asset that lists every
member's byte count and SHA-256. The packaging script streams every archive back
through a content verifier before publication. Full rejected RGB-D captures are
retained locally; their reports and selected diagnostic frames are published.

## Download, verify, extract

From a checkout of the release tag or `feat/data-generation-pipeline-v1`:

```bash
mkdir -p release-downloads
gh release download data-generation-v1-20261201 \
  --repo mjcha924/Robot-Aware-Foundation-Pose --dir release-downloads
(cd release-downloads && sha256sum -c SHA256SUMS)
for archive in release-downloads/*.tar.gz; do
  tar -xzf "$archive" -C .
done
```

Extract into a fresh checkout/workspace to preserve any local attempts. Archive
members retain `outputs/...` paths, so report references are easy to locate.
Tar hard links preserve identical raw/packaged artifacts without storing them
twice. The downloadable archive manifests enumerate those files individually.

## Reading the OMY samples

The three packaged sample roots are:

```text
outputs/generation_omy_qualification_004/omy_box_partial_occlusion_00/sample
outputs/generation_omy_qualification_004/omy_box_grasp_transport_00/sample
outputs/generation_omy_qualification_004/omy_box_release_retreat_00/sample
```

Use `scripts/read_tracking_sample.py` (or the legacy compatible
`read_omy_tracking_sample.py`) with your tracker's **previous estimated** object
pose. Camera, model and observation references used by this reader are local to
the sample. New synchronized samples require matching sensor and physics
timestamps; the reader rejects missing or mismatched values.

| File/group | Role |
| --- | --- |
| `rgb/`, `depth/` | Tracker observations; RGB PNG and uint16 millimetre optical-axis depth, zero invalid |
| `robot_observations.jsonl`, `previous_robot_state.json` | Measured joints/velocities, base and camera transforms, timestamps |
| `manifest.json`, `cam_K.txt`, `robot/`, `mesh/` | Calibration, canonical geometry and joint inventory |
| `frames.jsonl`, `masks/`, `validation/` | Privileged truth, masks, contacts and validation evidence; not ordinary tracking inputs |
| `generation.json`, attempt `status.json` | Plan/parent identity and development acceptance |

The per-sample `omy_tracking.accepted` field preserves the legacy cohort-selection
meaning. New-run development acceptance is in the enclosing attempt's
`status.json`; it does not promote the sample into the existing delivered cohort.

## Reproduction and portability limits

The archived reports and scene files preserve original workstation paths as
provenance. Do not assume those absolute paths exist on another machine. The
public sample reader uses within-package references, but rerunning validators
that resolve `source.diagnostic_parent` requires updating a **working copy** of
that manifest to the extracted raw directory. Keep the checksummed original
unchanged. Rendering also requires local simulator/asset paths and the appropriate
Isaac environment; adapt the capture configuration explicitly.

The archives do not bundle installed simulator extensions, downloaded USD asset
trees, FoundationPose weights, or the old 45-clip/82-sequence deliveries. The
Franka asset manifest pins the source URLs and hashes. Generated link/object
meshes are included where needed for geometry evaluation; source assets retain
their respective terms. Rendering a captured USD scene requires restoring its
referenced assets, not merely extracting the RGB-D archive.

The Franka data is a raw physical qualification capture, **not** a finished
portable tracking sample. Full noncontact occlusion, visibility/packaging gates,
common-runner integration and tracking evaluation remain pending. Lighting
derivatives likewise keep `accepted_for_training=false` until appearance review
and downstream packaging/cache qualification are complete.

## Counts and independence

- New OMY: three accepted development attempts, 2,467 raw frames and 1,312
  selected frames across A/B/C. Box, first repetition only.
- Franka: one physical box execution, 1,258 raw frames, 853 selected review/audit
  frames containing both grasp/transport and release/retreat.
- Lighting variants: zero added independent physical episodes. Older and
  corrected OMY occlusion attempts share a physical parent identity.
- Earlier pilot and expansion datasets remain unchanged. The published regression
  covers 111 existing clips / 36,140 frames; 16 held-out expansion clips were skipped.

The 18-episode-per-robot, 54-video-per-robot plan is a target, not a claim that all
of those samples have been generated or accepted.
