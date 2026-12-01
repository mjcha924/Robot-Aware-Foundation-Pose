# 로봇 조작 추적용 합성 데이터 파이프라인 설계안

2026-12-01 · 예비 설계 v0.2 · 생성·학습 미실행


## 한눈에 보는 아키텍처

![추적을 위한 합성 데이터 생성 파이프라인](assets/synthetic_data_pipeline_ko.svg)

하나의 거대한 스크립트가 아니라, 로봇별 실행 방법만 교체하고 기록·검증·출력은 공유하는 구조입니다.

조건 설정 → 시뮬레이션 → 관측·정답 기록 → 데이터 검증 → 데이터셋 출력. OMY에서 완성한 뒤 두 번째 로봇에서 재사용을 확인하고 규모를 늘린다.

## 0. 권고 방향

‘로봇 조작 중 물체 추적을 위한 검증 가능한 합성 데이터·평가 파이프라인’을 만든다. 범용 시뮬레이터나 생성형 영상 모델 개발은 목표로 삼지 않는다.

우선 OMY 생성·검증 코드를 공통화하고 두 번째 로봇에서 작은 규모로 재사용성을 확인한다. 아키텍처 탐색은 기존 데이터로 계속하되 대량 생성은 pilot 검증 뒤에 한다. 새 로봇의 점군 입력 문제가 뒤늦게 발견되지 않도록 로봇B pilot은 아키텍처 확정 전에 진행한다.

발표 전 핵심은 재현 가능한 plan, 관측·GT 정합성, 조건별 추적 평가다. 두 번째 로봇은 pilot 성공을 목표로 하고, Cosmos와 미끄러짐 대량 생성은 완료를 전제하지 않는다. 아래 수량·범위·일정은 최적값이나 실행 결과가 아니라 논의용 제안이다.

## 1. 무엇을 기여할 것인가

주 질문: 로봇–물체 관계, 가림, 로봇 형상을 통제한 데이터가 로봇 기하 기반 추적의 효과와 실패 조건을 설명하고 개선하는가?

기여 후보는 세 가지다.
- 정확성: 동기화·좌표계·FK·투영·물리 동작을 검증한 데이터 계약.
- 재사용성: 로봇 adapter를 교체하여 시나리오·출력·검사를 재사용.
- 실험적 가치: 같은 수량의 반복 생성보다 조건 다양화가 유리한지 검증.

조명 randomization이나 pose 자동 저장 자체를 새 알고리즘으로 주장하지 않는다. 조건 설계·검증·분석과 실측 결과가 기여의 근거다. 평균 성능이 개선되지 않아도 조건별 결과·비용·실패 원인을 보고한다. 논문 채택이나 국내 학회 수준 충족을 미리 보장하지 않는다.

범용 다지 손 제어, 새 조작 정책 학습, 대규모 Cosmos 생성은 현재 범위 밖이다. 자산 수를 늘리는 것보다 신뢰 가능한 생성·검증·평가 연결을 먼저 완성한다.

## 2. 공통 파이프라인

생성 plan → 물리 episode → 관측 렌더 → 센서 변형 → 품질 검사 → split·패키징 → 고정 모델 평가 → 다음 train 생성 plan.

Robot adapter: 자산 경로·hash·이용 조건, 관절 순서·한계, base/tool 좌표계, FK, IK·제어, gripper, visual/collision mesh, 접촉 link 집합.
Scenario: 물체 기준 작업 목표와 동작 단계. 동일 관절 궤적을 다른 로봇에 복사하지 않고 각 adapter가 공통 작업 목표를 실행한다.
Observation: 카메라·보정·조명·재질·렌더 설정. 물리 seed와 외관 seed를 분리한다.
Recorder: simulation timestamp, RGB-D, 관절·base 관측, 물체·link GT, 접촉과 외력. substep 접촉 시간과 이미지 시간 대응을 기록한다.
Validator: 공통 기하·동기화 검사와 상황별 물리 검사를 분리한다.
Dataset builder: 부모 관계·split·버전·checksum·승인/거절 이력·비용을 저장한다.

같은 episode를 다른 조명으로 렌더링하려면 저장된 물리 상태의 replay 경로를 둔다. 같은 seed로 다시 시뮬레이션했다고 동일 움직임을 가정하지 않는다. 카메라 변경 시 camera-frame GT와 visibility를 다시 계산하고 정합성 검사를 반복한다.

## 3. 기존 코드에서 바꿀 부분

앞선 검토 대상은 feature/omy-tracking-dataset 브랜치다. 이번 문서 작성에서는 simulator를 실행하지 않았다.

