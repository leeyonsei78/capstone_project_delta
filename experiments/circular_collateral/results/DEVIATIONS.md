# DEVIATIONS — 사전 등록 대비 변경·편차 기록

각 항목: 날짜 · 사유 · 영향 · 보존 조치.

---

## D-2026-12-03-05 — 사전등록 인수 조건 적용

- 사용자가 P3와 P_all에 동결된 인수 조건 적용을 확정했다. 실납입 보험료에만 배수 100을 적용하며 사전납입이나 준비금 전용을 도입하지 않았다. 양쪽 모두 발급 0건으로, 후속 지급 비용은 ‘비교 불가’다. Foundry 대조군과 Python 실행별 원자료는 REPORT §5에 있다.
- 기존 Python 지급 단계 분석과 통계·자본효율·그림은 과거 결과로 보존했다. 해당 분석의 재현 옵션은 `--settlement-only`다. 기본 실행의 P3·P_all은 인수 결과를 `mc/underwriting/`에 기록한다.

## D-2026-12-03-04 — 수리 회귀·가스와 100% 환급률 민감도

- B0의 회계 함수가 virtual이 아니어서 03 §6의 복사 방식을 사용했다. `patched/`의 보험 복사본에 회계 훅을 두고 P_atomic이 상속한다. 마스크 1, 2, 3은 각각 P1, P2, P1+P2이며 P4는 별도 펀드 두 종에 적용했다. P3·P_all은 QUESTIONS의 인수 조건 결정 대기 중이다.
- P4의 재원은 관리자가 실제 입금한 계정별 수익이다. 미충당 약정이자까지 예상 부채에 포함했다. 이자 지급 시점은 인출 시점이며 원금은 재원이 부족해도 인출 가능하다. §5.1의 폐형식과 B0 일별 내림 차이를 기록했다.
- Foundry의 최초 실행은 홈 경로 탐색, 다음 실행들은 import 해석 또는 Solc에 노출된 중복 인터페이스 명칭에서 중단됐다. 하네스에서 펀드를 명시적으로 import하고 patched 경로를 매핑했다. 초기 회귀 테스트의 warp 기준을 저장된 납기로 고친 뒤 재측정했다. 실패 로그 `patched_regression_01.log`~`05.log`와 통과 로그를 보존했다. 최종 `repair_foundry_01.log`는 별도 실행한 수리 3개 테스트 모음의 전체 로그다.
- 민감도 500회의 셀별 실행 ID가 지정되지 않아 기존 3,000개의 매 여섯 번째 ID를 결과와 독립적으로 선택했다. 동결된 시드 파생식을 사용했다. Python 3.13.3, NumPy 2.2.6에서 70% 비교군의 최종 요약을 전부 재현했고 100% 실행은 `mc/refund_100/`에 저장했다. `run_mc.py`가 무시하던 --runs 인자를 반영했다. 월별 CSV의 ceding 칸은 새 출력부터 월초·월말 누적액 차이를 기록한다. 기존 주 분석 월별 파일에는 이 칸이 0으로 기록되어 있어 누적액은 `all_runs.csv`의 ceded를 참조한다.
- 월별 원자료의 claims_paid_usdc와 refund_paid_usdc는 해당 월의 최초 처리 흐름이다. 잔액 회복 후 재시도 지급은 월말 잔액과 누적 체크포인트에 반영된다. 단위는 토큰 최소 단위(10⁻⁶ USDC)다.

## D-2026-12-03-03 — Foundry 설치 완료 → 온체인 수행(J-1 해소, 일부 제외)

- **경과**: 사용자가 Foundry 1.10.1을 직접 설치. OpenZeppelin v5.6.1(npm)·forge-std(git clone) 확보,
  solc 0.8.20 + `via_ir=true`(원본이 stack-too-deep → 원본 수정 없이 컴파일 옵션으로 해결), optimizer runs=1.
