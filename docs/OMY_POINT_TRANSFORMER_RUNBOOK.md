# 두 번째 RTX 5080: 데이터 전송부터 encoder 비교 완료까지

2026-12-01 · Claude 실행 인계서. 모델 명세는 `OMY_POINT_TRANSFORMER_DESIGN.md`.
새 브랜치 `feat/omy-point-transformer`. **실행 완료(2026-12-01)**: 아래 인계 내용은 원래 계획으로 보존한다. 실제 명령·환경·전송 검증은 `OMY_POINT_TRANSFORMER_MACHINE2.md`, 결과는 `OMY_POINT_TRANSFORMER_RESULTS.md`. 5절의 runner(`scripts/run_omy_encoder_experiment.py`)와 `docs/point_transformer_plan.example.json`은 구현되어 있다.

## 0. 작업 원칙

첫 번째 컴퓨터의 rollout 작업과 독립적으로 진행한다. 실행 중인 코드·dataset·cache·환경을 수정/종료하지 않는다. 두 번째 컴퓨터에 새 checkout, 별도 환경, 새 output root를 만든다. 이미 변경사항이 있으면 보존하고 worktree/새 checkout을 쓴다.

출발점은 사용자에게 SSH 접속 정보를 추측해서 요청하기 전, 현재 머신·승인된 SSH host alias·기존 데이터 위치를 확인하는 것이다. 원본 호스트/사용자/목적지 경로가 없으면 그 정보만 물어본다. 암호·private key를 문서/로그/Git에 넣지 않는다. 별도 유료 클라우드 자원을 만들지 않는다.

## 1. 코드 준비 (두 번째 컴퓨터)

새 폴더에서 실행하는 실제 Git 명령:

```bash
git clone --branch feat/omy-point-transformer --recurse-submodules https://github.com/mjcha924/Robot-Aware-Foundation-Pose.git rafp-point-transformer
cd rafp-point-transformer
git status --short
git submodule status --recursive
```

서브모듈은 저장소에 고정된 revision을 유지한다. 기존 checkout이라면 변경사항을 보존한 상태에서 해당 branch와 submodule을 맞춘다. 다른 기기에서 이 branch에 업데이트하면 fetch 후 차이를 확인하고 non-force push로 통합한다.

## 2. 전송 inventory 작성 (원본 컴퓨터, 읽기 전용)

현재 학습/평가 plan에서 실제 경로를 읽는다. 아래는 기존 기록의 위치 후보이며 현재 존재 여부를 반드시 확인한다.

| 항목 | 기존 기록에서 찾을 위치 |
|---|---|
| train cache | `/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001/motion-train` |
| val cache | 같은 root의 `motion-validation` |
| expansion dataset | `/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001` |
| 초기 pose | 기존 outputs/omy_expansion_eval_5080_001의 initial-oracle / initial-registered |
| weights | cache manifest의 cfg/weight hash와 FP cfg의 ckpt_dir를 통해 해결 |
| 기준 checkpoint | frame-gate002의 matched none s42 및 provenance, 필요시 s43/44/visual-ft |

전송 manifest는 각 파일의 원본 root, 상대 경로, destination root, byte size, SHA256, 목적을 기록한다. 완료된 immutable artifact만 snapshot한다. 학습 중 변경되는 파일은 복사 대상에서 제외한다. 데이터 symlink는 보존만 해서는 대상이 빠질 수 있으므로 참조 파일을 inventory에 포함하고 검증한다. 경로 탈출(`..`)/외부 symlink는 명시적으로 해결한다.

### 필요한 범위

- Train/val cache 전체: manifest.json, heads.pt, samples와 관련 provenance.
- 원본 train86 및 expansion val16의 RGB-D, camera K/pose/timestamps, robot observations·joint inventory·link meshes, object CAD·texture, frames/sequence manifests, checksum 파일. Train 원본은 smoke/추후 입력 재검증에 사용하고 현재 학습은 cache를 사용한다.
- Dataset의 공용 mesh/robot/texture 등 공유 참조도 포함. Split별 clip 폴더만 복사하고 공유 파일을 누락하지 않는다.
- 초기 pose 파일은 val16에 해당하는 것과 등록/초기화 provenance.
- 동일 pretrained FP refiner/config; evaluator/registration이 요구하는 경우 scorer weights/config도 포함.
- 기준 checkpoint 및 source hash/환경 기록. 기존 거대한 rollout output 전체는 필수 아님.
- Test16 payload는 이번 bundle에서 제외한다. 원래 manifest는 참조용 보존하고 실제 실행은 train/validation selector로 제한한다. 필터 manifest가 필요하면 원본을 덮어쓰지 말고 별도 파일로 기록한다.