- run_omy_expansion_*: 중복된 수동 variant 목록을 선언적 plan과 공통 runner로 이동.
- render_omy_expansion.py: 로봇별 하드코딩을 adapter로, 카메라·조명 값을 config로 분리. 기존 OMY 출력 회귀 검사.
- validate_omy_expansion.py: 안정 grasp, release, slip, 비접촉의 실측 판정 추가.
- audit_omy_recovery_window.py: 가림 구간에 실제 물체 이동·회전·재등장 조건을 결합.
- finalize_omy_expansion.py: episode/variant 계층, split 감사, 조건별 승인·실패 수 추가.
- 학습 reader와 FK/표면 샘플러: OMY 고정 관절·link 가정을 감사하고 robot metadata 경로 추가. 기존 checkpoint와 cache 계약 보존.

제안 경로: configs/generation/, src/data_generation/, scripts/run_generation.py. 아직 구현된 인터페이스가 아니다. 생성 구현은 feature/omy-tracking-dataset에서 분기한 feat/data-generation-pipeline-v1 브랜치를 권고한다. Point Transformer 작업과 섞지 않는다.

## 4. 데이터 계약과 누수 방지

episode_id는 독립 물리 실행, variant_id는 외관·시점·센서 변형, parent_group_id는 원본과 잘라낸 구간·재생·연관 파생 자료를 묶는다. 동일 parent_group의 모든 자료는 같은 split에 둔다. split은 생성 전에 배정하고 재시도도 같은 slot에 남긴다.

입력: RGB-D, calibration, measured joints/base, 알려진 로봇·물체 CAD.
정답·감사용: 물체 GT, simulator link GT, segmentation, 접촉·외력·controller phase. 이를 모델 입력에 자동 포함하지 않는다. Oracle mask 등록은 별도 조건으로 표시한다.

길이 m, 관절 rad, 시간 s, optical-axis depth와 invalid 규약, T_A_B 방향, quaternion 순서, timestamp를 고정한다. 오차가 적용된 관측과 깨끗한 GT는 분리한다.

코드·자산·설정 hash, simulator/renderer/driver 버전, seeds, 실행 명령, 승인 규칙 버전, attempt 이력, 비용을 저장한다. RGB 변형은 frozen CNN을 쓰더라도 새 visual cache를 만들어야 한다.

## 5. 단계별 데이터 수량

Q — OMY qualification: 3물체 × 6상황 × 1 = 18개 개발용 시도. 미끄러짐이 구현되지 않으면 해당 3개는 미완료로 남긴다. 개발 과정에서 본 자료는 test에 편입하지 않는다.

R — 두 번째 로봇 pilot: 3물체 × 3상황(부분 가림·안정 운반·release) × 2 = 18개 개발용 episode. adapter·FK·제어·reader 검증 목적이며 성능 확정용 benchmark가 아니다.

L — lighting pilot: 승인된 train episode 18개에 외관2종을 추가하여 36개 파생 영상. 기준 영상과 pairing하며 독립 episode 수는 늘지 않는다.

S — OMY 확대 목표: 3물체 × 6상황 × 10 = 180개 신규 독립 episode. 셀마다 train6/val2/test2, 총108/36/36. 개발 pilot과 별도다. 승인율과 비용을 보고 실행 여부를 결정한다.

M — 아키텍처 안정 후 로봇B 확대. 처음부터 로봇별180개를 약속하지 않는다. 로봇C는 미학습 평가가 목적이면 학습에 포함하지 않는다.

C — 선택적 Cosmos feasibility: train episode6개 × 외관2종 = 12개 짧은 변형. 정합성을 확인하기 전 본 학습에 넣지 않는다.

수량은 승인 목표다. 시도 수·탈락률을 함께 공개하고 미완료 셀을 다른 조건으로 몰래 채우지 않는다. 기존 데이터와 합칠 때 source 중복을 감사한다.

## 6. 상황과 난이도

여섯 상황: 정지 물체 부분 가림 / 정지 물체 완전·거의 완전 가림 / 안정 grasp·운반 / release·후퇴 / 로봇 비접촉 독립 움직임 / grasp 중 상대 운동·slip.

가림 초기 범위: 0.3–0.7초, 1–2초, 3–4초. 속도는 기존 제어의0.5/1/1.5배에서 탐색하되 실제 물체 선속도·각속도로 보고한다. 이 범위는 현실 분포를 실측한 값이 아니다.

셀당10개로 모든 조건의 완전 조합은 불가능하다. 균형 있는 부분 조합을 plan에 기록하고 빈 조합은 coverage 표에 표시한다. 모든 시나리오에 full-occlusion을 강제하지 않는다.