- **온체인 수행 완료**:
  - §4 Spike-0 Solidity 게이트 G1/G2/I4/G3 — `harness/test/Spike0.t.sol` 4/4 PASS.
  - §5 Foundry 불변식 하네스 — `runs=256, depth=100` : I1 PASS(건전성), I2·I3 탐지(반례), I4 결정적 입증.
  - §8.2 가스 측정 — `harness/test/Gas.t.sol` → `gas/gas_report.json`(autoCover 186k, submitClaim 410k,
    _compound 30d/365d/3650d = 125k/208k/1,032k = O(일수) D9).
  - §7.3 교차검증 — `mc/crosscheck.json` : Python J-1 vs Foundry **10/10 허용오차-0 일치**(G1/G2/I2/I3).
  - `env.json` 바이트코드 keccak256 5종 산출(J-1 때 N/A였던 항목 해소).
- **여전히 제외/축소**:
  - §7.3 "9셀 30실행 이벤트열 전수 재생"은 미구현(결정적 경로·최소반례 상수로 허용오차-0 대조). 후속 확장.
  - I4 랜덤 fuzz 미포착(2-청구 연쇄) → 결정적 테스트로 대체 입증(`onchain_invariants.md`).
  - 수리 P1~P4는 Python 모델로만 구현(Solidity 패치본 미작성) — RQ3 자본효율·귀속은 Python 기준.
- **원본 보존(R2)**: `blockchain-dental/*.sol` 미수정. 하네스는 상속(DentalInsuranceHarness)만 추가.

## D-2026-12-03-01 — Foundry(온체인) 미가용 → J-1 대안 채택 (※ D-...-03으로 부분 해소됨)

- **사유**: 실행 환경(Windows 11, Git Bash)에 Foundry(`forge`)가 설치돼 있지 않고,
  공식 설치 경로(`curl … | bash`, 원격 스크립트 실행)가 이 환경의 보안 분류기에 의해 차단됨.
  solc 바이너리도 없음(hardhat 설정상 0.8.20).
- **영향 (03 §9, J-1)**: 다음 항목을 온체인으로 수행하지 못함 →
  (a) §4 Spike-0 Solidity 게이트, (b) §5 Foundry 불변식 하네스(fuzz runs=256/depth=100),
  (c) §7.3 온체인-시뮬레이터 교차검증(허용오차 0), (d) §8.2 가스 측정(EVM 필요),
  (e) `env.json`의 컨트랙트 **바이트코드** keccak256.
- **대체 (J-1)**: RQ1·RQ3을 **Python 시뮬레이터**로 수행한다. 시뮬레이터는 B0 Solidity의
  회계 로직(정수 연산)을 함수 단위로 그대로 옮기고, 불변식 I1~I5를 매월 평가한다.
  Spike-0 게이트 G1/G2/G3은 동일 시뮬레이터로 재현한다.
- **금지 준수 (03 §9)**: 시뮬레이션 결과를 "온체인 결과"로 표기하지 않는다. 모든 산출물에
  `engine: "python-sim (J-1)"`를 명시한다. 가스·바이트코드 해시는 N/A로 둔다(날조 금지).
- **보존**: `env.json`에 `forge_version: MISSING`, `solc_binary: MISSING`,
  `contract_bytecode_keccak256: N/A`, `contract_source_sha256`(무결성 지문) 기록.
- **복구 경로**: 사용자가 Foundry(또는 Hardhat+ethers)를 설치하면 §4/§5/§7.3/§8.2를
  온체인으로 재수행 가능. 그 때 J-1 결과는 교차검증 대상으로 유지한다.

## D-2026-12-03-02 — Python 패키지 설치

- scipy 1.17.1, pandas 3.1.2, statsmodels 0.15.0 를 `pip install --user`로 설치(numpy 2.4.6 기존).
- 사전 등록 파라미터·시드·불변식 정의에는 영향 없음(통계 도구만).

## D-2026-12-04-01 — B0 월별 CSV와 체크포인트 내부 대조

