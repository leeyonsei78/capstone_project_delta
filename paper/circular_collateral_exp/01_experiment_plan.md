# 보험료 대환의 순환담보와 온체인 지급능력 불변식 — 실험 계획서

**부제**: 온체인 보험의 회계 정합성 위협모형과 불변식 강제 (Accounting Integrity & Solvency Invariants for On-Chain Insurance with Premium Financing)

| 항목 | 내용 |
|---|---|
| 문서 버전 | v1.1 (2026-12-03) — 재보험 정산을 범위에서 제외(§1.5), 불변식 I1~I5·수리 P1~P4로 재편 |
| 대상 시스템 | `capstone_project_delta` / `blockchain-dental` (2026-12-03 `capstone_project_beta`에서 이관) |
| 기준 커밋 (Baseline B0) | 태그 `baseline-b0` (= `main` 첫 커밋, 2026-12-03 이관 시점). 전체 해시는 `git rev-parse baseline-b0` |
| 사전 고정 시드 | `20261129` |
| 실험 기간 | 11주(3단계) + 완충 2주 |
| 목표 지면 | SCIE: IEEE Access / KSII TIIS · KCI: 정보보호학회논문지 / 정보과학회논문지 |
| 함께 보는 문서 | `02_paper_outline_and_runbook.md`(집필·실행), `03_claude_codex_prompt.md`(자동 실행 지시서), `model/collateral_math.py`(부록 계산) |

---

## 0. 결론 요약 (먼저 읽을 것)

1. **논지의 중심을 "공격자가 돈을 빼간다"에서 "회계가 스스로 오염되어 지급능력이 무너진다"로 옮긴다.** 코드 검토 결과, 대환은 가입자에게 이득이 되는 방향이 아니며(§1.3), 대신 ① 유입 없는 보험료 계상과 그 계상이 다시 담보로 참조되는 자기참조, ② 온체인 지급능력 게이트 부재, ③ 고정 APR 펀드와 riskLinked 펀드의 자금 미분리라는 세 가지가 **측정 가능한 결함**으로 남는다. 이 셋은 "보험사 파산을 막는다"는 목적과 정확히 일치한다. 재보험(`ReinsurancePool`) 정산은 범위에서 제외하고 ceding 5%를 고정 유출로만 계상한다(§1.5).
2. **사전 등록 가설 중 하나는 기각을 예상하고 넣는다.** "단일 증권에서 대환만으로 12개월을 버티면 장부 보험료가 현금의 12배가 된다"는 원 가설은 코드상 성립하지 않는다(증권당 대출 1건 제한, L798). 이를 `H0`으로 명시해 1주차에 기각 여부를 확정하고, 기각되면 논지를 §1.3의 세 축(무유입 계상·자기참조 담보, 지급능력 게이트, 펀드 분리)으로 고정한다. **가설을 세워 기각한 기록 자체가 "자작 시뮬레이션" 공격에 대한 방어**가 된다.
3. **객관성 장치는 네 겹으로 둔다**: 파라미터·시드·불변식 명세의 사전 고정(§6.1), 3,000회 계층화 Monte Carlo(§6.2), 온체인-시뮬레이터 교차 검증(§6.2c), 원시 로그·CSV·diff를 남기는 외부 재현 패키지(§6.3).
4. **불변식은 5종(I1~I5)** 이다: 현금 정합 · 대변 정합 · 담보 비순환 · 지급능력 여유 · 펀드 분리. 재보험 회수채권 대사는 대상 구현에 수납 카운터·지분 발행이 없어 불변식으로 세우지 않고 **범위 밖(Future Work)** 으로 둔다(§1.5). 측정할 수 없는 항목을 억지로 "통과"로 적지 않는다.
5. **수리(P1~P4)는 기능을 없애지 않는다.** 유연납입은 유지하되 담보에서 분리하고(비순환), 지급능력 게이트를 온체인에 두고, 펀드 간 자금을 분리하며, 이자를 발행이 아닌 원천에서 지급한다. 비용은 가스·필요준비금·판매 가능 보장한도 감소로 정량화한다(§4, RQ3).

---

## 1. 배경과 문제 정의

### 1.1 대상 시스템

`blockchain-dental`은 스테이블코인(USDC/KRW) 결제 덴탈보험 프로토타입으로, 다음 5개 회계 객체가 서로 다른 파일에 흩어져 있다.

| 객체 | 파일 | 회계 역할 |
|---|---|---|
| 보험계약(증권) | `contracts/DentalInsurance.sol` (1,313줄) | 보험료·보장한도·청구·약관대출·만기환급 |
| 준비금 계좌 | `contracts/ReserveFund.sol` (161줄) | 연 5% 일복리 예금, 이자를 토큰 발행으로 지급 |
| 대체투자 펀드 | `contracts/AltInvestmentFund.sol` (406줄) | 고정 APR 펀드 3종 + 재보험풀 연동 펀드 1종, **단일 토큰 잔액 공유** |
| 재보험 풀 | `contracts/ReinsurancePool.sol` (128줄) | LP 지분형 풀, ceding 수취 — **범위 외**: ceding 5%는 고정 유출로만 계상(§1.5) |
| 오프체인 감시 | `scripts/reserve-monitor.js` | 부족액 계산 후 **Slack 경고만** |

배포 파라미터(코드·`scripts/deploy.js`에서 확인): 준비금 50,000 USDC, 월 보험료 50~80 USDC 표본, 보장한도 1,000~2,000 USDC 표본, 만기환급율 70%, ceding 5%, 대출이자 연 5%, 대출한도 80%.

### 1.2 코드에서 확인된 회계 결함 (파일:라인 단위)

