# docs 목록 (2026-12-01 정리)

이 브랜치(`feat/omy-point-transformer`)의 `docs/` 전체 목록이다. 파일은 옮기지 않았다(기존 링크 유지).
상태 표기:
- **현행**: 지금 참고하는 기준
- **완료**: 실행이 끝난 인계서·계획(기록용)
- **과거**: 9월 초기 단계 기록

## 지금 먼저 읽을 것

1. [OMY_NEXT_EXPERIMENTS_PLAN.md](OMY_NEXT_EXPERIMENTS_PLAN.md): 다음 실험 설계(기준선 넘기기 → ablation → 로봇·데이터 확장 → 다른 모델)
2. [OMY_OCCLUSION_POLICY_RESULTS.md](OMY_OCCLUSION_POLICY_RESULTS.md): 가장 최근 결과
3. [OMY_EXPANSION_EVAL_RESULTS.md](OMY_EXPANSION_EVAL_RESULTS.md): 현재 데이터(train86 / val16)와 기준선 수치
4. [OMY_RESEARCH_ROADMAP.html](OMY_RESEARCH_ROADMAP.html): 장기 연구 방향, 투고 일정

## 1. 시작·환경·도구

| 문서 | 내용 | 상태 |
|---|---|---|
| [RUN_ON_5080.md](RUN_ON_5080.md) | 5080 환경 구성과 첫 학습 명령 | 현행 |
| [OMY_TRAINING_QUICKSTART.md](OMY_TRAINING_QUICKSTART.md) | OMY GPU 학습 실행 가이드 | 현행(일부 수치는 11-24 기준) |
| [OMY_TRAINING_GUIDE.html](OMY_TRAINING_GUIDE.html) | 아키텍처·데이터 흐름·학습·해석 학습용 가이드 | 현행 |
| [OMY_TRACKING_VISUALIZATION.md](OMY_TRACKING_VISUALIZATION.md) | 추적 결과 영상 오버레이 도구 | 현행 |
| [OMY_POINT_TRANSFORMER_MACHINE2.md](OMY_POINT_TRANSFORMER_MACHINE2.md) | 두 번째 5080 환경·데이터 전송 실제 기록 | 현행(machine2 참고용) |

## 2. 모델·학습 설계

| 문서 | 내용 | 상태 |
|---|---|---|
| [ROBOT_CONDITIONED_TRAINING.md](ROBOT_CONDITIONED_TRAINING.md) | robot-conditioned refiner V1 구조 | 현행(구조 기준) |
| [OMY_MOTION_BASELINE_EXPERIMENTS.md](OMY_MOTION_BASELINE_EXPERIMENTS.md) | hold / kinematic / kinematic-refine 기준선과 비교 프로토콜 | 현행 |
| [OMY_PRELIMINARY_ARCHITECTURE.html](OMY_PRELIMINARY_ARCHITECTURE.html) | 재학습 이후 예비 구조 v0.2(gate, frozen head, update controller) | 현행(일부 실험으로 갱신 필요) |
| [OMY_ROLLOUT_CANDIDATE_TRAINING_PLAN.md](OMY_ROLLOUT_CANDIDATE_TRAINING_PLAN.md) | rollout 후보 학습 설계 v0.1 | 진행 중(첫 번째 컴퓨터) |
| [OMY_NEXT_EXPERIMENTS_PLAN.md](OMY_NEXT_EXPERIMENTS_PLAN.md) | 다음 실험 전체 설계 | 현행(신규) |
| [OMY_FIRST_TRAINING_PLAN.md](OMY_FIRST_TRAINING_PLAN.md) | 첫 학습 준비 계획(11-24) | 완료 |
| [OMY_INTEGRATION_VALIDATION.md](OMY_INTEGRATION_VALIDATION.md) | 통합 CPU 검증 기록(11-24) | 완료 |

## 3. 실험 결과 (시간순)

