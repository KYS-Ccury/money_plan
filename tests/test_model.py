"""데이터 모델 계산 검증 (UI 없이 실행 가능)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from capital_calc.model import (Workspace, Category, Item, Plan, add_months, month_offset,  # noqa: E402
                                sample_plan, split_housing_rent, won)


def test_item_derived_values():
    loan = Item("대출", Category.LOAN, 12_000_000, rate=5.0)
    assert loan.monthly_interest() == 50_000
    assert loan.capital() == 12_000_000
    assert loan.monthly_cost() == 50_000

    loan.include_principal = False
    assert loan.capital() == 0

    bank = Item("예금", Category.BANK, 12_000_000, rate=3.0)
    assert bank.monthly_income() == 30_000
    assert bank.capital() == 12_000_000

    assert Item("보증금", Category.DEPOSIT, 1_000).once_cost() == 1_000
    assert Item("월세", Category.RENT, 500).monthly_cost() == 500
    assert Item("관리비", Category.MAINT, 100).monthly_cost() == 100


def test_summary_and_goal():
    p = Plan(months=12, target=30_000_000)
    p.add(Item("현금", Category.CASH, 20_000_000))
    p.add(Item("예금", Category.BANK, 10_000_000, rate=3.6))   # 월 30,000 수입
    p.add(Item("보증금", Category.DEPOSIT, 10_000_000))
    p.add(Item("월세", Category.RENT, 500_000))
    p.add(Item("관리비", Category.MAINT, 100_000))

    s = p.summary()
    assert s.capital == 30_000_000
    assert s.once_cost == 10_000_000
    assert s.monthly_cost == 600_000
    assert abs(s.monthly_income - 30_000) < 1e-6
    assert s.required == 10_000_000 + 600_000 * 12
    assert abs(s.net - (30_000_000 - 17_200_000 + 360_000)) < 1e-6
    assert s.gap == s.net - 30_000_000
    assert s.gap < 0
    assert abs(s.progress - s.net / 30_000_000) < 1e-9
    assert s.months_to_goal() is None  # 월 순수입이 음수

    p.add(Item("부수입", Category.INCOME, 700_000))
    s = p.summary()
    assert abs(s.monthly_net - (700_000 + 30_000 - 600_000)) < 1e-6
    assert s.gap < 0
    assert s.months_to_goal() is not None and s.months_to_goal() > 0

    p.add(Item("월급", Category.INCOME, 3_000_000))
    assert p.summary().months_to_goal() == 0


def test_add_remove_move_and_io(tmp_path):
    p = Plan()
    a = p.add(Item("A", Category.CASH, 1))
    b = p.add(Item("B", Category.CASH, 2))
    assert p.items == [a, b]
    p.move(1, -1)
    assert p.items == [b, a]
    assert p.remove(5) is None
    assert p.remove(0) is b
    assert p.items == [a]

    path = tmp_path / "data.json"
    sample_plan().save(path)
    loaded = Plan.load(path)
    assert loaded.to_dict() == sample_plan().to_dict()
    assert json.loads(path.read_text(encoding="utf-8"))["months"] == 12


def test_won_format():
    assert won(1234567) == "1,234,567원"
    assert won(-5000) == "-5,000원"


def test_loan_dates_and_repayments():
    # 기준일 2026-01, 12개월. 대출 1,200만원 연 10% (월 이자 10만원), 2026-04 ~ 2026-10
    p = Plan(months=12, target=0, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 10_000_000))
    loan = p.add(Item("대출", Category.LOAN, 12_000_000, rate=10.0,
                      start_date="2026-04-01", end_date="2026-10-01"))
    b = p.basis
    assert loan.active_range(b) == (3, 9)
    assert not loan.is_active(2, b) and loan.is_active(3, b) and not loan.is_active(9, b)
    # 0개월엔 대출 전: 자본은 현금만, 월 지출 0
    assert p.capital_at(0) == 10_000_000 and p.monthly_cost_at(0) == 0
    # 대출 기간 중: 원금 포함, 이자 10만원
    assert p.capital_at(3) == 22_000_000 and p.monthly_cost_at(3) == 100_000
    # 종료 후: 원금 상환되어 자본에서 빠짐, 이자 없음
    assert p.capital_at(9) == 10_000_000 and p.monthly_cost_at(9) == 0
    # 12개월 후 순 자본 = 현금 - 이자 6개월
    assert abs(p.net_at(12) - (10_000_000 - 600_000)) < 1e-6
    # 종료일 생략 = 무기한
    loan.end_date = None
    assert loan.active_range(b) == (3, None) and loan.is_active(100, b)

    # 중도 상환: 2026-07 에 600만원 → 이후 잔액 600만원, 이자 5만원
    loan.end_date = "2026-10-01"
    loan.repayments = [{"date": "2026-07-01", "amount": 6_000_000}]
    assert loan.remaining_at(5, b) == 12_000_000 and loan.remaining_at(6, b) == 6_000_000
    assert p.monthly_cost_at(5) == 100_000 and p.monthly_cost_at(6) == 50_000
    assert p.capital_at(6) == 16_000_000
    # 순 자본: 이자 3개월 x 10만 + 3개월 x 5만 = 45만
    assert abs(p.net_at(12) - (10_000_000 - 450_000)) < 1e-6

    # 원금을 자본에 포함하지 않는 경우: 상환액과 만기 잔액이 지출로 잡힌다
    loan.include_principal = False
    assert p.capital_at(6) == 10_000_000
    assert p.monthly_cost_at(6) == 50_000 + 6_000_000
    assert p.monthly_cost_at(9) == 6_000_000          # 만기 일시 상환
    assert abs(p.net_at(12) - (10_000_000 - 450_000 - 12_000_000)) < 1e-6


def test_plan_dates_roundtrip(tmp_path):
    p = Plan(start_date="2026-03-01")
    p.add(Item("대출", Category.LOAN, 1_000, rate=1, start_date="2026-03-01", end_date=None,
               repayments=[{"date": "2026-06-01", "amount": 100}]))
    path = tmp_path / "d.json"
    p.save(path)
    q = Plan.load(path)
    assert q.start_date == "2026-03-01"
    assert q.items[0].end_date is None
    assert q.items[0].repayments == [{"date": "2026-06-01", "amount": 100.0}]
    assert q.to_dict() == p.to_dict()


def test_months_to_goal_simulated():
    p = Plan(months=12, target=2_000_000, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 1_000_000))
    p.add(Item("수입", Category.INCOME, 50_000))
    s = p.summary()
    assert s.net == 1_600_000
    assert s.months_to_goal() == 8


def test_rent_and_maint_dates():
    p = Plan(months=12, target=0, start_date="2026-01-01")
    p.add(Item("월세", Category.RENT, 500_000, start_date="2026-02-01", end_date="2026-05-01"))
    p.add(Item("관리비", Category.MAINT, 100_000))                       # 날짜 없음 = 계속
    assert p.monthly_cost_at(0) == 100_000
    assert p.monthly_cost_at(1) == 600_000 and p.monthly_cost_at(3) == 600_000
    assert p.monthly_cost_at(4) == 100_000
    assert p.summary().required == 500_000 * 3 + 100_000 * 12


def test_goal_month_prediction():
    from datetime import date
    assert add_months(date(2026, 10, 28), 3) == date(2027, 1, 28)   # 날짜(일)를 지킨다
    assert add_months(date(2026, 12, 31), 2) == date(2027, 2, 28)   # 없는 날은 말일로
    # 날짜는 그 날이 지난 첫 눈금으로 올려 붙인다 (미리 나가는 일이 없게)
    assert month_offset(date(2026, 10, 28), date(2026, 12, 1)) == 2    # 1개월 칸(11/28)보다 뒤
    assert month_offset(date(2026, 10, 28), date(2026, 11, 28)) == 1   # 눈금에 딱 맞는 날
    assert month_offset(date(2026, 10, 28), date(2026, 11, 29)) == 2   # 하루 늦으면 다음 눈금
    assert add_months(date(2026, 1, 1), 24) == date(2028, 1, 1)

    p = Plan(months=12, target=2_000_000, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 1_000_000))
    p.add(Item("수입", Category.INCOME, 50_000))
    assert p.summary().goal_month() == 20          # 1,000,000 + 50,000*20 = 2,000,000
    p.target = 500_000
    assert p.summary().goal_month() == 0           # 이미 달성
    p.items[1].amount = 0
    p.target = 2_000_000
    assert p.summary().goal_month() is None        # 불가능


def test_monthly_repay_rate():
    # 대출 1,200만원, 연 12% (월 1%), 매달 원금의 10% (120만원) 정기 상환. 기준일부터 시작, 무기한
    p = Plan(months=12, target=0, start_date="2026-01-01")
    loan = p.add(Item("대출", Category.LOAN, 12_000_000, rate=12.0, monthly_repay_rate=10.0))
    b = p.basis
    assert loan.monthly_repay_amount() == 1_200_000
    assert loan.months_to_payoff(b) == 10
    assert loan.remaining_at(0, b) == 12_000_000
    assert loan.remaining_at(1, b) == 10_800_000
    assert loan.remaining_at(10, b) == 0 and loan.remaining_at(11, b) == 0
    # 이자는 달 초 잔액 기준
    assert abs(p.monthly_cost_at(0) - 120_000) < 1e-6
    assert abs(p.monthly_cost_at(1) - 108_000) < 1e-6
    assert p.monthly_cost_at(10) == 0
    assert loan.regular_repay_at(9, b) == 1_200_000 and loan.regular_repay_at(10, b) == 0
    # 원금 포함: 상환은 자본에서 빠진다 → 12개월 후 순자본 = -총이자 (잔액 0)
    total_interest = sum(12_000_000 * (1 - 0.1 * k) * 0.01 for k in range(10))
    assert abs(p.net_at(12) - (-total_interest)) < 1e-6
    # 원금 미포함: 상환이 지출로 잡힌다
    loan.include_principal = False
    assert abs(p.monthly_cost_at(0) - (120_000 + 1_200_000)) < 1e-6
    assert abs(p.net_at(12) - (-total_interest - 12_000_000)) < 1e-6

    # 정기 상환 + 중도 상환 혼합: 3개월째 600만원 중도 상환 후 잔액
    loan.include_principal = True
    loan.repayments = [{"date": "2026-04-01", "amount": 6_000_000}]
    # 3개월 초 잔액 = 1200 - 120*3 = 840만, 중도 600만 → 240만
    assert loan.remaining_at(3, b) == 2_400_000
    assert loan.regular_repay_at(4, b) == 1_200_000 and loan.regular_repay_at(5, b) == 0
    # 저장/불러오기 왕복
    d = Item.from_dict(loan.to_dict())
    assert d.monthly_repay_rate == 10.0


def test_workspace_scenarios(tmp_path):
    ws = Workspace([sample_plan()])
    assert ws.names() == ["시나리오 1"] and ws.active == 0
    ws.add()                                   # 빈 시나리오, 기간·목표 이어받음
    assert ws.names() == ["시나리오 1", "시나리오 2"] and ws.active == 1
    assert ws.plan.items == [] and ws.plan.target == 30_000_000
    ws.active = 0
    ws.duplicate()                             # 복제본은 바로 뒤에, 활성
    assert ws.names() == ["시나리오 1", "시나리오 1 복사 1", "시나리오 2"] and ws.active == 1
    assert len(ws.plan.items) == len(sample_plan().items) and ws.plan.items is not ws.plans[0].items
    assert ws.rename(1, "  전세 이사 ") and ws.plans[1].name == "전세 이사"
    assert not ws.rename(1, "   ")
    assert ws.remove(0) and ws.active == 0 and ws.names() == ["전세 이사", "시나리오 2"]
    assert ws.remove(1) and ws.active == 0
    assert not ws.remove(0)                    # 마지막 하나는 못 지움

    ws.add("B")
    path = tmp_path / "ws.json"
    ws.save(path)
    back = Workspace.load(path)
    assert back.names() == ["전세 이사", "B"] and back.active == 1
    assert back.plans[0].to_dict() == ws.plans[0].to_dict()
    assert Plan.load(path).name == "B"         # 묶음 파일에서 Plan.load 는 활성 시나리오

    legacy = tmp_path / "old.json"
    sample_plan().save(legacy)                 # 구버전(계획 하나) 파일
    old = Workspace.load(legacy)
    assert old.names() == ["시나리오 1"] and len(old.plan.items) == len(sample_plan().items)


def test_fixed_cost_category():
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 10_000_000))
    f = p.add(Item("보험료", Category.FIXED, 100_000))
    assert f.uses_dates and f.date_mode == "range"
    assert p.monthly_cost_at(0) == 100_000 and p.monthly_cost_at(50) == 100_000

    f.start_date, f.end_date = "2026-03-01", "2026-06-01"       # 2,3,4,5 개월째만
    assert p.monthly_cost_at(1) == 0 and p.monthly_cost_at(2) == 100_000
    assert p.monthly_cost_at(5) == 0
    assert p.net_at(12) == 10_000_000 - 100_000 * 3


def test_once_cost_date():
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 10_000_000))
    e = p.add(Item("이사비", Category.EXPENSE, 2_000_000))
    assert e.date_mode == "once" and not e.uses_dates
    assert e.once_month(p.basis) == 0                            # 날짜 없으면 기준일
    assert p.net_at(0) == 8_000_000 and p.once_cost_at(0) == 2_000_000

    e.start_date = "2026-05-01"                                  # 4개월째로 미루면
    assert e.once_month(p.basis) == 4
    assert p.once_cost_at(3) == 0 and p.once_cost_at(4) == 2_000_000
    assert p.net_at(3) == 10_000_000 and p.net_at(4) == 8_000_000
    assert p.summary().once_cost == 2_000_000                    # 12개월 안
    p.months = 2
    assert p.summary().once_cost == 0 and p.summary().required == 0

    # 기준일 전에 이미 나간 돈은 보유 자금에 없으므로 세지 않는다 (또 깎으면 이중 계산)
    e.start_date = "2025-06-01"
    assert e.once_month(p.basis) == -7
    assert p.once_cost_at(0) == 0 and p.net_at(0) == 10_000_000
    assert p.summary().once_cost == 0


def test_category_alias_from_old_file(tmp_path):
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"months": 12, "target": 0, "start_date": "2026-01-01",
                                "items": [{"name": "공과금", "category": "기타 지출(일시)", "amount": 50_000}]},
                               ensure_ascii=False), encoding="utf-8")
    p = Plan.load(path)
    assert p.items[0].category is Category.EXPENSE and p.once_cost() == 50_000


def test_repay_methods():
    from datetime import date as _date
    b = _date(2026, 1, 1)
    common = dict(rate=12.0, start_date="2026-01-01", end_date="2027-01-01")   # 12개월, 월 1%

    bullet = Item("만기", Category.LOAN, 12_000_000, **common)
    assert bullet.repay_method == "bullet" and bullet.term_months(b) == 12
    assert bullet.remaining_at(6, b) == 12_000_000          # 기간 중엔 원금 그대로
    assert bullet.interest_at(0, b) == 120_000
    assert bullet.months_to_payoff(b) is None
    assert abs(bullet.total_interest(b) - 120_000 * 12) < 1e-6

    eq = Item("원금균등", Category.LOAN, 12_000_000, repay_method="equal_principal", **common)
    assert eq.regular_repay_at(0, b) == 1_000_000
    assert eq.remaining_at(6, b) == 6_000_000 and eq.interest_at(6, b) == 60_000
    assert eq.payment_at(0, b) == 1_120_000                 # 첫 달이 가장 크고
    assert eq.payment_at(11, b) == 1_010_000                # 마지막 달이 가장 작다
    assert eq.remaining_at(12, b) == 0 and eq.months_to_payoff(b) == 12
    assert abs(eq.total_interest(b) - 780_000) < 1e-6

    lv = Item("원리금균등", Category.LOAN, 12_000_000, repay_method="equal_payment", **common)
    pay = lv.level_payment(b)
    assert abs(pay - 1_066_190) < 1_000
    for m in range(12):
        assert abs(lv.payment_at(m, b) - pay) < 1e-6        # 매달 같은 금액
    assert abs(lv.remaining_at(12, b)) < 1e-6
    assert lv.total_interest(b) > eq.total_interest(b) and lv.total_interest(b) < bullet.total_interest(b)

    # 만기가 없으면 균등 상환은 계산되지 않는다 (이자만)
    noend = Item("만기없음", Category.LOAN, 12_000_000, rate=12.0, start_date="2026-01-01",
                 repay_method="equal_payment")
    assert noend.term_months(b) is None and noend.regular_repay_at(3, b) == 0
    assert noend.remaining_at(36, b) == 12_000_000

    # 저장/불러오기에서 방식이 유지되고, 예전 파일(상환율만 있는 것)은 rate 로 읽힌다
    assert Item.from_dict(lv.to_dict()).repay_method == "equal_payment"
    assert Item.from_dict({"name": "옛날", "category": "대출/이자", "amount": 100, "monthly_repay_rate": 10}).repay_method == "rate"
    assert Item.from_dict({"name": "옛날", "category": "대출/이자", "amount": 100}).repay_method == "bullet"


def test_equal_payment_in_plan():
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 20_000_000))
    loan = p.add(Item("대출", Category.LOAN, 12_000_000, rate=12.0, include_principal=False,
                      start_date="2026-01-01", end_date="2027-01-01", repay_method="equal_payment"))
    pay = loan.level_payment(p.basis)
    assert abs(p.monthly_cost_at(0) - pay) < 1e-6           # 원금 미포함 → 원리금 전체가 월 지출
    assert abs(p.monthly_cost_at(11) - pay) < 1e-6
    assert p.monthly_cost_at(12) == 0                       # 만기 뒤엔 끝
    assert abs(p.net_at(12) - (20_000_000 - pay * 12)) < 1e-6


def test_shortfall():
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 3_000_000))
    rent = p.add(Item("월세", Category.RENT, 500_000))
    s = p.shortfall()
    assert s["month"] == 7                                  # 3,000,000 - 500,000 x 7 < 0
    assert s["horizon"] == 36 and s["months"] == 30
    assert s["min_month"] == 36 and s["min_net"] == 3_000_000 - 500_000 * 36

    rent.amount = 50_000
    assert p.shortfall()["month"] is None                    # 36개월 내내 플러스
    assert p.shortfall(120)["month"] == 61                   # 더 멀리 보면 부족해진다


def test_income_period():
    from datetime import date as _date
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 1_000_000))
    pay = p.add(Item("급여", Category.INCOME, 3_000_000,
                     start_date="2026-03-01", end_date="2026-07-01"))
    assert pay.uses_dates and pay.date_mode == "range" and pay.flow == "income"

    b = _date(2026, 1, 1)
    assert pay.monthly_income_at(1, b) == 0          # 아직 시작 전
    assert pay.monthly_income_at(2, b) == 3_000_000  # 3월부터
    assert pay.monthly_income_at(6, b) == 0          # 7월부터 끝
    assert p.monthly_income_at(0) == 0 and p.monthly_income_at(3) == 3_000_000

    # 4개월(3~6월)만 들어온다
    assert p.net_at(2) == 1_000_000
    assert p.net_at(6) == 1_000_000 + 3_000_000 * 4
    assert p.net_at(12) == 1_000_000 + 3_000_000 * 4
    assert p.summary().period_income == 3_000_000 * 4

    # 종료일을 비우면 계속
    pay.end_date = None
    assert p.net_at(12) == 1_000_000 + 3_000_000 * 10


def test_once_income_date():
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 1_000_000))
    bonus = p.add(Item("성과급", Category.INCOME_ONCE, 5_000_000, start_date="2026-05-01"))
    assert bonus.date_mode == "once" and bonus.flow == "income"
    assert bonus.once_income() == 5_000_000 and bonus.once_cost() == 0
    assert bonus.monthly_income_at(4, p.basis) == 0          # 월 수입이 아니다

    assert p.once_income_at(3) == 0 and p.once_income_at(4) == 5_000_000
    assert p.net_at(3) == 1_000_000
    assert p.net_at(4) == 6_000_000 and p.net_at(12) == 6_000_000
    assert p.once_income() == 5_000_000

    s = p.summary()
    assert s.once_income == 5_000_000 and s.period_income == 5_000_000
    p.months = 3
    assert p.summary().once_income == 0                      # 기간 밖

    # 수입일을 비우면 기준일에 들어온다
    bonus.start_date = None
    assert p.once_income_at(0) == 5_000_000 and p.net_at(0) == 6_000_000


def test_income_date_in_sample():
    p = sample_plan()
    kinds = {i.category for i in p.items}
    assert Category.INCOME in kinds and Category.INCOME_ONCE in kinds
    assert p.summary().once_income == 3_000_000              # 6개월 뒤 성과급 (12개월 안)


def test_deposit_return():
    p = Plan(months=36, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 100_000_000))
    dep = p.add(Item("전세 보증금", Category.DEPOSIT, 80_000_000,
                     start_date="2026-04-01", end_date="2028-04-01"))
    assert dep.returnable and dep.once_month(p.basis) == 3 and dep.return_month(p.basis) == 27

    assert p.net_at(2) == 100_000_000                 # 아직 안 나감
    assert p.net_at(3) == 20_000_000                  # 보증금 나감
    assert p.net_at(26) == 20_000_000                 # 2년 동안 묶여 있다
    assert p.net_at(27) == 100_000_000                # 계약 끝 → 돌려받음

    # 반환일을 비우면 예전처럼 계속 묶여 있다
    dep.end_date = None
    assert dep.return_month(p.basis) is None and p.net_at(27) == 20_000_000

    # 보증금이 아닌 일시 지출은 반환일이 없다
    exp = Item("이사비", Category.EXPENSE, 1_000_000, end_date="2028-04-01")
    assert not exp.returnable and exp.return_month(p.basis) is None


def test_housing_types():
    p = Plan(months=36, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 300_000_000))

    # 전세: 보증금만, 만기에 반환
    j = p.add(Item("전셋집", Category.DEPOSIT, 100_000_000, housing_type="jeonse",
                   start_date="2026-04-01", end_date="2028-04-01"))
    assert j.housing_label == "전세" and j.housing_rent() == 0 and j.returnable
    assert p.monthly_cost_at(6) == 0
    assert p.net_at(3) == 200_000_000 and p.net_at(27) == 300_000_000

    # 반전세: 보증금은 주거 항목, 월세는 '월세' 분류로 따로 선다.
    # (주거 항목에도 월세 칸이 있으면 넣는 길이 둘이어서 어디가 맞는지 알 수 없다)
    j.housing_type = "banjeonse"
    rent = p.add(Item("전셋집 월세", Category.RENT, 600_000,
                      start_date="2026-04-01", end_date="2028-04-01"))
    assert p.monthly_cost_at(2) == 0           # 입주 전
    assert p.monthly_cost_at(3) == 600_000
    assert p.monthly_cost_at(26) == 600_000
    assert p.monthly_cost_at(27) == 0          # 만기 이후
    assert p.net_at(27) == 300_000_000 - 600_000 * 24

    # 매매: 돌려받지 않는다
    p.items.remove(rent)
    j.housing_type = "buy"
    assert j.is_purchase and not j.returnable
    assert j.return_month(p.basis) is None     # 만기가 있어도 무시
    assert p.net_at(27) == 200_000_000

    # 형태를 안 주면 월세 유무로 정해진다
    assert Item("a", Category.DEPOSIT, 1).housing_type == "jeonse"
    assert Item("b", Category.DEPOSIT, 1, monthly=500_000).housing_type == "wolse"
    # 주거가 아닌 분류는 형태·월세를 갖지 않는다
    other = Item("c", Category.EXPENSE, 1, housing_type="buy", monthly=1)
    assert other.housing_type == "" and other.monthly == 0

    # 저장/불러오기, 예전 파일의 '보증금' 분류
    assert Item.from_dict(j.to_dict()).housing_type == "buy"
    old = Item.from_dict({"name": "옛날", "category": "보증금", "amount": 1_000})
    assert old.category is Category.DEPOSIT and old.housing_type == "jeonse"


def test_saving():
    p = Plan(months=24, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 10_000_000))
    sv = p.add(Item("적금", Category.SAVING, 500_000,
                    start_date="2026-01-01", end_date="2027-01-01"))   # 12개월 납입

    assert sv.saving_months(0, p.basis) == 0 and sv.saving_months(5, p.basis) == 5
    assert sv.saving_months(12, p.basis) == 12
    assert sv.saving_months(24, p.basis) == 12                 # 만기 뒤엔 더 안 넣는다

    assert p.monthly_cost_at(0) == 500_000                     # 납입 기간 동안 매달 나가고
    assert p.monthly_cost_at(12) == 0
    assert p.capital_at(6) == 10_000_000 + 500_000 * 6         # 그만큼 자본으로 쌓인다
    assert p.net_at(6) == 10_000_000                           # 순 자본은 그대로 (돈이 옮겨간 것뿐)
    assert p.net_at(12) == 10_000_000 and p.net_at(24) == 10_000_000
    assert sv.saving_balance_at(12, p.basis) == 6_000_000

    # 이율을 넣으면 이자만큼 순 자본이 는다
    sv.rate = 3.0
    mr = 0.03 / 12
    # 0개월에 넣은 돈은 1개월 시점에 한 달치 이자가 붙는다
    assert abs(sv.saving_balance_at(1, p.basis) - 500_000 * (1 + mr)) < 1e-6
    assert abs(sv.saving_balance_at(2, p.basis) - (1_000_000 + 500_000 * mr * 3)) < 1e-6   # 2 + 1
    bal = sv.saving_balance_at(12, p.basis)
    assert abs(bal - (6_000_000 + 500_000 * mr * 78)) < 1e-6   # 12+11+...+1 = 78개월분
    assert sv.saving_balance_at(24, p.basis) == bal            # 만기 뒤엔 이자도 멈춘다
    assert abs(p.net_at(24) - (10_000_000 + 500_000 * mr * 78)) < 1e-6

    # 종료일이 없으면 계속 넣는다
    sv.end_date = None
    assert sv.saving_months(24, p.basis) == 24


def test_planned_flows():
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 50_000_000))
    p.add(Item("급여", Category.INCOME, 3_000_000))
    p.add(Item("월세", Category.RENT, 500_000))
    p.add(Item("이사비", Category.EXPENSE, 1_200_000, start_date="2026-03-01"))
    p.add(Item("성과급", Category.INCOME_ONCE, 2_000_000, start_date="2026-04-01"))
    # 주거 항목의 '월세' 칸은 이제 계산에 쓰지 않는다 (불러올 때 split_housing_rent()
    # 가 따로 선 월세 항목으로 갈라낸다). 그래서 갈라낸 뒤의 모습으로 세운다.
    house = Item("전셋집", Category.DEPOSIT, 20_000_000, housing_type="banjeonse",
                 monthly=300_000, start_date="2026-02-01", end_date="2026-08-01")
    for it in split_housing_rent([house]):
        p.add(it)
    assert [i.name for i in p.items[-2:]] == ["전셋집", "전셋집 월세"]
    assert house.monthly == 0.0

    assert p.planned_out_at(0) == 500_000                       # 월세만
    assert p.planned_in_at(0) == 3_000_000

    # 2월: 보증금이 나가고 주거에 딸렸던 월세도 시작
    assert p.planned_out_at(1) == 500_000 + 300_000 + 20_000_000
    # 3월: 이사비
    assert p.planned_out_at(2) == 500_000 + 300_000 + 1_200_000
    # 4월: 성과급
    assert p.planned_in_at(3) == 3_000_000 + 2_000_000
    # 8월: 보증금 반환, 주거 월세는 끝
    assert p.planned_in_at(7) == 3_000_000 + 20_000_000
    assert p.planned_out_at(7) == 500_000


def test_planned_out_includes_loan_principal():
    p = Plan(months=12, start_date="2026-01-01")
    loan = p.add(Item("대출", Category.LOAN, 12_000_000, rate=12.0, include_principal=True,
                      start_date="2026-01-01", end_date="2027-01-01", repay_method="equal_principal"))
    # 원금을 자본에 넣었으면 월 지출에는 이자만 잡히지만, 실제로 나가는 돈은 원금 상환까지다
    assert p.monthly_cost_at(0) == 120_000
    assert p.planned_out_at(0) == 120_000 + 1_000_000
    assert loan.regular_repay_at(0, p.basis) == 1_000_000


def test_past_once_costs_are_not_counted_again():
    """기준일 전에 치른 보증금·이사비는 보유 자금에서 이미 빠져 있다. 또 빼면 이중 계산이다."""
    p = Plan(months=12, start_date="2026-10-28")
    p.add(Item("현금", Category.CASH, 5_000_000))
    # 2023-12 에 들어간 반전세 보증금, 만기 없음
    old = p.add(Item("전셋집", Category.DEPOSIT, 25_000_000, housing_type="banjeonse",
                     start_date="2023-12-01"))
    rent = p.add(Item("전셋집 월세", Category.RENT, 300_000, start_date="2023-12-01"))
    assert old.once_month(p.basis) < 0
    assert p.once_cost_at(0) == 0 and p.net_at(0) == 5_000_000
    assert p.summary().once_cost == 0
    # 월세는 그대로 나간다 (이미 입주했으니 계속 활성)
    assert p.monthly_cost_at(0) == 300_000

    # 만기를 넣으면 그 달에 돌려받는 것만 들어온다
    old.end_date = rent.end_date = "2027-04-01"
    assert old.return_month(p.basis) == 6      # 기준일이 28일이라 4월 1일은 아직 5개월째
    assert p.once_cost_at(6) == 0                       # 낸 적 없는 돈처럼 취급
    assert p.once_income_at(5) == 0 and p.once_income_at(6) == 25_000_000
    assert p.net_at(6) - p.net_at(5) == 25_000_000 - 300_000
    assert p.summary().once_income == 25_000_000

    # 이미 돌려받은 보증금은 아무 영향이 없다
    old.start_date, old.end_date = "2023-12-01", "2025-12-01"
    rent.start_date, rent.end_date = "2023-12-01", "2025-12-01"
    assert p.once_cost_at(0) == 0 and p.once_income_at(12) == 0
    assert p.net_at(0) == 5_000_000


def test_pending_inflows():
    """기간이 끝난 뒤에 들어올 돈. 기간 안에 들어오는 건 이미 순 자본에 들어 있다."""
    p = Plan(months=6, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 1_000_000))
    late = p.add(Item("전셋집", Category.DEPOSIT, 20_000_000, housing_type="jeonse",
                      start_date="2025-01-01", end_date="2027-01-01"))     # 12개월 뒤 반환
    soon = p.add(Item("원룸", Category.DEPOSIT, 5_000_000, housing_type="wolse",
                      start_date="2025-06-01", end_date="2026-04-01"))     # 3개월 뒤 반환 (기간 안)
    loan = p.add(Item("전세자금대출", Category.LOAN, 90_000_000, rate=2.0,
                      start_date="2026-11-01"))                            # 10개월 뒤 실행

    assert late.return_month(p.basis) == 12 and soon.return_month(p.basis) == 3
    rows = p.pending_inflows()
    assert [(r["name"], r["kind"], r["month"]) for r in rows] == [
        ("전세자금대출", "loan", 10), ("전셋집", "deposit", 12)]        # 이른 순
    assert rows[1]["amount"] == 20_000_000
    assert p.pending_total("deposit") == 20_000_000
    assert p.pending_total("loan") == 90_000_000
    assert p.pending_total() == 110_000_000

    # 기간을 늘려 모두 기간 안에 들어오면 남는 게 없다
    p.months = 24
    assert p.pending_inflows() == [] and p.pending_total() == 0
    p.months = 6

    # 원금을 자본에 넣지 않는 대출은 '들어올 돈'이 아니다 (빌려서 바로 나가는 돈)
    loan.include_principal = False
    assert [r["kind"] for r in p.pending_inflows()] == ["deposit"]
    loan.include_principal = True

    # 중도 상환이 걸려 있으면 실행 시점의 잔액만큼만 센다
    loan.repayments = [{"date": "2026-11-01", "amount": 10_000_000}]
    assert [r["amount"] for r in p.pending_inflows() if r["kind"] == "loan"] == [80_000_000]
    loan.repayments = []

    # 반환일이 없거나 이미 지난 보증금은 세지 않는다
    late.end_date = None
    assert [r["kind"] for r in p.pending_inflows()] == ["loan"]
    late.end_date = "2025-06-01"
    assert [r["kind"] for r in p.pending_inflows()] == ["loan"]

    # 가까운 순으로
    late.end_date = "2028-01-01"
    soon.end_date = "2027-06-01"
    assert [r["month"] for r in p.pending_inflows()] == [10, 17, 24]


def test_growth_rate():
    """해마다 한 번씩 오르는 금액 (급여 인상, 물가·월세 인상)."""
    p = Plan(months=36, start_date="2026-01-01")
    pay = p.add(Item("급여", Category.INCOME, 2_000_000, growth=5.0))
    assert pay.uses_growth and pay.growth == 5.0

    # 1년마다 한 번, 그 사이에는 그대로
    assert pay.growth_factor(0, p.basis) == 1.0
    assert p.monthly_income_at(11) == 2_000_000
    assert p.monthly_income_at(12) == 2_100_000
    assert p.monthly_income_at(23) == 2_100_000
    assert p.monthly_income_at(24) == 2_205_000
    assert abs(p.monthly_income_at(36) - 2_000_000 * 1.05 ** 3) < 1e-6

    # 시작일이 뒤면 그 시점부터 1년을 센다
    pay.start_date = "2026-07-01"
    assert p.monthly_income_at(17) == 2_000_000          # 시작 11개월째
    assert p.monthly_income_at(18) == 2_100_000          # 시작 12개월째
    pay.start_date = None

    # 지출도 오른다 (물가·월세)
    rent = p.add(Item("월세", Category.RENT, 500_000, growth=4.0))
    assert p.monthly_cost_at(11) == 500_000 and p.monthly_cost_at(12) == 520_000
    fixed = p.add(Item("생활비", Category.FIXED, 1_000_000, growth=2.0))
    assert p.monthly_cost_at(12) == 520_000 + 1_020_000

    # 순 자본에도 그대로 반영된다 (1년차 12달 + 2년차 12달 ...)
    p.items = [pay]
    assert p.net_at(24) == (2_000_000 * 12) + (2_100_000 * 12)

    # 상승률을 쓰지 않는 분류는 값을 갖지 않는다
    for cat in (Category.CASH, Category.BANK, Category.LOAN, Category.DEPOSIT,
                Category.EXPENSE, Category.INCOME_ONCE, Category.SAVING):
        it = Item("x", cat, 1_000, growth=5.0)
        assert not it.uses_growth and it.growth == 0
        assert it.growth_factor(24, p.basis) == 1.0

    # 저장/불러오기
    assert Item.from_dict(rent.to_dict()).growth == 4.0
    assert Item.from_dict({"name": "옛날", "category": "월세", "amount": 1}).growth == 0.0
    assert fixed.growth == 2.0


def test_saving_support():
    """청년도약계좌처럼 남이 보태 주는 돈. 내 지갑에서는 안 나가고 잔액만 는다."""
    p = Plan(months=60, start_date="2026-01-01")
    sv = p.add(Item("청년도약계좌", Category.SAVING, 200_000, support=300_000,
                    start_date="2026-01-01", end_date="2031-01-01"))
    assert sv.uses_support and sv.saving_deposit() == 500_000

    # 나가는 돈은 내 납입액뿐
    assert p.monthly_cost_at(0) == 200_000
    # 쌓이는 돈은 지원금까지
    assert sv.saving_balance_at(12, p.basis) == 500_000 * 12
    assert sv.support_total_at(12, p.basis) == 300_000 * 12
    assert sv.support_total_at(0, p.basis) == 0

    # 지원금만큼 순 자본이 는다 (12달 × 30만)
    assert p.net_at(12) == 300_000 * 12
    assert p.net_at(60) == 300_000 * 60
    assert p.net_at(72) == 300_000 * 60                  # 만기 뒤엔 멈춘다

    # 이자는 지원금까지 합친 금액에 붙는다
    sv.rate = 3.0
    mr = 0.03 / 12
    assert abs(sv.saving_balance_at(12, p.basis) - (500_000 * 12 + 500_000 * mr * 78)) < 1e-6

    # 지원금이 없으면 예전과 같다
    sv.support = 0
    assert sv.saving_deposit() == 200_000 and sv.support_total_at(12, p.basis) == 0
    assert p.net_at(12) == 0 + 200_000 * mr * 78

    # 적금이 아닌 분류는 지원금을 갖지 않는다
    for cat in (Category.CASH, Category.BANK, Category.LOAN, Category.INCOME,
                Category.RENT, Category.DEPOSIT, Category.EXPENSE):
        it = Item("x", cat, 1_000, support=50_000)
        assert not it.uses_support and it.support == 0
        assert it.saving_deposit() == 0

    # 저장 / 불러오기
    sv.support = 300_000
    assert Item.from_dict(sv.to_dict()).support == 300_000
    assert Item.from_dict({"name": "옛날", "category": "적금/저축(월)", "amount": 1}).support == 0.0


def test_locked_saving():
    """적금은 자본이지만 만기 전까지는 손댈 수 없다. 묶어 두면 만기에 한꺼번에 들어온다."""
    p = Plan(months=12, target=50_000_000, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 10_000_000))
    sv = p.add(Item("청년도약계좌", Category.SAVING, 200_000, support=300_000, locked=True,
                    start_date="2026-01-01", end_date="2031-01-01"))

    assert sv.maturity_month(p.basis) == 60 and sv.is_locked(p.basis)

    # 만기 전에는 보유 자금에 안 들어간다 (나가는 돈만 반영)
    assert p.capital_at(12) == 10_000_000
    assert p.capital_at(59) == 10_000_000
    assert p.net_at(12) == 10_000_000 - 200_000 * 12

    # 만기에 한꺼번에 들어온다 — 보유 자금이 아니라 '일시 수입' 으로 들어와 요약에 드러난다
    assert p.capital_at(60) == 10_000_000
    assert p.once_income_at(59) == 0
    assert p.once_income_at(60) == 500_000 * 60
    assert p.once_income_at(72) == 500_000 * 60           # 만기 뒤엔 그대로
    assert p.net_at(60) == 10_000_000 + 300_000 * 60      # 지원금만큼 는다
    p.months = 60
    assert p.summary().once_income == 500_000 * 60
    assert p.planned_in_at(60) == 500_000 * 60
    p.months = 12

    # 묶임을 풀면 예전처럼 쌓이는 대로 자본
    sv.locked = False
    assert p.capital_at(12) == 10_000_000 + 500_000 * 12
    assert p.net_at(12) == 10_000_000 + 300_000 * 12
    sv.locked = True

    # 만기가 없으면 묶임이 성립하지 않는다 (영원히 못 쓰는 돈은 없다)
    sv.end_date = None
    assert sv.maturity_month(p.basis) is None and not sv.is_locked(p.basis)
    assert p.capital_at(12) == 10_000_000 + 500_000 * 12
    sv.end_date = "2031-01-01"

    # 목표 바의 '앞으로 들어올 돈' 에 만기 수령액이 잡힌다
    rows = p.pending_inflows()
    assert [(r["kind"], r["month"]) for r in rows] == [("saving", 60)]
    assert rows[0]["amount"] == 500_000 * 60
    assert p.pending_total("saving") == 500_000 * 60

    # 기간이 만기를 넘으면 이미 순 자본에 있으므로 따로 세지 않는다
    p.months = 60
    assert p.pending_inflows() == []
    p.months = 12

    # 묶임을 풀면 들어올 돈이 아니라 이미 가진 돈이다
    sv.locked = False
    assert p.pending_inflows() == []

    # 적금이 아닌 분류는 묶을 수 없다
    for cat in (Category.CASH, Category.BANK, Category.LOAN, Category.DEPOSIT, Category.INCOME):
        it = Item("x", cat, 1_000, locked=True)
        assert it.locked is False and not it.is_locked(p.basis)

    # 저장 / 불러오기
    sv.locked = True
    assert Item.from_dict(sv.to_dict()).locked is True
    assert Item.from_dict({"name": "옛날", "category": "적금/저축(월)", "amount": 1}).locked is False


def test_summary_monthly_reflects_period():
    """기간 중에 시작하는 이자·월세는 0개월 시점에는 안 보인다. 요약은 기간 전체를 반영해야 한다."""
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("급여", Category.INCOME, 2_000_000))
    p.add(Item("생활비", Category.FIXED, 1_000_000))
    # 6개월 뒤에 시작하는 대출 — 월 이자 100,000
    p.add(Item("대출", Category.LOAN, 12_000_000, rate=10.0, start_date="2026-07-01"))

    s = p.summary()
    assert s.monthly_cost == 1_000_000                  # 지금은 이자가 없다
    assert s.last_cost == 1_100_000                     # 마지막 달에는 이자가 붙는다
    assert s.avg_cost == (1_000_000 * 12 + 100_000 * 6) / 12
    assert s.avg_income == 2_000_000 and s.last_income == 2_000_000
    assert s.monthly_net == 1_000_000                   # 0개월 기준
    assert s.avg_net == s.avg_income - s.avg_cost
    assert s.last_net == 900_000
    assert s.monthly_varies

    # 필요 자금과 평균이 서로 맞는다
    assert abs(s.required - s.avg_cost * 12) < 1e-6

    # 기간을 대출 시작 전으로 줄이면 평균도 0개월과 같아진다
    p.months = 6
    s = p.summary()
    assert s.avg_cost == 1_000_000 and s.last_cost == 1_000_000
    assert not s.monthly_varies

    # 기간이 0이면 이번 달 하나만 본다
    p.months = 0
    s = p.summary()
    assert s.avg_cost == s.monthly_cost == 1_000_000
    assert s.required == 0 and s.period_income == 0
    assert not s.monthly_varies

    # 연 상승률도 평균에 반영된다
    p.months = 24
    p.items[1].growth = 10.0                            # 생활비가 1년마다 10% 오른다
    s = p.summary()
    assert s.last_cost > s.monthly_cost and s.avg_cost > 1_000_000
    assert s.monthly_varies


def test_net_series_matches_net_at():
    """net_series 는 net_at 을 한 번에 구하는 빠른 길이다. 값이 달라지면 안 된다."""
    p = Plan(months=24, target=50_000_000, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 30_000_000))
    p.add(Item("급여", Category.INCOME, 2_000_000, growth=5.0, start_date="2026-03-01"))
    p.add(Item("생활비", Category.FIXED, 900_000))
    p.add(Item("전셋집", Category.DEPOSIT, 20_000_000, housing_type="banjeonse",
               start_date="2026-05-01", end_date="2028-05-01"))
    p.add(Item("전셋집 월세", Category.RENT, 400_000,
               start_date="2026-05-01", end_date="2028-05-01"))
    p.add(Item("대출", Category.LOAN, 50_000_000, rate=3.5, start_date="2026-05-01",
               end_date="2031-05-01", repay_method="equal_principal"))
    p.add(Item("청약", Category.SAVING, 200_000, rate=3.0, support=300_000, locked=True,
               start_date="2026-01-01", end_date="2029-01-01"))
    p.add(Item("성과급", Category.INCOME_ONCE, 3_000_000, start_date="2026-09-01"))

    series = p.net_series(60)
    assert len(series) == 61
    for m in range(61):
        assert abs(series[m] - p.net_at(m)) < 1e-6, f"{m}개월에서 어긋남"

    assert p.net_series(0) == [p.net_at(0)]
    assert p.net_series(-5) == [p.net_at(0)]        # 음수는 0개월로 본다


def test_first_month_reaching():
    """목표에 닿는 달을 한 번에 찾는다. 한 달씩 net_at 을 부르던 것과 값이 같아야 한다."""
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 1_000_000))
    p.add(Item("급여", Category.INCOME, 500_000))
    p.add(Item("월세", Category.RENT, 300_000))      # 월 +200,000

    # 1,000,000 에서 월 200,000 씩 → 3,000,000 은 10개월째
    assert p.first_month_reaching(3_000_000) == 10
    assert p.net_at(10) >= 3_000_000 and p.net_at(9) < 3_000_000
    assert p.first_month_reaching(1_000_000) == 0          # 이미 넘었으면 0개월
    assert p.first_month_reaching(0) == 0

    # after 를 주면 그 이후에서 찾는다
    assert p.first_month_reaching(3_000_000, after=20) == 20
    assert p.first_month_reaching(1_000_000, after=5) == 5

    # 못 닿으면 None
    assert p.first_month_reaching(10_000_000, limit=12) is None
    p.items[1].amount = 300_000                            # 수입 = 지출, 더 안 는다
    assert p.first_month_reaching(2_000_000) is None

    # 한 달씩 훑은 결과와 끝까지 같은지
    p.items[1].amount = 500_000
    for goal in (500_000, 1_200_000, 2_600_000, 5_000_000):
        want = next((m for m in range(601) if p.net_at(m) >= goal), None)
        assert p.first_month_reaching(goal) == want, goal


def test_goal_month_uses_fast_search():
    """Summary 의 달성 예측도 같은 값을 돌려줘야 한다."""
    p = Plan(months=6, target=3_000_000, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 1_000_000))
    p.add(Item("급여", Category.INCOME, 200_000))

    s = p.summary()
    assert s.goal_month() == 10
    assert s.months_to_goal() == 4                          # 기간 6개월 + 4
    assert s.net == p.net_at(6)

    # 목표가 없거나 이미 넘었으면
    p.target = 0
    assert p.summary().goal_month() == 0
    p.target = 1_000_000
    assert p.summary().months_to_goal() == 0

    # 영영 못 닿는 경우
    p.target = 99_000_000_000
    assert p.summary().goal_month() is None
    assert p.summary().months_to_goal() is None


# ───────────────────────── 저장 안전장치

def test_save_is_atomic_and_keeps_a_backup(tmp_path):
    """저장은 옆에 다 써 놓고 바꿔친다. 직전 파일은 .bak 으로 남는다."""
    from capital_calc.model import Category, Item, Plan, Workspace

    p = tmp_path / "data.json"
    ws = Workspace(plans=[Plan(months=12)])
    ws.plan.add(Item("현금", Category.CASH, 1_000_000))

    assert ws.save(p) is None                      # 처음 저장이면 백업할 것이 없다
    assert p.exists() and not (tmp_path / "data.json.tmp").exists()
    first = p.read_text(encoding="utf-8")

    ws.plan.items[0].amount = 2_000_000
    bak = ws.save(p)
    assert bak == tmp_path / "data.json.bak"
    assert bak.read_text(encoding="utf-8") == first         # 백업은 바뀌기 전 내용
    assert "2000000" in p.read_text(encoding="utf-8").replace(".0", "")
    assert not (tmp_path / "data.json.tmp").exists()        # 임시 파일을 남기지 않는다

    again = Workspace.load(p)
    assert again.plan.items[0].amount == 2_000_000


def test_a_failed_save_leaves_the_old_file_alone(tmp_path, monkeypatch):
    """쓰다가 터져도 원본은 그대로여야 한다 (잘린 파일이 남지 않는다)."""
    import json as json_mod

    from capital_calc.model import Category, Item, Plan, Workspace

    p = tmp_path / "data.json"
    ws = Workspace(plans=[Plan(months=12)])
    ws.plan.add(Item("현금", Category.CASH, 1_000_000))
    ws.save(p)
    before = p.read_text(encoding="utf-8")

    def boom(*_a, **_k):
        raise OSError("디스크가 꽉 찼습니다")

    monkeypatch.setattr(json_mod, "dumps", boom)
    ws.plan.items[0].amount = 9_999_999
    try:
        ws.save(p)
    except OSError:
        pass
    assert p.read_text(encoding="utf-8") == before           # 원본 그대로


# ───────────────────────────────── 1차 / 2차 분류
def test_every_category_sits_in_exactly_one_group():
    """트리에 빠진 분류도, 두 번 들어간 분류도 없어야 한다."""
    from capital_calc.model import CATEGORY_LIST, CATEGORY_ORDER, CATEGORY_TREE

    flat = [c for cs in CATEGORY_TREE.values() for c in cs]
    assert len(flat) == len(set(flat)) == len(CATEGORY_LIST)
    assert set(flat) == set(CATEGORY_LIST)
    assert CATEGORY_ORDER == flat                 # 화면 순서는 트리 순서


def test_housing_group_holds_only_housing():
    """주거 1차에는 주거에 관련된 것만 있다 (이것 때문에 나눈 것이다)."""
    from capital_calc.model import GROUP_HOUSING, CATEGORY_TREE

    assert CATEGORY_TREE[GROUP_HOUSING] == [Category.DEPOSIT, Category.RENT, Category.MAINT]


def test_group_is_filled_from_the_tree_only():
    """분류표의 group 은 트리가 채운다 — 손으로 적힌 값이 남아 있으면 안 된다."""
    from capital_calc.model import CATEGORY_INFO, GROUP_OF, group_of

    for cat, info in CATEGORY_INFO.items():
        assert info["group"] == GROUP_OF[cat] == group_of(cat)


def test_calculation_groups_come_from_the_shape_column():
    """계산이 보는 묶음이 분류표(shape)에서 끌어낸 그대로인지.

    예전에는 이 튜플을 손으로 적었다. 분류를 더하면서 튜플을 잊으면
    계산에서 조용히 빠지기 때문에 값을 못 박아 둔다.
    """
    from capital_calc.model import (INTEREST_CATEGORIES, MONTHLY_COST_CATEGORIES,
                                    MONTHLY_INCOME_CATEGORIES, ONCE_COST_CATEGORIES,
                                    ONCE_INCOME_CATEGORIES)

    assert MONTHLY_COST_CATEGORIES == (Category.RENT, Category.MAINT, Category.FIXED)
    assert ONCE_COST_CATEGORIES == (Category.DEPOSIT, Category.EXPENSE)
    assert MONTHLY_INCOME_CATEGORIES == (Category.INCOME,)
    assert ONCE_INCOME_CATEGORIES == (Category.INCOME_ONCE,)
    assert INTEREST_CATEGORIES == (Category.BANK, Category.SAVING)


def test_side_of_tells_capital_from_income_and_cost():
    from capital_calc.model import SIDE_CAPITAL, SIDE_COST, SIDE_INCOME, side_of

    assert side_of(Category.CASH) == side_of(Category.LOAN) == SIDE_CAPITAL
    assert side_of(Category.SAVING) == SIDE_CAPITAL          # 나가지만 자본으로 쌓인다
    assert side_of(Category.INCOME_ONCE) == SIDE_INCOME
    assert side_of(Category.DEPOSIT) == side_of(Category.MAINT) == SIDE_COST


def test_old_files_still_open_after_the_deposit_rename():
    """옛 이름으로 저장된 파일이 그대로 열려야 한다.

    **저장 파일에는 분류 '이름' 이 들어간다** (`Item.to_dict` 가
    `category.value` 를 적는다). 그래서 이름을 고칠 때마다 옛 이름을
    `CATEGORY_ALIASES` 에 더해야 한다 — 안 그러면 `Category(옛 이름)` 이
    ValueError 를 내며 그 파일이 **아예 안 열린다.**
    """
    assert Category.DEPOSIT.value == "보증금"
    it = Item.from_dict({"name": "전셋집", "category": "주거", "amount": 100_000_000})
    assert it.category == Category.DEPOSIT
    old = Item.from_dict({"name": "옛 보증금", "category": "보증금/매매가", "amount": 1})
    assert old.category == Category.DEPOSIT

    # 현금도 이름이 짧아졌다
    assert Category.CASH.value == "현금"
    cash = Item.from_dict({"name": "옛 현금", "category": "현금/자산", "amount": 1})
    assert cash.category == Category.CASH


def test_numbers_do_not_move_when_categories_are_regrouped():
    """1차를 다시 묶어도 분류 번호(cat_index)는 그대로다.

    번호는 QML 이 분류를 가리키는 주소다. 저장 파일에는 이름이 들어가므로
    번호가 밀려도 데이터는 안 깨지지만, 번호를 쓰는 자리가 백여 군데라
    일부러 enum 순서로 못 박아 둔다.
    """
    from capital_calc.model import CATEGORY_LIST

    assert CATEGORY_LIST == list(Category)
    assert CATEGORY_LIST.index(Category.CASH) == 0
    assert CATEGORY_LIST.index(Category.EXPENSE) == len(CATEGORY_LIST) - 1


def test_old_housing_rent_becomes_its_own_item_when_loaded():
    """예전 파일의 '주거에 딸린 월세' 는 불러올 때 월세 항목으로 갈라진다.

    숫자가 그대로여야 한다 — 주거의 월세가 나가던 구간과 월세 항목의 적용
    구간이 같은 식이기 때문이다.
    """
    old = {"months": 36, "start_date": "2026-01-01", "items": [
        {"name": "현금", "category": "현금/자산", "amount": 300_000_000},
        {"name": "전셋집", "category": "주거", "amount": 100_000_000,
         "housing_type": "banjeonse", "monthly": 600_000,
         "start_date": "2026-04-01", "end_date": "2028-04-01"},
    ]}
    p = Plan.from_dict(old)
    assert [i.name for i in p.items] == ["현금", "전셋집", "전셋집 월세"]
    dep, rent = p.items[1], p.items[2]
    assert dep.category == Category.DEPOSIT and dep.monthly == 0
    assert rent.category == Category.RENT and rent.amount == 600_000
    assert (rent.start_date, rent.end_date) == ("2026-04-01", "2028-04-01")

    # 손으로 두 항목을 넣은 것과 숫자가 같다
    same = Plan(months=36, start_date="2026-01-01")
    same.add(Item("현금", Category.CASH, 300_000_000))
    same.add(Item("전셋집", Category.DEPOSIT, 100_000_000, housing_type="banjeonse",
                  start_date="2026-04-01", end_date="2028-04-01"))
    same.add(Item("전셋집 월세", Category.RENT, 600_000,
                  start_date="2026-04-01", end_date="2028-04-01"))
    assert p.net_series(40) == same.net_series(40)

    # 다시 저장했다 불러도 또 갈라지지 않는다
    assert len(Plan.from_dict(p.to_dict()).items) == 3

    # 매매는 예전에도 월세가 안 나갔으므로 갈라지지 않는다 (죽은 값만 지운다)
    buy = Plan.from_dict({"months": 12, "start_date": "2026-01-01", "items": [
        {"name": "집", "category": "주거", "amount": 1, "housing_type": "buy",
         "monthly": 9}]})
    assert len(buy.items) == 1 and buy.items[0].monthly == 0

    # 꺼 둔 주거의 월세도 꺼진 채로 갈라진다
    off = Plan.from_dict({"months": 12, "start_date": "2026-01-01", "items": [
        {"name": "원룸", "category": "주거", "amount": 5_000_000, "housing_type": "wolse",
         "monthly": 400_000, "active": False}]})
    assert len(off.items) == 2 and off.items[1].active is False
    assert off.monthly_cost_at(0) == 0


def test_pay_day_is_kept_only_where_it_means_something():
    """'매달 며칠' 은 매달 오가는 돈에서만 쓴다. 숫자는 바꾸지 않는다."""
    pay = Item("급여", Category.INCOME, 2_000_000, pay_day=25)
    assert pay.pay_day == 25
    rent = Item("월세", Category.RENT, 600_000, pay_day=1)
    assert rent.pay_day == 1
    saving = Item("청약", Category.SAVING, 200_000, pay_day=5)
    assert saving.pay_day == 5

    # 한 번만 오가는 돈·자본에는 뜻이 없다
    assert Item("성과급", Category.INCOME_ONCE, 1, pay_day=25).pay_day == 0
    assert Item("현금", Category.CASH, 1, pay_day=25).pay_day == 0
    # 말도 안 되는 값은 다듬는다
    assert Item("급여", Category.INCOME, 1, pay_day=99).pay_day == 31
    assert Item("급여", Category.INCOME, 1, pay_day=-3).pay_day == 0

    # 계산은 달 단위라 그대로다
    p = Plan(months=12, start_date="2026-01-01")
    p.add(Item("급여", Category.INCOME, 2_000_000, pay_day=25))
    q = Plan(months=12, start_date="2026-01-01")
    q.add(Item("급여", Category.INCOME, 2_000_000))
    assert p.net_series(12) == q.net_series(12)

    # 저장했다 불러도 남는다
    assert Item.from_dict(pay.to_dict()).pay_day == 25
    assert Item.from_dict({"name": "옛날", "category": "월 수입", "amount": 1}).pay_day == 0


def test_lump_repayment_shows_as_a_once_cost_not_a_monthly_one():
    """만기에 한 번 갚는 원금이 '월 지출 평균' 에 녹지 않는지.

    순 자본과 필요 자금 총액은 그대로여야 한다 — 보여 주는 자리만 바뀐다.
    """
    p = Plan(months=36, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 200_000_000))
    p.add(Item("월세", Category.RENT, 500_000))
    loan = p.add(Item("전세자금대출", Category.LOAN, 90_000_000, rate=2.0,
                      include_principal=False, repay_method="bullet",
                      start_date="2026-04-01", end_date="2028-04-01"))

    s = p.summary()
    # 만기(27개월)에 갚는 9천만원은 일시 지출로 선다
    assert s.once_cost == 90_000_000
    # 월 지출 평균에는 월세와 이자만 (9천만 ÷ 36 = 250만원이 섞이면 안 된다)
    assert s.avg_cost < 1_000_000
    assert abs(s.required - (s.once_cost + s.avg_cost * 36)) < 1.0

    # 아무것도 잃거나 두 번 세지 않았다 — 갈라 놓기 전의 합과 같아야 한다
    raw = p.once_cost_at(36) + sum(p.monthly_cost_at(m) for m in range(36))
    assert abs(s.required - raw) < 1.0
    # 원금을 자본에 넣으면 상환은 자본이 줄어드는 것으로 반영되므로 여기 안 선다
    loan.include_principal = True
    assert p.summary().once_cost == 0


def test_a_deposit_can_be_counted_as_an_asset():
    """보증금을 '맡겨 둔 자산' 으로 보면 순 자본이 그만큼 남아 있어야 한다.

    묶여 있는 동안에는 보유 자금에 들어가고 일시 지출로도 빠지므로 순 자본이
    그대로다 (현금 → 보증금 으로 모양만 바뀐다). 돌려받는 달에도 튀지 않는다.
    """
    def build(as_asset):
        p = Plan(months=36, start_date="2026-01-01")
        p.add(Item("현금", Category.CASH, 200_000_000))
        p.add(Item("전세 보증금", Category.DEPOSIT, 150_000_000, housing_type="jeonse",
                   start_date="2026-04-01", end_date="2028-04-01", as_asset=as_asset))
        return p

    off, on = build(False), build(True)

    # 맡기기 전 (2026-04 = 3개월째에 나간다) 은 둘 다 같다
    assert off.net_at(2) == on.net_at(2) == 200_000_000
    # 맡긴 뒤: 끄면 보증금만큼 깎이고, 켜면 그대로다
    assert off.net_at(4) == 50_000_000
    assert on.net_at(4) == 200_000_000
    # 보유 자금에는 현금 + 보증금이 함께 서고, 같은 금액이 일시 지출로 빠진다
    assert on.capital_at(4) == 350_000_000
    # 돌려받는 달(27개월) 과 그다음 달에도 켠 쪽은 튀지 않는다
    assert on.net_at(27) == on.net_at(28) == 200_000_000
    assert off.net_at(27) == 200_000_000            # 끈 쪽은 이때 되돌아온다
    assert off.net_at(26) == 50_000_000


def test_as_asset_is_only_for_deposits_and_defaults_to_off():
    """예전 파일이 불러오기만으로 숫자가 달라지면 안 된다."""
    assert Item("현금", Category.CASH, 1000).as_asset is False
    # 보증금이 아닌 분류에 켜 두어도 털어 낸다
    assert Item("적금", Category.SAVING, 1000, as_asset=True).as_asset is False
    # 저장 → 불러오기 왕복
    it = Item("보증금", Category.DEPOSIT, 1000, housing_type="jeonse", as_asset=True)
    assert Item.from_dict(it.to_dict()).as_asset is True
    assert Item.from_dict({"name": "옛 보증금", "category": Category.DEPOSIT.value,
                           "amount": 1000}).as_asset is False


def test_a_deposit_paid_before_the_basis_counts_from_the_start():
    """이미 맡겨 둔 보증금도 자산으로 보면 처음부터 순 자본에 있다.

    기준일 전에 나간 돈은 일시 지출로 세지 않으므로(count_upto=0), 켜 두면
    반환일에 공짜로 생기는 것처럼 보이던 돈이 처음부터 제자리에 선다.
    """
    p = Plan(months=36, start_date="2026-06-01")
    p.add(Item("현금", Category.CASH, 10_000_000))
    p.add(Item("살고 있는 전세", Category.DEPOSIT, 90_000_000, housing_type="jeonse",
               start_date="2025-03-01", end_date="2027-03-01", as_asset=True))
    assert p.net_at(0) == 100_000_000
    assert p.net_at(8) == 100_000_000      # 2027-03 반환 (9개월째) 바로 전
    assert p.net_at(9) == 100_000_000      # 반환된 달에도 그대로


def test_tied_capital_tells_cash_apart_from_a_deposit():
    """보유 자금 가운데 보증금에 묶인 돈이 얼마인지 셀 수 있어야 한다.

    자산으로 켜면 보유 자금이 커지는데, 그게 다 현금인 줄 알면 계획을 잘못
    세운다. 끈 보증금은 애초에 보유 자금에 없으므로 0 이다.
    """
    p = Plan(months=36, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 200_000_000))
    dep = p.add(Item("전세 보증금", Category.DEPOSIT, 150_000_000, housing_type="jeonse",
                     start_date="2026-04-01", end_date="2028-04-01", as_asset=True))

    assert p.tied_capital_at(0) == 0                # 아직 안 맡겼다
    assert p.tied_capital_at(3) == 150_000_000      # 맡긴 뒤
    assert p.capital_at(3) - p.tied_capital_at(3) == 200_000_000   # 쓸 수 있는 돈
    assert p.tied_capital_at(27) == 0               # 돌려받으면 다시 현금이다

    dep.as_asset = False
    assert p.tied_capital_at(3) == 0                # 끄면 보유 자금에 아예 없다


def test_a_deposit_you_cannot_afford_still_raises_the_warning():
    """자산으로 켠 보증금이 현금 부족 경고를 가리면 안 된다.

    1억을 가지고 1.5억짜리 전세에 들어가면 순 자본은 1억 그대로지만(현금이
    보증금으로 바뀐 것으로 보므로) **낼 돈이 없다**. 경고는 순 자본이 아니라
    '쓸 수 있는 돈' 을 봐야 한다.
    """
    p = Plan(months=36, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 100_000_000))
    p.add(Item("전세 보증금", Category.DEPOSIT, 150_000_000, housing_type="jeonse",
               start_date="2026-03-01", as_asset=True))

    assert p.net_at(2) == 100_000_000          # 순 자본은 멀쩡해 보인다
    assert p.spendable_at(2) == -50_000_000    # 그러나 5천만원이 모자란다
    sf = p.shortfall()
    assert sf["month"] == 2
    assert sf["min_net"] == -50_000_000

    # 월 1천만씩 모으면서 입주를 미루면 어느 달부터 낼 수 있는지가 드러난다
    def with_salary(move_in):
        q = Plan(months=36, start_date="2026-01-01")
        q.add(Item("현금", Category.CASH, 100_000_000))
        q.add(Item("전세 보증금", Category.DEPOSIT, 150_000_000, housing_type="jeonse",
                   start_date=move_in, as_asset=True))
        q.add(Item("급여", Category.INCOME, 10_000_000, pay_day=25))
        return q

    assert with_salary("2026-03-01").shortfall()["month"] == 2   # 2천만 더 — 아직 모자란다
    assert with_salary("2026-06-01").shortfall()["month"] is None  # 5천만 모으면 딱 된다


def test_without_the_asset_flag_the_warning_is_what_it_always_was():
    """보증금을 자산으로 보지 않는 계획에서는 쓸 수 있는 돈 = 순 자본이다."""
    p = Plan(months=36, start_date="2026-01-01")
    p.add(Item("현금", Category.CASH, 100_000_000))
    p.add(Item("전세 보증금", Category.DEPOSIT, 150_000_000, housing_type="jeonse",
               start_date="2026-03-01"))
    assert [p.spendable_at(m) for m in (0, 2, 5)] == [p.net_at(m) for m in (0, 2, 5)]
    assert p.shortfall()["month"] == 2


def test_open_ended_saving_never_stops():
    """만기를 안 넣은 적금은 계획 끝까지 월 지출로 깔린다 (그래서 경고한다)."""
    plan = Plan(months=12, start_date="2026-11-25")
    closed = plan.add(Item("만기 있는 적금", Category.SAVING, 500_000,
                           start_date="2026-12-01", end_date="2027-06-01"))
    opened = plan.add(Item("만기 없는 적금", Category.SAVING, 500_000,
                           start_date="2026-12-01"))
    basis = plan.basis

    assert not closed.open_ended_saving()
    assert opened.open_ended_saving()

    # 만기가 있으면 그 달부터 납입이 멈춘다 (종료일은 '이 날부터 끝')
    assert closed.monthly_cost_at(6, basis) == 500_000     # 2027-05
    assert closed.monthly_cost_at(7, basis) == 0           # 2027-06
    assert closed.saving_balance_at(24, basis) == closed.saving_balance_at(7, basis)

    # 만기가 없으면 멈추지 않는다
    assert opened.monthly_cost_at(7, basis) == 500_000
    assert opened.monthly_cost_at(24, basis) == 500_000

    # 적금이 아니면 이 경고와 무관하다
    assert not plan.add(Item("월세", Category.FIXED, 500_000,
                             start_date="2026-12-01")).open_ended_saving()
