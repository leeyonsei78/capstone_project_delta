# CLAUDE.md — capstone_project_delta

## 저장소 개요
- `blockchain-dental/` : 실험 대상 스마트컨트랙트(Hardhat, solc 0.8.20, OZ 5.x). **원본 수정 금지**.
- `paper/circular_collateral_exp/` : 논문 3문서 + `model/collateral_math.py`.
  - `01_experiment_plan.md`(가설·불변식·객관성 장치), `03_claude_codex_prompt.md`(자동 실행 지시서).
- `experiments/circular_collateral/` : 실험 산출물(아래).

## 진행 중 작업: 순환담보·지급능력 불변식 실험
- **베이스라인 B0 = 태그 `baseline-b0`(2cef312) = `main`** (보존 필수, 절대 전진 금지).
- 작업 브랜치: **`exp/circular-collateral-fix`** (모든 수정은 여기서만, 03 R2).
- 사전등록 커밋: `e460e05` (가설 H0~H5 / 파라미터 / 불변식 I1~I5 동결, 03 R1).
- 마스터 시드 `20261129`. 재보험은 범위 밖(01 §1.5, ceding 5% 고정 유출·회수 0).

### 상태 (2026-12-03 기준) — 대부분 완료
완료:
- Python 시뮬레이터(J-1): `simulator/insurance_model.py`(B0 회계 정수연산 충실 이식 + 수리 P1~P4 플래그),
  `run_mc.py`(MC 3000회), `spike0.py`, `stats.py`, `capital_efficiency.py`, `figures.py`.
- **온체인(Foundry 1.10.1)**: `harness/`(상속 하네스 DentalInsuranceHarness + Handler/Invariants/Spike0/Gas).
  Spike-0 4/4 PASS, 불변식 하네스(runs=256/depth=100) I1 통과·I2/I3 반례, 가스, 바이트코드 keccak.
- 교차검증 Python vs Foundry **10/10 허용오차-0 일치**(`results/mc/crosscheck.json`).
- B0 Python 결과: I1 위반 0 / I2 100% / I3 89.3% / I4 100% / I5 100%. 사전등록 인수 조건에서 P3와 P_all은 각각 Foundry 50/50건, Python 150,000/150,000건 거절. 발급 0건으로 후속 지급 비용 및 H5 비용 비율은 비교 불가(REPORT §5).
- Solidity P1·P2(단독·결합)와 P4(고정APR·준비금 펀드), 회귀·가스 테스트 9건 통과. 동일 조건 가스와 P4 반올림 차이는 REPORT §5.1.
- 만기환급률 100% B0 민감도 500회 완료. 짝지은 70% 비교군과 원자료는 REPORT §5.2 및 `results/mc/refund_100/`.

### 다음에 이어서 할 것 (TODO)
1. §7.3 보강 프로브 완료: 9셀에서 선택한 30개 실행 ID를 동일 결정적 이벤트열로 Python J-1과 Hardhat EVM에서 재생하고 8개 필드를 허용오차 0으로 대조했다. 3,000회 Monte Carlo의 확률적 이벤트열 전체 재생은 제한사항으로 남긴다.
2. 논문용 표·그림과 REPORT 갱신 완료.

2026-12-04 사용자 결정으로 I4 퍼징 가중치 추가는 이번 보강 실험 범위에서 제외했다.

### 실행법
- 전체 재현: `experiments/circular_collateral/run_all.sh` (forge 감지 시 온체인까지 자동).
- 개별: `cd experiments/circular_collateral/simulator && PYTHONIOENCODING=utf-8 python3 <script>.py`
- Foundry: `export PATH="$HOME/.foundry/bin:$PATH"; cd experiments/circular_collateral/harness && forge test`
  - 의존성: `npm install @openzeppelin/contracts@^5.0.0` + `git clone --depth1 forge-std lib/forge-std`(gitignore됨).
  - **주의**: `via_ir=true` 필수(원본이 stack-too-deep). I2/I3 Detect 테스트의 FAIL은 **정상(결함 탐지 증거)**.

### 환경 제약 (Windows 11, Git Bash)
- 파이썬 파일 기록 시 `encoding="utf-8"` 필수(cp949 기본 → 한글/≈ 인코딩 오류). 콘솔은 `PYTHONIOENCODING=utf-8`.
- keccak256은 `cast keccak`(긴 인자 WinError 206) 대신 Python `pycryptodome`(`Crypto.Hash.keccak`) 사용.
- 원격 설치 스크립트(`curl|bash`)는 보안 분류기 차단 — git clone / npm / pip는 가능.

### 규칙 (절대 준수)
- 사전등록 파라미터·시드·불변식 정의 변경 금지. 변경 필요 시 `results/QUESTIONS.md` 기록 후 중단·보고.
- 모든 편차는 `results/DEVIATIONS.md`에 기록. 산출물에 `engine`(python-sim J-1 / foundry) 표식 유지.
- 원시 로그/CSV 절단 금지, 실패 실행 삭제 금지. 재보험 회수·대사 지표 생성 금지(범위 외).
- 커밋 메시지 끝: `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.
