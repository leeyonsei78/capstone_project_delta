# capstone_project_delta — 순환담보·지급능력 불변식 논문 실험

온체인 덴탈보험 프로토타입(`blockchain-dental`)에서 **보험료 대환의 순환담보**, **온체인 지급능력 게이트 부재**, **펀드 간 자금 미분리**를 실측하고, 불변식 5종(I1~I5)과 수리 4종(P1~P4)으로 막는 실험을 수행하는 저장소다.
논문 주제: 〈보험료 대환의 순환담보와 온체인 지급능력 불변식〉(Accounting Integrity & Solvency Invariants for On-Chain Insurance with Premium Financing).

이 저장소는 `leeyonsei78/capstone_project_beta`(여러 프로젝트가 섞인 원본)에서 **이 논문 실험에 필요한 것만** 2026-12-03에 옮긴 작업용 사본이다. Claude Code / Codex CLI를 저장소 루트에서 바로 실행할 수 있도록 파일 수를 줄였다.

## 구성

```
capstone_project_delta/
├── blockchain-dental/                     # 실험 대상 시스템 (Hardhat, Solidity 0.8.20)
│   ├── contracts/                         # DentalInsurance · ReserveFund · AltInvestmentFund · ReinsurancePool 등
│   ├── test/                              # 기존 Hardhat 테스트 (회귀 기준)
│   ├── scripts/                           # deploy.js, 오라클·감시 스크립트, check-secrets.js
│   ├── frontend/                          # 데모 UI (실험에는 불필요, 원본 보존)
│   ├── .env.example                       # 환경변수 예시 (.env는 저장소에 없다)
│   └── hardhat.config.js · package.json · package-lock.json
└── paper/circular_collateral_exp/
    ├── 01_experiment_plan.md              # 실험 설계 · 가설(H0~H5) · 불변식 명세(I1~I5)
    ├── 02_paper_outline_and_runbook.md    # 논문 구성안 · 저널 전략 · 실행 런북
    ├── 03_claude_codex_prompt.md          # Claude Code / Codex 실행 지시서 (여기서 시작)
    └── model/collateral_math.py           # §1.3 회계 계산 재현 스크립트
```

옮기지 않은 것: `paper/draft/`(원고·그림), `paper/eval/`(다른 논문의 평가 코드), `insurance_agent/`, `crypto_trading/` 등 나머지 프로젝트. 필요해지면 `capstone_project_beta`에서 그때 가져온다.

## Baseline (B0)

- **Baseline B0 = 태그 `baseline-b0`가 가리키는 커밋** = 이 저장소 `main`의 첫 커밋(2026-12-03 이관 시점).
- 전체 해시 확인: `git rev-parse baseline-b0`
- B0는 **읽기 전용**이다. 실험·수리 커밋은 전부 브랜치 `exp/circular-collateral-fix`에서만 하고, `main`은 건드리지 않는다.
- 변경 확인: `git diff baseline-b0..exp/circular-collateral-fix`

## 집 PC에서 실행하는 순서

```bash
git clone https://github.com/leeyonsei78/capstone_project_delta.git
cd capstone_project_delta
git tag -l baseline-b0            # 태그가 보이면 정상
```

1. 저장소 루트(`capstone_project_delta/`)에서 **Claude Code**(또는 Codex CLI)를 실행한다.
2. 아래 한 줄을 입력하거나, `paper/circular_collateral_exp/03_claude_codex_prompt.md` 전문을 첫 프롬프트로 붙여넣는다.

   ```
   paper/circular_collateral_exp/03_claude_codex_prompt.md 를 읽고 지시대로 실행해 줘.
   ```

3. 실행 결과는 `experiments/circular_collateral/results/`에 쌓인다(원시 로그·CSV·diff·MANIFEST 포함). 결과물은 커밋해서 푸시한다.

## 필요한 도구

| 도구 | 용도 | 비고 |
|---|---|---|
| Node.js 20+ / npm | 기존 Hardhat 테스트(`blockchain-dental/test/*.test.js`), `npm ci` | 없으면 설치 |
| Foundry (`forge`, `anvil`, `cast`) | 불변식 하네스(`forge test`, `forge snapshot`) | 없으면 설치 (`curl -L https://foundry.paradigm.xyz \| bash && foundryup`) |
| Python 3.12 + `numpy` `scipy` `pandas` `matplotlib` | Monte Carlo 3,000회 · 통계 · 그림 | `python3 -m pip install scipy pandas statsmodels` |

설치가 막히면 03 문서 §9의 **J-1 대안**(Python 시뮬레이터만으로 RQ1·RQ3 수행)으로 진행하고, 그 사실을 `results/DEVIATIONS.md`와 논문 Limitations에 적는다.

## 보안 · 비밀값

이 저장소는 **공개(public)** 다.

- `.env`는 올리지 않는다(`.env.example`만). 실제 RPC 키·OpenAI 키·Slack 웹훅·개인키는 절대 커밋하지 않는다.
- `blockchain-dental` 코드와 `.env.example`에 들어 있는 `0xac09…`, `0x7c85…` 류의 키는 **Hardhat이 기본으로 생성하는 공개 테스트 계정 키**(로컬 노드 전용, 실자금 없음)다. 실제 자산이 걸린 키로 오해하지 않되, 새 키를 만들 때는 `.env`에만 둔다.
- 결과물을 커밋하기 전 03 문서 §11 체크리스트의 `grep` 점검(개인정보·키·토큰)을 통과시킨다.

## 원본 · 관련 문서

- 원본 저장소: <https://github.com/leeyonsei78/capstone_project_beta> (`blockchain-dental/`, `paper/circular_collateral_exp/`의 출처)
- 실험 문서 3종의 관계: `01`(설계·가설·불변식) → `02`(논문 구성·런북) → `03`(자동 실행 지시서)
