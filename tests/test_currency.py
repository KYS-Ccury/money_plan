"""항목마다 통화 + 시나리오마다 환율.

계산은 기준 통화(Workspace.currency) 하나로 한다. 다른 통화 항목은 그 시나리오의
환율(Plan.rates)로 바꿔서 세고, 환율이 없으면 계산에서 뺀다. 항목 줄의 숫자는
그 항목의 통화로 적는다.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from capital_calc import i18n  # noqa: E402
from capital_calc.import_plan import parse_text  # noqa: E402
from capital_calc.model import Category, Item, Plan, Workspace, sample_plan, won  # noqa: E402


def _plan_with_dollar_salary(rate=None) -> Plan:
    p = Plan(months=12)
    p.add(Item("월급", Category.INCOME, 2_000_000))
    p.add(Item("해외 급여", Category.INCOME, 1_000, currency="usd"))
    if rate:
        p.rates["USD"] = rate
    return p


# ───────────────────────── 계산

def test_foreign_item_is_converted_with_the_scenario_rate():
    p = _plan_with_dollar_salary(1380)
    assert p.items[1].currency == "USD"                 # 소문자로 적어도 코드로
    assert p.monthly_income_at(0) == 2_000_000 + 1_380_000
    assert p.items[1].amount == 1_000                   # 원본은 그대로


def test_item_without_rate_is_left_out_and_reported():
    p = _plan_with_dollar_salary()
    assert p.monthly_income_at(0) == 2_000_000
    assert [i.name for i in p.unrated] == ["해외 급여"]
    p.items[1].active = False                           # 꺼 둔 것은 경고하지 않는다
    assert p.unrated == []


def test_conversion_covers_every_money_field():
    it = Item("대출", Category.LOAN, 10_000, 5.0, start_date="2026-01-01",
              repayments=[{"date": "2026-06-01", "amount": 1_000}], currency="EUR")
    c = it.converted(1500)
    assert c.currency == "" and c.amount == 15_000_000
    assert c.repayments == [{"date": "2026-06-01", "amount": 1_500_000}]
    s = Item("적금", Category.SAVING, 100, 3.0, support=50, currency="EUR").converted(2)
    assert (s.amount, s.support) == (200, 100)


# ───────────────────────── 저장

def test_round_trip_keeps_item_currency_and_rates():
    p = _plan_with_dollar_salary(1380)
    d = p.to_dict()
    assert d["rates"] == {"USD": 1380} and d["items"][1]["currency"] == "USD"
    q = Plan.from_dict(d)
    assert q.rates == {"USD": 1380.0} and q.items[1].currency == "USD"


def test_old_files_are_written_exactly_as_before():
    """통화를 안 쓰는 계획은 'currency'·'rates' 칸이 생기지 않는다."""
    d = sample_plan().to_dict()
    assert "rates" not in d
    assert all("currency" not in it for it in d["items"])


def test_unknown_currency_and_bad_rates_are_dropped_on_load():
    p = Plan.from_dict({"items": [{"name": "x", "category": "현금", "amount": 1, "currency": "XYZ"}],
                        "rates": {"USD": "abc", "EUR": -1, "JPY": 9.2, "zzz": 3}})
    assert p.items[0].currency == ""
    assert p.rates == {"JPY": 9.2}


def test_item_in_the_base_currency_is_normalized():
    """기준 통화와 같은 통화를 적어 둔 항목은 '기준 통화' 다 — 환율 없이 센다."""
    ws = Workspace([_plan_with_dollar_salary(1380)], currency="USD")
    ws.normalize_currencies()
    p = ws.plans[0]
    assert p.items[1].currency == "" and p.rates == {}
    assert p.monthly_income_at(0) == 2_000_000 + 1_000


def test_new_scenario_inherits_the_rates():
    ws = Workspace([_plan_with_dollar_salary(1380)])
    ws.add("두 번째")
    assert ws.plan.rates == {"USD": 1380}
    ws.plan.rates["USD"] = 1500                         # 시나리오마다 따로
    assert ws.plans[0].rates == {"USD": 1380}


# ───────────────────────── 표시

def test_using_currency_is_temporary():
    assert won(1234) == "1,234원"
    with i18n.using_currency("USD"):
        assert won(1234) == "$1,234"
    with i18n.using_currency(""):                       # 비우면 기준 통화 그대로
        assert won(1234) == "1,234원"
    assert won(1234) == "1,234원"


# ───────────────────────── 가져오기·내보내기

def test_plan_import_reads_the_currency_column():
    rows, _problems, _how = parse_text("이름\t분류\t금액\t통화\n해외 급여\t월 수입\t3000\tUSD\n월급\t월 수입\t100\t")
    assert [r["currency"] for r in rows] == ["USD", ""]
    rows, _p, _h = parse_text("이름\t분류\t금액\t통화\n해외 급여\t월 수입\t3000\t€")
    assert rows[0]["currency"] == "EUR"


def test_excel_item_sheet_has_currency_column(tmp_path):
    from openpyxl import load_workbook

    from capital_calc.export_excel import export_plan

    path = tmp_path / "plan.xlsx"
    export_plan(_plan_with_dollar_salary(1380), path)
    ws = load_workbook(path)["항목"]
    heads = [c.value for c in ws[1]]
    col = heads.index("통화") + 1
    assert [ws.cell(row=r, column=col).value for r in (2, 3)] == ["KRW", "USD"]
    assert "$" in ws.cell(row=3, column=3).number_format     # 금액 칸은 그 통화 꼴로


# ───────────────────────── backend

def _backend():
    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from capital_calc.backend import Backend

    return Backend(Plan(months=12))


def test_backend_item_currency_rate_and_undo():
    b = _backend()
    b.addItem("월급", 4, 2_000_000, 0, True)
    b.addItem("해외 급여", 4, 1_000, 0, True, currency="USD")
    assert b.itemCurrency(1) == "USD"
    assert b.unratedCount == 1                          # 아직 환율이 없다
    assert "환율" in b.status
    assert b._plan.monthly_income_at(0) == 2_000_000

    b.setRate("USD", 1380)
    assert b.unratedCount == 0 and b.rateOf("USD") == 1380
    assert b._plan.monthly_income_at(0) == 3_380_000
    row = next(r for r in b.rates if r["code"] == "USD")
    assert row == {"code": "USD", "symbol": "$", "rate": 1380.0, "used": 1}
    assert all(r["code"] != "KRW" for r in b.rates)     # 기준 통화는 목록에 없다

    m = b._items
    idx = m.index(1, 0)
    assert m.data(idx, m.AmountTextRole) == "$1,000"   # 그 항목의 통화로
    sub = m.data(idx, m.SubTextRole)
    assert "1 USD = 1,380원" in sub and "1,380,000원" in sub
    g = b.groupSummary("월 수입")
    assert g["total"] == 3_380_000                      # 묶음 합계는 기준 통화로

    b.undo()                                            # 환율 바꾸기 한 칸
    assert b.rateOf("USD") == 0 and b.unratedCount == 1


def test_backend_item_in_base_currency_is_stored_blank():
    b = _backend()
    b.addItem("현금", 0, 1_000, 0, True, currency="KRW")
    assert b.itemCurrency(0) == ""


def test_backend_switching_base_to_the_item_currency_normalizes_it():
    b = _backend()
    b.addItem("해외 급여", 4, 1_000, 0, True, currency="USD")
    b.setRate("USD", 1380)
    b.setCurrency("USD")
    assert b.itemCurrency(0) == "" and b._plan.rates == {}
    assert b._plan.monthly_income_at(0) == 1_000
    b.undo()
    assert b.currency == "KRW" and b.itemCurrency(0) == "USD"


def test_backend_set_item_currency_converts_the_amount_when_rates_are_known():
    """목록의 통화 단추: 항목 하나만 바꾼다. 환율을 알면 금액도 환산한다."""
    b = _backend()
    b.addItem("월급", 4, 1_380_000, 0, True)
    b.addItem("다른 항목", 0, 500, 0, True)
    b.setRate("USD", 1380)
    assert b.setItemCurrency(0, "USD")
    it = b._plan.items[0]
    assert it.currency == "USD" and round(it.amount, 2) == 1_000
    assert b._plan.items[1].currency == ""             # 다른 항목은 그대로
    assert b.currency == "KRW"                         # 기준 통화도 그대로
    assert round(b._plan.monthly_income_at(0)) == 1_380_000   # 계산 결과는 같다
    assert b.setItemCurrency(0, "KRW")                 # 기준 통화로 되돌리면 다시 원화
    assert b._plan.items[0].currency == "" and round(b._plan.items[0].amount) == 1_380_000
    b.undo()
    assert b._plan.items[0].currency == "USD"


def test_backend_set_item_currency_without_rate_keeps_the_number():
    b = _backend()
    b.addItem("해외 급여", 4, 3_000, 0, True)
    assert b.setItemCurrency(0, "EUR")
    it = b._plan.items[0]
    assert it.currency == "EUR" and it.amount == 3_000
    assert b.unratedCount == 1 and "환율" in b.status
    assert not b.setItemCurrency(0, "EUR")             # 같으면 아무 일 없음
    assert not b.setItemCurrency(5, "USD")             # 없는 줄


def test_backend_previews_use_the_item_currency():
    b = _backend()
    assert "$" in b.loanPreview(10_000, 5.0, "bullet", "2026-01-01", "2027-01-01", 0, "USD")["text"]
    assert b.wonIn(1000, "EUR") == "€1,000" and b.wonIn(1000, "") == "1,000원"
    assert b.unitOf("USD") == "$" and b.unitOf("") == "원"
