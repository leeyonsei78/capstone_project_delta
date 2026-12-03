# 보강 교차검증 표 — 논문 반영용

| 검증 항목 | 값 |
|---|---:|
| 선택 실행 수 | 30 |
| 셀 배분 | 9개 셀 × 3회 + 셀 0·4·8 각 1회 |
| 비교 필드 | 8개 |
| 정수 허용오차 0 일치 | 30/30 실행, 8/8 필드 |
| Python 기준 엔진 | python-sim (J-1) |
| Solidity 실행 엔진 | Hardhat 로컬 EVM, solc 0.8.20, viaIR |
| 비교 필드 | 계약 잔액, 장부 보험료, 지급 청구, 누적납입, 누적청구, 증권 활성상태, 대출 활성상태, 대출금 |

검증 이벤트열은 `create → pay → pay → autoCover 또는 pay → repay → requestLoan(조건부) → repay(조건부) → submitClaim`이다. 실행 ID는 사전등록 9셀 배분에서 선택했다. 원래 3,000회 Monte Carlo의 확률적 이벤트열 전체를 온체인에서 재생한 결과가 아니라, 동일 상태전이를 확인하는 결정적 프로브다. 원자료는 `experiments/circular_collateral/results/mc/crosscheck30_python.json`과 `crosscheck30_hardhat.json`이다.

기존 결과 그림 F1–F5는 보정된 월별 지급·환급 누계를 사용해 재생성했다. 그림 파일은 `experiments/circular_collateral/results/figures/`에 있다.
