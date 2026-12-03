#!/usr/bin/env python3
"""
collateral_math.py — 2순위 주제("보험료 대환의 순환담보") 실험계획서 부록 계산

목적
  - DentalInsurance.sol의 autoCoverArrearsWithLoan / getMaxLoanAmount /
    requestPolicyLoan / _payMaturityRefund 회계를 그대로 옮겨,
    "대환 1회로 장부 보험료가 얼마나 부풀고, 그 대가가 누구에게 가는가"를
    해석적으로 계산한다.
  - 이 파일은 Foundry 불변식 테스트의 기대값(오라클)으로 쓰기 위한 초안이며,
    아직 Solidity 실행과 대조하지 않았다(문서 §2.3 'Spike-0'에서 대조 예정).

파라미터 (모두 컨트랙트에서 읽은 값)
  maxLoanRatio          = 80   %   (DentalInsurance.sol:  maxLoanRatio = 80)
  maturityRefundRate r  = 70   %   (배포 스크립트의 refundRate 기본값) / 최대 100
  AUTO_CLAIM_APPROVAL_PERCENT = 20 %
  부호 주의: 금액 단위는 '월 보험료 P'의 배수로 표기한다.
"""

from dataclasses import dataclass

MAX_LOAN_RATIO = 0.80          # maxLoanRatio = 80 (%)
AUTO_CLAIM_PCT = 0.20          # AUTO_CLAIM_APPROVAL_PERCENT = 20


def max_loan(total_paid: float, r: float) -> float:
    """getMaxLoanAmount = totalPaid * maturityRefundRate% * maxLoanRatio%"""
    return total_paid * r * MAX_LOAN_RATIO


def min_total_paid_for_one_autocover(r: float) -> float:
    """
    autoCoverArrearsWithLoan은 totalPaid를 올리기 *전에* 대출 한도를 검사한다:
        require(getMaxLoanAmount(policyId) >= monthlyPremium)
    monthlyPremium = P 이므로  totalPaid * r * 0.8 >= P
    """
    return 1.0 / (r * MAX_LOAN_RATIO)          # 단위: P


def autocover_cycle(cash_months: int, r: float, cycles: int):
    """
    대환 1회는 (a) totalPaid += P, (b) loan = P 를 만들고, 토큰은 이동시키지 않는다.
    두 번째 대환은 'Existing loan not repaid'로 막히므로, 연속 대환하려면
    매번 원금 P + 이자를 현금으로 상환해야 한다(repayPolicyLoan).
    반환: (총 납입현금, 최종 totalPaid, 미상환 대출원금) — 단위 P
    """
    total_paid = float(cash_months)            # 초기 현금 납입
    cash_in = float(cash_months)
    loan = 0.0
    for _ in range(cycles):
        if max_loan(total_paid, r) < 1.0:      # 대출 한도 부족 → 대환 불가
            break
        total_paid += 1.0                      # 보험료 계상(현금 유입 없음)
        loan = 1.0                             # 대출 1건만 유지 가능
        # 다음 대환을 위해 원금을 현금 상환(이자는 0으로 근사: 1개월 이내 상환 가정)
        total_paid = total_paid                # 상환은 totalPaid를 줄이지 않는다
        cash_in += 1.0
        loan = 0.0
    return cash_in, total_paid, loan


def maturity_net(total_paid: float, loan: float, cash_in: float, r: float) -> dict:
    """_payMaturityRefund: refund = totalPaid*r - (loan + interest), 이자는 0으로 근사."""
    refund = max(total_paid * r - loan, 0.0)
    return {
        "total_paid": total_paid,
        "loan_outstanding": loan,
        "refund": refund,
        "cash_in": cash_in,
        "policyholder_net": refund - cash_in,
    }


