# 논문 구성안과 실행 런북 — 순환담보·지급능력 불변식

**짝 문서**: `01_experiment_plan.md`(실험 설계 · 가설 · 불변식 명세), `03_claude_codex_prompt.md`(자동 실행 지시서)
**범위(v1.1, 2026-12-03)**: 불변식 I1~I5 · 수리 P1~P4. 재보험(`ReinsurancePool`) 정산은 범위 외로 두고 §2.5의 Future Work로 옮겼다.

---

## 0. 요약

| 항목 | 결정 |
|---|---|
| 영문 SCIE 1지망 | **IEEE Access** (실측·재현성 중심, APC US$2,160 — 2026 투고분 기준) |
| 영문 SCIE 2지망 | **KSII TIIS** (구독형, 시스템·응용 수용) / **Applied Sciences** (APC CHF 2,400) |
| 국문 KCI | **정보보호학회논문지** 1지망, **정보과학회논문지** 2지망 |
| 투고 순서 | **국문 먼저 → 영문**(또는 그 반대) **순차**. 동시 투고 금지 |
| 원고 골격 | IMRaD 8절, 표 8개·그림 5개, 영문 약 9,000단어 / 국문 약 7,000자(원고지 환산 별도) |
| 범위 | 순환담보 회계 · 온체인 지급능력 게이트 · 펀드 분리 · 자본효율/가스 비용. **재보험 정산·회수권은 범위 외 → Future Work**(01 §1.5) |
| 핵심 3문장 | §2.2 참조 — 초록에 그대로 쓸 수 있게 미리 고정 |
| 전체 기간 | 11주 + 완충 2주 (프로그램 3주 → 실험 5주 → 집필 3주) |

---

## 1. 저널 전략

### 1.1 후보 비교

| 지면 | 성격 | 이 논문에 유리한 점 | 불리한 점 | 비용 |
|---|---|---|---|---|
| **IEEE Access** | SCIE, 폭넓은 공학 | 암호 **신규성 불요**, 시스템 완성도·실측·재현성 중심. "공격 + 수리 + 비용" 3종 세트를 선호 | 리뷰어가 "산업 사례 연구"로 축소 해석할 위험 → 일반화 절 필수 | APC **US$2,160**(2026 투고분, 2027년 $2,245) |
| **KSII TIIS** | SCIE, 정보·통신 | 시스템 구현·평가 논문을 꾸준히 게재, 국내 저자 비중 높음 | 분량 제한이 엄격, 그림 수 제한 | 구독형(OA 선택 시 별도) |
| **Applied Sciences** | SCIE, MDPI | 공학적 완성도 중심, 심사 빠름 | 학술 무게·인용 경쟁력 낮음("왜 이 저널인가" 약함) | APC **CHF 2,400** |
| **JISA** (Elsevier) | SCIE | 보안 응용 균형 | 리뷰 기간 길고 수정 요구 큼 | 구독형 |
| **정보보호학회논문지** | KCI | 주제 적합성 최상(온체인 보안·불변식), 국문 독자층 | 영문 인용 지수 없음 | 무료~소액 |
| **정보과학회논문지** | KCI | 시스템·소프트웨어 검증 축 수용 | 보안 색채가 약해 논지 재구성 필요 | 무료~소액 |

> **투고 전 재확인**: APC·KCI 등재 여부·분량 규정은 **투고 시점에 각 저널 홈페이지에서 다시 확인**한다(2026-11-28 조사 기준 값이며, 변동 가능).

### 1.2 겸용 전략

같은 실험 데이터로 **두 개의 다른 강조점**을 만든다.

| 축 | 영문 SCIE 원고 | 국문 KCI 원고 |
|---|---|---|
| 프레임 | *Accounting-integrity invariants for on-chain insurance* — 국제 독자 대상 설계 원칙 | *온체인 보험의 회계 무결성 검증* — 국내 실무·규제 맥락, K-ICS 연결 강조 |
| 강조 기여 | 불변식 최소성(RQ2), 수리 비용(RQ3) | 결함 실측(RQ1), 지급 실패 경로, 펀드 자금 미분리(I5) |
| 선행연구 | DeFi 담보·불변식 퍼징 중심 | 국내 보험 규제·전자계약·가명정보 맥락 추가(정성) |
| 분량 | ~9,000 단어 | ~7,000자 본문 + 표 6개 |
| 그림 | F1~F5 전부 | F1, F3, F5 (3개) |

