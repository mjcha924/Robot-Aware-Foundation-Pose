# 프레임별 geometry gate: Claude 구현·학습·평가 인계서

작성: 2026-11-30. **이 문서는 구현 명세다. 아래 신규 옵션·runner는 아직 구현되지 않았다.**
기준 코드: `feat/omy-training-ready`, `8687d503317aa48cd31fe8e0d168de9afd61c006`.
2026-12-01 실행 지침: `feat/omy-frame-gate`에서 작업한다. `OMY_GATE_CLAUDE_START.md` → `OMY_GATE_OVERNIGHT_PLAN.md` → 본 명세 순서로 읽는다. 실제 재학습은 완료됐으며 아래 초기 배경은 작성 당시의 기록이다. 기존 실행/output/cache/checkpoint를 덮어쓰지 않는다.

## 1. 목적과 범위

질문: 같은 PointNet++ geometry와 cross-attention에서 **입력에 따라 기하 정보의 사용 강도를 조절하면**, 기존 geometry의 부분 가림 이득을 유지하면서 다른 조건의 손해를 줄일 수 있는가?

이번 구현은 프레임별 scalar gate만 추가한다. encoder 교체, token별 gate, motion 입력, 추가 GT 입력, 새로운 loss, branch dropout, state corruption 학습, kinematic routing은 제외한다. 이들을 동시에 바꾸면 gate 효과를 구분할 수 없다.

현재 확장 데이터 중간 보고에서는 파일럿 geometry가 visual-ft보다 부분 가림(0.74 vs 1.20 mm), grasp(2.97 vs 9.47), release(3.76 vs 8.93)에서 좋았다. 완전 가림에서는 63.90 vs 54.53 mm로 나빴다. 이는 **재학습 전 파일럿 모델의 66클립 평가**이며 새 gate의 baseline 수치가 아니다. 재학습 결과는 아직 이 문서에 반영하지 않았다.

출처: [확장 평가 중간 보고, 고정 revision](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/878ae65ddb805a2bd4d8b0943db6a034dd549667/docs/OMY_EXPANSION_EVAL_RESULTS.md).

## 2. 구조: 기존과 새 모델

기존 `RobotConditionedRefiner.forward_tokens`:

```text
V = frozen visual tokens                         [B,L,512]
G = robot_norm(robot_encoder(points))             [B,32,512]
C = attention(visual_norm(V), G, G)               [B,L,512]
F = V + alpha * C
heads(F) -> translation / rotation correction
```

geometry 모드의 기존 규약을 유지한다. robot 512 + CAD 256점; velocity 6:9와 validity 10은 0. CAD-only로 바꾸거나 point 수를 바꾸지 않는다.

### 2.1 Gate 계산 명세

```python
# 의사코드: 신규 gate 내부. 실제 구현 파일은 아래 참조.
v = layer_norm(V.mean(dim=1), (512,))  # affine=False, eps=1e-5
c = layer_norm(C.mean(dim=1), (512,))  # affine=False, eps=1e-5
z = cat([v, c], dim=-1)                # [B,1024]
u = Linear(128, 1)(GELU(Linear(1024, 128)(z)))
g = sigmoid(u)                        # [B,1], 0..1
m = 2 * g                             # 초기 배율 1, 범위 0..2
F = V + alpha * m[:, :, None] * C      # broadcast [B,1,1]
```

- Gate 입력은 V와 C만 사용한다. GT pose/visibility/contact/phase, 미래 프레임, GT 오차를 넣지 않는다. GT는 기존 loss 및 사후 분석에만 사용한다.
- MLP 첫 Linear는 일반 초기화, 마지막 Linear의 weight와 bias는 모두 0. 따라서 최초 g=0.5, m=1이고 **같은 공통 weight의 기존 모델과 최초 출력이 일치**한다.
- alpha는 기존 `residual_scale` 그대로, 초기값 0.01, trainable. alpha의 범위/optimizer 정책도 바꾸지 않는다.
- 이전 대화의 `F=V+alpha*g*C`에 g=0.5를 바로 쓰면 초기 residual이 절반이 된다. 이 실험은 그 혼동을 피하려고 **정규화된 gate 배율 m=2g**를 쓴다. g는 0..1이지만 실제 배율은 0..2이며, 감쇠와 증폭 모두 가능하다. g=0.5가 기존 강도, g=0이 분기 차단이다. 단순한 신뢰 확률이 아니다.
- Gate와 C를 detach하지 않는다. pose loss가 encoder, attention, gate로 전파된다. 마지막 layer가 0이므로 첫 backward에서 gate 첫 layer gradient가 0일 수 있다. 두 번째 이후 update를 포함해 검증한다.
- Gate 하나를 모든 visual token과 translation/rotation head에 공유한다. B/L을 하드코딩하지 않는다.
- 정확히는 **한 frame의 각 hypothesis/refinement 호출마다 scalar 하나**다. 여러 후보/iteration이 있으면 서로 다른 g가 나온다. 시간 memory는 없다. 프레임별 로그에 hypothesis/iteration 식별자를 남긴다.
- Soft gate이므로 PointNet++와 attention 계산을 생략하지 않는다. 속도 향상은 목표가 아니다.