| # | 위치 | 확인된 사실 | 회계상 의미 |
|---|---|---|---|
| D8a | `DentalInsurance.sol:794-822` `autoCoverArrearsWithLoan` | 토큰 이체 없이 `policy.totalPaid += amount`, `totalPremiumsCollected += amount` | **유입 없는 매출 계상** |
| D8b | `:653-659` `getMaxLoanAmount` | `totalPaid × refundRate% × 80%` — `totalPaid`에 대환분이 포함 | **담보의 자기참조** |
| D8c | `:798` | `require(!policyLoans[policyId].active)` | 순환의 **상한 장치**(증권당 대출 1건) — §1.3에서 정량화 |
| D8d | `:1154-1166` `_payMaturityRefund` | 환급액에서 대출원금+이자를 차감하고 대출을 소각 | 대환의 손익이 만기에 정산됨 |
| D9 | `ReserveFund.sol:64-84` | 이자를 `faucet()`으로 **발행**해 지급, `_compound`는 일 단위 for 루프 | 수익의 원천이 운용수익이 아님, 가스 O(경과일) |
| D10 | `AltInvestmentFund.sol:97-130, 187-223` | 고정 APR 펀드와 riskLinked 펀드가 같은 `stablecoin.balanceOf(this)`를 공유, riskLinked 자금은 풀에 예치 | **펀드 간 자금 분리 없음** → 고정 APR 인출 실패 가능 |
| D-지급능력 | `DentalInsurance.sol:991-994` `_requireBalance`, `scripts/reserve-monitor.js` | 잔액 부족 시 `revert`(파산이 "지급 실패"로 표면화). 온체인 인수·청구 시점 게이트 없음, 감시는 오프체인 경고 | **지급능력이 상태가 아니라 사후 예외** |
| D-보장 | `:383-402, 449-470, 527-575` | `coverageLimit` 상한 없음, 월 보험료 하한 1 USDC, `riskScore`는 계산만 하고 미사용 | 보장 대비 보험료 무관 → 자동지급 1건이 준비금 전액을 소진할 수 있음 |

> **범위 제외**: 재보험 풀의 수취 카운터·회수청구권 부재는 결함 목록과 불변식에서 제외하고 §1.5의 Future Work로 옮긴다. 회계 효과는 ceding 5%의 고정 유출만 반영한다.

### 1.3 실측 전 확인 — 원 가설은 어디까지 성립하는가

실험을 설계하기 전에 회계 항등식으로 먼저 계산했다(재현: `model/collateral_math.py`). 아래는 **코드 실행이 아니라 산술 도출**이며, 1주차 Spike-0에서 온체인으로 대조한다.

**(1) 첫 대환의 성립 조건.** 제한 검사가 `totalPaid` 증가 **전**에 일어나므로 `totalPaid × refundRate × 0.8 ≥ P`.

| 만기환급율 | 첫 대환에 필요한 최소 장부 보험료 | 필요한 현금 납입 | 대환 후 장부 |
|---|---|---|---|
| 70% (배포 기본값) | 1.7857 P | 2 P | 3 P |
| 90% | 1.3889 P | 2 P | 3 P |
| 100% | 1.2500 P | 2 P | 3 P |

여기서 P = 월 보험료. **현금 2개월분이면 대환 1건이 열린다.**

**(2) "대환만으로 12개월 버티기"는 성립하지 않는다.** 두 번째 대환은 `Existing loan not repaid`(L798)로 막히므로, 연속 대환에는 매번 원금 P의 현금 상환이 필요하다. 상환은 `totalPaid`를 늘리지 않으므로 **장부와 현금의 비율이 1로 수렴**한다.

| 시나리오 | 현금 납입 | 장부 보험료 | 미상환 대출 | 팽창계수 |
|---|---|---|---|---|
| 대환 1건 후 방치 (현금 2P) | 2 P | 3 P | 1 P | **1.50×** |
| 12회 대환 (매회 상환, 현금 14P) | 14 P | 14 P | 0 P | **1.00×** |
| 원 가설("12개월 → 12배") | — | — | — | 성립 불가 |

**(3) 그 대환 1건의 만기 정산은 가입자 손실이다.**

| 만기환급율 | 만기 환급액 (대출 차감 후) | 가입자 순손익 |
|---|---|---|
| 70% | 1.10 P | **−0.90 P** |
| 90% | 1.70 P | −0.30 P |
| 100% | 2.00 P | 0.00 P (이자만 손실) |

즉 **가입자가 이 구조로 이득을 보는 경로는 없다.** 남는 것은 회계 오염과 지급 실패다.

**(4) 유입 없는 계상의 상한.** 증권당 `totalPaid` 중 대환으로 만들 수 있는 비중은 `1/(k+1)` (k = 현금 납입 개월 수). 현금 2P면 **33.3%**, 3P면 25%, 12P면 7.7%.

**(5) 준비금 소진 경로(가장 큼).** 월 100 USDC·보장한도 250,000 USDC 증권 1건에서 청구 1건이면 자동지급액은 보장한도의 20% = **50,000 USDC = 준비금 50,000 USDC의 100%**. 보장한도 소진까지 5회, 누적 250,000 USDC(보험료의 2,500배). 자동지급은 `oracleModeEnabled` 기본값 `true`에서 무증빙으로 실행된다.

### 1.4 그래서 남는 연구 문제

> 온체인 보험의 **회계 정합성(accounting integrity)** 은 스마트컨트랙트의 상태 변수 몇 개로 표현되는데, 그 변수들(장부 보험료·담보·지급여력·펀드 잔액)이 서로를 참조하도록 설계하면 어떤 실패가 생기며, **어떤 불변식 집합이 그 실패를 자동으로 잡아내는가?**

전통 보험에는 이미 대응 개념이 있다 — **자동대출납입(APL)**, 해지환급금, **K-ICS**의 가용자본/요구자본, **Solvency II**의 기술적준비금과 재보험 회수채권 인식. 문제는 그 개념들을 온체인으로 옮길 때 필요한 **불변식이 함께 옮겨지지 않았다**는 점이다. 이 논문은 그 누락 중 **순환담보·지급능력·펀드 분리**를 측정하고 복원하며, 재보험 회수채권은 Future Work로 남긴다.

