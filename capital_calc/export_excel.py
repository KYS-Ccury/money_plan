"""계획(Plan)을 엑셀(.xlsx)로 내보내기.

시트 구성
- 요약     : 기준일·기간·목표·보유 자금·필요 자금·순 자본·달성 예측
- 항목     : 입력한 항목 전체 (분류, 금액, 이율, 적용 기간, 중도 상환)
- 월별 추이: 0 ~ max(기간, 36) 개월의 보유 자금 / 월 지출 / 월 수입 / 순 자본 / 목표 대비
- 비중     : 보유 자금 · 월 지출 · 월 수입 구성 비율
- 시나리오 비교: 시나리오가 2개 이상일 때, 시나리오별 월별 순 자본 (선 그래프 포함)
- 가계부     : 기록이 있을 때 내역 / 월별(막대 그래프) / 연도별 / 예산(정해 둔 경우)
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, PieChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from datetime import date

from .i18n import currency, money, tr, unit, using_currency
from .model import CATEGORY_INFO, REPAY_METHODS, Category, Plan, add_months, month_offset

WON = '#,##0"원"'          # 한국어·원화일 때의 꼴. 내보낼 때는 `_money_format()` 을 쓴다
PCT = "0.0%"


def _money_format() -> str:
    """금액 칸의 엑셀 표시 형식 — 화면의 돈 표시(`i18n.money`)와 같은 자리에 단위를 붙인다.

    한국어·원화는 예전과 똑같이 '#,##0"원"', 일본어·엔화는 '#,##0"円"',
    기호를 뒤에 붙이는 말(스페인어 등)은 '#,##0" €"', 그 밖은 '"$"#,##0'.
    천 단위 구분자는 엑셀이 그 PC 의 지역 설정으로 보인다.
    """
    sample = money(1)                      # '1원' · '$1' · '1 €'
    if sample.endswith("1"):               # 기호가 앞
        return f'"{sample[:-1]}"#,##0'
    return f'#,##0"{sample[1:]}"'


def _ym_text(d: date) -> str:
    """'2026년 08월' (달은 두 자리 — 예전 strftime('%Y년 %m월') 과 같다)."""
    return tr("{y}년 {m}월").format(y=d.year, m=f"{d.month:02d}")
HEAD_FILL = PatternFill("solid", fgColor="2B3B62")
HEAD_FONT = Font(bold=True, color="FFFFFF")


def _header(ws, row: int, labels: list[str]) -> None:
    for c, label in enumerate(labels, start=1):
        cell = ws.cell(row=row, column=c, value=label)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.alignment = Alignment(horizontal="center")


def _autowidth(ws, min_width: int = 10, max_width: int = 48) -> None:
    widths: dict[int, int] = {}
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is None:
                continue
            n = len(str(cell.value))
            widths[cell.column] = max(widths.get(cell.column, 0), n)
    for col, n in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = max(min_width, min(max_width, int(n * 1.4) + 2))


def composition(plan: Plan, m: int = 0) -> dict[str, list[tuple[str, float]]]:
    """m개월 시점의 비중 (항목 이름 기준). 0 이하 값은 제외.

    m 을 안 주면 오늘이다 — 엑셀 '비중' 시트가 그렇게 쓴다. 화면의 '미래 보기' 는
    고른 시점을 넘겨, 그때 끝난 적금이 빠지고 그때 생긴 월세가 들어오도록 한다.
    끝난 항목은 `monthly_cost_at()` 이 이미 0 을 돌려주므로 따로 거르지 않아도
    `> 0` 조건에 걸러진다.
    """
    basis = plan.basis
    m = max(0, int(m))
    out: dict[str, list[tuple[str, float]]] = {"보유 자금": [], "월 지출": [], "월 수입": []}
    for it in plan.live:                      # 꺼 둔 항목은 비중에서도 뺀다
        c = it.capital_at(m, basis)
        if c > 0:
            out["보유 자금"].append((it.name, c))
        cost = it.monthly_cost_at(m, basis)
        if cost > 0:
            out["월 지출"].append((it.name, cost))
        inc = it.monthly_income_at(m, basis)
        if inc > 0:
            out["월 수입"].append((it.name, inc))
    return out


def _shortfall_text(plan: Plan) -> str:
    sf = plan.shortfall()
    if sf["month"] is None:
        return tr("없음 ({n}개월 내 순 자본이 마이너스가 되지 않음)").format(n=sf["horizon"])
    d = add_months(plan.basis, sf["month"])
    return tr("{when} ({m}개월 뒤) · {n}개월 중 {k}개월 부족").format(
        when=_ym_text(d), m=sf["month"], n=sf["horizon"], k=sf["months"])




def _ledger_sheets(wb, ledger, plan=None) -> None:
    """가계부 시트 3장: 내역 / 월별(계획 대비 포함) / 연도별 (+ 막대 그래프)."""
    from openpyxl.chart import BarChart

    WON = _money_format()       # noqa: N806 — 그때 고른 말·통화를 따른다
    # 이 시트들은 사람이 읽으려고 내보낸다 (가계부 가져오기는 첫 시트 '요약' 을
    # 읽으므로 이 파일을 그대로 되읽지 않는다) — 머리글·분류를 화면 말로 옮긴다.
    ws = wb.create_sheet(tr("가계부 내역"))
    _header(ws, 1, [tr("날짜"), tr("수입/지출"), tr("분류"), tr("내용"), tr("금액"),
                    tr("결제수단"), tr("메모")])
    rows = sorted(ledger.entries, key=lambda e: e.date)
    for r, e in enumerate(rows, start=2):
        ws.cell(row=r, column=1, value=e.date)
        ws.cell(row=r, column=2, value=tr("수입") if e.is_income else tr("지출"))
        ws.cell(row=r, column=3, value=tr(e.category))
        ws.cell(row=r, column=4, value=e.name)
        ws.cell(row=r, column=5, value=e.signed).number_format = WON
        ws.cell(row=r, column=6, value=e.pay or None)
        ws.cell(row=r, column=7, value=e.note or None)
    _autowidth(ws)

    ws = wb.create_sheet(tr("가계부 월별"))
    _header(ws, 1, [tr("연월"), tr("수입"), tr("지출"), tr("남은 돈"), tr("건수"),
                    tr("계획 수입"), tr("계획 지출"), tr("지출 차이")])
    months = sorted({e.ym for e in ledger.entries})
    basis = plan.basis if plan is not None else None
    for r, ym in enumerate(months, start=2):
        s = ledger.summary(ym)
        ws.cell(row=r, column=1, value=ym)
        ws.cell(row=r, column=2, value=s["income"]).number_format = WON
        ws.cell(row=r, column=3, value=s["cost"]).number_format = WON
        ws.cell(row=r, column=4, value=s["net"]).number_format = WON
        ws.cell(row=r, column=5, value=s["count"])
        if basis is None:
            continue
        m = month_offset(basis, date(int(ym[:4]), int(ym[5:7]), 1))
        if m < 0:
            continue
        p_in, p_out = plan.planned_in_at(m), plan.planned_out_at(m)
        ws.cell(row=r, column=6, value=p_in).number_format = WON
        ws.cell(row=r, column=7, value=p_out).number_format = WON
        ws.cell(row=r, column=8, value=s["cost"] - p_out).number_format = WON
    _autowidth(ws)
    if months:
        bar = BarChart()
        bar.title = tr("월별 수입 · 지출")
        bar.y_axis.title = unit()
        bar.height, bar.width = 9, 22
        bar.add_data(Reference(ws, min_col=2, max_col=3, min_row=1, max_row=len(months) + 1), titles_from_data=True)
        bar.set_categories(Reference(ws, min_col=1, min_row=2, max_row=len(months) + 1))
        ws.add_chart(bar, "G2")

    if ledger.has_budgets():
        ws = wb.create_sheet(tr("가계부 예산"))
        _header(ws, 1, [tr("분류"), tr("한 달 예산"), tr("월평균 실제"), tr("차이"), tr("쓴 달 수")])
        months = sorted({e.ym for e in ledger.entries})
        n = max(1, len(months))
        spent: dict[str, float] = {}
        used_months: dict[str, set] = {}
        for e in ledger.entries:
            if e.is_income:
                continue
            spent[e.category] = spent.get(e.category, 0.0) + e.amount
            used_months.setdefault(e.category, set()).add(e.ym)
        names = sorted({c for c, v in ledger.budgets.items() if v > 0} | set(spent))
        for r, c in enumerate(names, start=2):
            limit = ledger.budget_of(c)
            avg = spent.get(c, 0.0) / n
            ws.cell(row=r, column=1, value=tr(c))
            ws.cell(row=r, column=2, value=limit or None).number_format = WON
            ws.cell(row=r, column=3, value=avg).number_format = WON
            if limit > 0:
                ws.cell(row=r, column=4, value=avg - limit).number_format = WON
            ws.cell(row=r, column=5, value=len(used_months.get(c, ())))
        _autowidth(ws)

    ws = wb.create_sheet(tr("가계부 연도별"))
    _header(ws, 1, [tr("연도"), tr("수입"), tr("지출"), tr("남은 돈"), tr("건수")])
    for r, row in enumerate(ledger.totals_by_year(), start=2):
        ws.cell(row=r, column=1, value=row["year"])
        ws.cell(row=r, column=2, value=row["income"]).number_format = WON
        ws.cell(row=r, column=3, value=row["cost"]).number_format = WON
        ws.cell(row=r, column=4, value=row["net"]).number_format = WON
        ws.cell(row=r, column=5, value=row["count"])
    _autowidth(ws)


def export_plan(plan: Plan, path: str | Path, scenarios: list[Plan] | None = None, ledger=None) -> Path:
    """plan 을 내보낸다. scenarios 에 2개 이상을 주면 '시나리오 비교', ledger 에 기록이 있으면 가계부 시트가 붙는다."""
    path = Path(path)
    if path.suffix.lower() != ".xlsx":
        path = path.with_suffix(".xlsx")
    s = plan.summary()
    sf = plan.shortfall()
    wb = Workbook()
    WON = _money_format()       # noqa: N806 — 그때 고른 말·통화를 따른다

    def later(d: date, m: int) -> str:
        return tr("{when} ({m}개월 뒤)").format(when=_ym_text(d), m=m)

    # ---------------------------------------------------------- 요약
    ws = wb.active
    ws.title = tr("요약")
    goal = s.goal_month()
    goal_text = (
        tr("이미 달성") if goal == 0
        else later(add_months(plan.basis, goal), goal) if goal is not None
        else tr("50년 내 도달 불가")
    )
    rows = [
        (tr("기준일"), plan.start_date, None),
        (tr("기간(개월)"), plan.months, None),
        (tr("목표 자본금"), plan.target, WON),
        (tr("보유 자금 (0개월)"), s.capital, WON),
        (tr("일시 지출 ({n}개월 내)").format(n=plan.months), s.once_cost, WON),
        (tr("일시 수입 ({n}개월 내)").format(n=plan.months), s.once_income, WON),
        (tr("월 지출 (0개월)"), s.monthly_cost, WON),
        (tr("월 수입 (0개월)"), s.monthly_income, WON),
        (tr("{n}개월 필요 자금").format(n=s.months), s.required, WON),
        (tr("{n}개월 수입").format(n=s.months), s.period_income, WON),
        (tr("{n}개월 후 순 자본").format(n=s.months), s.net, WON),
        (tr("목표 대비"), s.gap, WON),
        (tr("달성률"), s.progress if plan.target > 0 else None, PCT),
        (tr("달성 예측"), goal_text, None),
        (tr("현금 부족 시작"), _shortfall_text(plan), None),
        (tr("최저 순 자본 ({n}개월 내)").format(n=sf["horizon"]), sf["min_net"], WON),
        (tr("최저 시점"), later(add_months(plan.basis, sf["min_month"]), sf["min_month"]), None),
    ]
    # '요약' 은 사람이 읽는 시트라 머리글도 옮긴다. 계획 가져오기는 이름에 '항목' 이
    # 든 시트를 먼저 보므로(import_plan._sheets) 아래 '항목' 시트 이름은 그대로 둔다.
    _header(ws, 1, [tr("항목"), tr("값")])
    for i, (label, value, fmt) in enumerate(rows, start=2):
        ws.cell(row=i, column=1, value=label).font = Font(bold=True)
        cell = ws.cell(row=i, column=2, value=value)
        if fmt:
            cell.number_format = fmt
    _autowidth(ws)

    # ---------------------------------------------------------- 항목
    ws = wb.create_sheet("항목")
    # 머리글 이름은 import_plan.HEADER_KEYS 와 짝이다 — 여기를 고치면 거기도 고친다.
    # '첫 달 상환액'·'총 이자'·'월 환산' 은 계산해서 보여 주는 값이라 다시 읽지 않는다.
    # **이 시트는 화면 말로 옮기지 않는다** — 시트 이름·머리글·칸 값('예/아니오',
    # 분류 이름, '계속', 'N일', 'N개월마다', '(꺼짐)' …)을 가져오기가 한국어로 되읽는다.
    # 금액 칸의 표시 형식만 통화를 따른다 (값은 숫자라 되읽기에 상관없다).
    _header(ws, 1, ["이름", "분류", "금액", "연이율(%)", "원금 자본 포함", "시작일", "종료일",
                    "상환 방식", "첫 달 상환액", "총 이자", "중도 상환", "월 환산(0개월)", "연 상승률(%)",
                    "월 지원금", "만기까지 묶임", "받는 날", "복리", "세후 이자", "가계부 분류", "켜짐",
                    "자산으로 포함", "되풀이", "장(페이지)", "통화"])
    basis = plan.basis
    for r, it in enumerate(plan.items, start=2):
        info = CATEGORY_INFO[it.category]
        with using_currency(it.currency):
            IW = _money_format()        # noqa: N806 — 이 항목 통화의 금액 형식
        reps = ", ".join(f"{x['date']} {x['amount']:,.0f}원" for x in it.repayments)
        ws.cell(row=r, column=1, value=it.name if it.active else f"{it.name} (꺼짐)")
        ws.cell(row=r, column=2, value=f"{it.category.value} ({it.housing_label})" if it.is_housing else it.category.value)
        ws.cell(row=r, column=3, value=it.amount).number_format = IW
        ws.cell(row=r, column=4, value=it.rate if info["uses_rate"] else None)
        is_loan = it.category == Category.LOAN
        ws.cell(row=r, column=5, value=("예" if it.include_principal else "아니오") if is_loan else None)
        if it.uses_dates:
            ws.cell(row=r, column=6, value=it.start_date or plan.start_date)
            ws.cell(row=r, column=7, value=it.end_date or "계속")
        elif it.date_mode == "once":
            ws.cell(row=r, column=6, value=it.start_date or plan.start_date)
            ws.cell(row=r, column=7, value=(it.end_date + " 반환") if it.return_month(basis) is not None else "일시")
        if is_loan:
            label = REPAY_METHODS.get(it.repay_method, "")
            if it.repay_method == "rate":
                label += f" ({it.monthly_repay_rate:g}%)"
            start_m, _ = it.active_range(basis)
            ws.cell(row=r, column=8, value=label)
            ws.cell(row=r, column=9, value=it.payment_at(start_m, basis)).number_format = IW
            ws.cell(row=r, column=10, value=it.total_interest(basis) or None).number_format = IW
        ws.cell(row=r, column=11, value=reps or None)
        ws.cell(row=r, column=12, value=it.monthly_net_at(0, basis)).number_format = IW
        ws.cell(row=r, column=13, value=it.growth or None)
        ws.cell(row=r, column=14, value=it.support or None).number_format = IW
        # 아래 칸들은 **되읽기 위한** 칸이다. 비워 두면 가져올 때 기본값으로 돌아가
        # 버리므로, 그 분류에서 뜻이 있는 설정이면 '예/아니오' 로 또렷이 적는다.
        ws.cell(row=r, column=15, value=("예" if it.locked else "아니오")
                if it.category == Category.SAVING else None)
        ws.cell(row=r, column=16, value=(f"{it.pay_day}일" if it.pay_day else None))
        if info["uses_rate"]:
            ws.cell(row=r, column=17, value="예" if it.compound else "아니오")
            ws.cell(row=r, column=18, value="예" if it.after_tax else "아니오")
        ws.cell(row=r, column=19, value=it.ledger_category or None)
        ws.cell(row=r, column=20, value="예" if it.active else "아니오")
        ws.cell(row=r, column=21, value=("예" if it.as_asset else "아니오")
                if it.category == Category.DEPOSIT else None)
        # 되풀이 주기와 장은 '다시 읽기 위한' 칸이다 — 없으면 왕복에서 조용히 사라진다
        ws.cell(row=r, column=22, value=(f"{it.every}개월마다" if it.every else None))
        ws.cell(row=r, column=23, value=it.page or None)
        # 통화도 되읽기 위한 칸이다 (비어 있으면 기준 통화로 읽는다)
        ws.cell(row=r, column=24, value=it.currency or currency())
    _autowidth(ws)

    # ---------------------------------------------------------- 월별 추이 (+ 선 그래프)
    ws = wb.create_sheet(tr("월별 추이"))
    _header(ws, 1, [tr("개월"), tr("날짜"), tr("보유 자금"), tr("월 지출"), tr("월 수입"),
                    tr("순 자본"), tr("목표"), tr("목표 대비")])
    n = max(plan.months, 36)
    for m in range(0, n + 1):
        r = m + 2
        ws.cell(row=r, column=1, value=m)
        ws.cell(row=r, column=2, value=add_months(basis, m).strftime("%Y-%m"))
        ws.cell(row=r, column=3, value=plan.capital_at(m)).number_format = WON
        ws.cell(row=r, column=4, value=plan.monthly_cost_at(m)).number_format = WON
        ws.cell(row=r, column=5, value=plan.monthly_income_at(m)).number_format = WON
        ws.cell(row=r, column=6, value=plan.net_at(m)).number_format = WON
        ws.cell(row=r, column=7, value=plan.target).number_format = WON
        ws.cell(row=r, column=8, value=plan.net_at(m) - plan.target).number_format = WON
    _autowidth(ws)
    chart = LineChart()
    chart.title = tr("월별 순 자본 추이")
    chart.y_axis.title = unit()
    chart.x_axis.title = tr("개월")
    chart.height, chart.width = 9, 22
    chart.add_data(Reference(ws, min_col=6, min_row=1, max_row=n + 2), titles_from_data=True)
    chart.add_data(Reference(ws, min_col=7, min_row=1, max_row=n + 2), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=n + 2))
    ws.add_chart(chart, "J2")

    # ---------------------------------------------------------- 비중 (+ 원형 그래프)
    ws = wb.create_sheet(tr("비중"))
    comp = composition(plan)
    row = 1
    for group, entries in comp.items():
        total = sum(v for _, v in entries)
        group = tr(group)          # '보유 자금' 등 — composition() 의 열쇠는 그대로, 보일 때만 옮긴다
        _header(ws, row, [group, tr("금액"), tr("비중")])
        start = row + 1
        for i, (name, v) in enumerate(entries):
            r = start + i
            ws.cell(row=r, column=1, value=name)
            ws.cell(row=r, column=2, value=v).number_format = WON
            ws.cell(row=r, column=3, value=(v / total) if total else 0).number_format = PCT
        end = start + max(0, len(entries) - 1)
        if entries:
            pie = PieChart()
            pie.title = tr("{group} 비중").format(group=group)
            pie.height, pie.width = 7.5, 11
            pie.add_data(Reference(ws, min_col=2, min_row=start, max_row=end))
            pie.set_categories(Reference(ws, min_col=1, min_row=start, max_row=end))
            ws.add_chart(pie, f"E{row}")
        row = end + (2 if entries else 1) + max(0, 15 - len(entries))   # 다음 그룹은 그래프 아래로
    _autowidth(ws)

    # ---------------------------------------------------------- 시나리오 비교 (+ 선 그래프)
    if scenarios and len(scenarios) >= 2:
        ws = wb.create_sheet(tr("시나리오 비교"))
        n = max([plan.months, 36] + [p.months for p in scenarios])
        _header(ws, 1, [tr("개월")] + [p.name or tr("시나리오 {n}").format(n=i + 1)
                                       for i, p in enumerate(scenarios)])
        for m in range(0, n + 1):
            ws.cell(row=m + 2, column=1, value=m)
            for c, p in enumerate(scenarios, start=2):
                ws.cell(row=m + 2, column=c, value=p.net_at(m)).number_format = WON
        _autowidth(ws)
        chart = LineChart()
        chart.title = tr("시나리오별 순 자본 추이")
        chart.y_axis.title = unit()
        chart.x_axis.title = tr("개월")
        chart.height, chart.width = 9, 22
        for c in range(2, 2 + len(scenarios)):
            chart.add_data(Reference(ws, min_col=c, min_row=1, max_row=n + 2), titles_from_data=True)
        chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=n + 2))
        ws.add_chart(chart, f"{get_column_letter(len(scenarios) + 3)}2")

    # ---------------------------------------------------------- 가계부
    if ledger is not None and ledger.entries:
        _ledger_sheets(wb, ledger, plan)

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