### 2.2 옵션과 호환성

`mode=geometry`는 유지하고 별도 architecture 필드 `fusion_gate={none,frame,constant}`를 제안한다.

| 값 | 정의 | 역할 |
|---|---|---|
| none | 기존 F=V+alpha*C; gate 모듈 없음 | 직접 비교 기준 |
| frame | 위 MLP에 z 입력, m=2sigmoid(MLP(z)) | 제안 모델 |
| constant | 같은 MLP에 z와 같은 shape의 고정 ones 입력 | 입력 의존성 대조 |

constant는 프레임 내용에 무관한 전역 학습 배율이다. 같은 수의 MLP 파라미터와 optimizer 설정을 갖지만 표현력/유효 자유도까지 완전히 같은 것은 아니다. alpha와 중복된 전역 스케일링을 허용하는 진단군으로 해석한다.

Gate 입력 모듈은 공통 모듈 뒤에 생성하거나 독립 RNG 범위에서 초기화한다. 같은 seed만 준다고 공통 weight·shuffle가 같아지는 것은 아니다. 공통 state_dict tensor equality와 별도 DataLoader generator로 이를 확인한다.

기존 checkpoint에 gate metadata가 없으면 legacy none으로만 읽는다. frame checkpoint를 none 모델로 조용히 읽거나 `strict=False`로 차이를 숨기지 않는다. `fusion_gate`, version, hidden_dim=128, pooling/normalization, g0=0.5, multiplier=2 등 architecture metadata를 저장하고 resume/rollout에서 검증한다. 기존 cache의 V/points는 그대로 재사용할 수 있다. cache identity와 model identity를 혼동해 불필요한 cache 재생성을 요구하지 않는다.

## 3. 수정 대상과 산출물

| 대상 | 필요한 작업 |
|---|---|
| `src/robot_conditioned_pose/model.py` | FrameGate, none/frame/constant fusion, 선택적 진단 반환 |
| `scripts/train_robot_refiner.py`, `src/robot_conditioned_pose/trainer.py` | CLI, optimizer 포함 확인, architecture metadata, gate TensorBoard/JSONL |
| `scripts/evaluate_robot_tracker.py` 및 checkpoint 생성 경로 | metadata로 구조 복원, gate override와 프레임 로그 |
| `src/robot_conditioned_pose/contracts.py` 또는 별도 model contract | 엄격한 architecture/resume 호환 검사 |
| `scripts/run_omy_comparison.py` 또는 신규 runner | 기존 비교 기능 유지, 아래 실행 단계 자동화 |
| `tests/test_frame_gate.py` (신규) | 아래 기능 검증 |
| `docs/OMY_FRAME_GATE_RESULTS.md` (신규) | 완료된 값만 기록, baseline/seed별/condition별 결과 |

새 orchestration 파일 `scripts/run_omy_frame_gate_experiment.py`를 만들고 `plan/train/evaluate/analyze` 단계, dry-run 기본값, `--execute` 명시 실행을 지원한다. 경로는 plan.json에 명시하고 임의 GPU 경로를 코드에 박지 않는다. 실패·재개 시 성공 output을 덮어쓰지 않고 plan/architecture/hash가 같은 완료 작업만 건너뛴다.

## 4. 공정한 학습 설계

### 데이터