### 1.5 범위 경계 — 재보험 정산은 이 논문에서 다루지 않는다

이 논문의 측정 대상은 **단일 준비금 풀(single reserve pool)** 안에서 닫히는 회계다: 보험료 파이낸싱의 순환담보, 온체인 지급능력 게이트, 펀드 간 자금 분리, 그리고 그 수리의 자본효율·가스 비용. 재보험은 다음 이유로 **핵심 실험과 불변식에서 제외**하고, 정산·회수권 설계는 Future Work로 남긴다.

1. **모델 경계**: 대상 구현의 재보험은 ceding만 있고 보험계약 앞 지분·회수채권이 없어 "이전분 대 수취분"의 양측 대사 자체가 성립하지 않는다. 없는 회계를 불변식으로 세우면 결과가 측정 불가에 머물러 논지(순환담보·지급능력·펀드 분리)를 흐린다.
2. **파라미터 처리**: ceding 5%는 **고정 유출(fixed outflow)** 로 취급한다. I1(현금 정합)에서 `X = cedingBps × 보험료`로 결정적으로 빠져나가는 항으로만 등장하고, 회수(recovery)는 0으로 보수적으로 가정한다. 이 가정은 지급능력 여유(I4)를 **과대평가하지 않는 방향**이다.
3. **다중 당사자 정산 제외**: 재보험자·LP·보험계약자 3자 간 지분 발행, 손해배분(quota share), 회수 지연·분쟁은 계리·법률 모델이 따로 필요해 11주 실험 범위를 넘는다.

**Future Work(논문 Limitations·Conclusion에 그대로 사용)**: ① 풀에 `totalCededReceived` 카운터와 보험계약별 ceding 지분 발행, ② `recoverable`의 온체인 자산 계상, ③ `Σceded == pool.totalCededReceived` 및 `recoverable == pool.claimableOf(insurance)` 대사 불변식, ④ 회수 경로의 호출자 제한·자동화, ⑤ 재보험 후 지급능력(I4의 확장형) 자본효과 측정. 본 논문의 5종 불변식(I1~I5)은 이 항목을 **의도적으로 비워 둔 상태**에서 측정되었음을 명시한다.

---

## 2. 연구질문과 사전 등록 가설

### 2.1 연구질문

| RQ | 질문 | 답의 형태 |
|---|---|---|
| **RQ1** | Baseline(B0)에서 5종 불변식은 **어떤 호출 시퀀스로, 몇 번째 호출/몇 개월째** 위반되는가? 위반의 최소 재현 시퀀스는 무엇인가? | 불변식별 최소 위반 시퀀스 표 + 생존곡선(월별 위반 누적) |
| **RQ2** | 불변식 집합은 **최소이면서 충분한가**? 각 불변식을 제거했을 때 잡지 못하는 위반 클래스는 무엇이며, 하나의 시퀀스가 여러 불변식을 동시에 깨는 중복은 얼마인가? | 탐지 행렬(불변식 × 위반 클래스), 민감도/중복도 |
| **RQ3** | 수리(P1~P4) 적용 시 **위반 0**을 유지하는 비용은? 필요 준비금 증가율, 호출당 가스 증가분, 판매 가능한 보장한도 감소는 얼마인가? | 파레토 곡선(자본효율 vs 보장능력), 가스 표 |

부가 질문(논문 Discussion으로): **RQ4** — 이 실패 클래스는 다른 디지털 원장(선불형 상품, 적립형 구독, 마일리지 부채)에도 나타나는가? (정성 분석, 실험 아님)

### 2.2 사전 등록 가설 (수정 금지 · 사전 확정)

아래 가설은 **실험 코드를 작성하기 전에 고정**하며, 결과와 무관하게 §6.5 방식으로 전문을 남긴다.

| ID | 가설 | 예상 결과 | 기각 시 의미 |
|---|---|---|---|
| **H0** | 단일 증권에서 대환만으로 12개월을 버티면 `totalPaid ≥ 12 × 현금납입` | **기각 예상** (증권당 대출 1건 제한) | 논지에서 "팽창" 표현 삭제, §1.3(4)의 상한값으로 대체 |
| **H1** | `autoCoverArrearsWithLoan`은 현금 유입 없이 `totalPremiumsCollected`를 증가시켜 I2를 위반한다 | **채택 예상** | — |
| **H2** | 대환 1건만으로 `getMaxLoanAmount`가 그 대환분을 담보로 인식해 I3가 위반된다 | **채택 예상** | — |
| **H3** | 자동지급(보장한도 20%) 1건으로 준비금이 고갈되고, 그 뒤 승인 청구·만기환급이 revert되어 I4가 위반된다 | **채택 예상** | — |
| **H4** | riskLinked 펀드 예치로 고정 APR 펀드 인출이 실패하는 I5 위반이 발생한다 | **채택 예상** | — |
| **H5** | 수리(P1~P4) 후 I1~I5 위반은 0이며, 필요 준비금 증가율은 **20% 이내**이고 호출당 가스 증가는 **2배 이내** | 방향성 예상 | 초과 시 "자본효율–보장능력" 트레이드오프 곡선으로 보고 |

> **H0을 넣는 이유**: 원 가설은 이미 내부 논의에서 사용자에게 제시된 바 있다. 사전 등록·기각 기록 없이 조용히 바꾸면 "결과에 맞춘 가설"이 되고, 반대로 기각을 명시하면 재현성·정직성의 증거가 된다.
>
> **범위 조정 기록(v1.1)**: 이전 판의 재보험 대사 가설(당시 H4, "N/A 예상")과 재보험 정합 수리(당시 P4)는 §1.5에 따라 범위에서 제외했다. 가설은 H0~H5, 수리는 P1~P4로 다시 매겼으며, 남은 번호에 결번은 없다.

