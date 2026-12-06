# 온체인 보험 회계 무결성 실험 요약

## 목적

E1의 사전등록 조건과 결과는 그대로 보존하고, 별도 E2 시나리오로 실제 영업 사례에 가까운 `7+3` 구조를 검토했다. E1은 50개 증권·36개월·3,000회 Python 시뮬레이션과 Foundry 하네스를 사용했고, E2는 원화 정수 단위의 결정적 120개월 원장 시나리오다.

## E2 입력

| 항목 | 값 |
|---|---:|
| 월 보험료 | 1,003,420원 |
| 직접 납입 | 84개월 |
| 대환 납입 | 36개월 |
| 직접 납입 합계 | 84,287,280원 |
| 대환 원금 | 36,123,120원 |
| 보험료 원금 기준 증가율 | 42.857143% |
| 연 단리 | 3.75% |
| 3년 단리 이자 | 4,063,851원 |
| 대출 원리금 | 40,186,971원 |

42.857143%는 보험료 원금만 비교한 값이다. 이자는 별도로 3년(1,095일) aggregate loan에 대해 계산했다.

## E1 핵심 결과

B0에서 I1 현금정합 위반율은 0.0%였지만, I2 대변정합은 100%, I3 순환담보는 89.3%, I4 지급능력은 100%, I5 펀드분리는 100%였다. 첫 위반 중앙값은 각각 I2 3개월, I3 9개월, I4 1개월, I5 2개월이다. 평균 유입 없는 계상 비중은 0.034448834, 담보 팽창계수는 1.0357485366666666, 지급 실패율은 0.899945였다.

P3/P_all은 사전등록 인수 조건에서 Foundry 청약 50건을 모두 거절하고 0건을 발급했다. 따라서 발급 후 지급 비용 비교는 산출하지 않았다. 이 한계는 논문에서 명시했다.

## E2 결과

### B0

84개월 현금납입은 84,287,280원이지만, 36개월 대환분을 더한 B0 장부 보험료는 120,410,400원이다. B0의 담보 기준은 totalPaid이므로 최대 대출한도는 67,429,824원이다. 현금납입만으로 계산한 한도 47,200,876원보다 20,228,948원 크다.

### P1/P2/P3

- **P1:** 장부 보험료를 현금 84,287,280원과 대환 receivable 36,123,120원으로 분리한다. 단독 P1은 담보 기준까지 바꾸지 않으므로 B0식 담보 팽창은 남는다.
- **P2:** 현금납입 기준 담보를 사용하고, 대환 누적을 현금납입의 50% 이내로 제한한다. E2 대환 원금은 한도 42,143,640원 이내이므로 대환 receivable은 기록되지만 담보를 늘리지 않는다.
- **P3:** 현금 유입이 0인 신규 발행 경로를 거절한다. P3와 P1+P2+P3 모두 해당 경로에서 발급되지 않았다.
- **정상 약관대출 통제:** 이미 발행되어 84개월 현금납입을 완료한 증권에서 36,123,120원 현금대출을 요청했다. P1, P2, P3, P1+P2, P1+P2+P3의 5개 수리 마스크 모두 허용되어 5/5, 즉 100%였다. 이는 P3가 모든 약관대출을 금지한다는 뜻이 아니라, 무담보 신규 발행과 정상적인 현금 기반 대출을 구분한다는 뜻이다.

## 교차검증 및 한계

Python과 별도 Solidity E2 ledger adapter는 6개 마스크·20개 필드를 허용오차 0으로 일치했다. E2 JSON 교차검증 엔진은 Hardhat EVM(solc 0.8.20)이며, Foundry는 별도 회귀 테스트로 실행했다. 원본 E1 컨트랙트는 증권당 활성 대출 1건만 표현하므로, E2의 36개월 대환분은 별도 aggregate adapter로 모델링했다.

기존 Windows 결과를 덮어쓰지 않고, 커밋 `7098fed642c5a9db6fc02419c7d14ea76659dfce`의 clean clone을 VirtualBox Ubuntu에서 독립 재현했다. E1 3,000회 B0 수치가 일치했고, E2 6-mask·20-field 비교와 선택 30-run 프로브가 Hardhat에서 허용오차 0으로 일치했다. 30-run 프로브는 Foundry에서도 허용오차 0으로 일치했으며, Node 22.14.0 직접 실행 Hardhat 회귀는 185 passing이었다. 이는 새 사전등록 실험이 아니라 실행환경 독립성 검증이다. 전체 로그·해시·JSON 스냅샷은 `results/reproduction_ubuntu/`에 저장했다.

SCIE 심사 대응용 보강으로 직접납입 기간 6개 × 대환 기간 6개 × 금리 3개, 총 108개 결정 셀의 민감도 분석을 별도 실행했다. B0 담보 팽창은 대환기간이 늘수록 단조 증가했고, P2의 거절량은 현금납입 50% 경계를 정확히 따랐다. 84개월 직접납입의 P2 경계는 42개월이며, 60개월 대환을 시도하면 42개월을 허용하고 18개월을 거절했다. 별도 Python 정상 현금대출 경계 표는 수리 마스크 5개를 라벨링해 한도 이내 요청 20/20건을 허용하고, 한도 초과 5/5건을 거절했다. 이 분석은 사후 보강이며 E1과 주 E2 결과를 변경하지 않는다.

재보험 회수·대사 지표는 만들지 않았다. ceding은 고정 유출·회수 0으로 두었고, I5/P4는 펀드별 실제 수익원 조건을 포함한 기존 범위로 유지했다. 모든 편차는 `experiments/circular_collateral/results/DEVIATIONS.md`에 기록했다.

## 산출물

- `experiments/circular_collateral/results/e2_summary.json`
- `experiments/circular_collateral/results/e2_7plus3_monthly.csv`
- `experiments/circular_collateral/results/e2_7plus3_acceptance.csv`
- `experiments/circular_collateral/results/e2_7plus3_crosscheck.json`
- `experiments/circular_collateral/results/e2_7plus3_sensitivity.csv`
- `experiments/circular_collateral/results/e2_7plus3_normal_loan_boundary.csv`
- `experiments/circular_collateral/results/e2_sensitivity_summary.json`
- `experiments/circular_collateral/results/figures/e2_7plus3_ledger.png`
- `experiments/circular_collateral/results/figures/e2_7plus3_sensitivity.png`
- `experiments/circular_collateral/results/reproduction_ubuntu/ubuntu_reproduction.log`
- `experiments/circular_collateral/results/reproduction_ubuntu/evidence/`
- `paper/draft_en.md`
- `paper/numbers.csv`
