# Qualified lighting derivatives

**Delivered December 4:** [68 accepted derivatives / 30,858 new lighting frame views; full matched-state gallery and coverage](lighting-20261204/README.md) · [Downloads and verification](lighting-20261204/DATA.md). All 34 declared parents have both recipes. The target counts and contract below are fulfilled for this collection.

Lighting was previously demonstrated with replay examples, but the published physical cohorts used baseline illumination. A planned lighting variant was not accepted data. The lighting delivery workflow adds explicit qualification, portable samples, unique IDs, cache isolation, resumable execution and a complete-grid release check.

## Scope and counting

The declared target is baseline, weak diffuse and side lighting for every sequence in the [34-sequence physical collection](growth-20261204/collection_index.json). The two new recipes target **68 derivatives / 30,858 rendered frame views**. Completion requires all targets to pass; planned counts are not delivered counts. Baseline plus both variants would contain **102 sequence variants / 46,287 observation frame views**, still representing **34 physical sequences / 15,429 physical frame timestamps**. Related motions, camera views, contexts and lighting variants share conservative grouping; these numbers do not establish statistical independence.

Applying every recipe to every accepted parent keeps the lighting factor crossed with the existing object, motion, context and camera coverage. Each lighting setting has the same frame-view count; this removes lighting-only coverage gaps within this collection, while retaining the physical collection's existing imbalance and selection limits.

This scope excludes rejected physical captures, earlier v1 qualification sets and unexecuted cells of the larger motion/context/camera plans. It does not claim arbitrary-arm support, every possible lighting condition, a balanced held-out benchmark, tracking accuracy or real-world transfer.

## How the lighting stage works

```mermaid
flowchart LR
  A[Accepted physical parent] --> B[Replay recorded world poses with physics disabled]
  B --> C[Apply constant lighting recipe]
  C --> D[Verify geometry, images, temporal changes and lineage]
  D --> E[Package new RGB with original geometry and labels]
  E --> F[Schema, reader isolation, FK and video audits]
  F --> G[Seal derivative files]
  G --> H[Require every parent and requested light before release]
```

Replay places the recorded robot links, target and camera at every selected timestamp. The selected camera, intrinsics, scene materials, objects, motion and task interval stay fixed. Only existing light parameters are overridden. Physics is disabled during replay; the derivative does not provide another grasp or release trial.

| Recipe | Fill intensity | Key intensity | Temperature | Key rotation | Purpose |
| --- | ---: | ---: | --- | --- | --- |
| Baseline | Authored | Authored | Authored | Authored | Preserve the physical capture and its original RGB-D |
| Weak diffuse | 500 | 250 | Both 5000 K | Authored | Reduce illumination while checking the target remains usable when visible |
| Side | 500 | 1500 | Fill 5000 K, key 4500 K | Additional XYZ `(0, 35, 0)` degrees | Change directional shading, highlights and shadows at the same physical states |

Values are simulator light intensities, **not calibrated illuminance in lux**. Recipes remain constant within a clip. Their effects depend on scene geometry and materials; they are not a claim that all pixels become equally darker or that individual lighting parameters have been causally isolated.

## Acceptance contract

The versioned [policy](../../configs/generation/lighting_acceptance.json) is an engineering quality contract for development data. It is not learned from tracking results or a claim that these thresholds cover every valid low-light task.

- The parent must already have successful physical, technical, scenario and delivery evidence. Parent identity, group, split, manifest, episode, physical scene and recorded-state hashes must match.
- Every replay frame must match its parent's frame identity and timestamp. Recorded world-pose placement error must be finite, nonnegative and at most `1e-7` in matrix elements.
- Visible masks must be pixel-identical, depth validity identical, depth absolute-error p95 at most 1 mm, and maximum depth error at most 3 mm. The replay's own geometry checks must also pass.
- Images must decode as aligned RGB8. Mean luminance must lie in `[2, 253]`; at most 95% of pixels may be near-black or near-white. For targets with at least 16 visible pixels, luminance p90 must be at least 10 and p10 at most 245. Fully hidden/tiny target masks are excluded from this target-brightness check, not invented or rejected as missing detections.
- Whole-frame lighting-to-baseline luminance ratios are compared through time. Their adjacent log-ratio jump must not exceed 0.15. This detects abrupt relative exposure changes; it is not a guarantee against every local flicker artifact.
- Average absolute RGB change from the physical baseline must be at least one 8-bit level, preventing an unchanged RGB copy from qualifying as new lighting.
- The packaged derivative must pass schema, frame inventory, timestamps, all-frame FK, joint limits, fixed-camera consistency, video decoding and the public reader's privileged-data isolation audit.

Failures stay outside the accepted derivative collection. Acceptance is only recorded after portable delivery succeeds. The raw replay report remains an intermediate report with `accepted_for_training: false`; the delivered sample's `lighting_status.json`, manifest and `validation/lighting_delivery.json` record the final result.

## Labels, geometry and feature caches

Canonical derivatives use the **newly rendered RGB** and retain byte-identical parent depth, masks, calibration, robot observations, timestamps, object/robot poses and meshes. Re-rendered depth/masks are used to verify consistency before retaining the original modalities. Thus lighting does not create another physical label stream or silently change the selected scenario interval.

Original physical acceptance reports are explicitly stored under `validation/parent`. The inherited geometry overlay documents those same states; it is not a video of the new illumination. A fresh RGB review video is encoded for every derivative. No original physical sample is overwritten.

The current public reader loads RGB-D directly and does not require a precomputed appearance-feature cache. Delivery whitelists geometry/observation files and excludes arbitrary parent caches. Each derivative has a unique sequence ID and an RGB payload digest. Downstream consumers must regenerate their own RGB-derived features and include that identity/digest in cache keys; parent RGB features cannot be reused for relit images.

All current derivatives remain development/train and preserve parent groups. Keep the broader robot/object/motion family together when defining future splits; splitting two lighting views of the same scene between train and test would leak correlated observations.

## Run and resume

Install the same simulator environment/assets required by the physical capture pipeline. Extract the original capture archives as well as the canonical baseline data: replay needs the recorded physical scene and world poses. Use an unused output directory for a fresh run.

```bash
OMNI_KIT_ACCEPT_EULA=YES python scripts/run_lighting_cohort.py \
  --collection docs/generation/growth-20261204/collection_index.json \
  --output outputs/my_lighting_cohort \
  --isaac-python /path/to/isaac/python \
  --lighting weak_diffuse side
```

Repeat that command with `--resume` after an interruption. The collection, plan and implementation hashes must match. Completed derivatives are checked against their file seals before being skipped. Interrupted attempts are retained; incomplete deliveries are moved to the run's `failed_deliveries` directory before retry. The worker stops on a failed render or qualification rather than promoting partial output.

`--limit N` permits a bounded pilot. A limited run is explicitly incomplete and cannot be packaged as a complete grid. The packager verifies every sealed file and requires every declared parent/lighting pair:

```bash
python scripts/package_lighting_release.py \
  --cohort outputs/my_lighting_cohort \
  --baseline-index docs/generation/growth-20261204/collection_index.json \
  --release-tag my-reviewed-lighting-release \
  --output outputs/my_lighting_archives
```

The resulting collection index contains portable paths relative to a common extraction root. Archives are partitioned, streamed back and checked against per-file SHA-256 manifests. Baseline downloads remain in their original releases; derivative archives supply self-contained samples for the existing reader. Publication is a separate reviewed step with remote checksum verification.