---

## 3. 변수와 정량 지표

### 3.1 독립변수

| 축 | 수준 | 근거 |
|---|---|---|
| 구현 버전 | B0, P1, P2, P3, P4(누적), P_all | §4.3 |
| 청구빈도 λ (건/증권·연) | 0.5 / 2.0 / 6.0 | 계리 관행의 저·중·고 |
| 청구심도 s (보장한도 대비) | 5% / 18% / 40% | **20% 자동지급 임계값의 아래·근접·위** |
| 관측기간 | 12 / 24 / 36개월 (한 실행에서 3개 체크포인트) | 만기 정산이 12개월 후부터 발생 |
| 만기환급율 r | 70% (주 분석) / 100% (민감도) | 배포 기본값 / 상한 |
| 초기 준비금 | 50,000 USDC (고정) | `deploy.js` |
| 코호트 크기 | 50 증권/실행 | 계약 1개 인스턴스의 현실적 규모 |

### 3.2 종속변수(지표) — 정의와 측정 방법

| ID | 지표 | 정의 | 측정 |
|---|---|---|---|
| M1 | 유입 없는 계상 비중 | `(totalPaid − cashPaid) / totalPaid` | 상태 변수 + ghost 변수 |
| M2 | 담보 팽창계수 | `totalPaid / cashPaid` | 동일 |
| M3 | 지급능력 여유 | `balance − (승인미지급 + 만기미지급)` (회수채권 없음 — §1.5) | 매 블록 계산, 음수 전환 시점 기록 |
| M4 | 지급 실패율 | revert된 청구/만기환급 시도 ÷ 전체 시도 | 하네스 revert 카운터 |
| M5 | 손해율 왜곡 | `claimsPaid/totalPremiumsCollected` − `claimsPaid/cashPremiums` | 두 정의의 차이(%p) |
| M6 | 위반까지 호출 수 | 첫 불변식 위반까지의 트랜잭션 수 | Foundry 시퀀스 길이 |
| M7 | 가스 | `autoCover`, `submitClaim`(자동지급), `_payMaturityRefund`, `_compound(d)` d∈{30,365,3650} | `forge snapshot` + `gas_report.json` |
| M8 | 필요 준비금 | I4를 유지하는 최소 초기 잔액(이분탐색) | 시뮬레이터 + 온체인 대조 |
| M9 | 보장능력 | 동일 준비금에서 판매 가능한 총 보장한도 | 인수 게이트 하에서 최대화 |

### 3.3 통계 처리

- **불확실성**: 부트스트랩 95% CI(percentile, 10,000 재표본, 시드 `20261129`), 실행 단위 재표본.
- **짝 비교**: 동일 시나리오에서 B0 vs Pk의 이진 결과(위반 발생 유/무)는 **McNemar 정확검정**(b, c와 양측 p). 연속 지표는 Hodges–Lehmann 추정량 + 부트스트랩 CI.
- **다중비교**: 불변식 5종 × 수리 4종 = 20 비교 → **Holm 보정**, 원자료와 함께 보정 전·후 p를 모두 보고.
- **효과크기**: 비율 차이는 절대 %p와 상대 %, 연속은 중앙값 차이와 Cliff's δ.

---

## 4. 대조 설계 — Baseline B0 vs Patched P1~P4

### 4.1 Baseline B0 (동결)

| 항목 | 값 |
|---|---|
| 커밋 | 태그 `baseline-b0` (= `main` 첫 커밋, 2026-12-03 이관). 전체 해시는 `git rev-parse baseline-b0` |
| 수정 금지 | B0는 **읽기 전용**. 수리는 별도 브랜치 `exp/circular-collateral-fix`에서만 |
| 컴파일러 | solc 고정(실제 버전은 `results/env.json`에 기록), Foundry 버전 고정·기록 |
| 배포 파라미터 | 준비금 50,000 USDC, ceding 5%, 대출이자 5%, 대출한도 80%, 자동지급 20%, `oracleModeEnabled=true` |
| 무증빙 자동지급 | **유지**(끄지 않는다 — 끄면 결함이 사라져 측정 대상이 없어짐) |

### 4.2 수리 설계 P1~P4

| 버전 | 대응 | 변경 내용 | 건드리는 불변식 |
|---|---|---|---|
| **P1** | H1 3계정 분리 | `cashPremiums` / `financedPremiums` / `accruedLiabilities` 카운터 신설. `totalPremiumsCollected`는 현금만 집계하고 대환분은 별도 노출. 이벤트에 `fundingSource` 필드 | I1, I2, M5 |
| **P2** | H2 비순환 담보 | `getMaxLoanAmount`를 `cashPremiums` 기준으로만 계산. 대환분은 **미수금(receivable)** 으로 계상하고 담보·만기환급 대상에서 제외(보장은 유지, 담보는 부여하지 않음). 대환 누적에 상한(예: 현금납입의 50%) | I3 |
| **P3** | H3 온체인 지급능력 게이트 | `settle` 계열 진입부에 `balance ≥ approvedUnpaid + maturedUnpaid` 검사, 위반 시 자동지급 정지 + `ReserveGateTripped` 이벤트(회로차단기). 인수 시점에 `coverageLimit ≤ k × cashPremiums` 및 잔여 여력 대비 상한 | I4, M3, M9 |
| **P4** | H4 수익의 실체화 | 이자를 발행이 아니라 보험료·운용수익 버킷에서 지급(파우셋 의존 제거), `_compound`를 폐형식 `principal × (1 + r/365)^d`(고정소수점 이진거듭제곱)로 교체 | I5, M7 |

