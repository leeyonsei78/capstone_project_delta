#!/usr/bin/env bash
# run_all.sh — 전체 재현 (engine: python-sim, J-1). 03 §6.3 / 01 §6.2(d).
set -euo pipefail
cd "$(dirname "$0")/simulator"
export PYTHONIOENCODING=utf-8
python3 spike0.py                                        # Spike-0 게이트 G1/G2/G3
python3 run_mc.py --mask 0  --refund-rate 70            # B0 3000회 + raw CSV
for mv in "1 P1" "2 P2" "4 P3" "8 P4" "15 P_all"; do
  set -- $mv; python3 run_mc.py --mask "$1" --refund-rate 70 --no-raw --out "../results/mc/variants/$2"
done
python3 stats.py                                         # 부트스트랩·McNemar·Holm
python3 capital_efficiency.py                            # RQ3 자본효율 (가스는 N/A)
python3 figures.py                                       # F1~F5
echo "DONE. 산출물: ../results/"