- Train: 기존 pilot train 36 + expansion train 50 = 86 clips. 실제 manifest와 진행 중 retrain plan을 읽어 확인한다.
- Validation: expansion validation 16 clips. 물리 parent가 train과 겹치지 않는지 먼저 검사한다. 기존 pilot validation 9는 보조 regression 표로만 보고 주 checkpoint 선택에 섞지 않는다.
- Test: expansion test 16은 이번 개발 실험에서 열지 않는다. 구조·선택 규칙을 확정한 후 별도 최종 평가한다.
- retrain 후 expansion train 50을 포함한 66개 평균을 held-out 성능으로 보고하지 않는다.
- 모든 arm에 동일 temporal cache, candidate pose, sample 목록/순서, CAD loss 점, preprocessing/decoder를 사용한다. 최신 회전 decoder의 transpose 규약을 유지한다.

### 공통 학습 설정

먼저 진행 중 `omy_retrain_5080_001`의 실제 plan/run.json과 cache hash를 읽고 다음 값과 대조한다. 차이가 있으면 실행 전 최종 plan에 확정하고 **모든 arm에 같은 값**을 적용한다.

| 설정 | 이번 실험 기본값 |
|---|---|
| seeds | 42,43,44 |
| epochs / batch | 20 / 4 |
| encoder | FoundationPose encodeA/encodeAB frozen + eval |
| heads | 동일 pretrained heads에서 시작, epoch 0부터 학습 |
| branch/gate LR | 1e-4 |
| head LR | 1e-5 |
| optimizer | AdamW, weight_decay=0.01, betas=(0.9,0.999), eps=1e-8 |
| gradient clipping | global norm 1.0, 동일 적용 |
| loss / scheduler / AMP | 기존 retrain과 동일; gate 전용 loss·scheduler 추가 없음 |
| best.pt | expansion val one-step surface loss 최소, 동률이면 먼저 나온 epoch |

같은 seed에서 encoder/attention/heads/alpha 초기 tensor는 같아야 한다. gate용 RNG가 training dropout/shuffle 상태를 바꾸지 않도록 학습 시작 RNG 및 loader generator를 통제한다. GPU 연산의 완전 결정성 여부는 별도 기록한다. 파라미터 수·시간은 늘어나므로 “동일 compute”가 아니라 “동일 데이터·step 예산” 비교라고 쓴다.

### 실행 arm 및 예산

1. geometry-none × 3 seeds
2. geometry-frame × 3 seeds
3. geometry-constant × 3 seeds

핵심 비교는 frame vs none, constant는 frame별 적응 자체의 설명을 강화한다. 최대 9회 학습. 기존 재학습 geometry 3개가 데이터·설정·초기 weight·선택 규칙까지 일치하면 none으로 재사용하여 새 학습은 6회다. 설정이 다르면 fresh none을 돌린다. **학습 완료 geometry에 gate만 붙여 추가 20 epoch 돌린 모델과 기존 20 epoch 모델을 비교하지 않는다.**

reference로 같은 86clip visual-ft 3 seeds와 원본 FoundationPose, kinematic-refine을 같은 val16/초기화로 평가한다. 기존 checkpoint가 완전히 맞으면 재사용한다. random/CAD 모델 재학습은 이번 최소 범위에 포함하지 않는다.

기존 모델과 비교할 때 heads 정책은 동일하게 유지한다. visual-only heads를 고정하는 별도 fallback 설계는 이번 실험과 섞지 않는다. g=0이어도 fine-tuned heads이므로 원본 FP나 visual-ft로 되돌아가는 것은 아니다.

## 5. 평가 순서와 사전에 고정할 지표

### 단계 A: 구현 확인 → smoke

- CPU 단위 검증 후 seed42, 2 epoch, 고정 소규모 train/val subset으로 GPU smoke.
- full run과 output 폴더 분리, smoke 모델은 성능표에 사용하지 않는다.
- gradient/NaN/로그/재개/rollout 경로를 확인한다. smoke는 성능 판정용이 아니다.
- GPU를 다른 재학습과 공유한 시간은 speed benchmark로 쓰지 않는다. 5080 한 장에서 순차 실행. 측정한 epoch 시간으로 나머지 run 시간을 계산하고 peak allocated/reserved VRAM을 기록한다.

### 단계 B: 주 실험

위 9회(또는 적격 baseline 재사용 시 새 6회)를 같은 예산으로 학습한다. one-step val로 best.pt를 선택한다. rollout을 보고 checkpoint를 다시 고르지 않는다. best.pt가 주 결과, last.pt는 선택 규칙 민감도 보조 결과다.