**P_all** = P1+P2+P3+P4 동시 적용(최종 권고안). 각 Pk는 **단독 적용**도 측정해 기여 분해(attribution)를 낸다.

### 4.3 측정 매트릭스

| 조합 | 목적 |
|---|---|
| B0 단독 | 결함 실측(RQ1), 위반 시퀀스 채굴 |
| B0 → P1 → P2 → P3 | 누적 수리의 효과 순서(어느 수리가 어느 위반을 닫는가) |
| P1~P4 각각 단독 | 기여 분해, RQ2의 탐지 행렬 |
| P_all | 최종 비용(RQ3), 심사자용 권고안 |
| P_all − Ik 적용 제외(k=1..5) | **불변식 최소성** 검정(그 불변식이 없으면 어떤 위반이 되살아나는가) |

---

## 5. 불변식 5종 명세

표기: `C` = 현금 보험료 누적, `F` = 대환 계상 누적, `L` = 실행된 대출 누적, `R` = 대출 상환 누적, `Pc` = 지급된 청구, `Pr` = 지급된 만기환급, `D` = 관리자 입금, `X` = 재보험 ceding 누적(고정 유출, 회수 0), `B` = 토큰 잔액.

### I1 — 현금 정합 (Cash conservation)

```
B == D + C + R − Pc − Pr − L − X ± ε        (ε = 반올림 누적, 0으로 고정 목표)
```

**Solidity 조건**
```solidity
function invariant_cashConservation() public view {
    assertEq(
        token.balanceOf(address(insurance)),
        ghost.deposits + ghost.cashPremiums + ghost.loanRepaid
        - ghost.claimsPaid - ghost.refundsPaid - ghost.loansOut - ghost.ceded
    );
}
```
검사 위치: 모든 상태 변경 함수 종료 시(Foundry handler), 그리고 배포 직후·각 시나리오 종료 시.
위반 신호: `CashConservationBroken(block, B, expected)`. **B0에서도 위반이 없어야 정상** — 위반하면 다른 결함의 2차 증거다.

### I2 — 대변 정합 (Revenue authenticity)

```
totalPremiumsCollected == C            (B0: F가 섞여 위반)
cashPremiums == C  ∧  financedPremiums == F   (P1 이후)
```

**Solidity 조건**
```solidity
// P1 이후
function invariant_revenueAuthenticity() public view {
    assertEq(insurance.cashPremiums(), ghost.cashPremiums);
    assertEq(insurance.financedPremiums(), ghost.financedPremiums);
}
```
위반 재현(기대): 현금 2P 납입 → `autoCoverArrearsWithLoan` 1회 → `totalPremiumsCollected = 3P` vs `C = 2P` → **33.3% 초과 계상**(M1).

### I3 — 담보 비순환 (Non-circular collateral)

```
∀ 활성 증권 p:  loan(p) ≤ C(p) × r(p)/100 × 80/100
                (B0: totalPaid(p) 기준 → F(p) > 0 이면 위반)
```

**Solidity 조건**
```solidity
function invariant_nonCircularCollateral() public view {
    uint256[] memory ids = insurance.getAllPolicyIdsForTest();
    for (uint256 i = 0; i < ids.length; i++) {
        uint256 id = ids[i];
        if (!insurance.isPolicyActive(id)) continue;
        uint256 cap = insurance.cashPremiumsOf(id) * insurance.policies(id).maturityRefundRate
                      * insurance.maxLoanRatio() / 10_000;
        assertLe(insurance.policyLoans(id).loanAmount, cap);
    }
}
```
> B0에는 `cashPremiumsOf`가 없으므로, 하네스에서 `totalPaid − ghostFinancedOf(id)`로 계산해 **동일 정의를 재구성**한다(원본 수정 없이 측정).

### I4 — 지급능력 (Solvency headroom)

```
B ≥ 승인미지급 + 만기미지급 + (선택) 활성 증권 해지환급금 합
게이트: 위 조건을 만족하지 못하면 settle()는 실행되지 않는다 (P3)
(회수채권 없음 — 재보험 정산은 §1.5 범위 외이므로 B만 본다)
```

**Solidity 조건**
```solidity
function invariant_solvencyHeadroom() public view {
    (uint256 approvedUnpaid, uint256 maturedUnpaid) = insurance.liabilitiesForTest();
    uint256 headroom = token.balanceOf(address(insurance));
    if (headroom < approvedUnpaid + maturedUnpaid) {
        // B0: 위반 기록만 (지급은 이미 revert로 실패)
        emit SolvencyDeficit(headroom, approvedUnpaid + maturedUnpaid);
    } else {
        assertFalse(insurance.reserveGateTripped());
    }
}
```
B0 측정: 위반이 발생한 **시점의 월**, 그 시점 이후의 지급 실패율(M4). P3 측정: 위반이 **발생하지 않음**(게이트가 먼저 막음) + 보장능력 감소(M9).

### I5 — 펀드 분리 (Fund isolation)

```
∀ 고정APR 펀드 f:  인출가능(f) ≤ 그 펀드에 실제 예치된 자금
Σ 펀드 부채 ≤ AltFund 보유 토큰 + 풀에서 인출 가능한 가치 − 락업 중인 riskLinked 몫
```

**Solidity 조건**
```solidity
function invariant_fundIsolation() public view {
    uint256 liability;
    for (uint256 f = 0; f < fund.getFundCount(); f++) {
        if (fund.getFund(f).riskLinked) continue;
        liability += fund.previewPositionTotals(f);   // 신설 뷰
    }
    assertLe(liability, fund.fixedAprAssets());
}
```
측정: riskLinked 예치 후 고정 APR 인출 시도 → `Transfer failed` revert율(M4의 한 갈래).

### 5.1 불변식–지표–수리 대응표

