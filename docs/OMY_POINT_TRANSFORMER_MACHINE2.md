# 두 번째 RTX 5080: 실제 실행 기록 (point encoder 비교)

2026-11-30 (machine2 local time, UTC-8) · 실험 ID `omy_point_transformer_001`.
설계 `OMY_POINT_TRANSFORMER_DESIGN.md`, 인계 `OMY_POINT_TRANSFORMER_RUNBOOK.md`, 결과 `OMY_POINT_TRANSFORMER_RESULTS.md`.
아래 명령은 모두 이 컴퓨터에서 실제로 실행해 확인한 것이다. 경로의 `$RAFP_WORK`는
`/run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work` (ext4, 자동 mount; 시스템 디스크 `/`는 여유 5 GB라 사용하지 않음).

## 1. 컴퓨터

Ubuntu 26.04.1, kernel 7.0.0-1014, RTX 5080 16 GB (sm_120), driver 595.99.02 (CUDA 13.2), 20 cores, 60 GB RAM.
기존 Python/Conda/Docker 없음, 시스템 gcc 15.2 (CUDA 12.8 nvcc 미지원). sudo 없이 진행.

## 2. 코드

```bash
cd "/home/mecha/rv project"
git clone --branch feat/omy-point-transformer --recurse-submodules \
  https://github.com/mjcha924/Robot-Aware-Foundation-Pose.git rafp-point-transformer
cd rafp-point-transformer
git submodule status --recursive   # a1b694b83e633c2cb6115b9063d940a687759392 third_party/FoundationPose
```

## 3. 환경 (첫 기기 기록 재현, 환경 폴더/.so 복사 없음)

```bash
W=$RAFP_WORK
bash Miniforge3-Linux-x86_64.sh -b -p $W/miniforge3
$W/miniforge3/bin/conda create -y -p $W/env/rafp python=3.10
$W/env/rafp/bin/pip install torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cu128
$W/miniforge3/bin/conda install -y -p $W/env/rafp -c conda-forge cuda-nvcc=12.8 cuda-cudart-dev=12.8 \
  cuda-libraries-dev=12.8 cuda-cccl=12.8 cuda-version=12.8 gcc=13 gxx=13 cmake ninja boost-cpp eigen pybind11
source $W/activate.sh     # PATH, CUDA_HOME, CC/CXX (conda gcc 13), CPATH/LIBRARY_PATH(targets/x86_64-linux),
                          # TORCH_CUDA_ARCH_LIST=12.0, TORCH_EXTENSIONS_DIR/WARP_CACHE_PATH on the work disk
pip install -c $W/constraints.txt numpy==2.2.6 scipy==1.15.3 trimesh==4.12.2 tensorboard==2.21.0 pytest \
  Pillow imageio scikit-learn h5py joblib PyYAML ruamel.yaml opencv-python open3d transformations matplotlib \
  pandas pyrender PyOpenGL PyOpenGL_accelerate kornia omegaconf psutil tqdm warp-lang scikit-image ninja
pip install -c $W/constraints.txt --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast.git@v0.3.3"
pip install -c $W/constraints.txt --no-build-isolation "git+https://github.com/facebookresearch/pytorch3d.git@V0.7.8"  # 대문자 V 태그
(cd third_party/FoundationPose && bash build_all_conda.sh)   # mycpp
# 첫 기기에만 있던 패키지(fvcore, yacs, imageio-ffmpeg 등)를 같은 버전으로 추가 설치
```

`constraints.txt`: torch 2.8.0, torchvision 0.23.0, numpy 2.2.6, scipy 1.15.3, trimesh 4.12.2, tensorboard 2.21.0.
첫 기기 `pip freeze`와 비교해 핵심 패키지 버전이 모두 동일 (`docs/results/omy_point_transformer_001/environment/`).
확인: `pip check` 통과, FoundationPose `check_env.py` 통과, nvdiffrast 실제 rasterize, pytorch3d CUDA knn, warp kernel.

## 4. 데이터 전송

첫 기기(192.168.0.85)는 LAN에서 이 기기로의 응답이 돌아오지 않아(방화벽 아님; 원인 미확정) SSH 대신 외장 드라이브로 옮겼다.
첫 기기에서 `scripts/export_omy_transfer_bundle.sh <drive> [--copy]`와 같은 규칙(test16 제외, 원본 기준 sha256, 환경 기록)으로
`rafp-transfer/`를 만들었고, 이 기기에서:

```bash
rsync -rt <drive>/rafp-transfer/<item>/ $W/data/transfer/<item>/
(cd $W/data/transfer/<item> && sha256sum -c ../checksums/<item>.sha256)
```

결과: train_cache 5,523 / val_cache 1,241 / dataset 98,986 / initial_oracle 67 / initial_registered 68 / weights 4 /
reference_none_s42·43·44 각 4 파일, 105,901개 전부 OK, 총 19 GB. Test16 16 clip 미포함.
Weights는 `third_party/FoundationPose/weights/<run>` → `$W/data/transfer/weights/<run>` symlink (gitignored);
refiner `model_best.pth` sha256 `774700586ddc…`가 cache manifest와 일치. cache manifest의 절대 경로는 수정하지 않았다
(`ckpt_dir`는 원래 semantic_config에서 제외되는 machine-local 값).

## 5. 실험 실행

```bash
source $W/activate.sh
P=configs/omy_point_transformer_001.json
python scripts/run_omy_encoder_experiment.py env-check --plan $P
python scripts/run_omy_encoder_experiment.py plan --plan $P            # dry-run: hash/sample/test-split checks
# 예비(별도 output root): configs/omy_point_transformer_001_prelim.json — repeat, smoke, overfit, benchmark
tmux new-session -d -s rafp-main "bash $W/run_main.sh 2>&1 | tee -a $W/logs/main_console.log"
#   run_main.sh = plan --execute && queue --execute   (repeat → smoke/overfit/benchmark → 6 train → 6 oracle eval
#                                                     → 6 registered eval → analyze; 첫 실패에서 정지, 자동 재시도 없음)
```

진행 확인: `tmux attach -t rafp-main` (분리 `Ctrl+b d`), `tail -f $W/logs/main_console.log`,
`$W/outputs/omy_point_transformer_001/status.json` (job별 pending/running/completed/failed, exit code, 초, plan hash),
job 로그 `$W/outputs/omy_point_transformer_001/logs/<job>.log`.
같은 명령을 다시 실행하면 같은 plan hash로 완료·검증된 job만 건너뛴다. 실패 job은 원인을 고친 뒤 `--retry-failed`로만 다시 돈다
(이전 출력은 `.failed-<time>`으로 보존).

주의: 작업 디스크가 데스크톱 세션의 자동 mount이므로 실행 중 로그아웃/재부팅하지 않는다.

## 6. 반복성·재현성 확인 결과

- 기준 checkpoint(frame-gate-002 none s42, sha `550aa121…`)를 같은 2 clip에서 두 번 평가: 542 frame pose가 bit 단위로 동일,
  clip 오차 1.7119 / 0.7615 mm로 첫 GPU 기록과 소수 4자리까지 일치.
- 본 학습 PN2 s42: 20 epoch validation 곡선과 best.pt weights가 첫 GPU frame-gate none s42와 bit 단위로 동일
  (파일 hash 차이는 새 `architecture` metadata 필드뿐). Oracle val16 rollout도 16 clip 모두 일치(최대 차 8.9e-16 mm).
