# Rebuild the diversity reports and media

Use the release assets from [DATA.md](DATA.md), extracted at the repository root. The canonical `dataset-*` archives are sufficient for reading the delivered data. Rebuilding the full historical comparison also needs the qualification/evidence archives and the earlier December 1 OMY reference release. Installed Isaac assets are needed for resimulation, but not for rebuilding charts from saved observations.

The commands below use a Python environment containing NumPy, SciPy, Pillow, Matplotlib, and `imageio-ffmpeg`. Use fresh output directories. They do not rerun physics or alter the original samples.

```bash
python scripts/audit_generation_diversity.py \
  outputs/generation_diversity_{002..017} \
  --output outputs/diversity_reaudit
python scripts/deliver_generation_cohort.py \
  outputs/generation_diversity_{002..017} \
  outputs/generation_diversity_franka_001 \
  --output outputs/diversity_redelivery
python scripts/package_generation_diversity.py \
  outputs/generation_diversity_{002..017} \
  --output outputs/diversity_regallery \
  --baseline outputs/generation_omy_qualification_004
python3 - <<'PY'
import json
from pathlib import Path
p = Path('docs/generation/diversity_showcase_inputs.json')
inputs = json.loads(p.read_text())
inputs['gallery'] = 'outputs/diversity_regallery'
Path('outputs/diversity_showcase_inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
PY
python scripts/package_diversity_supplements.py \
  --inputs outputs/diversity_showcase_inputs.json
```

The supplied [showcase input manifest](diversity_showcase_inputs.json) records the lighting comparison, native Franka capture, support/workspace/controller comparisons, and numerical Jacobian probes. Edit those paths to compare another cohort. The aggregate gallery builder produces context grids, motion plots, visibility/frame accounting, full RGB/overlay videos, and looping previews; the supplement builder adds matched-state lighting and correction evidence. The original rendered colors are retained. Scientific depth/metric displays and 4 fps GIF previews are labeled separately.

The accepted-coverage audit deduplicates retries by logical episode and physical parent, selecting the latest accepted source in the supplied run order. Its CSV contains an explicit `selected_for_coverage` column. Failed attempts and earlier accepted versions stay in the ledger. Canonical delivery verifies copied payload bytes, assigns unique manifest sequence IDs, and reruns the read-only delivery audit. It does not re-label observations or invent new independent episodes.

For new physical captures, use the commands and prerequisites in [DIVERSITY.md](DIVERSITY.md#reproducing-and-inspecting-the-change). The recorded source-parity report identifies the commits matching the capture modules, configurations, and runner-stage scripts. Later documentation/media tooling is not evidence that an entire working tree was frozen during capture. Hardware, simulator dependencies, and historical provenance paths are described in [DATA.md](DATA.md).