Strict full은 target pixels=0, near-full은 visible/amodal≤5% 또는≤10%로 별도 집계한다. 이동 중 가림과 정지 중 가림을 구분한다. 기존 최소2초 clear 재등장 조건을 유지한다.

Slip은 마찰·grip·가속도로 유발하고 손–물체 상대 pose, 접촉 지속, 낙하 여부로 확인한다. 비접촉 외력 운동을 slip으로 부르지 않는다. 정상 hold의 수치 흔들림과 slip의 경계는 pilot에서 정하고 본 생성 전에 고정한다.

완전 가림 중 임의 운동은 관측 불가능할 수 있다. 가림 중 오류와 재등장 후 회복 시간을 분리한다. GT phase·접촉 라벨로 gate를 구동하지 않는다.

## 7. 두 번째 로봇 선정

권고: 다른 팔 형태와 비슷한 평행 gripper. 검증된 USD/URDF·collision, FK, 제어기, 이용 조건, 실물 접근성을 기준으로 선택한다. 구체적 로봇 이름은 미확정이며 다지 손은 후속이다.

수용 순서: 로드 → joint limits·FK 투영 → 비접촉 sweep → 안정 grasp → release. 통과 전 추적 성능을 비교하지 않는다.

공통 점군 입력에서 큰 팔이 고정 점 예산을 독점하지 않는지, gripper coverage, normal, 후보 좌표계 정규화, radius grouping을 검사한다. 물체 근처 sampling에 GT 대신 현재 추정 pose를 사용한다. sampling을 바꾸면 OMY baseline에도 동일 정책을 적용한다.

실험 구분: OMY-only→B / OMY+소량B→B 별도평가 / OMY+B→미학습C. B 결과를 보고 아키텍처를 고르면 B는 완전히 손대지 않은 일반화 benchmark가 아니다. 개발용 B와 최종 평가의 역할을 명시한다.

초기 로봇 비교는 물체·조명을 맞춘다. 동일 task command가 동일 난이도를 보장하지 않으므로 실제 속도·가림·접촉을 함께 비교한다.

## 8. 외관·센서·Cosmos

Lighting은 기준·약한 확산광·측면광부터. 광량0.5–1.5배, 색온도3500–6500K는 탐색 시작점이다. episode 내 고정이 기본이며 과포화·암부 손실을 확인한다. 어려운 가림에만 어두운 조명을 배정하지 않는다.

카메라는 기존 시점 주변 작은 변화부터. target CAD 외관은 우선 유지하고 배경·조명부터 변형한다. 관측이 바뀌면 투영과 visibility를 재검사한다.

센서 오차는 상태1/2/3프레임 지연, 작은 관절 노이즈, depth 누락·경계 오류를 각각 평가한다. 물리 GT는 보존하고 관측 복사본만 수정한다. 실측 센서 오차가 있으면 범위를 그에 맞춘다.

Cosmos는 physics/GT 생성 대체재가 아니라 RGB 외관 변형 플러그인이다. 구조 조건을 제공해도 기존 GT 보존은 보장되지 않는다. 생성 RGB에서 윤곽·가림 경계·재등장 시간·물체 정체성·시간 일관성·depth 정합성을 검사한다. 원본 mask를 그대로 저장한 것은 정합성 증거가 아니다.

배경 중심 변형부터 고려하되 경계 합성과 그림자도 검사한다. 정합성 미확인 영상은 pose supervision에 넣지 않는다. 모델·해상도·길이별 VRAM과 속도를 확인하기 전 5080 가능 여부나 비용을 약속하지 않는다. Cosmos는 발표 핵심의 의존성이 아니다.

## 9. 품질 관문과 선택 편향

1. Schema·finite state·시간·단위·관절 순서.
2. CAD 투영·measured-joint FK와 audit GT 비교·RGB-depth 정합성.
3. 실제 물리 동작·관통·접촉·support·slip.
4. 실측 가림·재등장·물체 운동과 시나리오 일치.
5. Parent split·checksum·reader의 privileged-data 접근 차단·배포 완전성.

기존 threshold를 근거 없이 완화하지 않는다. 수정 시 규칙 버전을 올리고 영향받는 자료에 재적용한다. 새 기준은 pilot에서 정하고 본 생성 전에 고정한다.

모델이 잘 추적한 episode만 승인하지 않는다. 기술적 품질과 모델 성능은 분리한다. 실패 grasp는 성공 시나리오에서 탈락시켜도 원본과 이유는 보존한다. 물리적으로 유효한 낙하는 후속 독립 조건으로 다룰 수 있다.