코드만 Git으로 받고 위 데이터는 SSH/로컬 디스크 등 승인된 경로로 별도 전송한다. Isaac Sim 설치나 전체 simulator asset library는 기존 데이터 학습/평가에 필요하지 않다.

## 3. 전송·검증

대상 디스크의 여유 공간을 inventory 총량과 새 checkpoint/log 공간을 합해 확인한다. 기존 자료가 있으면 SHA256으로 일치 여부를 확인해 재사용한다.

아래는 **실제 SSH alias와 경로로 치환한 뒤** 사용할 rsync 형태다. `.txt`에는 해당 source root 안의 검증된 상대 파일 경로만 넣는다. root별로 반복한다. 공간이 있는 경로는 remote quoting을 별도로 처리한다.

```bash
# 먼저 dry-run. SRC_HOST, SRC_ROOT, DST_ROOT는 실행 전에 실제 값 지정.
rsync -an --files-from=transfer-files.txt "${SRC_HOST}:${SRC_ROOT}/" "${DST_ROOT}/"
# 목록을 확인한 뒤 복사. --delete나 원본 삭제 옵션은 사용하지 않음.
rsync -a --partial --progress --files-from=transfer-files.txt "${SRC_HOST}:${SRC_ROOT}/" "${DST_ROOT}/"
# 목적지에서, 동일 상대 경로 기준으로 생성한 원본 checksum 검증.
(cd "$DST_ROOT" && sha256sum -c "$OMY_CHECKSUM_FILE")
```

빈 경로 변수를 허용하지 말고 source/destination을 로그에 출력해 확인한다. Source-root별 checksum 파일은 실제 전송 inventory에서 원본 기기에서 생성한다. 경로와 whitespace를 올바르게 처리하는 inventory/verify utility를 구현해 사용해도 된다. 전송 성공 exit code만으로 데이터 검증을 대체하지 않는다.

체크: train samples5523, val sample 수는 실제 manifest와 일치, cache geometry_version/weight hash, train86/val16 및 parent split 무중복. 자동 필터링으로 파일 수가 줄었다면 이유와 정확한 sample mapping을 확인한다.

### 절대 경로 이동

Data/config의 로컬 weight 경로는 destination에서 해결하되 semantic provenance와 원본 hashes는 유지한다. cache manifest 전체에 일괄 문자열 치환하거나 provenance mismatch 검사를 끄지 않는다. 원본 cfg 사본+로컬 override 또는 명시적인 path mapping을 사용한다. 원본 upstream weights와 cache heads.pt를 혼동하지 않는다.

## 4. 환경 재현

첫 기기의 최신 성공 실행 환경을 먼저 export한다: Python/PyTorch/torchvision/CUDA runtime/driver, pip freeze, conda explicit(사용 시), GPU 모델, submodule SHA, nvdiffrast/PyTorch3D/mycpp 빌드 정보. 인증정보가 포함된 index URL 등은 공유 artifact에서 제거한다.

기존 저장 기록은 Python3.10.22, torch2.8.0+cu128, torchvision0.23.0+cu128, nvdiffrast0.3.3, pytorch3d0.7.8이다. 이는 과거 성공 조합이며 새 머신에 무조건 강제할 최신 설치 명령이 아니다. 현재 성공 환경의 container image digest 또는 lock을 우선한다.

- Native conda 환경 폴더를 통째로 복사하지 말고 별도 env/container로 재현한다.
- Driver가 CUDA runtime을 지원하는지 확인한다. 임의 driver 변경/시스템 전체 torch 교체를 하지 않는다.
- FoundationPose native extensions는 두 번째 환경과 고정 submodule revision에 맞춰 빌드한다. 옛 CUDA GPU용 .so를 무조건 복사하지 않는다.
- 모델 추가는 순수 PyTorch이므로 새 pointops/spconv/FlashAttention/PTv3 패키지 설치 불필요.
- `requirements-training.txt`는 FP 전체 환경 설치 스크립트가 아니다. 동작 환경을 만든 뒤 필요한 추가 패키지만 설치하고 실제 version lock을 기록한다.

