# Tracking evidence download

[Qualification checkpoint release](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-qualification-20261205)

[Publication receipt](evidence/publication_receipt.json) verifies the release tag's source commit, all three remote asset sizes and SHA-256 digests, and the archive's 1,236 packaged files.

This release contains **408 existing-collection static tracking runs**, not new robot captures. Each run includes `summary.json`, `poses.jsonl`, and `frame_metrics.jsonl`. It also includes the analysis, plots, prospective protocol, test logs and a checkpoint of the waiting capture queue. The queue snapshot is historical; live local progress is described in the [checkpoint](README.md).

| Asset | Contents |
| --- | --- |
| `static-tracking-evidence.tar.gz` | 28,397,968 bytes; raw tracker outputs, analysis and supporting evidence |
| `manifest.json` | Every packaged file and its SHA-256 |
| `SHA256SUMS` | Archive and manifest checksums |

Archive SHA-256: `ac70bc9d98651bd734f2974ed51f0129608dbcaab4264949797c7be3d1eb1639`.

```bash
gh release download data-generation-qualification-20261205 \
  --repo mjcha924/Robot-Aware-Foundation-Pose \
  --dir qualification-20261205
cd qualification-20261205
sha256sum -c SHA256SUMS
tar -xzf static-tracking-evidence.tar.gz
```

Tracker runs are under `tracking/eval/oracle/static/<model>/<sequence>/`. The corresponding sensor data, meshes, labels and lighting variants remain in the [existing dataset release](../lighting-20261204/DATA.md). The raw output hashes match [input_hashes.json](tracking/input_hashes.json). Source equivalence and per-run metrics are retained in [results.json](tracking/results.json).

Interpretation: development data; oracle first-frame initialization; static policy; two refinement iterations; three trained seeds plus FoundationPose. Frame 0 is excluded from tracking means. The reserved validation family has not yet been captured or evaluated.
