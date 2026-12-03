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
