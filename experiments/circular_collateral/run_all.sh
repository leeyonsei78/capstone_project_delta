#!/usr/bin/env bash
# run_all.sh — 전체 재현 (engine: python-sim, J-1). 03 §6.3 / 01 §6.2(d).
set -euo pipefail
cd "$(dirname "$0")/simulator"
export PYTHONIOENCODING=utf-8
python3 spike0.py                                        # Spike-0 게이트 G1/G2/G3
python3 run_mc.py --mask 0  --refund-rate 70            # B0 3000회 + raw CSV
python3 run_mc.py --mask 0 --refund-rate 100 --runs 500 # B0 민감도, 동일 run_id로 짝지음
for mv in "1 P1" "2 P2" "8 P4"; do
  set -- $mv; python3 run_mc.py --mask "$1" --refund-rate 70 --no-raw --out "../results/mc/variants/$2"
done
for mv in "4 P3" "15 P_all"; do
  set -- $mv
  python3 run_mc.py --mask "$1" --refund-rate 70
  # Preserve the original settlement-only study for its historical statistics and plots.
  python3 run_mc.py --mask "$1" --refund-rate 70 --settlement-only --no-raw --out "../results/mc/variants/$2"
done
python3 stats.py                                         # 부트스트랩·McNemar·Holm
python3 capital_efficiency.py                            # RQ3 자본효율
python3 figures.py                                       # F1~F5
python3 e3_p3_liveness.py                                # E3 P3 liveness boundary (post hoc)

# ── 온체인 (Foundry 설치 시) ──────────────────────────────────────
if command -v forge >/dev/null 2>&1; then
  cd ../harness
  [ -d node_modules/@openzeppelin ] || npm install @openzeppelin/contracts@^5.0.0
  [ -d lib/forge-std ] || git clone --depth 1 https://github.com/foundry-rs/forge-std lib/forge-std
  forge test --match-path "test/Spike0.t.sol"            # §4 Spike-0 게이트
  forge test --match-path "test/Gas.t.sol"               # §8.2 가스
  forge test --match-contract '^(PatchedRegressionTest|FundedInterestTest|RepairGasTest|UnderwritingTest)$' # 인수·수리 회귀·가스
  forge test --match-contract "E3P3LivenessTest"         # E3 P3-D 경계·지급능력 게이트
  forge test --match-contract "E3GasTest"                # E3 gas·runtime bytecode
  forge test --match-contract '^(E4ParametricInvariantTest|E4ReinsuranceInvariantTest|E4DeterministicBoundaryTest)$' # E4 계약 일반화
  forge test --match-path "test/Invariants.t.sol" || true # §5 (I2/I3 탐지 FAIL = 기대)
  forge test -vvvv > ../results/forge_test_full.log 2>&1 || true
  cd ../simulator
else
  echo "forge 미설치 — 온체인 단계 건너뜀(J-1)."
fi
echo "DONE. 산출물: ../results/"