**주의**: 동일 데이터라도 **문장 재사용 금지**(표절·중복게재 문제). 표·그림은 출처 표기 후 재사용 가능한 범위에서만.

---

## 2. IMRaD 구성안 (영문 SCIE 기준)

### 2.1 절별 설계

| # | 절 | 분량 | 반드시 들어갈 것 | 대응 산출물 |
|---|---|---|---|---|
| — | Abstract | 250단어 | 문제 1문장 → 방법 1문장 → 수치 3개(RQ1 위반 시점, RQ2 탐지, RQ3 비용) → 결론 | T1, T5 |
| 1 | **Introduction** | 900 | (i) 온체인 보험의 회계는 변수 3~4개로 축약된다 (ii) 그 변수들이 서로를 참조하면 어떤 일이 생기는가 (iii) 기여 3개 명시 (iv) F1로 전체 그림 | F1 |
| 2 | **Background & Threat Model** | 1,400 | 2.1 대상 프로토타입 구조(5개 회계 객체) 2.2 위협모형: **신뢰 경계표**(증명하는 것 / 신뢰하는 것) 2.3 전통 보험 대응(APL·K-ICS·Solvency II)과 **이식되지 않은 4요소** | T1, T2 |
| 3 | **Related Work** | 1,200 | 3.1 DeFI 담보·청산·오라클 무결성 3.2 온체인 보험 지급능력 3.3 스마트컨트랙트 불변식 퍼징 3.4 보험료 파이낸싱·APL(계리) — **각 절 끝에 "이 논문과의 차이 1문장"** | — |
| 4 | **Case Study: 프로토타입의 회계 결함** | 1,300 | D8a~D-보장 표(8종), 각 결함의 코드 위치, **원 가설(H0)이 기각된 과정을 명시** | T2 |
| 5 | **Method** | 1,800 | 5.1 불변식 5종(수학+Solidity) 5.2 Foundry 하네스(ghost 변수·handler) 5.3 시나리오·시드·계층화 5.4 통계(부트스트랩·McNemar·Holm) 5.5 재현 패키지 | T3, T4 |
| 6 | **Results** | 2,000 | 6.1 RQ1(위반 시점·최소 시퀀스) 6.2 RQ2(탐지 행렬·최소성) 6.3 RQ3(자본효율·가스 파레토) — 모든 수치에 CI | T5~T7, F2~F4 |
| 7 | **Discussion** | 900 | 7.1 설계 원칙 4개(§2.4) 7.2 일반화: 디지털 원장 전반 7.3 위협(합성 데이터·1인 수행) | F5 |
| 8 | **Conclusion & Limitations** | 400 | 재현 패키지 URL, 한계를 **먼저** 쓰고(합성 데이터·단일 프로토타입·1인 수행), 재보험 정산 제외를 Future Work로 명시(§2.5) | — |
| — | References | 45~55편 | 2022~2026 중심, 계리·규제 문헌 5편 이상 포함 | — |

### 2.2 §1.3의 "핵심 3문장" (초록·서론에 그대로 사용)