def main():
    print("=" * 78)
    print("[A] 첫 대환 1건을 가능하게 하는 최소 장부 보험료 / 최소 현금")
    print("=" * 78)
    print(f"{'refundRate':>10} | {'min totalPaid':>14} | {'현금 납입 개월수':>16} | {'대환 후 총 장부':>14}")
    for r in (0.70, 0.90, 1.00):
        need = min_total_paid_for_one_autocover(r)
        months = int(need) + (1 if need % 1 else 0)   # P 단위 정수 납입
        print(f"{r*100:9.0f}% | {need:13.4f}P | {months:16d} | {months + 1:13.0f}P")

    print()
    print("=" * 78)
    print("[B] '대환만으로 12개월 버티기'가 성립하는가 (단일 증권)")
    print("=" * 78)
    for r in (0.70, 0.90, 1.00):
        cash_in, total_paid, loan = autocover_cycle(cash_months=2, r=r, cycles=12)
        print(f"  refundRate {r*100:3.0f}% : 12회 연속 대환 → 현금납입 {cash_in:.0f}P, "
              f"장부 {total_paid:.0f}P, 미상환대출 {loan:.0f}P")

    print()
    print("=" * 78)
    print("[C] 대환 1건(무상환)의 만기 정산 — 누가 손해인가")
    print("=" * 78)
    for r in (0.70, 0.90, 1.00):
        # 현금 2P 납입 → 대환 1회(장부 3P, 대출 1P 미상환)
        res = maturity_net(total_paid=3.0, loan=1.0, cash_in=2.0, r=r)
        print(f"  refundRate {r*100:3.0f}% : 장부 {res['total_paid']:.0f}P, 대출 {res['loan_outstanding']:.0f}P, "
              f"환급 {res['refund']:.2f}P (현금 {res['cash_in']:.0f}P) → 가입자 순손익 "
              f"{res['policyholder_net']:+.2f}P")

    print()
    print("=" * 78)
    print("[D] 장부 보험료 중 '유입 없는 계상' 비중 상한 (단일 증권)")
    print("=" * 78)
    for cash in (2, 3, 12):
        total = cash + 1
        print(f"  현금 {cash:2d}P 납입 + 대환 1건 → 장부 {total:3d}P, "
              f"무유입 계상 비중 {1/total*100:5.1f}%  (대출한도 {max_loan(total, 1.0):.2f}P)")

    print()
    print("=" * 78)
    print("[E] 청구 즉시지급(AUTO_CLAIM_APPROVAL_PERCENT=20%)으로 본 준비금 소진")
    print("=" * 78)
    P = 100.0                      # 월 보험료 100 USDC
    limit = 250_000.0              # 커버리지 한도(코드상 상한 없음)
    reserve = 50_000.0             # deploy.js 준비금
    per_claim = limit * AUTO_CLAIM_PCT
    print(f"  월 {P:.0f} USDC 가입, 보장한도 {limit:,.0f} USDC")
    print(f"  → 1회 자동지급 {per_claim:,.0f} USDC = 보험료의 {per_claim/P:,.0f}배")
    print(f"  → 준비금 {reserve:,.0f} USDC 대비 {per_claim/reserve*100:.0f}% (증권 1건·청구 1건으로 소진)")
    print(f"  → 보장한도 소진까지 청구 {limit/per_claim:.0f}회, 누적 지급 {limit:,.0f} USDC")

    print()
    print("=" * 78)
    print("[F] ceding(5%)의 양측 대조 가능성 — 범위 외 기록")
    print("=" * 78)
    print("  _cedeToPool은 stablecoin.transfer(pool, cut)만 수행:")
    print("   - ReinsurancePool에 수취 카운터가 없다(totalDeposited/totalWithdrawn/totalDrawnForClaims만 존재)")
    print("   - 풀 지분이 보험계약에 발행되지 않는다 → 보험계약은 풀에 대한 청구권이 없다")
    print("   - 회수는 owner의 drawForClaim → owner 지갑 → depositFunds 2단계 수동")
    print("   ⇒ 회수권·양측 대사는 본 논문의 불변식에서 제외하고 Future Work로 남긴다(01 §1.5)")
    print("     ceding은 I1의 고정 유출(X)로만 계상하고 회수는 0으로 둔다")


if __name__ == "__main__":
    main()