| 불변식 | 핵심 지표 | B0 예상 | 닫는 수리 | 심사자에게 보일 표 |
|---|---|---|---|---|
| I1 | 잔액 오차 | 위반 0 | — (ceding은 고정 유출) | T4 |
| I2 | M1, M5 | 위반(≤33.3% 초과) | P1 | T2, T4 |
| I3 | M2, M6 | 위반(1회 호출) | P2 | T2, T3 |
| I4 | M3, M4 | 위반(준비금 고갈 시) | P3 | T5, F3 |
| I5 | M4(펀드) | 위반(공유 잔액) | P4 | T7 |

---

## 6. 객관성·입증 가능성 확보 장치

### 6.1 사전 고정 파라미터·시드 (Pre-registration)

아래 표는 **실험 코드 작성 전에 커밋**하며, 실행 중 변경은 `results/DEVIATIONS.md`에 사유·시각·영향과 함께 기록하고 변경 전 결과도 함께 보존한다.

| 항목 | 고정값 |
|---|---|
| 마스터 시드 | `20261129` |
| 시드 파생 | `np.random.SeedSequence([20261129, cell_id, run_index])` (cell_id = 3×freq + sev) |
| 부트스트랩 | 10,000회, percentile, seed `20261129` |
| 청구빈도 λ | {0.5, 2.0, 6.0} 건/증권·연 |
| 청구심도 s | {5%, 18%, 40%} of coverageLimit |
| 코호트 | 50 증권/실행, 초기 준비금 50,000 USDC |
| 기간 | 36개월 실행, 체크포인트 12/24/36 |
| 실행 수 | 3,000 (9셀 × 333 + 최고분산 셀 3) |
| 보험료 P | 100 USDC/월 |
| 보장한도 | 250,000 USDC (자동지급 1건 = 50,000) |
| 만기환급율 | 70% (주 분석, 전 증권), 100% (민감도 500회) |
| 코호트 구성 | 50 증권 = 유연납입 30%(15) + 보장한도 상한(250,000) 근처 10%(5) + 기본 60%(30) |
| 연체 확률 p_delinq | {5%, 20%} — 증권별로 시드 배정(실행 간 균형) |
| 관리자 승인율 | 90% (20% 초과 청구의 수동 심사) |
| 청구금액 변동 | s × limit × (1 ± 15%), 균등분포, 상한 = 보장한도 |
| 컴파일러 | solc 고정(실제 버전은 `results/env.json`에 기록), optimizer 200 runs |
| Foundry | 버전 고정, `runs = 256`, `depth = 100`, `fail_on_revert = false` |
| 유의수준 | α = 0.05, Holm 보정 |
| 제외 규칙 | revert로 끝난 실행은 "지급 실패"로 집계하고 버리지 않는다 |

### 6.2 3,000회 Monte Carlo — 설계

**(a) 단위와 계층화.** 실행 1회 = **하나의 컨트랙트 인스턴스 + 코호트 50 증권 + 36개월 타임라인**. 9개 (빈도, 심도) 셀에 각 333회, 최고분산 셀(6.0, 40%)에 3회를 더해 총 3,000. 12·24개월은 같은 실행의 체크포인트로 평가하므로 별도 실행이 필요 없다.

**(b) 한 실행의 절차**

1. 코호트 50 증권: 30%(15건) 유연납입 활성, 10%(5건) 보장한도 상한(250,000) 근처, 나머지 30건 기본값. 만기환급율은 전 증권 70%(민감도 분석에서만 100%).
2. 월 루프 (t = 1..36):
   - 납입 이벤트: Bernoulli(1·월납입률) — 연체 확률 p_delinq ∈ {5%, 20%} (시드로 배정).
   - 연체 시: 유연납입 대상이면 `autoCoverArrearsWithLoan` 시도(성립 조건 검사), 아니면 실효 없이 미납 누적.
   - 청구: 증권별 Poisson(λ/12), 금액 = s × limit × (1 ± 15% 변동), 상한 = 보장한도.
   - 지급: 금액 ≤ 20%×limit → 자동지급, 아니면 관리자 승인 대기(승인율 90% 가정, 시드 고정).
   - 만기: 만기 도달 시 환급 + 대출 상계, 잔액 부족이면 revert 기록.
   - 매 월말: I1~I5 평가, M1~M9 기록.
3. 산출: 증권 단위가 아니라 **실행 단위 요약** + 원시 이벤트 로그.

**(c) 온체인-시뮬레이터 교차 검증(핵심 장치).** 3,000 중 **30 실행(셀별 3~4)** 을 Foundry로 **동일 시드·동일 이벤트열**로 재생해 Python 모델과 상태 변수를 비교한다(허용오차 0). 불일치가 1건이라도 있으면 모델을 수정하고 **전체를 재실행**한다(부분 재사용 금지).

**(d) 재현성.** 실행 코드·시드·출력 해시를 `results/mc/MANIFEST.json`에 남기고, `run_all.sh` 한 번으로 CSV 전부 재생성 가능해야 한다.

### 6.3 외부 재현 패키지 규격

| 파일 | 내용 | 형식/규칙 |
|---|---|---|
| `results/git_diff.patch` | B0→P_all 전체 diff | `git diff baseline-b0..exp/circular-collateral-fix` |
| `results/commits.txt` | 브랜치·커밋 해시 목록, main 보존 확인 | 텍스트 |
| `results/env.json` | solc/forge/python/numpy/scipy 버전, 컨트랙트 바이트코드 keccak, OS | JSON |
| `results/forge_test_full.log` | `forge test -vvvv` **전체 원시 로그**(절단 금지) | 텍스트, 크기 무관 |
| `results/invariant/` | `forge test --match-test invariant` 반복 실행 결과, 반례 시퀀스 JSON | JSON per run |
| `results/gas/gas_report.json` | 함수·d별 가스(중앙값/IQR) | JSON |
| `results/mc/raw/run_XXXXX.csv` | 실행별 원시 이벤트(1행=1이벤트) | CSV, 스키마는 03 문서 부록 |
| `results/mc/all_runs.csv` | 1행=1실행 요약(M1~M9) | CSV |
| `results/stats/bootstrap_ci.json` | 지표별 점추정·CI | JSON |
| `results/stats/mcnemar.json` | b/c/정확 p, Holm 보정 후 | JSON |
| `results/capital_efficiency.json` | Pk별 필요 준비금·보장능력·가스 | JSON |
| `results/DEVIATIONS.md` | 사전 등록 대비 모든 변경 | 텍스트 |
| `results/MANIFEST.sha256` | 위 파일 전부의 해시 | checksum |
| `run_all.sh` | 설치 확인 → 테스트 → MC → 통계 → 매니페스트 | 실행 스크립트 |