- 대상은 `ab0a6af`의 `mc/raw/`와 `mc/checkpoints.csv`다. 엔진은 python-sim (J-1)이다. 실행 ID 오름차순으로 셀 0·4·8에서 처음 4개씩, 나머지 6개 셀에서 처음 3개씩 골랐다. 이 사후 표본 선택은 원자료 점검에만 적용한다.
- 30개 실행의 12·24·36개월 저장 잔액은 체크포인트와 90/90건 일치했다. 그러나 초기 준비금 50,000 USDC에서 시작해 직전 월말 잔액에 당월 현금 납입·상환을 더하고 출재·보험금·환급·대출을 차감하면, 1,080/1,080개월에서 저장 잔액과 차이가 났다. 비교 단위는 정수 μUSDC다.
- 월별 흐름을 실행 시작부터 각 체크포인트까지 합산했다. 대응하는 누계와 차이가 난 체크포인트는 출재액 90/90개, 보험금 60/90개, 환급액 51/90개였다. 현금 납입·대환·대출·상환 누계는 각각 90/90개가 일치했다.
- 원자료 생성 커밋 `90bad79`의 CSV 작성 코드는 출재액 열에 상수 0을 기록한다. `ab0a6af`의 작성 코드는 당월 출재액 증분을 사용한다. 보험금·환급액 열은 개별 지급 처리 중에만 합산해 월말에 성공한 미지급 건의 재지급액을 누락했다. 체크포인트 누계와 월말 잔액에는 재지급이 반영됐다.
- CSV 작성식을 고쳐 재지급 처리 후의 보험금·환급액 누계에서 각 월초 누계를 차감했다. 같은 30개 실행을 Python 3.13.3·NumPy 2.2.6으로 임시 디렉터리에서 재계산한 결과, 정수 μUSDC 단위로 월별 흐름에서 산출한 잔액이 월말 잔액과 1,080/1,080건 일치했다. 7개 흐름 항목의 누계는 보관된 체크포인트와 90/90건 일치했고, 새 체크포인트는 90건 모두 기존 체크포인트의 모든 열과 같았다. 보관된 원시 CSV는 교체하지 않았다.
- 저장된 행의 단위는 월별 집계다. 이 점검으로는 §7.3에서 요구하는 개별 이벤트별 Foundry 상태 일치 여부를 판단할 수 없다.

## D-2026-12-04-02 — §7.3 결정적 30-run EVM 프로브

- I4 퍼징 가중치는 사용자 결정으로 제외했다. §7.3 보강은 사전등록 9셀 배분에서 선택한 30개 실행 ID로 수행했다. 셀 0·4·8은 각 4개, 나머지 셀은 각 3개다.
- Python J-1과 Solidity 0.8.20 계약을 동일한 8개 이벤트열로 재생했다. 이벤트열은 `create → pay → pay → autoCover 또는 pay → repay → requestLoan(조건부) → repay(조건부) → submitClaim`이다. 비교 필드는 계약 잔액, 장부 보험료, 지급 청구, 누적납입, 누적청구, 증권 활성상태, 대출 활성상태, 대출금이다.
- Hardhat 로컬 EVM 실행 결과는 30/30 실행에서 8/8 필드가 정수 허용오차 0으로 일치했다. 원자료는 `mc/crosscheck30_python.json`과 `mc/crosscheck30_hardhat.json`이다. Python 비교 명령은 `python simulator/crosscheck30.py --compare`다.
- 같은 이벤트열의 Foundry 소스는 `harness/test/Crosscheck30.t.sol`에 추가했다. 이 Windows 세션에서 Foundry 1.10.1은 SVM 홈 탐색 오류로 새 테스트 컴파일을 시작하지 못해, 보강 결과의 온체인 엔진 표기는 Hardhat으로 고정했다. 이 프로브는 3,000회 Monte Carlo의 확률적 이벤트열 전체 재생이 아니라 동일 상태전이를 확인하는 결정적 검증이다.

## D-2026-12-06-01 — E2 `7+3` 영업 사례 추가