Slot별 최대 재시도와 변경 가능한 제어 설정을 plan에 명시한다. Test 결과를 보고 생성기나 모델을 조정했다면 새로운 고정 test가 필요하다. 독립 프레임 수가 아닌 parent episode가 데이터 독립성의 단위다.

## 10. 모델·데이터 실험

PN2/PT와 rollout 탐색 중에는 새 데이터에 고정 checkpoint를 평가한다. 모델을 고른 뒤 데이터 ablation을 진행한다.

A: 기존 데이터 + 기존 분포의 추가 episode.
B: 기존 데이터 + 같은 수량의 균형 있는 새 상황 episode.
C: B와 같은 부모 episode + lighting 변형.

A/B는 추가 독립 episode 수·step·seed·초기화를 맞춘다. C는 부모 sampling과 총step을 맞추고 외관 선택만 바꾼다. 파일럿1seed는 기능 검증이고 최종 비교는 가능하면3seed를 모두 보고한다.

평가는 고정 val/test, oracle-init primary와 등록-init secondary(마스크 규약 명시). 기존 surface metric, translation/rotation, 대칭 보조 지표, 상황·물체·로봇·가림시간별 실패·회복을 병기한다.

회복 임계값과 연속 프레임 규칙은 사전 고정한다. 미회복 clip을 제외하지 않는다. 프레임을 독립 표본으로 간주한 신뢰구간 대신 paired episode 결과와 seed 변동을 보고한다.

Synthetic-only로 실세계 일반화를 주장하지 않는다. 실물 데이터는 GT 정확도와 입력에 보이는 marker의 영향 등을 확인해야 한다. 정량 GT가 없으면 정성 평가로 한정한다.

## 11. 일정·비용·완료 기준

12/01–03: 계약·adapter 경계·plan, OMY 회귀, 대표 생성 비용 측정.
12/04–07: OMY qualification, 로봇B pilot, lighting pilot.
12/08–11: 승인된 조건만 확대, 고정 모델 평가, 대조 학습.
12/12–14: 설정 변경 중단, 결과·실패·데모 정리.
12/15: 발표. 이후 slip 확대·제3로봇·데이터 규모·Cosmos 채택 여부 결정.

이는 제안 일정이며 실행 보장이 아니다. 로봇B grasp가 불안정하면 비접촉까지 검증했다고 정확히 보고한다. 생성과 학습이 같은 GPU라면 자원 일정을 분리하고 기존 job을 중단하지 않는다.

비용은 capture/render·audit·encoding·cache·저장bytes를 대표 시도에서 측정한다. 예상 비용은 승인목표/실측승인율×시도당비용+최종검사비용으로 추정하고 상황별 차이를 보고한다.

MVP 완료: OMY 공통 runner, 고정 plan, manifest·검증 보고, split 감사, 고정 모델의 조건별 평가 재현. 다중 로봇 완료는 B에서도 실제 승인 episode와 tracking 실행이 있어야 한다. 180개·Cosmos 완료는 MVP 필수가 아니다.

## 12. 다음에 함께 확정할 사항

기본 권고는 추적 특화 pipeline, 평행 gripper 로봇B, qualification 우선, Cosmos 보류다.

결정이 필요한 항목은 ① 실제 접근 가능한 로봇B 자산·실물 후보 ② 생성 머신·저장 공간·simulator 버전 ③ slip 제어 개발에 쓸 시간이다. 나머지 공통 계약과 OMY adapter 설계는 이 결정 전에도 진행할 수 있다.

다음 구현 문서는 실제 asset revision, 수용 threshold, runner와 stage 명령을 확정해야 한다. 아직 없는 script나 미확인 경로를 실행 가능한 명령처럼 안내하지 않는다. 본 문서는 설계 초안이며 생성기 수정이나 데이터·학습 실행 결과가 아니다.

## 참고 자료

기존 생성 코드: https://github.com/mjcha924/Robot-Aware-Foundation-Pose/tree/feature/omy-tracking-dataset/scripts
생성 설정: https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/feature/omy-tracking-dataset/configs/omy_tracking/pilot_capture.json
Isaac SDG: https://docs.isaacsim.omniverse.nvidia.com/6.1.0/replicator_tutorials/tutorial_replicator_sdg_workflows.html
Replicator: https://docs.omniverse.nvidia.com/extensions/latest/ext_replicator/randomizer_details.html
Cosmos: https://github.com/nvidia-cosmos/cosmos-transfer2.5

외부 자료는 기능과 접근 방식의 근거다. 수량·일정·우선순위는 우리 프로젝트의 제안이다.
