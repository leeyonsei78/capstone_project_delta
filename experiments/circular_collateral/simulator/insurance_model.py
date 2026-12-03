#!/usr/bin/env python3
"""
insurance_model.py — DentalInsurance(B0) 및 수리본(P1~P4)의 회계 로직을 정수 연산으로
그대로 옮긴 결정적 원장(ledger) 모델. 불변식 I1~I5를 매월 평가한다.

엔진: python-sim (J-1). Foundry/EVM 미가용 환경의 대안 (DEVIATIONS.md D-2026-12-03-01).
모든 금액은 USDC 6-decimals 정수. 근사 금지 — Solidity의 floor 정수 나눗셈(//)을 그대로 쓴다.

대응 소스 (baseline-b0 = 2cef312):
  DentalInsurance.sol:
    payPremium(958) / collectPremium(1192)  : balance+=P; totalPaid+=P; books+=P; _cedeToPool
    autoCoverArrearsWithLoan(794)           : loan=P(active); totalPaid+=P; books+=P; *토큰 이체 없음*
    getMaxLoanAmount(653) = totalPaid*r//100*80//100
    requestPolicyLoan(686)                  : loan=amt; transfer(out)  (현금 유출 L)
    repayPolicyLoan(713)                    : transferIn(principal+interest) (현금 유입 R)
    submitClaim(1019)/_autoPayClaim(1001)   : amount<=20%limit & oracle → 즉시지급; else Pending
    _payMaturityRefund(1146) = totalPaid*r//100 − (loanPrincipal+interest)
    _cedeToPool(858) = amount*cedingBps//10000  (고정 유출 X, 회수 0)
  AltInvestmentFund.sol: invest/_investRiskLinked/withdraw, _compound(일복리), _fundInterest(faucet)
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import numpy as np

# ── 사전 고정 상수 (PREREGISTRATION.md §2) ──────────────────────────────
DEC                 = 1_000_000               # USDC 6 decimals
P_DEFAULT           = 100 * DEC               # 월 보험료 100 USDC
LIMIT_DEFAULT       = 250_000 * DEC           # 보장한도
RESERVE_DEFAULT     = 50_000 * DEC            # 초기 준비금
MAX_LOAN_RATIO      = 80                      # %
LOAN_INTEREST_BPS   = 500                     # 연 5%
CEDING_BPS          = 500                     # 5% 고정 유출
AUTO_CLAIM_PCT      = 20                      # 보장한도 20% 이하 자동지급
DAY                 = 86400
MONTH_SEC           = 30 * DAY                # premiumInterval = 30 days
YEAR_SEC            = 365 * DAY
ADMIN_APPROVE_PROB  = 0.90                    # 20% 초과 청구 수동 승인율

# 수리 마스크 비트
P1 = 1   # 3계정 분리 (I2)
P2 = 2   # 비순환 담보 (I3)
P3 = 4   # 지급능력 게이트 (I4)
P4 = 8   # 펀드/이자 실체화 (I5)
P_ALL = P1 | P2 | P3 | P4

FINANCED_CAP_PCT = 50   # P2: 대환 누적 상한 = 현금납입의 50%
P3_COVERAGE_K    = 100  # P3: coverageLimit <= k * cashPremiums (인수 게이트)


@dataclass
class Policy:
    id: int
    premium: int
    limit: int
    refund_rate: int          # r (0~100)
    flexible: bool
    maturity_month: int       # 만기(개월)
    total_paid: int = 0       # 장부 누적 (현금+대환)
    cash_paid: int = 0        # C(p): 현금 누적 (ghost / P1에선 상태)
    financed: int = 0         # F(p): 대환 누적 (ghost / P1에선 상태)
    total_claimed: int = 0
    active: bool = True
    maturity_paid: bool = False
    # 약관대출
    loan_amount: int = 0
    loan_active: bool = False
    loan_borrowed_at: int = 0
    loan_is_financed: bool = False   # autoCover로 생긴 대출인지(현금 유출 없음)


class InsuranceSim:
    """DentalInsurance 단일 인스턴스의 결정적 원장."""

    def __init__(self, mask: int = 0, ceding_bps: int = CEDING_BPS,
                 oracle_mode: bool = True, initial_reserve: int = RESERVE_DEFAULT,
                 settlement_only: bool = False):
        self.mask = mask
        self.settlement_only = settlement_only
        self.underwriting_rejections = 0
        self.ceding_bps = ceding_bps
        self.oracle_mode = oracle_mode
        self.now = 0

        # 토큰 잔액 (추적) + I1 ghost 누적
        self.balance = 0
        self.g_deposits = 0     # D
        self.g_cash = 0         # C (현금 보험료 gross)
        self.g_repaid = 0       # R (대출 상환 현금 유입)
        self.g_claims = 0       # Pc
        self.g_refunds = 0      # Pr
        self.g_loans_out = 0    # L (requestPolicyLoan 현금 유출)
        self.g_ceded = 0        # X
        self.g_financed = 0     # F (대환 계상 누적)

        # 장부 매출 (B0: 현금+대환, P1: 현금만)
        self.books_premiums = 0            # totalPremiumsCollected
        self.state_cash_premiums = 0       # P1 상태변수 cashPremiums
        self.state_financed_premiums = 0   # P1 상태변수 financedPremiums

        self.policies: dict[int, Policy] = {}
        self._next_id = 1

        # 미지급 부채 (I4)
        self.unpaid_claims: list[int] = []     # 승인(자동/수동)됐으나 잔액부족으로 미지급
        self.unpaid_refunds: list[int] = []    # 만기도달·미지급
        self.reserve_gate_tripped = False      # P3 회로차단기

        # 카운터
        self.payment_attempts = 0
        self.payment_failures = 0

        if initial_reserve > 0:
            self.deposit_funds(initial_reserve)

    # ── 관리자 입금 ────────────────────────────────────────────────
    def deposit_funds(self, amount: int):
        self.balance += amount
        self.g_deposits += amount

    # ── 증권 생성 ──────────────────────────────────────────────────
    def create_policy(self, premium, limit, refund_rate, flexible, maturity_month) -> Policy | None:
        if self.mask & P3 and not self.settlement_only and limit > P3_COVERAGE_K * self.g_cash:
            self.underwriting_rejections += 1
            return None
        pid = self._next_id; self._next_id += 1
        pol = Policy(id=pid, premium=premium, limit=limit, refund_rate=refund_rate,
                     flexible=flexible, maturity_month=maturity_month)
        self.policies[pid] = pol
        return pol

    # ── 대출 한도 / 이자 (Solidity 정수 연산 그대로) ──────────────────
    def get_max_loan(self, pol: Policy) -> int:
        if pol.total_paid == 0 or not pol.active:
            return 0
        basis = pol.cash_paid if (self.mask & P2) else pol.total_paid
        surrender = (basis * pol.refund_rate) // 100
        return (surrender * MAX_LOAN_RATIO) // 100

    def current_interest(self, pol: Policy) -> int:
        if not pol.loan_active or pol.loan_amount == 0:
            return 0
        elapsed = self.now - pol.loan_borrowed_at
        return (pol.loan_amount * LOAN_INTEREST_BPS * elapsed) // (YEAR_SEC * 10000)

    # ── 보험료 납입 (현금) ─────────────────────────────────────────
    def pay_premium(self, pol: Policy):
        amt = pol.premium
        self.balance += amt
        self.g_cash += amt
        pol.total_paid += amt
        pol.cash_paid += amt
        self.books_premiums += amt
        self.state_cash_premiums += amt
        # ceding (고정 유출)
        cut = (amt * self.ceding_bps) // 10000
        if cut > 0:
            self.balance -= cut
            self.g_ceded += cut

    # ── 연체 대환 (autoCover) — 토큰 이체 없음 ───────────────────────
    def auto_cover(self, pol: Policy) -> bool:
        if not pol.flexible or pol.loan_active:
            return False
        amt = pol.premium
        # P2: 대환 누적 상한 = 현금납입의 50%
        if self.mask & P2:
            if pol.financed + amt > (pol.cash_paid * FINANCED_CAP_PCT) // 100:
                return False
        if self.get_max_loan(pol) < amt:
            return False
        pol.loan_amount = amt
        pol.loan_active = True
        pol.loan_borrowed_at = self.now
        pol.loan_is_financed = True
        pol.total_paid += amt
        pol.financed += amt
        self.g_financed += amt
        self.books_premiums += amt           # B0 결함: 현금 유입 없이 매출 계상
        if not (self.mask & P1):
            pass  # B0: books_premiums에 대환분 포함(위 라인)
        else:
            # P1: 대변은 현금만. 위 books_premiums += amt 를 되돌리고 financed 상태에 기록
            self.books_premiums -= amt
            self.state_financed_premiums += amt
        return True

    # ── 대출 상환 (현금 유입) ──────────────────────────────────────
    def repay_loan(self, pol: Policy):
        if not pol.loan_active:
            return
        principal = pol.loan_amount
        interest = self.current_interest(pol)
        total = principal + interest
        # autoCover 대출은 현금 유출이 없었으므로, 상환 시 현금이 유입된다.
        self.balance += total
        self.g_repaid += total
        pol.loan_active = False
        pol.loan_amount = 0
        pol.loan_is_financed = False

    # ── 실제 약관대출 (현금 유출) ──────────────────────────────────
    def request_loan(self, pol: Policy, amount: int) -> bool:
        if pol.total_paid == 0 or pol.loan_active:
            return False
        if amount <= 0 or amount > self.get_max_loan(pol):
            return False
        if self.balance < amount:
            return False
        pol.loan_amount = amount
        pol.loan_active = True
        pol.loan_borrowed_at = self.now
        pol.loan_is_financed = False
        self.balance -= amount
        self.g_loans_out += amount
        return True

    # ── 청구 ───────────────────────────────────────────────────────
    def submit_claim(self, pol: Policy, amount: int, approve_roll: float) -> str:
        """반환: 'paid' | 'pending_paid' | 'rejected' | 'revert_balance' | 'revert_coverage' | 'revert_nopaid' | 'gate'"""
        if pol.total_paid == 0:
            return 'revert_nopaid'
        if amount <= 0 or pol.total_claimed + amount > pol.limit:
            return 'revert_coverage'
        auto = self.oracle_mode and amount <= (pol.limit * AUTO_CLAIM_PCT) // 100
        if auto:
            self.payment_attempts += 1
            # P3 지급능력 게이트
            if self.mask & P3:
                if self.balance < amount + self._outstanding_obligations():
                    self.reserve_gate_tripped = True
                    return 'gate'
            if self.balance < amount:
                self.payment_failures += 1
                self.unpaid_claims.append(amount)   # 승인됐으나 미지급 부채
                return 'revert_balance'
            self._pay_claim(pol, amount)
            return 'paid'
        else:
            # 20% 초과 → 관리자 수동 심사 (승인율 90%)
            if approve_roll > ADMIN_APPROVE_PROB:
                return 'rejected'
            self.payment_attempts += 1
            if self.mask & P3:
                if self.balance < amount + self._outstanding_obligations():
                    self.reserve_gate_tripped = True
                    return 'gate'
            if self.balance < amount:
                self.payment_failures += 1
                self.unpaid_claims.append(amount)
                return 'revert_balance'
            self._pay_claim(pol, amount)
            return 'pending_paid'

    def _pay_claim(self, pol: Policy, amount: int):
        pol.total_claimed += amount
        self.balance -= amount
        self.g_claims += amount

    # ── 만기환급 ───────────────────────────────────────────────────
    def maturity_refund(self, pol: Policy) -> str:
        if pol.maturity_paid or pol.total_paid == 0:
            return 'skip'
        refund = (pol.total_paid * pol.refund_rate) // 100
        if self.mask & P2:
            # P2: 대환분은 담보·환급 대상 제외 → 현금 기준 환급
            refund = (pol.cash_paid * pol.refund_rate) // 100
        if pol.loan_active:
            principal = pol.loan_amount
            interest = self.current_interest(pol)
            loan_total = principal + interest
            refund = 0 if loan_total >= refund else refund - loan_total
            pol.loan_active = False
            pol.loan_amount = 0
        self.payment_attempts += 1
        if self.mask & P3:
            if self.balance < refund + self._outstanding_obligations_excl_self():
                self.reserve_gate_tripped = True
                return 'gate'
        if self.balance < refund:
            self.payment_failures += 1
            self.unpaid_refunds.append(refund)
            return 'revert_balance'
        pol.maturity_paid = True
        pol.active = False
        if refund > 0:
            self.balance -= refund
            self.g_refunds += refund
        return 'paid'

    def _outstanding_obligations(self) -> int:
        return sum(self.unpaid_claims) + sum(self.unpaid_refunds)

    def _outstanding_obligations_excl_self(self) -> int:
        return sum(self.unpaid_claims) + sum(self.unpaid_refunds)

    def retry_unpaid(self):
        """잔액이 회복되면 미지급 부채를 정산 시도 (I4 회복 측정)."""
        new_claims = []
        for amt in self.unpaid_claims:
            if self.balance >= amt:
                self.balance -= amt
                self.g_claims += amt
            else:
                new_claims.append(amt)
        self.unpaid_claims = new_claims
        new_refunds = []
        for amt in self.unpaid_refunds:
            if self.balance >= amt:
                self.balance -= amt
                self.g_refunds += amt
            else:
                new_refunds.append(amt)
        self.unpaid_refunds = new_refunds

    # ── 불변식 평가 ────────────────────────────────────────────────
    def check_I1(self) -> bool:
        expected = (self.g_deposits + self.g_cash + self.g_repaid
                    - self.g_claims - self.g_refunds - self.g_loans_out - self.g_ceded)
        return self.balance == expected   # True == 정합(위반 아님)

    def check_I2(self) -> bool:
        if self.mask & P1:
            return (self.state_cash_premiums == self.g_cash
                    and self.state_financed_premiums == self.g_financed)
        return self.books_premiums == self.g_cash

    def i3_violated(self) -> bool:
        for pol in self.policies.values():
            if not pol.active or not pol.loan_active:
                continue
            cap = ((pol.cash_paid * pol.refund_rate) // 100 * MAX_LOAN_RATIO) // 100
            if pol.loan_amount > cap:
                return True
        return False

    def i4_violated(self) -> bool:
        return self.balance < self._outstanding_obligations()

    def obligations(self) -> int:
        return self._outstanding_obligations()


# ── AltInvestmentFund 모델 (I5 펀드 분리) ───────────────────────────────
BPS_DENOM = 10000
DAYS_PER_YEAR = 365


def _compound(principal: int, apr_bps: int, days: int) -> int:
    """AltInvestmentFund._compound — 일 단위 복리 (Solidity 정수 루프 그대로)."""
    for _ in range(days):
        principal += (principal * apr_bps) // (BPS_DENOM * DAYS_PER_YEAR)
    return principal


@dataclass
class FixedPos:
    principal: int
    deposit_day: int
    last_accrual_day: int
    lockup_days: int
    apr_bps: int


class FundSim:
    """
    AltInvestmentFund + ReinsurancePool(최소)의 I5 모델.
    고정APR 펀드와 riskLinked 펀드가 같은 alt_balance(=stablecoin.balanceOf(this))를 공유.
    faucet_enabled=True (B0)  : 이자를 faucet로 발행해 원금에 반영 (발행 의존 회계, D9).
    faucet_enabled=False (P4) : 이자를 운영수익 버킷에서 지급 — 버킷 부족 시 미발행(실체 없는 약속 노출).
    """
    def __init__(self, faucet_enabled: bool = True, income_bucket: int = 0, closed_form: bool = False):
        self.alt_balance = 0
        self.pool_assets = 0
        self.pool_shares = 0
        self.pool_shares_of_alt = 0
        self.fixed: Optional[FixedPos] = None
        self.risklinked_amount = 0       # 투자자 B가 넣은 원금(풀로 이동)
        self.faucet_enabled = faucet_enabled
        self.income_bucket = income_bucket
        self.closed_form = closed_form
        self.minted_total = 0

    def invest_fixed(self, amount: int, day: int, lockup_days: int, apr_bps: int):
        self.alt_balance += amount
        self.fixed = FixedPos(principal=amount, deposit_day=day, last_accrual_day=day,
                              lockup_days=lockup_days, apr_bps=apr_bps)

    def invest_risklinked(self, amount: int, day: int):
        # transferFrom → alt_balance += amount ; approve+deposit → pool로 이동
        self.alt_balance += amount
        minted = amount if self.pool_shares == 0 else (amount * self.pool_shares) // max(self.pool_assets, 1)
        self.pool_assets += amount
        self.pool_shares += minted
        self.pool_shares_of_alt += minted
        self.risklinked_amount += amount
        self.alt_balance -= amount   # 풀로 예치되어 alt_balance에서 빠짐

    def _projected_fixed(self, day: int) -> int:
        if not self.fixed:
            return 0
        days = (day - self.fixed.last_accrual_day)
        if days <= 0:
            return self.fixed.principal
        return _compound(self.fixed.principal, self.fixed.apr_bps, days)

    def accrue_fixed(self, day: int):
        if not self.fixed:
            return
        days = day - self.fixed.last_accrual_day
        if days <= 0:
            return
        if self.closed_form:
            # P4: 폐형식 근사는 정수 루프와 동일 결과를 목표(여기선 동일 _compound 사용)
            new_p = _compound(self.fixed.principal, self.fixed.apr_bps, days)
        else:
            new_p = _compound(self.fixed.principal, self.fixed.apr_bps, days)
        interest = new_p - self.fixed.principal
        if interest > 0:
            if self.faucet_enabled:
                self.alt_balance += interest       # faucet 발행
                self.minted_total += interest
            else:
                pay = min(interest, self.income_bucket)
                self.income_bucket -= pay
                self.alt_balance += pay            # 버킷에서만 실제 뒷받침
            self.fixed.principal = new_p
        self.fixed.last_accrual_day = day

    def fixed_apr_assets(self) -> int:
        """고정 APR 펀드에 실제로 귀속되는 토큰. riskLinked는 이미 풀로 빠졌으므로 alt_balance 전체."""
        return self.alt_balance

    def i5_violated(self, day: int) -> bool:
        """
        I5: 고정APR 부채(미확정 이자 포함 예상가치) <= 실제 뒷받침 토큰.
        B0(faucet): 미확정 이자는 발행(faucet)으로만 메워지므로 실제 예치로 뒷받침되지 않음 → 위반.
        P4(bucket): 약속된 이자를 운영수익 버킷(실토큰)에서 예약 지급 → 버킷이 커버하면 비위반.
        """
        if not self.fixed:
            return False
        liability = self._projected_fixed(day)            # 약속된 가치(미확정 이자 포함)
        pending = liability - self.fixed.principal
        if self.faucet_enabled:
            real_backing = self.fixed_apr_assets()        # faucet 발행분은 실체로 치지 않음
        else:
            real_backing = self.fixed_apr_assets() + min(pending, self.income_bucket)
        return liability > real_backing

    def can_withdraw_fixed(self, day: int) -> bool:
        """락업 경과 후 전액 인출 가능 여부(= accrue 후 잔액이 원금+이자 이상인가)."""
        if not self.fixed:
            return False
        if day < self.fixed.deposit_day + self.fixed.lockup_days:
            return False
        projected = self._projected_fixed(day)
        interest = projected - self.fixed.principal
        backing = self.alt_balance + (interest if self.faucet_enabled else min(interest, self.income_bucket))
        return backing >= projected