환경 확인 명령(활성 환경에서):

```bash
nvidia-smi
python -c "import torch; print(torch.__version__,torch.version.cuda); assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0)); x=torch.randn(32,32,device='cuda',requires_grad=True); x.square().mean().backward(); print('CUDA backward OK')"
python -m pip check
```

이후 import 검사, 저장 sample 한 batch 읽기, 기존 checkpoint forward, 실제 mesh 렌더, 기존 baseline 짧은 rollout을 순서대로 수행한다. 실패 trace를 보존하고 환경 문제를 해결한 뒤 구현 학습으로 넘어간다.

## 5. 구현·테스트·실험 runner

`OMY_POINT_TRANSFORMER_DESIGN.md`의 정확한 경량 구조를 구현한다. 기존 gate runner를 읽되 gate arm 의미를 encoder arm에 혼용하지 않는다. `point_encoder` metadata가 모든 로딩 경로에 전달되게 한다.

Claude가 제공할 산출물:

- Encoder 코드와 모델·trainer·evaluator 통합.
- `tests/test_point_transformer_encoder.py` 및 legacy regression 테스트.
- Plan 기반 stage runner(이름은 제안: `scripts/run_omy_encoder_experiment.py`). inventory/verify/env-check/smoke/train/evaluate/analyze 단계 또는 이에 대응하는 명확한 명령을 제공한다.
- `docs/point_transformer_plan.example.json`: data/cache/weights/initial poses/output paths, arms/seeds/hyperparameters, code/weight/data hashes, split·metric 규칙.
- 실제 명령을 채운 machine2 runbook, environment lock, resolved plan.

위 신규 script/JSON은 아직 존재하지 않으므로 지금 실행 가능한 것처럼 안내하지 않는다. 구현 후 --help와 dry-run을 검증하고 실제 명령을 보고서에 적는다.

## 6. GPU 실행 순서

1. 기존 checkpoint를 같은 short sequence에서 두 번 평가하여 새 환경의 반복성을 확인한다.
2. PN2/PT 각각 tiny train64/val32, 2epoch smoke와 실제 rollout. GT 없이 입력 구성 가능, gradient/metadata/재개 확인.
3. 작은 train subset overfit 진단으로 새 encoder 학습 경로를 확인한다. 이 수치는 성능표에 포함하지 않는다.
4. 코드·설정 commit, resolved plan 고정. 별도 output ID에서 PN2/PT×3seeds 본 학습. 원본 pretrained heads 출발, matched common weight/loader RNG, 기존 cache 사용.
5. Best.pt oracle val16 평가, registered 보조, 분석/시각화. test16 미개봉. 전체 및 모든 seed/clip 결과 보존.
6. 결과 doc `OMY_POINT_TRANSFORMER_RESULTS.md`, docs/results/<id>/plan·provenance·표·그림 작성, 같은 branch에 push. 큰 cache/weights는 Git에 넣지 않는다.

새 encoder가 학습되지 않거나 느리다는 이유로 평가 조건을 몰래 바꾸지 않는다. 메모리 문제로 batch를 바꾸면 양쪽 arm의 유효 batch/step budget을 맞춘 새 plan으로 다시 정의한다. 성능에 따른 seed 선별 금지.

## 7. 무인 진행과 보고

환경 확인·구현·테스트에서 끝내지 말고 본 학습·평가까지 이어간다. 일반 버그는 로그를 보존하고 수정/재검증한다. 접근정보/데이터 누락이나 범위 밖 시스템 변경이 필요하면 정확히 필요한 정보만 요청한다.

승인된 GPU를 순차 사용하고 다른 job을 죽이지 않는다. tmux 등 기존 세션 관리로 연결 종료 시에도 queue를 유지하고 attach 명령과 로그 위치를 알려준다. runner는 단계별 pending/running/completed/failed, exit code, plan hash를 기록하고 동일 완료 작업만 skip한다. 실패를 무한 재시도하지 않는다.

최종 보고: branch/commit, 전송 검증, 실제 환경, 테스트 결과, 완료/실패/대기 run, paired 성능과 비용, 반복성·한계. 실행을 걸어둔 상태와 완료 상태를 구분한다. 첫 GPU의 rollout 실험은 결과를 가져오기 전까지 자동 merge/결합하지 않는다.