**Oracle-first-frame rollout**을 주 평가로 고정한다. 모든 모델 동일 초기 pose, stride, refinement 횟수, mask 사용, renderer 설정; frame0 제외, GT reset 없음. **Registered initialization**은 별도 보조 평가로 같은 저장된 초기 pose를 공유한다. GT visible mask를 등록에 쓴 경우 oracle-mask-assisted 등록이라고 명시한다. 등록 실패를 조용히 제외하지 말고 전체 시도 수와 함께 보고한다.

평가 CAD 표면 4096점/seed2026, 기존 canonical surface metric 유지. per-clip 평균을 낸 뒤 clip macro 평균; 세 seed를 각각 계산하고 평균/표준편차(ddof=1)를 제시한다.

주 지표: **expansion val16 전체 macro surface error(mm)의 frame−none paired difference** (음수면 개선).

함께 반드시 보고할 것:

- 다섯 조건(partial/full occlusion, grasp transport, release retreat, relative motion)별 macro, clip 수, 물체별 표.
- translation mm, rotation deg, 최종 surface>50mm lost 건수/분모, surface>0.1 diameter인 프레임 비율. lost와 frame failure를 혼동하지 않는다.
- 가림 후 회복: 기존 metric 구현/threshold를 그대로 재사용하고 plan에 정확히 명시. visible>=50% 첫 프레임 뒤 surface<=0.1diam 5연속 프레임이면 회복으로 정의하는 신규 보조 지표를 쓸 경우 모든 arm에 적용하고, 회복시간은 첫 성공 프레임까지 실제 timestamp로 계산한다. clip 끝의 미회복/5frame 확인 불가를 실패/관측 부족으로 구분해 분모를 공개한다.
- ADD-S는 대칭 때문에 회전 오류를 숨길 수 있으므로 보조값. 현재 primary metric을 바꾸지 않는다.
- seed별 paired delta, clip별 paired delta, 실패 사례. 프레임을 독립 표본으로 간주해 유의성을 과장하지 않는다. CI를 만들면 같은 물리 parent를 묶은 paired bootstrap을 사용하고 16clip/3seed의 제한을 밝힌다.

사전 해석 규칙: 전체 평균 개선과 함께 partial의 기존 이득이 유지되는지, full/release에 손해가 옮겨가지 않는지 본다. “모든 조건 개선”은 각 조건 결과가 뒷받침할 때만 쓴다. 전체 평균만 좋아지고 partial이 악화되면 trade-off로 보고한다. 임의로 작은 개선 폭에 성공 임계값을 나중에 맞추지 않는다. 3seed 결과는 탐색적이며 독립 test의 최종 확인 전 일반화 주장은 제한한다.

### 단계 C: gate가 실제로 적응하는가? (추가 학습 없음)

frame best.pt 각 seed에 대해 같은 val16에서:

1. learned gate: 정상 평가.
2. fixed g=0.5 (m=1): 학습된 네트워크에서 순간 gate 조절 제거.
3. fixed g=각 checkpoint의 **train cache에서 eval mode로 측정한 평균 g**: 평균 강도를 보존한 전역 gate. val/test로 이 값을 맞추지 않는다. cached one-step 분포에서의 평균이라는 한계를 기록한다.
4. fixed g=0 (m=0): branch-off 진단. 원본 FP baseline이라고 부르지 않는다.

2~4는 추론 분포를 바꾸는 개입이다. 성능 변화 하나만으로 causal mechanism을 확정하지 않는다. constant를 처음부터 학습한 arm과 함께 해석한다. gate가 다르게 나오기만 하고 fixed gate보다 좋지 않으면 “상황 적응이 성능 향상 원인”이라고 결론내리지 않는다.

추가 robustness 보조평가: geometry-none/frame에 동일 delay15, joint noise0.02rad, donor swap을 적용한다. 기존 mismatch 구현·donor map·seed를 공유하고 current camera/hypothesis/CAD는 유지한다. clean 대비 악화량을 비교한다. geometry의 zero-velocity는 이미 0이므로 유효한 신규 대조가 아니다. 해당 교란이 너무 약하면 gate가 안 변해도 실패라고 단정하지 않는다.

## 6. 로그와 그림

Training/TensorBoard: 기존 loss/LR/alpha 외에 g mean/std/p05/p50/p95, g<0.05 및 >0.95 비율, m 통계, gate gradient norm, gate parameter norm, 아래 residual ratio, train/val 분리. validation 진단은 eval mode. constant gate std는 batch 내 거의 0이어야 한다.