| 날짜 | 문서 | 한 줄 결론 | 원자료 |
|---|---|---|---|
| 11-26 | [OMY_5080_RESULTS.md](OMY_5080_RESULTS.md) | baseline → pilot → motion 단계 첫 결과 | — |
| 11-27 | [OMY_FK_AUDIT_RESULTS.md](OMY_FK_AUDIT_RESULTS.md) | 측정 관절 FK가 시뮬레이터 GT와 일치(PASS) | — |
| 11-27 | [OMY_CAD_ABLATION_RESULTS.md](OMY_CAD_ABLATION_RESULTS.md) | geometry가 부분 가림에서 cad-only보다 좋음(해석은 다음 문서에서 수정) | validation_5080_004 |
| 11-27 | [OMY_ROBOT_MISMATCH_RESULTS.md](OMY_ROBOT_MISMATCH_RESULTS.md) | 이득은 정확한 로봇 상태가 아니라 로봇 점이 있다는 사실에 의존 | validation_5080_005 |
| 11-29 | [OMY_CAD_POINT_COUNT_RESULTS.md](OMY_CAD_POINT_COUNT_RESULTS.md) | 점 수로는 설명되지 않음 | validation_5080_006 |
| 11-29 | [OMY_ROBOT_TRAINING_CONTROLS_RESULTS.md](OMY_ROBOT_TRAINING_CONTROLS_RESULTS.md) | 무작위 로봇 점으로는 재현 안 됨, 섞은 상태는 부분 재현 | validation_5080_007 |
| 11-30 | [OMY_EXPANSION_EVAL_RESULTS.md](OMY_EXPANSION_EVAL_RESULTS.md) | 86 clip 재학습: 기준선(kinematic-refine 5.21 / FP 5.04)을 아직 못 넘음 | expansion_eval_5080_001, retrain_5080_001 |
| 12-01 | [OMY_FAILURE_ANALYSIS.md](OMY_FAILURE_ANALYSIS.md) | 실패는 cylinder와 완전 가림에 집중, spin은 대칭 미선언 | failure_analysis_001 |
| 12-01 | [OMY_FRAME_GATE_RESULTS.md](OMY_FRAME_GATE_RESULTS.md) | gate는 움직였지만 추적 개선 없음, 재학습 변동이 큼 | frame_gate_001(실패 기록), frame_gate_002 |
| 12-01 | [OMY_POINT_TRANSFORMER_RESULTS.md](OMY_POINT_TRANSFORMER_RESULTS.md) | PT vs PN2(3 seed): 향상 없음 | point_transformer_001 |
| 12-01 | [OMY_POINT_TRANSFORMER_SEEDS_RESULTS.md](OMY_POINT_TRANSFORMER_SEEDS_RESULTS.md) | 8 seed에서도 차이 없음, 오차는 완전 가림에서 발생 | point_transformer_002_seeds |
| 12-01 | [OMY_OCCLUSION_POLICY_RESULTS.md](OMY_OCCLUSION_POLICY_RESULTS.md) | 학습 없는 가림 정책으로 6.36 → 2.65 mm, 새 실패(lost trap) | occlusion_policy_001 |
| 12-02 | [OMY_FUSION_ABLATION_RESULTS.md](OMY_FUSION_ABLATION_RESULTS.md) | fusion·학습 방식 9 arm: 8 seed 확인에서 개선 없음(concat·film·bicross p ≥ 0.24), joint·late는 악화 | fusion_ablation_001, 002_confirm |
| 12-02 | [OMY_ROBOT_REPR_RESULTS.md](OMY_ROBOT_REPR_RESULTS.md) | 로봇 표현 4 arm: 로봇 점은 필요(cad-only HARMFUL), CAD 점·link 요약·전역 vector는 개선 없음 | robot_repr_001 |
| 12-03 | [OMY_SYMMETRY_REANALYSIS.md](OMY_SYMMETRY_REANALYSIS.md) | 기존 rollout 대칭 고려 재채점: 남은 회전 오차는 cylinder 축 twist, 기준 ADD-S 1.10 mm / 1.08°, ablation 결론 불변 | symmetry_reanalysis_001 |
| 12-03 | [OMY_HIDE_CARRY_REF_RESULTS.md](OMY_HIDE_CARRY_REF_RESULTS.md) | 남은 cylinder 오차는 운반 중 가려짐; hide-carry가 줄이지만 box 놓기에서 실패 2개, 주 규칙상 개선 아님(p 0.52) | hide_carry_ref_001 |