**금지**: 요약 수치만 남기고 원자료를 지우는 것, 로그를 `grep`으로 줄여 저장하는 것, 실패 실행을 삭제하는 것.

### 6.4 예상 심사 공격과 방어 논리

| # | 예상 지적 | 방어 |
|---|---|---|
| A1 | **"이건 그냥 버그 리포트 아닌가?"** | (i) 확인된 회계 결함을 **하나의 실패 클래스**로 일반화: "보험료 파이낸싱을 가진 온체인 보험에서 담보·수입·지급여력·펀드 잔액이 같은 변수를 참조하면 생기는 실패". (ii) 불변식 5종을 **최소성·탐지력**으로 비교(RQ2)해 도구적 기여를 제시. (iii) 파레토 곡선(RQ3)으로 수리 비용까지 제시. (iv) 특정 저장소가 아니라 **설계 체크리스트**로 끝낸다(02 문서 §2.4). |
| A2 | **"자작 시뮬레이션 아닌가?"** | (i) Python 모델을 온체인으로 **역검증**(§6.2c, 30 실행, 허용오차 0). (ii) 사전 등록 가설과 **기각 기록**(H0). (iii) 원시 CSV·전체 forge 로그·diff 공개(§6.3). (iv) 계리 파라미터는 업계 관행값 인용, 임의 조정 금지. |
| A3 | **"파우셋은 테스트 전용 아닌가?"** | 별도 절로 분리: 실 토큰 배포 시 `faucet()` 부재로 **입출금이 전면 정지**하는 실패 모드(코드상 `_fundInterest`가 항상 faucet 호출). 즉 데모 결함이 아니라 **발행 의존 회계**의 문제로 일반화. |
| A4 | **"불변식은 누구나 쓴다"** | 기여를 "불변식을 썼다"가 아니라 **"어떤 불변식 집합이 이 클래스를 최소로 잡는가"**로 한정(RQ2). 기존 DeFi 불변식(담보비율·총공급 정합)이 **보험 특유의 만기환급·펀드 자금 분리를 다루지 못함**을 표로 보인다. 재보험 대사는 범위 외임을 Limitations에 명시(§1.5). |
| A5 | **"전통 보험에 이미 있는 개념 아닌가(APL)"** | 맞다. 그래서 기여는 개념이 아니라 **이식 실패의 측정**이다: APL에는 (1) 실제 적립금에서 나오는 담보, (2) 별도 계정 기록, (3) K-ICS/Solvency II 지급여력 규제, (4) 미상환 시 보장 축소 규칙이 있고, 이 구현에는 (1)~(4)가 **모두 없다**. 표로 1:1 대응시켜 "무엇이 옮겨지지 않았는가"를 명시. |
| A6 | **"로컬 테스트넷 결과가 대표성 있나"** | 가스는 절대값이 아니라 **비율(B0 대비)** 로 보고, 메인넷 가스 가격 민감도(부록)를 붙인다. 회계 결론은 가스와 무관함을 명시. |
| A7 | **"표본이 합성 데이터인가"** | 합성임을 제목·초록에 명시하고, 파라미터 출처를 밝힌다. 실사례(캡스톤 심사자료 등)는 **별도 승인 문제**로 본 실험에서 제외하며, 그 사실을 Limitations에 쓴다. |

### 6.5 사전 등록 문서의 취급

`results/PREREGISTRATION.md`에 §2.2 가설, §6.1 파라미터, §5 불변식 정의를 **실험 코드 작성 전 커밋**하고, 그 커밋 해시를 논문 각주에 넣는다. 실험 중 변경은 `DEVIATIONS.md`에만 기록한다.

---

## 7. 실험 절차 — 11주 + 완충 2주

| 주 | 단계 | 내용 | 완료 기준(DoD) |
|---|---|---|---|
| 0 | 준비 | 저장소 동기화, 브랜치 `exp/circular-collateral-fix`, `PREREGISTRATION.md` 커밋 | 커밋 해시 확보 |
| 1 | **Spike-0 (게이트)** | (a) B0에서 대환 1건 재현, (b) 12개월 연속 대환 시도→revert 확인(H0), (c) 자동지급 1건 준비금 소진 재현, (d) 펀드 공유 잔액 revert 재현 | H0 채택/기각 확정, `results/spike0/` |
| 2 | 하네스 | ghost 변수·handler·I1~I5 불변식, `GETALL` 뷰 신설(테스트 전용) | `forge test` 전건 실행, 위반 재현 |
| 3 | 하네스 심화 | 시퀀스 축소(반례 최소화), 가스 baseline | `invariant/` 로그, T3 |
| 4-5 | 수리 P1·P2 | 3계정 분리, 비순환 담보 | I2·I3 위반 0 |
| 6 | 수리 P3 | 지급능력 게이트·회로차단기·인수 상한 | I4 위반 0, 보장능력 측정 |
| 7 | 수리 P4 | 이자 회계·폐형식 복리 | I5 위반 0, 가스 측정 |
| 8-9 | Monte Carlo | 3,000 실행, 온체인 교차검증 30건 | CSV 전부 + 불일치 0 |
| 10 | 통계·그림 | 부트스트랩·McNemar·Holm, 표/그림 확정 | T1~T8, F1~F5 초안 |
| 11 | 정리 | 재현 패키지·MANIFEST, 초록·기여 3문장 | `run_all.sh` 성공 |
| +2 | 완충 | 재실행, 심사 시뮬레이션(자문 1회) | 투고 가능 상태 |

