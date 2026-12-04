# Lighting-complete collection delivery

[Download lighting data](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-lighting-20261204) · [Results and comparisons](README.md) · [Combined collection index](collection_index.json) · [Pipeline and reproduction](../LIGHTING.md)

The release adds **68 lighting derivatives / 30,858 rendered frame views** to 34 accepted physical sequences. Baseline + weak diffuse + side illumination form **102 sequence variants / 46,287 observation frame views**, without adding physical executions. The counts exclude older v1 qualification sets and rejected physical samples.

Download all `lighting-*` archive groups, including `lighting-index`, and every numbered part of each group. Extract at the common repository/extraction root: paths under `outputs/generation_lighting_cohort_20261204/dataset/` are retained. The standalone `collection_index.json` is the portable entry point. Each entry's `path` resolves from that extraction root. Baseline entries link to their three original releases; download their `dataset-*` archives to use the full combined collection.

Every derivative contains re-rendered RGB, original depth/masks/calibration/robot observations/poses/models, original physical evidence under `validation/parent`, new lighting qualification, a fresh RGB review video and independent delivery audit. Geometry overlays are inherited from the same parent states, not depictions of the new illumination. The canonical observation payload is self-contained for `read_tracking_input`; re-simulation additionally requires the original capture scenes and installed simulator/assets.

All examples retain development/train roles and conservative parent/motion-family grouping. No RGB-derived feature caches are inherited. Regenerate downstream appearance features and key caches by the unique sequence ID and RGB payload digest in the manifest.

`replay-evidence` stores renderer provenance, recipes, per-frame consistency reports and logs. Supplement archives contain review media and analysis; these do not add samples. The raw replay report is an intermediate result, while the canonical manifest, `lighting_status.json` and `validation/lighting_delivery.json` carry final acceptance.

See the [archive catalog](release_catalog.json), [archive checksums](release_SHA256SUMS), [software tests](evidence/software_tests_release.log), [simulator tests](evidence/isaac_tests.log), [relocated reader checks](evidence/relocated_reader_checks.json) and [media verification](evidence/media_verification.json).

Every archive is streamed back against its per-file SHA-256 manifest. The release includes archive checksums, file manifests, a catalog and the combined index. Uploaded asset digests are checked again before publication; the final receipt is committed on the branch. Earlier physical datasets are unchanged.