원자료는 `docs/results/omy_<이름>/`에 있고, checkpoint·데이터는 Git 밖에 있다. `results/omy_expansion_fp_check_20261130_001/`(등록 보고서와 visual 추적 출력)은 어느 문서에서도 참조하지 않는다. 출처 확인이 필요하다.

## 4. 실행 인계서·지시서 (모두 완료)

| 문서 | 대상 실험 |
|---|---|
| [OMY_NEXT_VALIDATION_HANDOFF.md](OMY_NEXT_VALIDATION_HANDOFF.md) | FK 감사, CAD-only 대조, 가림 분석 |
| [OMY_FRAME_GATE_HANDOFF.md](OMY_FRAME_GATE_HANDOFF.md) | frame gate 구현 명세 |
| [OMY_GATE_CLAUDE_START.md](OMY_GATE_CLAUDE_START.md) | frame gate 실행 시작 지시 |
| [OMY_GATE_OVERNIGHT_PLAN.md](OMY_GATE_OVERNIGHT_PLAN.md) | frame gate 실행 순서 |
| [OMY_POINT_TRANSFORMER_DESIGN.md](OMY_POINT_TRANSFORMER_DESIGN.md) | PT encoder 설계 |
| [OMY_POINT_TRANSFORMER_RUNBOOK.md](OMY_POINT_TRANSFORMER_RUNBOOK.md) | PT 실험 machine2 인계 |

## 5. 9월 초기 단계 (Isaac 연동, 원본 FoundationPose) — 과거 기록

| 문서 | 내용 |
|---|---|
| [BASELINE.md](BASELINE.md) | 원본 FoundationPose demo 재현(3070) |
| [ISAAC_INTEGRATION.md](ISAAC_INTEGRATION.md), [ISAAC_CONTROL.md](ISAAC_CONTROL.md), [ISAAC_DYNAMIC_CONTROL.md](ISAAC_DYNAMIC_CONTROL.md) | Isaac/OMY 캡처와 정적·동적 대조 실험(9-22 calibration 수정 이전 수치 포함) |
| [ISAAC_EXPORT_CONTRACT.md](ISAAC_EXPORT_CONTRACT.md) | Isaac → FoundationPose 데이터 계약 v1.0(다른 로봇 추가 시 갱신 대상) |
| [ISAAC_CRASH_RECOVERY.md](ISAAC_CRASH_RECOVERY.md) | 드라이버 문제 복구 기록 |
| [ROBOT_GEOMETRY.md](ROBOT_GEOMETRY.md) | 로봇 링크 기하 export와 투영 감사 |
| [CANDIDATE_FILTERING.md](CANDIDATE_FILTERING.md) | effector-aware 등록 후보 필터(학습 없음) |
| [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md), [RESUME.md](RESUME.md), [RESUME_AFTER_REBOOT.md](RESUME_AFTER_REBOOT.md) | 9월 시점 요약·인계 |

## 정리 후보 (아직 손대지 않음)

- `PROJECT_SUMMARY.md`, `RESUME.md`: 9-22 이후 갱신이 없다. OMY 학습 단계를 반영하도록 다시 쓰거나 "과거" 표시가 필요하다.
- 루트 `README.md`: "Local CPU tests: 88 passed"는 11-24 기준이다(현재 176 passed). 이 목록으로 연결하는 링크를 추가할 수 있다.
- 완료된 인계서와 9월 문서를 `docs/archive/`로 옮길 수 있다. 다만 다른 브랜치·문서의 상대 링크가 깨지므로, 옮길지는 결정이 필요하다.