- E2는 E1의 사전등록 파라미터·시드·원자료를 변경하지 않는 별도 시나리오다. 단위는 KRW 정수 원이며, 월 보험료 1,003,420원, 직접납입 84개월, 대환 36개월, 연 3.75% 단리로 고정했다. E1의 USDC·36개월 Monte Carlo와 결과를 합산하지 않았다.
- E2의 영업 산술은 36개월 대환분을 하나의 aggregate receivable로 취급한다. 이는 E1 원본 Solidity의 `policyLoans`가 증권당 활성 대출 1건만 보유하고 월별 대환분의 동시 누적을 표현하지 못하기 때문이다. 따라서 E2의 별도 `E2SevenPlusThree`는 원본 컨트랙트 수정이 아닌 시나리오 ledger adapter이며, E1의 온체인 결과를 대체하지 않는다.
- P3는 발행 시점 인수 게이트이므로, 무현금 신규 발행 경로는 P3/P_all에서 거절했다. 정상 약관대출의 오탐 검사는 이미 발행되어 84개월 현금 납입을 완료한 통제 증권에서 별도로 수행했다. 이 통제는 사후 대출이 P3 인수 게이트의 재평가 대상이라는 주장을 하지 않는다.
- Python과 Solidity adapter의 E2 비교는 `e2_7plus3_crosscheck.json`에 Hardhat EVM(solc 0.8.20)으로 기록했다(6 masks × 20 fields, tolerance 0). 기존 D-2026-12-04-02와 같은 이유로 이 E2 교차검증의 EVM 엔진 표기는 Hardhat이며, Foundry는 별도 회귀 테스트로만 실행한다.
- E2는 재보험 회수·대사 지표를 만들지 않았다. E1에서 기록한 재보험 범위 제외와 I5/P4의 실체화·수익원 조건은 그대로 Limitations에 반영한다.

## D-2026-12-06-02 — E2 구조적 민감도·경계 통제

- SCIE 심사 대응용 보강으로 직접납입 기간 6개, 대환 기간 6개, 단리율 3개를 조합한 108개 결정 셀을 추가했다. 이는 사후 보강 분석이며 E1 사전등록 결과와 주 E2 파일을 수정하지 않는다.
- 보강 분석은 B0 담보 팽창의 대환기간 단조성, P2의 현금납입 50% 경계, 금리 변화가 원금 기준 담보 팽창과 독립인지 검증한다. 정상 약관대출은 수리 마스크 5개를 라벨링한 Python ledger 경계 표에서 현금담보 한도의 25/50/75/100% 요청을 허용하고 100.01% 요청을 거절하는지 확인했다.
- 민감도 격자는 동일한 정수 원장식을 Python에서 평가했다. 주 E2 84+36개월·375 bps 셀은 `e2_summary.json`과 B0 장부·담보 팽창 값이 일치한다. 이 보강분 자체는 모든 격자 셀을 EVM에서 재생하지 않으며, 주 E2의 6-mask·20-field Hardhat EVM 교차검증을 보완하는 구조적 분석으로 보고한다.

## D-2026-12-06-03 — 독립 Ubuntu 재현

- 기존 결과를 덮어쓰지 않는 VirtualBox Ubuntu VM의 clean clone에서 커밋 `7098fed642c5a9db6fc02419c7d14ea76659dfce`를 checkout하고 E1·E2의 핵심 산출물을 재실행했다. Python 3.12.3, Foundry 1.10.1, solc 0.8.20을 사용했고, Hardhat 전체 회귀는 Node 22.14.0으로 프로젝트 디렉터리에서 직접 실행해 185 passing을 확인했다. 원문 로그와 독립 산출물 스냅샷은 `results/reproduction_ubuntu/`에 있다.
- Ubuntu 실행에서 E1 3,000회 결과는 B0 I2=1.0, I3=0.893, I4=1.0, I5=1.0, 지급 실패율=0.899945로 기존 결과와 일치했다. E2는 6 masks × 20 fields, Hardhat EVM, 정수 허용오차 0에서 `all_match=true`였고, 사전 선택 30-run 프로브도 Hardhat과 Foundry 각각 `all_match=true`였다.
- Foundry 통과군은 Spike-0 4건, Crosscheck30 1건, E2 2건, P1/P2 회귀 3건, 이자 5건, underwriting 1건, gas 1건이다. I1 통과와 I2/I3/I4 의도적 탐지 실패는 별도 로그로 보존했으며 일반 회귀 테스트 실패로 집계하지 않았다.
- `run_all.sh`는 clean clone에서 CRLF 때문에 직접 실행 시 `pipefail` 오류가 났다. 원본을 수정하지 않고 실행 시 `tr -d '\r'`로 정규화했다. 또한 clean commit에 `harness/package.json`이 없어 OpenZeppelin 설치용 package manifest를 VM에만 임시 생성했다. 두 실행환경 편차 모두 원문 로그와 함께 공개한다.
- Foundry 30-run 프로브에서 `policyLoans` getter의 첫 반환값(`policyId`)을 대출금으로 읽던 테스트 하네스 destructuring 오류를 발견해 `Crosscheck30.t.sol`만 수정했다. 원본 `blockchain-dental` Solidity는 변경하지 않았고, 수정 후 Foundry·Python 비교를 허용오차 0으로 재실행했다.