```text
residual_ratio[b] = ||alpha * m[b] * C[b]||_F / (||V[b]||_F + 1e-8)
```

alpha가 음수일 수도 있으므로 alpha 자체와 ratio 둘 다 저장한다. g/alpha만 보고 실제 기여 크기를 말하지 않는다. 로그로 GPU tensor graph를 보관하지 않고 detach해 저장한다.

Rollout JSONL/CSV: model,seed,sequence,frame,timestamp,hypothesis_id,iteration,g,m,alpha,residual_ratio,pose_prediction; GT error/visibility/phase는 별도 평가 필드로 분리. gate 입력으로 역유입되지 않도록 한다.

그림: (1) 같은 clip 시간축의 surface error와 g/m, (2) visibility는 별도 평가 track, (3) 조건별 paired delta, (4) seed별 결과, (5) 정상/교란 입력 비교. 좋은 clip만 선택하지 말고 대표/최악/기존 회복 실패 clip의 선택 기준을 적는다. 완전 가림에서는 geometry gate만 꺼도 시각 업데이트는 계속된다는 점을 설명한다.

## 7. 구현 완료 검증 기준

- none은 기존 checkpoint와 동일 출력/기존 테스트 통과. 기존 CLI 기본 동작 변경 없음.
- frame 초기 m=1일 때 동일 공통 weight none과 fused/output allclose; constant도 동일. CPU FP32 atol=1e-6, rtol=1e-5를 기본으로 두고 GPU precision 차이는 별도 명시.
- batch=1/4, 다른 L에서 scalar broadcast 및 sample별 독립 동작 확인. frame gate에 한 sample 변경이 다른 sample gate에 영향을 주면 안 됨(eval).
- g=0이면 해당 모델의 heads(V), g=0.5이면 heads(V+alpha*C). alpha가 학습 중 음수가 돼도 식을 그대로 유지.
- 두 번 이상 optimizer step 후 gate/encoder/attention gradient와 업데이트 확인, frozen CNN은 불변. heads는 공통 정책대로 업데이트.
- 진단 on/off 출력 동일, train/rollout 같은 fusion 경로. bypass의 기존 의미 보존.
- checkpoint roundtrip/resume 일치; architecture mismatch 명확히 실패; legacy none 로딩 성공.
- RNG/공통 초기 tensor·loader 순서 검증; gate logging이 RNG를 소비하지 않음.
- 관측 입력에서 GT label 제거해도 추론 가능. 분석용 GT visibility를 gate가 읽지 않음.
- smoke 종료, 전체 실험 명령 dry-run 검토 후 본 학습. 현재 실행 중인 retrain과 자원 충돌은 피한다.

## 8. Claude가 제공할 실행 인터페이스

아래는 **구현 후 제공해야 할 인터페이스 계약**이다. 현재 실행 가능한 명령이 아니다. plan 단계에서 실제 cache/manifest/checkpoint 경로를 받아 resolved plan.json과 경로·hash·설정 검증 결과를 생성한다. 누락을 추측해서 채우지 않는다. plan.example.json도 제공한다.

```bash
# 구현 후: 복사한 예시의 실제 경로를 먼저 채운다.
cp docs/frame_gate_plan.example.json frame_gate_plan.json
python scripts/run_omy_frame_gate_experiment.py plan --plan frame_gate_plan.json
python scripts/run_omy_frame_gate_experiment.py train --plan frame_gate_plan.json --smoke --execute
python scripts/run_omy_frame_gate_experiment.py train --plan frame_gate_plan.json --execute
python scripts/run_omy_frame_gate_experiment.py evaluate --plan frame_gate_plan.json --execute
python scripts/run_omy_frame_gate_experiment.py analyze --plan frame_gate_plan.json --execute
```

실행 기본값은 dry-run이고 --execute 때만 실행한다. plan에는 train/val cache, dataset manifest, seed, arms, 공통 hyperparameters, init pose paths, gate interventions, selection/metric 규칙, output root, code SHA, checkpoint SHA, manifest/cache hash를 포함한다. 본 학습 시작 후 plan 수정 대신 새 experiment ID를 만든다.

완료 시 구현 commit, 테스트 요약, 실제 5080 명령, 걸린 시간/VRAM, 미완료 항목을 보고하고 결과 doc 및 HTML 28절을 업데이트한다. 이 인계 단계에서는 GPU 학습을 실행하지 않는다.