1. **문제**: 온체인 보험에서 보험료 파이낸싱은 장부의 보험료 계상을 현금 유입에서 분리시키고, 그 계상이 다시 대출 담보로 참조되면서 회계가 자기 자신을 근거로 삼는다.
2. **측정**: 프로토타입 1건에서 우리는 (a) 장부 보험료의 최대 **33.3%**가 유입 없는 계상이고 그 계상이 다시 대출 담보로 참조되며, (b) 고정 APR 펀드와 `riskLinked` 펀드가 같은 토큰 잔액을 공유해 인출이 실패하고, (c) 지급능력 검사가 온체인에 없어 **청구 1건**이 준비금 전액을 소진할 수 있음을 실측했다.
3. **수리 실측**. 로컬 EVM에서 P1+P2 대환 가스는 188,758에서 253,402로 늘었고, 고정 APR 펀드의 3,650일 후 추가 투자 가스는 1,032,092에서 144,613으로 줄었다. 사전등록 인수 조건에서 P3와 P_all은 각각 Foundry 청약 50건과 Python 청약 150,000건을 모두 거절했다. 발급 건수가 0이므로 두 버전의 후속 지급 비용은 비교 불가다. [실험 보고서 §5](../../experiments/circular_collateral/results/REPORT.md)

   B0 만기환급률 민감도에서는 동일 시드 500쌍 중 담보 불변식 I3 위반 실행이 70% 환급률에서 445건, 100%에서 411건이었다. 전체 지급 시도 중 실패 비율은 각각 90.06%, 91.55%였다. [실험 보고서 §5.2](../../experiments/circular_collateral/results/REPORT.md#52-만기환급률-100-민감도)

### 2.3 표·그림 목록

| ID | 제목 | 내용 | 데이터 출처 |
|---|---|---|---|
| **T1** | 대상 시스템의 회계 객체와 신뢰 경계 | 5개 객체 × (상태 변수 / 신뢰 주체 / 검증 가능성) | 코드 정독 |
| **T2** | 확인된 회계 결함 D8a~D-보장 | 위치(파일:라인) · 사실 · 영향 · 관련 불변식 | 코드 정독 |
| **T3** | 불변식 5종 명세 | 수학식 + Solidity 조건 + 검사 위치 + 위반 신호 | 01 §5 |
| **T4** | 지표 정의표 | M1~M9, 계산식, 단위 | 01 §3.2 |
| **T5** | RQ1 결과: 불변식별 첫 위반 | 불변식 × (최소 호출 수 / 월 / 재현율 / CI) + 생존곡선 수치 | `mc/all_runs.csv` |
| **T6** | RQ2 결과: 탐지 행렬 | 5 불변식 × 5 위반 클래스, 제거 실험 결과 열 포함 | `invariant/`, `stats/` |
| **T7** | RQ3 결과: 비용 | B0/P1~P4/P_all × (필요 준비금, 가스, 보장능력, 위반 수) | `capital_efficiency.json`, `gas_report.json` |
| **T8** | 전통 보험 대응표 | APL·해지환급금·K-ICS·Solvency II ↔ 온체인 구현의 유/무 | 문헌 |
| **F1** | 전체 구조와 실패 경로 | 5개 객체 + 3개 실패 경로(무유입 계상·자기참조 담보 / 지급능력 게이트 부재 / 펀드 자금 미분리) 화살표 | 개념도 |
| **F2** | 생존곡선 | 월별 누적 위반 건수, 불변식별 곡선 + 95% CI 밴드 | MC |
| **F3** | 지급능력 여유 시계열 | B0 vs P3, 준비금 고갈 시점 표시 | MC/온체인 |
| **F4** | 파레토 곡선 | 준비금 증가율(X) vs 보장능력 감소(Y), Pk별 점 | RQ3 |
| **F5** | 불변식 최소성 | 5개 제거 실험의 위반 재발 히트맵 | RQ2 |

### 2.4 Discussion에서 제시할 설계 원칙 4개 (논문의 실질 기여)

1. **유입과 계상을 분리하라** — 보험료 수입은 현금 유입과 파이낸싱을 별도 계정으로 기록하고, 재무 지표는 현금 기준으로만 계산한다.
2. **담보는 참조하지 말고 실체를 참조하라** — 약관대출 한도는 장부 보험료가 아니라 실제 유입액에서 계산한다. 파이낸싱분은 미수금으로 계상하고 담보에서 제외한다.
3. **지급능력은 상태다, 예외가 아니다** — 지급 시점의 잔액 검사(`_requireBalance`)가 아니라, 인수·정산 시점의 여력 검사와 회로차단기로 표현한다.
4. **수익은 발행이 아니라 원천에서 나와야 한다** — 이자를 토큰 발행으로 지급하는 구조는 실 토큰 배포에서 입출금 정지로 귀결된다.

> 재보험 양측 대사(이전분·수취분 카운터, 회수채권의 온체인 자산 계상)는 이 논문의 설계 원칙에서 빼고 **Future Work로 둔다**(§2.5). ceding은 고정 유출로만 모델링하므로 “지급능력은 상태” 원칙과 충돌하지 않는다.

### 2.5 범위 제외와 Future Work — 재보험 정산

이 논문은 **단일 준비금 풀** 안의 회계 정합성(순환담보·지급능력 게이트·펀드 분리)과 수리 비용에 집중한다. 재보험(`ReinsurancePool`)의 정산·회수권은 다음 이유로 **측정 대상에서 제외**한다.

| 항목 | 이 논문의 처리 | 근거 |
|---|---|---|
| 재보험 ceding 5% | **고정 유출 파라미터**로 I1에만 반영, 회수 0 가정 | 회수를 0으로 두면 I4를 과대평가하지 않음(보수적) |
| 수취 카운터·회수청구권 | **다루지 않음**(결함 목록·불변식에서 제외) | 구현에 회수권이 없어 대사가 성립하지 않음(01 §1.5) |
| 다자 정산(지분·손해배분·회수 지연) | **Future Work** | 계리·법률 모델 추가 필요, 11주 범위 초과 |

**논문에 쓸 문장(Conclusion & Limitations)**: "본 연구는 단일 준비금 풀을 전제하며, 재보험 회수채권의 온체인 인식과 양측 대사(ceded vs received)는 구현에 카운터·지분 발행이 없어 범위에서 제외했다. ceding은 고정 유출로 보수적으로 계상했으며, 다자 재보험 정산의 자본효과는 후속 연구로 남긴다."

---

## 3. 선행연구 배치

### 3.1 세 갈래와 배치 위치

| 갈래 | 대표 문헌 (내부 검토 기록 기준) | 배치 | 이 논문이 더하는 것 |
|---|---|---|---|
| **DeFi 부채·담보·청산** | Darlin et al. (2022), Wu (2026) | §3.1 | 그들은 **프로토콜 대출**의 담보·청산을 다룬다. 여기는 **보험료 파이낸싱**이라는 다른 객체이며, 담보가 만기환급금이라는 **미래 확정 지급**이다 |
| **온체인 보험 지급능력** | Goffard & Loisel (2025), Singh et al. (2024) `BAKUP`, Medved (2025) | §3.2 | 지급능력 **모니터링·경고** 중심. 여기는 **게이트 강제**와 **펀드 자금 분리**까지 |
| **스마트컨트랙트 불변식 퍼징** | Gan et al. (2025) `FinanceFuzz`, `FASVERIF`, Lin et al. (2026) | §3.3 | 도구는 이미 있다. 여기는 **어떤 불변식 집합이 보험 회계 실패 클래스를 최소로 잡는가**(RQ2) |
| **보험계리: APL·해지환급금** | 계리 교과서·규제 문서(K-ICS, Solvency II) | §2.3, §3.4 | 개념은 이미 있다. 여기는 **온체인 이식 시 누락되는 4요소**의 측정 |

> **서지 검증 상태(중요)**: 위 저자·연도는 **내부 검토 기록에서 확인된 것**이며, 정확한 제목·권호·DOI는 아직 대조하지 않았다. 투고 전 아래 절차로 **전건 Crossref 조회**하고, 확인되지 않는 항목은 인용에서 제외한다.

### 3.2 인용 검증 절차 (투고 전 필수)

1. Crossref Works API로 저자·연도·제목 질의 → DOI 확보.
2. DOI로 메타데이터 재조회 → 학술지·권호·페이지 일치 확인.
3. 확인된 항목만 `refs.bib`에 넣고, **확인 실패 항목은 본문에서 삭제**(추정 인용 금지).
4. 인용한 모든 문헌의 주장은 **원문 초록 또는 해당 절**에서 확인한 것만 쓴다(2차 인용 금지).

### 3.3 배치 시 유의

- **A1("버그 리포트 아닌가") 방어**를 위해 §3.3 끝에 반드시 다음 문장을 둔다: *"불변식 퍼징 도구는 성숙했으나, 보험 고유의 만기환급·펀드 간 자금 분리·파이낸싱 계정을 함께 다루는 불변식 집합에 대한 비교 연구는 확인되지 않았다."* — "확인되지 않았다"는 **이번 검색 범위**를 뜻하며, 세상에 없다는 주장이 아님을 각주로 명시.
- **재보험 대사 연구**는 §3.2(온체인 보험 지급능력)에서 “회수채권을 온체인 자산으로 다루는 연구는 존재하나, 구현에 카운터·지분이 없어 본 실험에서는 제외했다”로 한 문장만 두고 §2.5로 넘긴다.
- 계리 문헌은 **3편 이내**로 제한(과확장 시 오류 위험).

---

## 4. 3단계 작업 분담

### 4.1 단계 정의

| 단계 | 기간 | 목표 | 산출물 | 담당 | 완료 기준(DoD) |
|---|---|---|---|---|---|
| **1. 프로그램 생성** | 3주 | 하네스 + 수리 4종 + 시뮬레이터 | `harness/`, `patched/`, `simulator/` | Claude Code(실행) / 저자(검토·판단) | B0에서 I1~I5 위반 재현, P_all에서 위반 0, `forge test` 전건 통과 |
| **2. 실험 실행** | 5주 | 3,000회 MC + 온체인 교차검증 + 통계 | `results/` 전부(§6.3 규격) | Claude Code(실행) / 저자(중간 점검 2회) | `run_all.sh` 1회 성공, MANIFEST 생성, CSV 원자료 보존 |
| **3. 논문 집필** | 3주 | 영문 SCIE + 국문 KCI 원고 | `manuscript_en.md`, `manuscript_ko.md`, 표·그림 | 저자(주) / Claude(초안·수치 대조) | 수치-원자료 1:1 대조표, 인용 전건 검증, 심사 시뮬레이션 통과 |

### 4.2 게이트(단계 전환 조건)

| 게이트 | 조건 | 실패 시 |
|---|---|---|
| **S1→S2** | Spike-0 결과가 `results/spike0/`에 있고, H0 채택/기각이 문서화됨 | 1주 연장, 가설 재정의 |
| **S2 중간** | 30% 실행 완료 시점에 온체인-시뮬레이터 불일치 0 | G4 규칙 적용(01 §7) |
| **S2→S3** | 모든 표 T5~T7의 숫자가 원자료에서 재생성됨 | 집필 착수 금지 |
| **S3 내부** | 심사 시뮬레이션(§6.4 공격 7개) 전부 답변 존재 | 해당 절 보강 |

### 4.3 집필 시 수치 대조표(필수)

논문의 모든 숫자 옆에 출처 파일·행 번호를 병기한 `numbers.csv`(열: `논문위치, 값, 출처파일, 필터조건, 재생성명령`)를 만든다. 심사자가 수치를 물으면 즉시 답할 수 있어야 한다.

---

## 5. 실행 런북

### 5.1 환경 확인 결과 (2026-11-29 09:5x, 이 작업 환경 실측)

| 도구 | 상태 | 확인 방법 | 의미 |
|---|---|---|---|
| `python3` | **있음** — 3.12.16 | `python3 --version` | 시뮬레이터·통계 가능 |
| `pip` | **있음** — 25.0.1 | `python3 -m pip --version` | 패키지 설치 가능 |
| PyPI 접속 | **가능** — HTTPS 200 | `curl -sI https://pypi.org/simple/` | `scipy`·`pandas`·`statsmodels` 설치 가능 |
| `numpy` | **있음** — 2.5.4 | import 확인 | MC 즉시 가능 |
| `matplotlib` | **있음** — 3.11.2 | import 확인 | 그림 생성 가능 |
| `scipy` | **없음** | import 실패 | **설치 필요**(McNemar 정확검정) |
| `pandas` | **없음** | import 실패 | **설치 필요**(CSV 집계) |
| `node` | **없음** | `command -v node` | Hardhat 실행 불가 → **설치 필요** |
| `npm` | **없음** | `command -v npm` | 위와 동일 |
| `forge` (Foundry) | **없음** | `command -v forge` | 불변식 테스트 불가 → **설치 필요** |
| `cast` / `anvil` | **없음** | — | Foundry 설치 시 함께 |
| `solc` | **없음** | — | Foundry가 자동 다운로드 |
| `docker` | **없음** | `command -v docker` | 컨테이너 재현은 선택 사항 |
| `git` | **있음** — 2.47.3 | `git --version` | 형상관리 정상 |
| 저장소 | 태그 `baseline-b0` = **실험 베이스라인**(`main` 첫 커밋, 이후 `main`이 전진해도 불변) | `git rev-parse baseline-b0`, `git merge-base --is-ancestor baseline-b0 HEAD` | Baseline 확정 |

> **주의**: 셸이 `sh`(dash)라 `which` 명령이 없다. `command -v`를 쓴다.
> **측정하지 않은 것**: 메인넷 RPC, GitHub 외 외부 API 접속, GPU. 필요 시 별도 확인.

### 5.2 설치 절차 (1회, 약 10~20분)

```bash
# 1) Python 통계 패키지
python3 -m pip install --quiet scipy pandas statsmodels

# 2) Foundry (forge/anvil/cast)
curl -L https://foundry.paradigm.xyz | bash
# 새 셸에서:
foundryup
forge --version    # 버전을 results/env.json 에 기록

# 3) (선택) Hardhat — JS 스크립트 재사용이 필요할 때만
#    node/npm 부재 시: NodeSource 또는 nvm
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs
cd blockchain-dental && npm ci
```

**설치 실패 시 대안**: (a) Foundry 없이 Python 시뮬레이터만으로 RQ1·RQ3 진행(온체인 대조 생략, 한계에 명시), (b) GitHub Codespaces 등 외부 환경 사용. 어느 쪽이든 **사유를 `results/DEVIATIONS.md`에 기록**.

### 5.3 실행 순서 (명령 단위)

> 아래 명령은 **bash** 기준이다(이 셸은 `sh`/dash지만, 실제 실험은 bash·zsh에서 수행).

```bash
# ── 0. 디렉토리·동기화·브랜치 ───────────────────────
cd capstone_project_delta
git pull --ff-only
mkdir -p experiments/circular_collateral/{pre-registration,harness,patched,simulator,results/{spike0,invariant,gas,mc/raw,stats,figures}}
git checkout -b exp/circular-collateral-fix
git rev-parse HEAD > experiments/circular_collateral/results/BASE_COMMIT.txt

# ── 1. 사전 등록 고정 ────────────────────────────
cp paper/circular_collateral_exp/01_experiment_plan.md experiments/circular_collateral/pre-registration/
git add experiments/circular_collateral/pre-registration
git commit -m "Pre-register hypotheses, parameters, and invariant specs"
git rev-parse HEAD > experiments/circular_collateral/results/PREREG_COMMIT.txt

# ── 2. Spike-0 (게이트) ─────────────────────────
forge init --no-commit experiments/circular_collateral/harness  # 최초 1회
forge test --match-path "experiments/circular_collateral/harness/test/Spike0.t.sol" -vvvv \
  | tee experiments/circular_collateral/results/spike0/full.log

# ── 3. 불변식 하네스 ────────────────────────────
forge test --match-test invariant -vv \
  | tee experiments/circular_collateral/results/forge_test_full.log

# ── 4. 수리 P1~P4 · P_all ───────────────────────
forge test --match-path "**/Patched*.t.sol" -vv \
  | tee -a experiments/circular_collateral/results/forge_test_full.log

# ── 5. 가스 ────────────────────────────────────
forge snapshot --snap experiments/circular_collateral/results/gas/.gas-snapshot

# ── 6. Monte Carlo (3,000 실행) ─────────────────
python3 experiments/circular_collateral/simulator/run_mc.py \
  --seed 20261129 --runs 3000 --months 36 --cohort 50 \
  --out experiments/circular_collateral/results/mc

# ── 7. 온체인 교차검증 (30 실행) ────────────────
python3 experiments/circular_collateral/simulator/crosscheck30.py --write-expected
# 동일 이벤트열을 Solidity 0.8.20 로컬 EVM에서 재생한 뒤
# `CROSSCHECK_NODE_ROOT`와 `CROSSCHECK_SOLC_ROOT`를 임시 설치 경로로 지정해
# `harness/crosscheck30_hardhat.cjs`를 실행한다.
python3 experiments/circular_collateral/simulator/crosscheck30.py --compare

# ── 8. 통계 ────────────────────────────────────
python3 experiments/circular_collateral/simulator/stats.py \
  --in experiments/circular_collateral/results/mc --out experiments/circular_collateral/results/stats

# ── 9. 그림 ────────────────────────────────────
python3 experiments/circular_collateral/simulator/figures.py \
  --in experiments/circular_collateral/results --out experiments/circular_collateral/results/figures

# ── 10. 재현 패키지 마감 ────────────────────────
git diff baseline-b0..HEAD > experiments/circular_collateral/results/git_diff.patch
find experiments/circular_collateral/results -type f -exec sha256sum {} + \
  > experiments/circular_collateral/results/MANIFEST.sha256
```

### 5.4 예상 소요·함정

| 작업 | 예상 | 함정과 대응 |
|---|---|---|
| Foundry 설치·컴파일 | 20분 | OZ 5.x remapping 누락 → `remappings.txt`에 `@openzeppelin/=lib/openzeppelin-contracts/` 명시 |
| 하네스 작성(ghost·handler) | 3일 | `DentalInsurance`에 전체 ID 조회 뷰가 없을 수 있음 → **테스트 전용 뷰를 별도 상속 컨트랙트에 추가**(원본 수정 금지, `git diff`에 드러남) |
| 시퀀스 최소화 | 2일 | 반례가 길게 나옴 → 수동 축소 스크립트, 최소 시퀀스를 T5에 수록 |
| MC 3,000 실행 | 1~2시간 | 코호트 50×36개월 = 5.4만 증권-월/실행 → 벡터화 필수, 진행 로그 남기기 |
| 온체인 교차검증 | 2일 | 이벤트열 재생기 필요 → Python 모델이 이벤트를 CSV로 내보내고 Foundry가 읽는 구조 |
| 통계 | 1일 | McNemar에서 b+c=0(완전 일치) 케이스 → p=1로 보고, 사유 명시 |

### 5.5 재현 체크리스트 (논문 부록에 그대로)

- [ ] `results/env.json`에 도구 버전·바이트코드 해시가 있다
- [ ] `results/PREREGISTRATION.md`의 커밋이 `BASE_COMMIT`보다 뒤에 있다
- [ ] `forge test` 전체 로그가 **절단 없이** 저장되어 있다
- [ ] MC 원시 CSV가 실행 단위로 존재한다(요약본만 있으면 불가)
- [ ] 모든 표의 숫자가 CSV에서 재생성된다
- [ ] `MANIFEST.sha256` 검증이 통과한다
- [ ] `git diff`로 B0 대비 변경이 전부 보인다(main 브랜치는 원본 그대로)
- [ ] 실패·중단된 실행도 삭제되지 않았다
- [ ] 개인정보·키·토큰이 로그·문서에 없다

---

## 6. 심사 대응 준비물

| 심사 단계 | 준비물 |
|---|---|
| Cover letter | 기여 3문장 + "재현 패키지 포함" + 유사 논문 대비 차이 1문장 |
| 초록 심사 | T5의 대표 수치 1개(예: "자동지급 1건이 준비금의 100%를 소진") |
| 1차 리뷰 | §6.4 공격 7개에 대한 답변 초안을 미리 작성 |
| 리비전 | 추가 실험 요구에 대비해 **민감도 분석 3종**(환급율 100%, 준비금 2배, 코호트 100)을 미리 돌려 둔다 |
| 데이터 공개 | 저장소 `paper/circular_collateral_exp/` + `experiments/` (공개 저장소이므로 **개인정보·키 포함 금지**) |

---

## 부록 — 이 문서에서 확정하지 않은 것

| 항목 | 상태 |
|---|---|
| ACP·KCI 등재·분량 규정 | 2026-11-28 조사 기준, **투고 시점 재확인 필요** |
| 선행연구 정확한 서지(DOI·권호) | **미검증** — §3.2 절차로 투고 전 확인 |
| K-ICS·Solvency II 조문 번호 | 미확인 — 원문 규정 확인 후 인용 |
| 실험 수치(X%, Y배, Z%) | 실험 후 확정 |