**중단·전환 규칙**
- **G1(1주차)**: H0이 **채택**되면(즉 12배 팽창이 실제로 재현되면) 내부 논의가 틀렸던 것이므로 §1.3 계산을 폐기하고 본 실험을 "팽창형"으로 되돌린다.
- **G2(1주차)**: 자동지급 준비금 소진이 재현되지 않으면(예: `oracleModeEnabled=false` 기본값) 청구 경로를 수동 승인으로 바꿔 I4만 측정한다.
- **G3(3주차)**: 불변식 위반이 전혀 재현되지 않으면 하네스 결함으로 간주하고 원본 재검토(수리 코드 작성 금지).
- **G4(9주차)**: Python-온체인 불일치가 5% 초과면 모델을 폐기하고 **온체인 실행만**으로 RQ1을 재구성(표본 축소 허용, 사유 기록).

---

## 8. 제출 산출물 (로컬)

```
work_blockchain_paper/
├── 01_experiment_plan.md            ← 이 문서
├── 02_paper_outline_and_runbook.md
├── 03_claude_codex_prompt.md
├── model/
│   └── collateral_math.py           ← §1.3 계산 재현
└── (실행 산출물은 저장소 쪽)
capstone_project_delta/
├── blockchain-dental/               ← 실험 대상 컨트랙트(Hardhat)
├── paper/circular_collateral_exp/   ← 위 3문서 사본(공개)
└── experiments/circular_collateral/
    ├── pre-registration/            # PREREGISTRATION.md, DEVIATIONS.md
    ├── harness/                     # Foundry 테스트·handler
    ├── patched/                     # P1~P4 컨트랙트
    ├── simulator/                   # Python MC
    └── results/                     # §6.3 규격
```

---

## 9. 리스크와 한계 (미리 쓸 것)

| 리스크 | 영향 | 대응 |
|---|---|---|
| Node/Foundry 미설치 | 실험 착수 지연 | 현재 셸에는 `node`·`forge`가 없다(02 문서 §5.1). 설치 스크립트와 소요(약 10~20분)를 런북에 명시 |
| 가설 H0 기각 | 원 사례의 표현 사용 불가 | 사전 등록으로 처리, §1.3의 상한값으로 대체(논지 유지) |
| 온체인-Python 불일치 | 재현성 공격 | §7 중단·전환 규칙 G4, 온체인 단독 재구성 |
| 재보험 정산 범위 제외 | "부분 모델" 지적 | §1.5에서 범위 근거를 밝히고, ceding 5%는 고정 유출로 보수적 계상(회수 0), 회수권·대사는 Future Work로 명시 |
| 합성 데이터 | 외적 타당성 | 파라미터 출처 명시, Limitations, 민감도 분석 |
| 1인 수행 | 심사 지적(검토 부족) | 10주차 자문 1회, RQ2로 도구적 기여 보강 |
| 계리 문헌 검토 부족 | A5 공격 | APL·K-ICS·Solvency II 3개 축만 정확히 인용(과확장 금지) |

---

## 부록 A — Baseline 파라미터 (코드에서 읽은 값)

| 파라미터 | 값 | 위치 |
|---|---|---|
| `autoApproveCoverageCount` | 2 | `DentalInsurance.sol:119` |
| `minMonthlyPremium` | 1 USDC | `:120` |
| `maxActivePoliciesPerPerson` | 3 | `:121` |
| `loanInterestRate` | 500 bps (5%) | `:125` |
| `maxLoanRatio` | 80% | `:126` |
| `AUTO_CLAIM_APPROVAL_PERCENT` | 20% | `:996` |
| `cedingBps` | 500 (5%) — 고정 유출 파라미터(회수·정산은 범위 외, §1.5) | `deploy.js` |
| 준비금 | 50,000 USDC | `deploy.js:46` |
| `PREMIUM_INTERVAL_TEST` | 5분 (피보험자가 선택 가능) | `:886` |
| `ReserveFund.ANNUAL_RATE_BPS` | 500 (5%), 일복리 | `ReserveFund.sol:24` |
| AltFund 고정 APR | 7.5% / 9% / 12% | `deploy.js:326-328` |
| riskLinked 펀드 | 락업 30일, 조기해지 2% | `deploy.js:463-467` |

## 부록 B — §1.3 계산 재현

```bash
python3 paper/circular_collateral_exp/model/collateral_math.py
# 로컬 사본: work_blockchain_paper/model/collateral_math.py
```
출력: 첫 대환 임계값 표, 12회 대환 시 팽창계수 1.00, 만기 순손익 −0.90/−0.30/0.00 P, 무유입 계상 상한 33.3%, 준비금 소진 계산.

## 부록 C — 용어

| 용어 | 뜻 |
|---|---|
| 대환(financing) | `autoCoverArrearsWithLoan`으로 연체 보험료를 약관대출로 대신 계상하는 것 |
| 순환담보 | 대출로 만든 보험료 계상이 다시 대출 한도의 근거가 되는 자기참조 |
| 무유입 계상 | 토큰 유입 없이 장부의 `totalPaid`·`totalPremiumsCollected`만 증가하는 것 |
| 지급능력 여유 | 보유 자산 − 확정 지급 의무 (회수채권은 범위 외) |
| 재보험 ceding | 보험료의 5%를 풀에 넘기는 고정 유출. 본 논문은 회수·정산을 다루지 않는다(Future Work) |
