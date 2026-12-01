#!/usr/bin/env bash
# Export the point-encoder experiment inputs from the FIRST computer to a removable drive.
# Read-only on the source: nothing is modified, moved or deleted; running jobs are untouched.
#
#   bash export_omy_transfer_bundle.sh /media/$USER/<DRIVE>            # check sizes only
#   bash export_omy_transfer_bundle.sh /media/$USER/<DRIVE> --copy     # copy + source checksums
#
# Test16 clips are excluded (names read from the dataset's dataset_manifest.json split field).
# Symlinks are copied as the files they point to (removable drives often lack symlinks).
# Checksums are computed from the SOURCE files, so the destination copy can be verified.
set -euo pipefail
DEST_DRIVE="${1:?usage: $0 <destination drive mount> [--copy]}"
MODE="${2:-check}"
P=/home/a09/mj-projects
DATASET=$P/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001
declare -A SRC=(
  [train_cache]=$P/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001/motion-train
  [val_cache]=$P/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001/motion-validation
  [dataset]=$DATASET
  [initial_oracle]=$P/Robot-Aware-Foundation-Pose/outputs/omy_expansion_eval_5080_001/initial-oracle
  [initial_registered]=$P/Robot-Aware-Foundation-Pose/outputs/omy_expansion_eval_5080_001/initial-registered
  [weights]=$P/Robot-Aware-Foundation-Pose/third_party/FoundationPose/weights
  [reference_none_s42]=$P/rafp-frame-gate/outputs/omy_frame_gate_002/training/geometry-none-s42
  [reference_none_s43]=$P/rafp-frame-gate/outputs/omy_frame_gate_002/training/geometry-none-s43
  [reference_none_s44]=$P/rafp-frame-gate/outputs/omy_frame_gate_002/training/geometry-none-s44
)
ORDER=(train_cache val_cache dataset initial_oracle initial_registered weights reference_none_s42 reference_none_s43 reference_none_s44)
OUT="$DEST_DRIVE/rafp-transfer"

for k in "${ORDER[@]}"; do
  [ -d "${SRC[$k]}" ] || { echo "MISSING source $k: ${SRC[$k]}"; exit 2; }
done
[ -f "$DATASET/dataset_manifest.json" ] || { echo "MISSING $DATASET/dataset_manifest.json"; exit 2; }

# Test16 names from the split field; never copied.
mapfile -t TEST < <(python3 -c "
import json,sys
m=json.load(open(sys.argv[1]))['sequences']
print('\n'.join(sorted(s for s,v in m.items() if v['split']=='test')))" "$DATASET/dataset_manifest.json")
echo "Test sequences excluded: ${#TEST[@]}"
EXCL=(); for t in "${TEST[@]}"; do EXCL+=(--exclude="/$t" --exclude="/$t.npy"); done

total=0
for k in "${ORDER[@]}"; do
  bytes=$(rsync -rtLn --stats "${EXCL[@]}" "${SRC[$k]}/" /tmp/rafp-nonexistent-dry-run/ 2>/dev/null | awk -F': ' '/Total file size/{gsub(/[ ,a-z]/,"",$2); print $2}')
  awk -v k="$k" -v b="$bytes" -v s="${SRC[$k]}" 'BEGIN{printf "%-20s %8.2f GiB  %s\n", k, b/1073741824, s}'
  total=$((total + bytes))
done
free=$(df -B1 --output=avail "$DEST_DRIVE" | tail -1)
awk -v t="$total" -v f="$free" -v d="$DEST_DRIVE" 'BEGIN{printf "TOTAL %.2f GiB; free on %s: %.2f GiB\n", t/1073741824, d, f/1073741824}'
if [ "$MODE" != "--copy" ]; then echo "Size check only. Re-run with --copy to copy."; exit 0; fi
[ "$free" -gt $((total + 1073741824)) ] || { echo "Not enough space on the drive (need TOTAL + 1 GiB)."; exit 3; }

mkdir -p "$OUT/checksums" "$OUT/source_environment"
for k in "${ORDER[@]}"; do
  echo "== $k"
  mkdir -p "$OUT/$k"
  rsync -rtL --info=progress2 "${EXCL[@]}" "${SRC[$k]}/" "$OUT/$k/"
  # source-side checksums of exactly the copied relative paths
  (cd "${SRC[$k]}" && rsync -rtLn --out-format='%n' "${EXCL[@]}" ./ /tmp/rafp-nonexistent-dry-run/ \
     | grep -v '/$' | grep -v '^\./$' | sort | tr '\n' '\0' | xargs -0 sha256sum) > "$OUT/checksums/$k.sha256"
  echo "$k ${SRC[$k]}" >> "$OUT/checksums/SOURCE_ROOTS.txt"
done
printf '%s\n' "${TEST[@]}" > "$OUT/checksums/EXCLUDED_TEST_SEQUENCES.txt"

# Environment record of the working first-computer setup (no credentials).
E=~/miniforge3/envs/rafp
{ date -Is; hostname; nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv; } > "$OUT/source_environment/system.txt" 2>&1 || true
"$E/bin/python" -m pip freeze --all > "$OUT/source_environment/pip_freeze.txt" 2>&1 || true
~/miniforge3/bin/conda list -p "$E" > "$OUT/source_environment/conda_list.txt" 2>&1 || true
~/miniforge3/bin/conda list -p "$E" --explicit > "$OUT/source_environment/conda_explicit.txt" 2>&1 || true
"$E/bin/python" -c "import sys,torch;print(sys.version);print(torch.__version__,torch.version.cuda)" > "$OUT/source_environment/python_torch.txt" 2>&1 || true
"$E/bin/nvcc" --version > "$OUT/source_environment/nvcc.txt" 2>&1 || true
for r in Robot-Aware-Foundation-Pose rafp-frame-gate; do
  [ -d "$P/$r/.git" ] && git -C "$P/$r" log -1 --format="$r %H %cI" >> "$OUT/source_environment/git_commits.txt" || true
  [ -d "$P/$r/.git" ] && git -C "$P/$r" submodule status --recursive >> "$OUT/source_environment/git_commits.txt" 2>&1 || true
done
sed -i -E 's#(https?://)[^/@ ]+@#\1#g' "$OUT/source_environment/"*.txt   # strip any credentials in index URLs
sync
echo "DONE. Bundle at $OUT"