## D-2026-12-06-04 — E3 P3 안전성·사용가능성 경계 실험

- E3 계획은 커밋 `8ef3968`로 먼저 고정·push한 뒤 구현했다. E1의 파라미터·시드·불변식과 E2 `7+3` 결과는 변경하지 않았다.
- 현재 strict P3(A0)의 초기 현금 0 발행 봉쇄를 숨기지 않고, 실제 USDC 예치를 요구하는 테스트 전용 P3-D(A1)를 별도 비교군으로 추가했다. A1은 E1 P3의 소급 수정이나 production 배포 판정이 아니다.
- Python은 동결된 E1 배분의 3,000 실행×50 청약을 A0 1개와 A1 4개 예치 경계에 적용했다. 원자료는 `results/e3_p3_liveness/`에 별도 보존하며 기존 `mc/` 파일을 덮어쓰지 않았다.
- 초기 Solidity 점검에서 `oracleVerifyAndProcess`가 P3 지급능력 gate를 우회할 수 있음을 발견했다. patched base에 자동청구·Oracle 지급·수동 지급·만기환급의 공통 solvency gate를 반영하고, 이를 Foundry/Hardhat의 `Reserve gate` 통제로 검증했다. 원본 `blockchain-dental/`은 수정하지 않았다.
- Foundry E3 경계·lifecycle 6건과 Hardhat EVM 고정 통제 7건은 모두 통과했다. E1의 3,000개 확률적 이벤트열 전체를 Solidity로 재생한 것은 아니므로 E3 온체인 결과는 경계·lifecycle 검증으로 한정한다.
- E3 gas/bytecode는 같은 solc 0.8.20, viaIR, optimizer runs=1, Paris 조건에서 별도 측정했다. P3-D runtime 28,531바이트가 EVM 24,576바이트 제한을 초과하므로 즉시 배포 가능성은 주장하지 않는다.

## D-2026-12-06-05 — E4 독립 계약 일반화

- E4 계획은 커밋 `5ba1ea5`로 구현·실행 전에 고정했다. E1–E3의 원자료와 원본 `blockchain-dental/contracts/`는 변경하지 않았다.
- `ParametricInsurance.sol`과 `ReinsurancePool.sol`을 독립 대상으로 선택하고, 각 계약의 토큰 흐름·상태 의미에 맞는 Handler ghost ledger를 별도로 작성했다. 두 계약 모두 Foundry 256 runs/depth 100에서 25,600 calls를 실행했다.
- PI-1~PI-3, RP-1~RP-3 및 trigger/expiry/부족 잔액/지분 인출 경계를 모두 통과했다. 이는 두 계약의 보편적 안전성 증명이 아니라 불변식 검증 절차의 제한된 portability 증거다.
- E4는 동일 `MockUSDC`와 합성 Handler를 사용했으며, 외부 oracle·실제 보험 데이터·다른 token implementation까지의 일반화는 수행하지 않았다. 결과는 `results/e4_cross_contract/`에 별도 보존한다.
