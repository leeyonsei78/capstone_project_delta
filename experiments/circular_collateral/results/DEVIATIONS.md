# DEVIATIONS — 사전 등록 대비 변경·편차 기록

각 항목: 날짜 · 사유 · 영향 · 보존 조치.

---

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
