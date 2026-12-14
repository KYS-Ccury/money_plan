"""QML 프론트엔드에 노출되는 Python 백엔드.

역할 분담:
- model.py  : 순수 계산 로직 (Qt 를 전혀 모름)
- backend.py: model.py 를 QObject / QAbstractListModel 로 감싸서 QML 에 신호·슬롯·프로퍼티로 제공
- qml/      : 화면, 레이아웃, 애니메이션 (Python 을 모름, backend 프로퍼티만 바인딩)
"""
from __future__ import annotations

import functools
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import (
    Property,
    QAbstractListModel,
    QLocale,
    QModelIndex,
    QObject,
    QSettings,
    QSortFilterProxyModel,
    Qt,
    QTimer,
    QUrl,
    Signal,
    Slot,
)

from . import i18n, translator
from .i18n import tr
from .export_excel import composition, export_plan
from .export_pdf import export_summary
from .import_ledger import NeedsPassword, WrongPassword, parse_file, parse_text
from .import_plan import parse_file as parse_plan_file
from .import_plan import parse_text as parse_plan_text
from .ledger import sort_key
from .ledger import (LEDGER_COST_CATEGORIES, LEDGER_INCOME_CATEGORIES, Entry, Fixed,
                     Ledger, kind_of, month_key, prev_period, same_day_in, sample_ledger,
                     shift_month)
from .model import (CATEGORY_TREE, INTEREST_CATEGORIES, INTEREST_TAX, MONTHLY_SHAPES, ORDER_OF,
                     SIDE_CAPITAL, SIDE_COST, SIDE_INCOME, group_of, side_of)
from .model import (PAGE_DEFAULT,
                     CATEGORY_INFO, CATEGORY_LIST, HOUSING_INFO, HOUSING_TYPE_LIST, HOUSING_TYPES,
                     REPAY_METHOD_LIST, REPAY_METHODS, TERM_METHODS, month_offset,
                     Category, Item, Plan, Workspace, add_months, parse_date, sample_plan, won)

# 창 크기·위치·마지막 화면을 적어 두는 파일. 데이터 파일 옆에 둔다
# (테스트가 데이터 파일을 임시 폴더로 돌리면 이것도 따라간다).
def _window_file() -> Path:
    return DATA_FILE.with_name(DATA_FILE.stem + "_window.ini")


def _default_data_file() -> Path:
    """데이터 파일의 기본 자리.

    소스에서 돌릴 때는 지금처럼 저장소 맨 위(`main.py` 옆)다. **빌드한 실행
    파일**(PyInstaller 가 `sys.frozen` 을 세운다)에서는 그 자리가 프로그램 폴더
    안쪽(`_internal/`)이 되고, 스토어(MSIX)로 깔면 그 폴더는 읽기 전용이라
    저장이 늘 실패한다. 그래서 그때는 사용자의 `%LOCALAPPDATA%\\CapitalCalc` 에
    둔다 (MSIX 는 이 자리를 앱 몫의 폴더로 알아서 옮겨 준다).
    """
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        return base / "CapitalCalc" / "capital_data.json"
    return Path(__file__).resolve().parent.parent / "capital_data.json"


# 데이터 파일. CAPITAL_DATA_FILE 로 다른 곳을 가리킬 수 있다 —
# 테스트·실험이 진짜 데이터 파일을 건드리지 않게 하려는 장치다.
DATA_FILE = Path(os.environ.get("CAPITAL_DATA_FILE") or _default_data_file())


# 기간(개월) 상한 — 600개월(50년).
#
# 기간은 달마다 항목을 다시 훑어 수지를 세므로, 손이 미끄러져 99999 가 들어가면
# 창이 그 자리에서 한참 멈춘다. 상한을 화면(기간 칸의 IntValidator·＋ 단추)에만
# 두었더니 **종료일 칸으로 들어오는 길이 그냥 통과했다** — `endDate` 에
# '2099-01-01' 을 치면 `_set_end_date` 가 876 을 밀어 넣었고, 그러면 기간 칸은
# 제 validator 가 안 받는 수를 띄우고 있게 된다. 그래서 문을 여기 하나로 모은다.
MAX_MONTHS = 600


def capped_months(m: object) -> int:
    """0 ~ MAX_MONTHS 로 자른 개월 수 (수가 아니면 0)."""
    try:
        return max(0, min(MAX_MONTHS, int(m)))
    except (TypeError, ValueError):
        return 0


# ---- 별점 부탁 ----
# Microsoft Store 의 제품 번호. 별점 쓰는 화면을 바로 여는 주소에 쓴다.
STORE_PRODUCT_ID = "9NFQ00QTZSWL"
REVIEW_MIN_LAUNCHES = 5      # 이만큼 켜 본 뒤에야 묻는다
REVIEW_MIN_DAYS = 7          # 처음 켠 날로부터 이만큼 지난 뒤에야 묻는다
REVIEW_LATER_LAUNCHES = 10   # '나중에' 를 누르면 이만큼 더 켠 뒤 한 번 더 묻는다


def store_installed() -> bool:
    """Microsoft Store(MSIX)로 깐 앱인가.

    스토어로 깐 앱은 `C:\\Program Files\\WindowsApps\\<패키지>\\` 에서 돈다.
    소스에서 돌리거나 압축 파일로 받은 exe 에서는 별점 쓸 스토어 화면이 없으니
    묻지 않는다. 눈으로 확인할 때는 `CAPITAL_FAKE_STORE=1` 로 스토어인 척한다.
    """
    if os.environ.get("CAPITAL_FAKE_STORE"):
        return True
    return bool(getattr(sys, "frozen", False)) and \
        "\\windowsapps\\" in str(Path(sys.executable)).lower()


def review_due(launches: int, first: date, today: date, state: str, next_at: int) -> bool:
    """별점을 물어볼 때가 됐는가.

    - `state` 가 "done"(별점 화면을 열었음) 이나 "never"(다시 묻지 말라 함) 면 다시는 안 묻는다.
    - 켠 횟수가 REVIEW_MIN_LAUNCHES 이상이고 처음 켠 날로부터 REVIEW_MIN_DAYS 가
      지나야 한다 — 깔자마자 묻지 않는다.
    - "later" 면 켠 횟수가 `next_at` 에 이르러야 다시 묻는다.
    """
    if state in ("done", "never"):
        return False
    if launches < REVIEW_MIN_LAUNCHES or (today - first).days < REVIEW_MIN_DAYS:
        return False
    if state == "later" and launches < next_at:
        return False
    return True


class ItemListModel(QAbstractListModel):
    """Plan.items 를 QML ListView 에 보여주는 리스트 모델."""

    NameRole = Qt.ItemDataRole.UserRole + 1
    CategoryRole = Qt.ItemDataRole.UserRole + 2
    CategoryIndexRole = Qt.ItemDataRole.UserRole + 3
    AmountRole = Qt.ItemDataRole.UserRole + 4
    AmountTextRole = Qt.ItemDataRole.UserRole + 5
    RateRole = Qt.ItemDataRole.UserRole + 6
    RateTextRole = Qt.ItemDataRole.UserRole + 7
    MonthlyTextRole = Qt.ItemDataRole.UserRole + 8
    MonthlyKindRole = Qt.ItemDataRole.UserRole + 9   # "income" | "cost" | "once" | "capital"
    IncludePrincipalRole = Qt.ItemDataRole.UserRole + 10
    UsesRateRole = Qt.ItemDataRole.UserRole + 11
    StartDateRole = Qt.ItemDataRole.UserRole + 12
    EndDateRole = Qt.ItemDataRole.UserRole + 13
    RepaymentsRole = Qt.ItemDataRole.UserRole + 14
    SubTextRole = Qt.ItemDataRole.UserRole + 15   # 적용 기간·상환 요약 (이름 아래 작은 글씨)
    MonthlyRepayRateRole = Qt.ItemDataRole.UserRole + 16
    SourceRowRole = Qt.ItemDataRole.UserRole + 17   # 원본 모델에서의 행 번호 (묶어 보기용)
    RepayMethodRole = Qt.ItemDataRole.UserRole + 18
    HousingTypeRole = Qt.ItemDataRole.UserRole + 19
    MonthlyRole = Qt.ItemDataRole.UserRole + 20     # 주거의 월세
    GrowthRole = Qt.ItemDataRole.UserRole + 21      # 연 상승률 %
    SupportRole = Qt.ItemDataRole.UserRole + 22     # 적금 월 지원금
    LockedRole = Qt.ItemDataRole.UserRole + 23      # 만기 전까지 묶인 돈인가
    GroupPosRole = Qt.ItemDataRole.UserRole + 24    # 같은 분류 안에서 몇 번째인가 (묶어 보기 ▲▼ 용)
    GroupCountRole = Qt.ItemDataRole.UserRole + 25  # 같은 분류 항목이 몇 개인가
    ActiveRole = Qt.ItemDataRole.UserRole + 26      # 켜져 있는가 (꺼 두면 계산에서 빠진다)
    EveryRole = Qt.ItemDataRole.UserRole + 27       # 몇 개월마다 되풀이되는지 (0 = 한 번만)
    LedgerCategoryRole = Qt.ItemDataRole.UserRole + 28   # 가계부에서 볼 분류 ("" = 자동)
    AfterTaxRole = Qt.ItemDataRole.UserRole + 29    # 이자에서 세금을 떼는가
    CompoundRole = Qt.ItemDataRole.UserRole + 30    # 복리인가
    PayDayRole = Qt.ItemDataRole.UserRole + 31      # 매달 며칠에 오가는지 (0 = 정하지 않음)
    AsAssetRole = Qt.ItemDataRole.UserRole + 32     # 보증금을 자산으로 보아 순 자본에 넣는가
    PageRole = Qt.ItemDataRole.UserRole + 33        # 어느 장(페이지)에 둔 항목인가
    WarnRole = Qt.ItemDataRole.UserRole + 34        # 줄에 띄울 경고 ("" = 없음)
    CurrencyRole = Qt.ItemDataRole.UserRole + 35    # 항목 통화 ("" = 기준 통화)

    _ROLES = {
        NameRole: b"name",
        CategoryRole: b"category",
        CategoryIndexRole: b"categoryIndex",
        AmountRole: b"amount",
        AmountTextRole: b"amountText",
        RateRole: b"rate",
        RateTextRole: b"rateText",
        MonthlyTextRole: b"monthlyText",
        MonthlyKindRole: b"monthlyKind",
        IncludePrincipalRole: b"includePrincipal",
        UsesRateRole: b"usesRate",
        StartDateRole: b"startDate",
        EndDateRole: b"endDate",
        RepaymentsRole: b"repayments",
        SubTextRole: b"subText",
        MonthlyRepayRateRole: b"monthlyRepayRate",
        SourceRowRole: b"sourceRow",
        RepayMethodRole: b"repayMethod",
        HousingTypeRole: b"housingType",
        MonthlyRole: b"monthly",
        GrowthRole: b"growth",
        SupportRole: b"support",
        LockedRole: b"locked",
        GroupPosRole: b"groupPos",
        GroupCountRole: b"groupCount",
        ActiveRole: b"active",
        EveryRole: b"every",
        LedgerCategoryRole: b"ledgerCategory",
        AfterTaxRole: b"afterTax",
        CompoundRole: b"compound",
        PayDayRole: b"payDay",
        AsAssetRole: b"asAsset",
        PageRole: b"page",
        WarnRole: b"warn",
        CurrencyRole: b"currency",
    }

    def __init__(self, plan: Plan, parent: QObject | None = None):
        super().__init__(parent)
        self._plan = plan

    # ---- Qt 모델 필수 메서드 ----
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._plan.items)

    def roleNames(self) -> dict:  # noqa: N802
        return dict(self._ROLES)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._plan.items)):
            return None
        it = self._plan.items[index.row()]
        if role == self.CurrencyRole:
            return it.currency
        if not it.currency or role not in (self.AmountTextRole, self.SubTextRole, self.MonthlyTextRole):
            return self._data(it, index, role)
        # 다른 통화 항목: 그 항목의 숫자는 그 통화로 적고, 아래 줄에 기준 통화 값을 붙인다
        with i18n.using_currency(it.currency):
            text = self._data(it, index, role)
        if role == self.SubTextRole:
            text = "  ·  ".join(x for x in (self._fx_note(it), text) if x)
        return text

    def _fx_note(self, it: Item) -> str:
        """'1 USD = 1,380원 · ≈ 4,140,000원' 또는 환율이 없다는 경고."""
        r = self._plan.rate_for(it.currency)
        if r is None:
            return tr("⚠ {cur} 환율이 없어 계산에서 빠졌습니다").format(cur=it.currency)
        return tr("1 {cur} = {rate}  ·  ≈ {amount}").format(
            cur=it.currency, rate=won(r), amount=won(it.amount * r))

    def _data(self, it: Item, index: QModelIndex, role: int):
        if role == self.NameRole:
            return it.name
        if role == self.CategoryRole:
            return it.category.value
        if role == self.CategoryIndexRole:
            return CATEGORY_LIST.index(it.category)
        if role == self.AmountRole:
            return it.amount
        if role == self.AmountTextRole:
            return won(it.amount)
        if role == self.RateRole:
            return it.rate
        if role == self.RateTextRole:
            return f"{it.rate:.2f}%" if CATEGORY_INFO[it.category]["uses_rate"] else "-"
        if role == self.UsesRateRole:
            return CATEGORY_INFO[it.category]["uses_rate"]
        if role == self.IncludePrincipalRole:
            return it.include_principal
        if role == self.StartDateRole:
            return it.start_date or ""
        if role == self.EndDateRole:
            return it.end_date or ""
        if role == self.RepaymentsRole:
            return [dict(r) for r in it.repayments]
        if role == self.MonthlyRepayRateRole:
            return it.monthly_repay_rate
        if role == self.ActiveRole:
            return it.active
        if role == self.EveryRole:
            return it.every
        if role == self.LedgerCategoryRole:
            return it.ledger_category
        if role == self.AfterTaxRole:
            return it.after_tax
        if role == self.CompoundRole:
            return it.compound
        if role in (self.GroupPosRole, self.GroupCountRole):
            same = [k for k, x in enumerate(self._plan.items) if x.category == it.category]
            if role == self.GroupCountRole:
                return len(same)
            return same.index(index.row())
        if role == self.SourceRowRole:
            return index.row()
        if role == self.RepayMethodRole:
            return it.repay_method
        if role == self.HousingTypeRole:
            return it.housing_type
        if role == self.MonthlyRole:
            return it.monthly
        if role == self.PayDayRole:
            return it.pay_day
        if role == self.AsAssetRole:
            return it.as_asset
        if role == self.PageRole:
            return it.page or self._plan.first_page()
        if role == self.GrowthRole:
            return it.growth
        if role == self.SupportRole:
            return it.support
        if role == self.LockedRole:
            return it.locked
        if role == self.WarnRole:
            # 지금은 한 가지뿐이지만, 줄에 띄울 경고가 늘면 여기에 모은다
            if it.open_ended_saving():
                return tr("만기(종료일)가 없어 납입이 계획 끝까지 계속 월 지출로 잡힙니다")
            return ""
        if role == self.SubTextRole:
            if it.date_mode == "once":
                d = parse_date(it.start_date) or (self._plan.basis if it.is_housing else None)
                if not d:
                    return ""
                om = it.once_month(self._plan.basis)
                income = it.flow == "income"
                if om < 0:
                    when = tr("지난 수입") if income else tr("지난 지출")
                elif om == 0:
                    when = tr("기준일에 수입") if income else tr("기준일에 지출")
                else:
                    when = (tr("{n}개월 뒤 수입") if income else tr("{n}개월 뒤 지출")).format(n=om)
                head = (tr("{housing} · {month} 입주").format(housing=tr(it.housing_label), month=d.isoformat()[:7])
                        if it.is_housing else f"{d.isoformat()[:7]}  ·  {when}")
                parts = [head]
                if it.repeats:
                    n = self._plan.months
                    times = it.count_upto(n, self._plan.basis)
                    tail = tr("{cycle} · {n}개월 안에 {times}번").format(
                        cycle=self._cycle_text(it.every), n=n, times=times)
                    if it.end_date:
                        tail += " · " + tr("{month} 까지").format(month=it.end_date[:7])
                    parts.append(tail)
                rm = it.return_month(self._plan.basis)
                if rm is not None:
                    parts.append(tr("{month} 반환").format(month=it.end_date[:7])
                                 + (" (" + tr("{n}개월 뒤").format(n=rm) + ")" if rm > 0 else ""))
                if it.as_asset:
                    parts.append(tr("순 자본에 자산으로 포함"))
                return "  ·  ".join(parts)
            # 이자가 붙는 분류는 단리/복리·세후/세전을 늘 밝힌다 (숫자의 전제이므로)
            interest_note = ""
            if it.category in INTEREST_CATEGORIES and it.rate > 0:
                interest_note = ((tr("복리") if it.compound else tr("단리"))
                                 + (" · " + tr("세후 (이자 {tax}%)").format(tax=INTEREST_TAX)
                                    if it.after_tax else " · " + tr("세전")))
            if not it.uses_dates:
                return interest_note          # 예금처럼 기간이 없는 항목
            start = (it.start_date or self._plan.start_date)[:7]
            end = it.end_date[:7] if it.end_date else tr("계속")
            parts = [f"{start} ~ {end}"]
            if it.pay_day > 0:
                parts.append(tr("매달 {day}일").format(day=it.pay_day))
            if interest_note:
                parts.append(interest_note)
            if it.category == Category.SAVING:
                basis = self._plan.basis
                n = self._plan.months
                k = it.saving_months(n, basis)
                if it.support > 0:
                    parts.append(tr("내 돈 {mine} + 지원 {support} = 매달 {total}").format(
                        mine=won(it.amount), support=won(it.support), total=won(it.saving_deposit())))
                parts.append(tr("{n}개월 후 {amount} ({k}회 납입)").format(
                    n=n, amount=won(it.saving_balance_at(n, basis)), k=k))
                if it.support > 0 and k > 0:
                    parts.append(tr("받은 지원금 {amount}").format(amount=won(it.support_total_at(n, basis))))
                if it.open_ended_saving():
                    parts.append(tr("⚠ 만기(종료일) 없음 — 계속 납입합니다"))
                if it.is_locked(basis):
                    mat = it.maturity_month(basis)
                    parts.append(tr("만기까지 묶임 · {n}개월 뒤 {amount} 수령").format(
                        n=mat, amount=won(it.saving_balance_at(mat, basis))))
                elif it.locked:
                    parts.append(tr("묶임 설정했지만 만기(종료일)가 없습니다"))
            if it.category == Category.LOAN:
                basis = self._plan.basis
                label = tr(REPAY_METHODS.get(it.repay_method, ""))   # 보여 주기만 한다
                start_m, _end_m = it.active_range(basis)
                interest = it.interest_at(max(0, start_m), basis)
                if interest > 0:
                    parts.append(tr("월 이자 {amount}").format(amount=won(interest)))
                if it.repay_method == "rate" and it.monthly_repay_amount() > 0:
                    n = it.months_to_payoff(basis)
                    parts.append(tr("월 {rate}% 상환 {amount}").format(
                        rate=f"{it.monthly_repay_rate:g}", amount=won(it.monthly_repay_amount()))
                        + (" · " + tr("{n}개월 완납").format(n=n) if n else ""))
                elif it.repay_method in TERM_METHODS:
                    n = it.term_months(basis)
                    if n:
                        start_m, _ = it.active_range(basis)
                        parts.append(tr("{method} {n}개월 · 첫 달 {amount}").format(
                            method=label, n=n, amount=won(it.payment_at(start_m, basis))))
                    else:
                        parts.append(label + " · " + tr("종료일(만기) 필요"))
                else:
                    parts.append(label)
            if it.repayments:
                parts.append(tr("중도상환 {count}건 {amount}").format(
                    count=len(it.repayments), amount=won(it.total_repaid())))
            if it.growth:
                parts.append(tr("해마다 {rate}% 인상").format(rate=f"{it.growth:g}"))
            return "  ·  ".join(parts)
        if role in (self.MonthlyTextRole, self.MonthlyKindRole):
            basis = self._plan.basis
            if it.uses_dates and not it.is_active(0, basis):
                start_m, _end_m = it.active_range(basis)
                text = tr("{n}개월 뒤 시작").format(n=start_m) if start_m > 0 else tr("종료됨")
                return text if role == self.MonthlyTextRole else "capital"
            net = it.monthly_net(basis)
            if it.category == Category.LOAN and it.include_principal and it.regular_repay_at(0, basis) > 0:
                # 원금 포함 대출: 이자는 지출, 정기 상환은 자본에서 빠짐 → 둘 다 매달 나가는 돈으로 표시
                net -= it.regular_repay_at(0, basis)
            if net > 0:
                kind, text = "income", "+" + won(net)
            elif net < 0:
                kind, text = "cost", won(net)
            elif it.once_cost() > 0:
                kind, text = "once", self._once_text(it, basis, "-" + won(it.once_cost()))
            elif it.once_income() > 0:
                kind, text = "income", self._once_text(it, basis, "+" + won(it.once_income()))
            else:
                kind, text = "capital", tr("자본")
            return text if role == self.MonthlyTextRole else kind
        return None

    def _renumbered_from(self, start: int) -> None:
        """start 이후 행의 번호가 밀렸다고 알린다.

        SourceRowRole 은 '행 번호' 그 자체라서 삭제·이동만으로 값이 달라진다.
        알리지 않으면 QML 델리게이트가 예전 번호를 들고 있다가 엉뚱한 항목을 지운다.
        """
        n = len(self._plan.items)
        if n:
            # 묶음 안 위치·개수는 start 앞쪽 항목도 달라질 수 있으므로 전부 알린다
            self.dataChanged.emit(self.index(0), self.index(n - 1),
                                  [self.SourceRowRole, self.GroupPosRole, self.GroupCountRole])

    def _once_text(self, it: Item, basis, money: str) -> str:
        """일시 지출·수입의 '월 환산' 칸 글. 되풀이면 몇 달마다인지 보여 준다."""
        if it.repeats:
            return f"{self._cycle_text(it.every)} {money}"
        om = it.once_month(basis)
        if om > 0:
            return tr("{n}개월 뒤 일시 {amount}").format(n=om, amount=money)
        return tr("일시 {amount}").format(amount=money)

    @staticmethod
    def _cycle_text(every: int) -> str:
        """되풀이 주기 글 ('분기마다', '3개월마다' …)."""
        word = {3: "분기마다", 6: "반년마다", 12: "해마다"}.get(every)
        return tr(word) if word else tr("{n}개월마다").format(n=every)

    def refresh_all(self) -> None:
        """기준일이 바뀌면 표시 문자열이 전부 달라지므로 전체 갱신."""
        if self._plan.items:
            self.dataChanged.emit(self.index(0), self.index(len(self._plan.items) - 1))

    # ---- 변경 (begin/end 호출로 QML 에 add/remove 애니메이션이 걸린다) ----
    def set_plan(self, plan: Plan) -> None:
        self.beginResetModel()
        self._plan = plan
        self.endResetModel()

    def add(self, item: Item) -> None:
        n = len(self._plan.items)
        self.beginInsertRows(QModelIndex(), n, n)
        self._plan.add(item)
        self.endInsertRows()

    def update(self, row: int, item: Item) -> None:
        if 0 <= row < len(self._plan.items):
            self._plan.items[row] = item
            idx = self.index(row)
            self.dataChanged.emit(idx, idx)

    def remove(self, row: int) -> Item | None:
        if not (0 <= row < len(self._plan.items)):
            return None
        self.beginRemoveRows(QModelIndex(), row, row)
        removed = self._plan.remove(row)
        self.endRemoveRows()
        self._renumbered_from(row)
        return removed

    def move(self, row: int, delta: int) -> bool:
        dst = row + delta
        n = len(self._plan.items)
        if not (0 <= row < n and 0 <= dst < n):
            return False
        # beginMoveRows 의 destinationChild 규칙: 아래로 옮길 땐 dst+1
        qt_dst = dst + 1 if delta > 0 else dst
        if not self.beginMoveRows(QModelIndex(), row, row, QModelIndex(), qt_dst):
            return False
        self._plan.move(row, delta)
        self.endMoveRows()
        self._renumbered_from(min(row, dst))
        return True

    def set_active(self, row: int, on: bool) -> bool:
        """항목을 켜거나 끈다. 목록에서 사라지지 않고 계산에서만 빠진다."""
        if not (0 <= row < len(self._plan.items)):
            return False
        it = self._plan.items[row]
        if it.active == on:
            return False
        it.active = on
        idx = self.index(row)
        self.dataChanged.emit(idx, idx)      # 역할을 가리지 않는다 (요약 글씨도 함께 흐려진다)
        return True

    def swap(self, a: int, b: int) -> bool:
        """떨어져 있는 두 줄의 자리를 맞바꾼다 (묶어 보기에서 같은 분류끼리 옮길 때).

        move() 는 이웃끼리만 바꾸므로, 사이에 다른 분류가 끼어 있으면 쓸 수 없다.
        beginMoveRows 를 두 번 써서 다른 줄은 그대로 두고 둘만 바꾼다.
        """
        n = len(self._plan.items)
        if a == b or not (0 <= a < n and 0 <= b < n):
            return False
        lo, hi = (a, b) if a < b else (b, a)
        items = self._plan.items
        if not self.beginMoveRows(QModelIndex(), hi, hi, QModelIndex(), lo):
            return False
        items.insert(lo, items.pop(hi))
        self.endMoveRows()
        # 방금 밀려난 '원래 lo' 가 지금 lo+1 에 있다. 그걸 hi 자리로 보낸다.
        if self.beginMoveRows(QModelIndex(), lo + 1, lo + 1, QModelIndex(), hi + 1):
            items.insert(hi, items.pop(lo + 1))
            self.endMoveRows()
        self._renumbered_from(lo)
        return True

    def clear(self) -> None:
        if not self._plan.items:
            return
        self.beginRemoveRows(QModelIndex(), 0, len(self._plan.items) - 1)
        self._plan.clear()
        self.endRemoveRows()


def _display_pos(cat_index: int) -> int:
    """분류 번호 → 화면에 놓이는 자리. 번호 순서가 아니라 1차 순서로 늘어놓는다
    (CATEGORY_TREE). 트리에 없는 번호는 맨 뒤로 보낸다."""
    if 0 <= cat_index < len(CATEGORY_LIST):
        return ORDER_OF[CATEGORY_LIST[cat_index]]
    return len(CATEGORY_LIST)


class GroupedItems(QSortFilterProxyModel):
    """분류별로 묶어 보여주는 프록시. 1차 분류 순서(CATEGORY_TREE)로 정렬한다.
    같은 분류 안에서는 원본 순서를 유지한다 (안정 정렬).

    접기는 '걸러내기'가 아니라 '화면에서 숨기기'다. 줄을 걸러내면 그 분류의
    섹션 헤더까지 사라져 다시 펼 수가 없고, 헤더를 누르는 순간 그 헤더 자신이
    파괴되면서 앱이 죽는다. 그래서 줄은 그대로 두고 QML 이 높이를 0 으로 만든다."""

    def __init__(self, source: ItemListModel, parent: QObject | None = None):
        super().__init__(parent)
        self._collapsed: set[int] = set()
        self._grouped = True          # 끄면 원본 순서 그대로 (ListView 의 모델은 바꾸지 않는다)
        self._page = ""               # "" 면 모든 장 (= '전체' 탭)
        self._query_text = ""         # 사람이 적은 그대로 (칸에 다시 비칠 글자)
        self._query = ""              # 맞춰 볼 때 쓰는 것 (casefold). "" 면 안 거른다
        self._scope = "all"           # 무엇을 뒤질까: all | name | category
        self.setSourceModel(source)
        self.setSortRole(ItemListModel.CategoryIndexRole)
        self.setDynamicSortFilter(True)
        self.sort(0, Qt.SortOrder.AscendingOrder)

    def roleNames(self) -> dict:  # noqa: N802
        return self.sourceModel().roleNames()

    def _refilter(self, change) -> None:
        """거르는 조건을 바꾸고 줄을 다시 거른다.

        `invalidateFilter()` 는 Qt 6.10 에서 낡은 것이 되어 부를 때마다
        DeprecationWarning 이 났다. 새 방식은 조건을 바꾸기 **전에**
        `beginFilterChange()`, 바꾼 **뒤에** `endFilterChange(Rows)` 를 부르는
        것이다 (줄만 거르므로 열은 다시 보지 않는다). 6.10 보다 앞선 Qt 에는
        그 둘이 없어서, 그때는 낡지 않은 `invalidateRowsFilter()` 로 간다.
        """
        begin = getattr(self, "beginFilterChange", None)
        if begin is None:
            change()
            self.invalidateRowsFilter()
            return
        begin()
        change()
        self.endFilterChange(QSortFilterProxyModel.Direction.Rows)

    def set_page(self, page: str) -> None:
        """보여 줄 장. 빈 문자열이면 모든 장을 함께 본다.

        장은 **보기** 묶음일 뿐이라 여기서만 걸러낸다 — 계산(Plan)은 늘 모든
        장의 항목을 함께 센다.
        """
        page = page or ""
        if page != self._page:
            self._refilter(lambda: setattr(self, "_page", page))

    @property
    def page(self) -> str:
        return self._page

    def set_query(self, text: str) -> None:
        """검색어. 빈 문자열이면 안 거른다."""
        self._query_text = text or ""
        q = self._query_text.strip().casefold()
        if q != self._query:
            self._refilter(lambda: setattr(self, "_query", q))

    @property
    def query(self) -> str:
        """사람이 적은 그대로 (맞춰 보는 것은 `self._query`)."""
        return self._query_text

    def set_scope(self, scope: str) -> None:
        """무엇을 뒤질지 — all(이름+분류) · name · category."""
        scope = scope if scope in ("all", "name", "category") else "all"
        if scope != self._scope:
            if self._query:              # 검색어가 없으면 거를 것도 없다
                self._refilter(lambda: setattr(self, "_scope", scope))
            else:
                self._scope = scope

    @property
    def scope(self) -> str:
        return self._scope

    def accepts(self, name: str, category: str, page: str) -> bool:
        """이 항목이 지금 목록에 보일까 — 장과 검색어를 함께 본다.

        **규칙을 여기 한 군데에만 둔다.** 목록의 줄은 `filterAcceptsRow` 가,
        분류 머리줄의 `합계`·`N개` 는 `Backend.groupSummary()` 가 세는데, 둘이
        따로 세면 어긋난다 — 실제로 장을 고르면 세 줄만 보이는데 머리줄에는
        열여섯 개를 다 더한 합계가 적혀 있었다. 둘 다 이 함수를 부른다.
        """
        if self._page and (page or PAGE_DEFAULT) != self._page:
            return False
        if not self._query:
            return True
        if self._scope == "name":
            hay = name or ""
        elif self._scope == "category":
            hay = category or ""
        else:
            hay = (name or "") + " " + (category or "")
        return self._query in hay.casefold()

    def filterAcceptsRow(self, row: int, parent: QModelIndex) -> bool:  # noqa: N802
        if not self._page and not self._query:
            return True                  # 거를 것이 없으면 줄을 읽지도 않는다
        src = self.sourceModel()
        idx = src.index(row, 0, parent)
        return self.accepts(src.data(idx, ItemListModel.NameRole) or "",
                            src.data(idx, ItemListModel.CategoryRole) or "",
                            src.data(idx, ItemListModel.PageRole) or "")

    def set_grouped(self, on: bool) -> None:
        """분류별 묶기 켜기/끄기. 끄면 걸러내지도 정렬하지도 않는다."""
        on = bool(on)
        if on != self._grouped:
            self._grouped = on
            self.invalidate()

    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:  # noqa: N802
        if not self._grouped:
            return left.row() < right.row()        # 묶기를 끄면 원본 순서
        a = self.sourceModel().data(left, ItemListModel.CategoryIndexRole)
        b = self.sourceModel().data(right, ItemListModel.CategoryIndexRole)
        if a != b:
            return _display_pos(a) < _display_pos(b)
        return left.row() < right.row()        # 같은 분류: 원본 순서

    def is_collapsed(self, cat_index: int) -> bool:
        return cat_index in self._collapsed

    def toggle(self, cat_index: int) -> None:
        """접힘 상태만 바꾼다. 줄을 걸러내지 않으므로 모델 구조는 그대로다."""
        if cat_index in self._collapsed:
            self._collapsed.discard(cat_index)
        else:
            self._collapsed.add(cat_index)

    def expand_all(self) -> None:
        self._collapsed.clear()




# 가계부 화면에 보이는 달·요일 이름. 원문이 곧 번역표의 열쇠다 (한국어는 그대로)
_MONTH_SHORT = ("1월", "2월", "3월", "4월", "5월", "6월",
                "7월", "8월", "9월", "10월", "11월", "12월")
_WEEKDAY_PAREN = ("(월)", "(화)", "(수)", "(목)", "(금)", "(토)", "(일)")


def _month_short(m: int) -> str:
    """그래프 눈금용 달 이름 ('3월' · 'Mar')."""
    return tr(_MONTH_SHORT[m - 1]) if 1 <= m <= 12 else f"{m}월"


def _day_text(d: date) -> str:
    """'3월 5일' — 가계부 줄·날짜 구분줄에 쓴다."""
    return tr("{m}월 {d}일").format(m=d.month, d=d.day)


class LedgerModel(QAbstractListModel):
    """가계부 내역을 기간으로 걸러서 보여주는 리스트 모델 (최신 날짜가 위)."""

    DateRole = Qt.ItemDataRole.UserRole + 1
    DateTextRole = Qt.ItemDataRole.UserRole + 2
    CategoryRole = Qt.ItemDataRole.UserRole + 3
    NameRole = Qt.ItemDataRole.UserRole + 4
    AmountRole = Qt.ItemDataRole.UserRole + 5
    AmountTextRole = Qt.ItemDataRole.UserRole + 6
    KindRole = Qt.ItemDataRole.UserRole + 7
    NoteRole = Qt.ItemDataRole.UserRole + 8
    SourceRowRole = Qt.ItemDataRole.UserRole + 9   # Ledger.entries 에서의 번호
    DaySectionRole = Qt.ItemDataRole.UserRole + 10  # 날짜 구분 헤더용
    RuleRole = Qt.ItemDataRole.UserRole + 11        # 고정 규칙이 적어 준 줄이면 그 번호
    SelectedRole = Qt.ItemDataRole.UserRole + 12    # 여러 건 고르기에서 골라졌는가
    PayRole = Qt.ItemDataRole.UserRole + 13         # 결제수단

    _ROLES = {
        DateRole: b"date",
        DateTextRole: b"dateText",
        CategoryRole: b"category",
        NameRole: b"name",
        AmountRole: b"amount",
        AmountTextRole: b"amountText",
        KindRole: b"kind",
        NoteRole: b"note",
        SourceRowRole: b"sourceRow",
        DaySectionRole: b"daySection",
        RuleRole: b"rule",
        SelectedRole: b"selected",
        PayRole: b"pay",
    }

    def __init__(self, ledger: Ledger, parent: QObject | None = None):
        super().__init__(parent)
        self._ledger = ledger
        # 고른 줄 (Ledger.entries 의 번호). Backend 가 가진 집합을 그대로 가리킨다
        self._selection: set[int] = set()
        self._period = ""
        self._query = ""
        self._kind = ""
        self._category = ""
        self._pay = ""
        self._min = 0.0
        self._max = 0.0
        self._sort = "date"          # "date" | "amount"
        self._desc = True
        self._rows: list[int] = []
        self._rebuild()

    def roleNames(self):
        return dict(self._ROLES)

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._rows)):
            return None
        src = self._rows[index.row()]
        e = self._ledger.entries[src]
        if role == self.DateRole:
            return e.date
        if role == self.DateTextRole:
            return _day_text(e.day)
        if role == self.CategoryRole:
            return e.category
        if role == self.NameRole:
            return e.name
        if role == self.AmountRole:
            return e.amount
        if role == self.AmountTextRole:
            return ("+" if e.is_income else "-") + won(e.amount)
        if role == self.KindRole:
            return e.kind
        if role == self.NoteRole:
            return e.note
        if role == self.SourceRowRole:
            return src
        if role == self.DaySectionRole:
            return e.date if self._sort == "date" else ""
        if role == self.RuleRole:
            return e.rule
        if role == self.PayRole:
            return e.pay
        if role == self.SelectedRole:
            return src in self._selection
        return None

    # ---- 갱신 ----
    def _rebuild(self) -> None:
        key = sort_key(self._sort)
        rows = [(key(e), i) for i, e in enumerate(self._ledger.entries)
                if self._ledger.matches(e, self._period, self._query, self._kind,
                                        self._category, self._pay, self._min, self._max)]
        rows.sort(key=lambda t: t[0], reverse=self._desc)
        self._rows = [i for _, i in rows]

    def refresh(self) -> None:
        self.beginResetModel()
        self._rebuild()
        self.endResetModel()

    def set_selection(self, selection: set) -> None:
        """Backend 의 집합을 그대로 들고 있는다 (복사하면 둘이 어긋난다)."""
        self._selection = selection
        self.refresh_selection()

    def refresh_selection(self) -> None:
        """고른 줄 표시만 다시 그린다 (목록을 통째로 새로 만들지 않는다)."""
        if self._rows:
            self.dataChanged.emit(self.index(0), self.index(len(self._rows) - 1),
                                  [self.SelectedRole])

    def visible_sources(self) -> list[int]:
        """지금 보이는 줄들의 Ledger.entries 번호."""
        return list(self._rows)

    def set_ledger(self, ledger: Ledger) -> None:
        self.beginResetModel()
        self._ledger = ledger
        self._rebuild()
        self.endResetModel()

    def set_period(self, period: str) -> None:
        if period != self._period:
            self.beginResetModel()
            self._period = period
            self._rebuild()
            self.endResetModel()

    def set_filters(self, query: str, kind: str, category: str, pay: str = "",
                    min_amount: float = 0.0, max_amount: float = 0.0) -> None:
        want = (query, kind, category, pay, min_amount, max_amount)
        if want != (self._query, self._kind, self._category, self._pay, self._min, self._max):
            self.beginResetModel()
            (self._query, self._kind, self._category, self._pay,
             self._min, self._max) = want
            self._rebuild()
            self.endResetModel()

    def set_sort(self, sort: str, desc: bool) -> None:
        if (sort, desc) != (self._sort, self._desc):
            self.beginResetModel()
            self._sort, self._desc = sort, desc
            self._rebuild()
            self.endResetModel()


def undoable(label: str):
    """이 슬롯이 무언가를 바꿨으면, 바꾸기 전 상태를 되돌리기 더미에 올린다.

    하기 전/후를 견줘서 **정말 바뀐 경우에만** 쌓는다. 이름이 겹쳐 거절된
    '계획에서 가져오기' 처럼 아무 일도 안 일어난 동작으로 더미가 더러워지면,
    Ctrl+Z 를 눌러도 아무 일도 안 일어나는 것처럼 보이기 때문이다.
    """
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(self, *args, **kwargs):
            before = self._ws.to_dict()
            path = self._data_path
            out = fn(self, *args, **kwargs)
            if self._ws.to_dict() != before:
                self._push_undo(label, before, path)
                self._mark_dirty()
            return out
        return wrapper
    return deco


class Backend(QObject):
    """QML 에서 `backend` 이름으로 접근하는 객체."""

    summaryChanged = Signal()
    monthsChanged = Signal()
    targetChanged = Signal()
    basisDateChanged = Signal()
    statusChanged = Signal()
    itemsChanged = Signal()
    dataPathChanged = Signal()
    groupsChanged = Signal()        # 묶어 보기 켜짐/꺼짐, 접힘 상태 변화
    itemFilterChanged = Signal()    # 항목 목록 검색어·검색 범위 변화
    scenariosChanged = Signal()     # 시나리오 추가/삭제/이름/활성 변경
    ledgerChanged = Signal()        # 가계부 내역·기간 변경
    budgetsChanged = Signal()       # 예산만 변경 (가계부 집계는 그대로)
    fixedChanged = Signal()         # 고정 지출·수입 규칙 변경
    undoChanged = Signal()          # 되돌리기 더미 변경
    dirtyChanged = Signal()         # 저장 안 된 변경 유무
    selectionChanged = Signal()     # 가계부에서 고른 줄 변경
    importChanged = Signal()        # 가계부 가져오기 미리보기 변경
    planImportChanged = Signal()    # 계획(항목) 가져오기 미리보기 변경
    saved = Signal(str)        # 저장 완료 (경로)
    exported = Signal(str)     # 엑셀 내보내기 완료 (경로)
    loaded = Signal(str)       # 불러오기 완료 (경로)
    failed = Signal(str)       # 실패 메시지
    ledgerRecorded = Signal(str)   # 계획 → 가계부 기록 성공 (어느 달 며칠에 얼마를)
    languageChanged = Signal()     # 화면 언어 변경 (main.py 가 engine.retranslate 에 잇는다)
    currencyChanged = Signal()     # 통화 변경
    uiRevChanged = Signal()        # 언어·통화가 바뀌어 돈·말 표시를 다시 그려야 함

    def __init__(self, plan: Plan | Workspace | None = None, parent: QObject | None = None):
        super().__init__(parent)
        # 화면 언어: 환경변수 CAPITAL_LANG > 창 설정 ini > 시스템 언어.
        # **데이터를 읽기 전에** 정한다 — 새 계획의 기본 통화가 언어를 따른다.
        self._ui_rev = 0
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        i18n.set_language(i18n.pick_language(
            os.environ.get("CAPITAL_LANG"),
            str(st.value("appearance/language", "") or ""),
            QLocale.system().name()))
        translator.install()
        # 이 실행에서 실제로 불러왔거나 저장한 파일에만 자동 저장한다.
        # (파일이 있다는 것만으로 쓰기 시작하면, 다른 목적으로 Backend 를 만든
        #  코드가 남의 파일을 덮어쓸 수 있다.)
        #
        # **`_load_or_sample()` 보다 먼저 세워야 한다.** 이 줄이 아래쪽에 있었을
        # 때는, 시작할 때 파일을 제대로 열어 `_load_or_sample()` 이 켜 둔 허락을
        # 뒤늦게 도는 이 줄이 **도로 꺼 버렸다**. 그래서 평소 시작 경로에서는
        # 자동 저장이 영영 안 돌았고, 가져온 99건이 '저장 안 됨' 인 채로 떠 있다가
        # 창을 닫으면 사라졌다.
        self._autosave_path_ok = False
        if isinstance(plan, Workspace):
            self._ws = plan
        elif plan is not None:
            self._ws = Workspace([plan])
        else:
            self._ws = self._load_or_sample()
        self._plan = self._ws.plan
        self._sync_currency(emit=False)
        # 저장된 파일·예시의 기간도 상한을 지나게 한다 (손으로 고친 json 포함)
        self._plan.months = capped_months(self._plan.months)
        self._items = ItemListModel(self._plan, self)
        self._ledger_model = LedgerModel(self._ws.ledger, self)
        self._selected: set[int] = set()        # 가계부에서 고른 줄 (entries 번호)
        self._import: list[dict] = []           # 가져오기 미리보기 (아직 넣지 않은 내역)
        self._import_info: dict = {}
        # 고른 파일 경로. 암호가 걸렸을 때 비밀번호를 받아 **다시 읽으려고** 들고 있다.
        # 비밀번호는 들고 있지 않는다 — 슬롯 지역변수로 받아 쓰고 버린다.
        self._import_path: Path | None = None
        self._plan_import_path: Path | None = None
        self._plan_import: list[dict] = []      # 계획 가져오기 미리보기 (아직 넣지 않은 항목)
        self._plan_import_info: dict = {}
        self._ledger_model.set_selection(self._selected)
        self._ledger_year = ""
        self._ledger_month = 0          # 0 = 그 해 전체
        self._ledger_query = ""
        self._ledger_kind = ""          # "" | income | cost
        self._ledger_category = ""      # "" = 전체
        self._ledger_pay = ""           # "" = 전체 (결제수단 거르기)
        self._ledger_day = ""           # 'YYYY-MM-DD' 하루만 보기 ("" = 그 달 전체)
        self._ledger_min = 0.0          # 금액 범위 (0 = 제한 없음)
        self._ledger_max = 0.0
        self._ledger_sort = "date"      # "date" | "amount"
        self._ledger_desc = True        # 큰 것·최신이 위
        self._grouped = GroupedItems(self._items, self)
        self._group_by_category = True
        self._status = ""
        # 한 번 계산한 요약·부족 구간·들어올 돈을 담아 둔다.
        # QML 은 바인딩마다 이 값을 읽으므로 (기간 1개월 바꾸면 summary 만 187번)
        # 계획이 바뀔 때까지는 같은 결과를 돌려준다.
        self._cache: dict = {}
        self._end_text = ""            # 사용자가 직접 친 종료일 (개월 수와 맞는 동안 그대로 보여 준다)
        # 되돌리기: (무엇을 했는지, 그 전 상태, 그때의 파일 경로)
        self._undo: list[tuple[str, dict, Path]] = []
        self._redo: list[tuple[str, dict, Path]] = []
        self.summaryChanged.connect(self._clear_cache)
        self._data_path = Path(DATA_FILE)
        # 저장 안 된 변경이 있는가. 자동 저장은 '이미 저장해 둔 파일이 있을 때' 만 한다
        # (처음 실행에서 예시 데이터를 멋대로 파일로 만들어 두지 않으려고).
        self._dirty = False
        self._saved_at = ""
        self._autosave = True
        # `_autosave_path_ok` 는 맨 위에서 세운다 (`_load_or_sample()` 보다 먼저).
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setSingleShot(True)
        self._autosave_timer.setInterval(self.AUTOSAVE_MS)
        self._autosave_timer.timeout.connect(self._autosave_now)
        # 모델이 바뀌면 요약도 다시 계산되도록 연결
        for sig in (
            self._items.rowsInserted,
            self._items.rowsRemoved,
            self._items.rowsMoved,
            self._items.dataChanged,
            self._items.modelReset,
        ):
            sig.connect(self._emit_summary)

        # 안 쓴 동안 밀린 고정 지출·수입을 적는다. 여태 이것을 하는 곳이
        # `_reset_ledger()`(불러오기·예시)와 `_fixed_touched()`(고정 항목을 건드릴 때)
        # 뿐이어서, **평소 시작 경로(파일 자동 불러오기)에서는 영영 안 적혔다** —
        # 앱을 켜 둔 채 달이 바뀌어도 마찬가지였다. 맨 끝에서 부른다: `_mark_dirty()`
        # 가 `_dirty`·자동 저장 타이머를 쓰므로 그것들이 다 선 뒤여야 한다.
        applied = self._apply_fixed()
        if applied:
            self._ledger_model.refresh()
            self._set_status(tr("고정 항목으로 내역 {n}건을 적었습니다.").format(n=applied))

    def _load_or_sample(self) -> Workspace:
        if DATA_FILE.exists():
            try:
                ws = Workspace.load(DATA_FILE)
                self._autosave_path_ok = True      # 이 파일에서 열었으니 여기에 저장해도 된다
                return ws
            except Exception:
                pass
        return Workspace([sample_plan()])

    def _emit_summary(self, *_args) -> None:
        self._summary_changed()
        self.itemsChanged.emit()

    # ---- 언어·통화 ----
    def _sync_currency(self, emit: bool = True) -> None:
        """작업 공간이 바뀐 뒤(시작·불러오기·되돌리기) 그 파일의 통화를 쓴다.

        통화가 비어 있으면(예시·새 계획) 지금 언어의 기본 통화로 채운다 —
        채워 두어야 저장했다가 다시 열어도 같은 돈으로 읽힌다.
        """
        if self._ws.currency not in i18n.CURRENCY_CODES:
            self._ws.currency = i18n.default_currency()
        if i18n.set_currency(self._ws.currency) and emit:
            self.currencyChanged.emit()
            self._refresh_texts()

    def _refresh_texts(self) -> None:
        """언어·통화가 바뀌었다. 파이썬이 만들어 주던 글자(돈·분류 이름)를 다시 읽게 한다.

        QML 의 qsTr 은 engine.retranslate() 가 고치지만, `backend.won(x)` 처럼
        파이썬이 만든 글자는 인자가 그대로면 다시 부르지 않는다. 그래서
        `backend.won(x, backend.uiRev)` 로 uiRev 를 물려 두고 여기서 올린다.
        모델은 줄을 그대로 두고 다시 읽게만 한다 (모든 줄 dataChanged).
        """
        self._ui_rev += 1
        self._cache.clear()
        self.uiRevChanged.emit()
        for m in (self._items, self._ledger_model):     # GroupedItems 는 이것을 따라간다
            n = m.rowCount()
            if n:
                m.dataChanged.emit(m.index(0, 0), m.index(n - 1, 0), [])
        self._summary_changed()
        self.itemsChanged.emit()
        self.scenariosChanged.emit()
        self.ledgerChanged.emit()
        self.budgetsChanged.emit()
        self.fixedChanged.emit()

    @Property(int, notify=uiRevChanged)
    def uiRev(self) -> int:
        return self._ui_rev

    @Property(str, notify=languageChanged)
    def language(self) -> str:
        return i18n.language()

    @Property(str, notify=currencyChanged)
    def currency(self) -> str:
        return i18n.currency()

    @Property(str, notify=uiRevChanged)
    def currencyUnit(self) -> str:
        """금액 입력칸 옆 단위 ('원', '円', '$'…). 언어·통화를 따른다."""
        return i18n.unit()

    @Property("QVariantList", constant=True)
    def languages(self) -> list[dict]:
        """메뉴에 보일 언어들: [{code, name}] (이름은 그 말로 쓴 것)."""
        return [{"code": c, "name": n} for c, n in i18n.LANGUAGES]

    @Property("QVariantList", constant=True)
    def currencies(self) -> list[dict]:
        """메뉴에 보일 통화들: [{code, symbol}]."""
        return [{"code": c, "symbol": s} for c, s in i18n.CURRENCIES]

    # ---- 환율 (시나리오마다) ----
    ratesChanged = Signal()

    def _after_rates(self) -> None:
        """환율·통화가 바뀌었다 — 숫자와 항목 줄을 다시 그린다."""
        self._summary_changed()
        self._items.refresh_all()
        self.ratesChanged.emit()

    @Property("QVariantList", notify=ratesChanged)
    def rates(self) -> list[dict]:
        """환율 창의 줄: 기준 통화를 뺀 통화마다
        [{code, symbol, rate(0 = 안 정함), used(그 통화를 쓰는 항목 수)}]."""
        used: dict[str, int] = {}
        for it in self._plan.items:
            if it.currency:
                used[it.currency] = used.get(it.currency, 0) + 1
        return [{"code": c, "symbol": s, "rate": float(self._plan.rates.get(c, 0.0)),
                 "used": used.get(c, 0)}
                for c, s in i18n.CURRENCIES if c != self._ws.currency]

    @Property(int, notify=ratesChanged)
    def unratedCount(self) -> int:
        """환율이 없어 계산에서 빠진 항목 수 (경고용)."""
        return len(self._plan.unrated)

    @Slot(str, float)
    @undoable("환율 바꾸기")
    def setRate(self, code: str, rate: float) -> None:
        """이 시나리오의 환율: 1 code = rate (기준 통화). 0 이하면 지운다."""
        code = (code or "").strip().upper()
        if code not in i18n.CURRENCY_CODES or code == self._ws.currency:
            return
        rate = float(rate or 0)
        if rate > 0:
            if self._plan.rates.get(code) == rate:
                return
            self._plan.rates[code] = rate
            self._set_status(tr("환율: 1 {cur} = {rate}").format(cur=code, rate=won(rate)))
        else:
            if code not in self._plan.rates:
                return
            del self._plan.rates[code]
            self._set_status(tr("{cur} 환율을 지웠습니다").format(cur=code))
        self._after_rates()

    @Slot(str, result=float)
    def rateOf(self, code: str) -> float:
        """1 code 가 기준 통화로 얼마인가 (기준 통화면 1, 안 정했으면 0)."""
        code = (code or "").strip().upper()
        if not code or code == self._ws.currency:
            return 1.0
        return float(self._plan.rates.get(code, 0.0) or 0.0)

    @Slot(int, str, result=bool)
    @undoable("항목 통화 바꾸기")
    def setItemCurrency(self, row: int, code: str) -> bool:
        """항목 하나만 다른 통화로 (기준 통화 전체를 바꾸는 setCurrency 와 다르다).

        두 통화의 환율을 다 알면 **금액도 환산**한다 — 1,380,000원 → $1,000.
        하나라도 모르면 숫자는 그대로 두고 통화만 바꾼 뒤 환율을 넣으라고 알린다."""
        items = self._plan.items
        if not (0 <= row < len(items)):
            return False
        code = (code or "").strip().upper()
        target = "" if code in ("", self._ws.currency) else code
        if target and target not in i18n.CURRENCY_CODES:
            return False
        it = items[row]
        if it.currency == target:
            return False
        old_r, new_r = self._plan.rate_for(it.currency), self._plan.rate_for(target)
        label = target or self._ws.currency
        if old_r and new_r:
            new = it.converted(old_r / new_r)          # 금액 칸을 모두 환산한 사본
            new.currency = target
            self._items.update(row, new)
            with i18n.using_currency(target):
                amount = won(new.amount)
            self._set_status(tr("'{name}' → {cur}  ({amount})").format(
                name=it.name, cur=label, amount=amount))
        else:
            it.currency = target
            self._items.update(row, it)
            self._set_status(tr("'{name}' 의 통화를 {cur} 로 바꿨습니다. 환율이 없어 금액은 그대로입니다 — "
                                "설정 → 환율에서 넣으세요.").format(name=it.name, cur=label))
        self._after_rates()
        return True

    @Slot(int, result=str)
    def itemCurrency(self, row: int) -> str:
        items = self._plan.items
        return items[row].currency if 0 <= row < len(items) else ""

    @Slot(str, int, result=str)
    @Slot(str, result=str)
    def unitOf(self, code: str, _rev: int = 0) -> str:
        """금액 칸 옆 단위 글자. 비우면 기준 통화."""
        return i18n.unit(code or None)

    @Slot(float, str, int, result=str)
    @Slot(float, str, result=str)
    def wonIn(self, v: float, code: str, _rev: int = 0) -> str:
        """그 통화로 적은 돈. 비우면 기준 통화 (won 과 같다)."""
        with i18n.using_currency(code):
            return won(v)

    @Slot(str)
    def setLanguage(self, code: str) -> None:
        """화면 언어를 바꾸고 창 설정에 적어 둔다.

        **언어만 바꾼다** — 통화(기준 통화·항목 통화)는 건드리지 않는다. 한국 사람이
        영어 화면을 써도 돈은 원화일 수 있고, 해외 수입은 항목마다 통화를 고른다."""
        if not i18n.set_language(code):
            return
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        st.setValue("appearance/language", i18n.language())
        st.sync()
        self.languageChanged.emit()
        self._refresh_texts()

    @Slot(str)
    @undoable("통화 바꾸기")
    def setCurrency(self, code: str) -> None:
        """통화를 바꾼다. 숫자는 그대로 두고 표시만 바뀐다 (환율 계산은 하지 않는다).
        통화는 계획 파일에 적힌다."""
        code = (code or "").strip().upper()
        if code not in i18n.CURRENCY_CODES or code == self._ws.currency:
            return
        self._ws.currency = code
        self._ws.normalize_currencies()
        self._sync_currency()
        self._after_rates()

    @Slot(str, int, result=str)
    @Slot(str, result=str)
    def tr(self, source: str, _rev: int = 0) -> str:
        """파이썬이 넘겨준 이름(분류 등)을 보일 때 옮긴다. QML 에서는
        `backend.tr(name, backend.uiRev)` 처럼 uiRev 를 물려 부른다 — 언어가
        바뀌면 uiRev 가 올라 바인딩이 다시 돈다."""
        return i18n.tr(source)

    @Slot(str, int, result=str)
    @Slot(str, result=str)
    def shown(self, name: str, _rev: int = 0) -> str:
        """저장된 시나리오·장 이름을 보일 때 (i18n.shown). 고르기·비교에는 원래 이름을 쓴다."""
        return i18n.shown(name)

    def _set_status(self, text: str) -> None:
        self._status = text
        self.statusChanged.emit()

    # ------------------------------------------------------------ 프로퍼티
    @Property(QObject, constant=True)
    def items(self) -> ItemListModel:
        return self._items

    @Property(int, notify=itemsChanged)
    def offCount(self) -> int:
        """꺼 둔 항목 수 (계산에서 빠져 있다)."""
        return self._plan.off_count

    @Property(int, notify=itemsChanged)
    def itemCount(self) -> int:
        return len(self._plan.items)

    # ---- 분류별 묶어 보기 ----
    @Property(QObject, constant=True)
    def groupedItems(self) -> GroupedItems:
        return self._grouped

    def _get_group_by(self) -> bool:
        return self._group_by_category

    def _set_group_by(self, v: bool) -> None:
        v = bool(v)
        if v != self._group_by_category:
            self._group_by_category = v
            if not v:
                self._grouped.expand_all()
            self._grouped.set_grouped(v)
            self.groupsChanged.emit()

    groupByCategory = Property(bool, _get_group_by, _set_group_by, notify=groupsChanged)

    # ---- 항목 목록 검색 ----
    #
    # 장과 같은 성격이다 — **보기만 거르고 계산은 전부 센다.** 검색 중에도 순
    # 자본·요약·그래프는 열여섯 개를 다 세므로, 숫자가 안 변하는 것이 맞다.
    # (분류 머리줄의 합계만 걸러진 것을 센다 — 그 줄은 '지금 보이는 것' 의 요약이다.)
    ITEM_SCOPES: list[tuple[str, str]] = [("all", "전체"), ("name", "이름"), ("category", "분류")]

    @Property("QVariantList", constant=True)
    def itemScopeNames(self) -> list[str]:
        """검색칸 앞 고르개에 세울 이름들 (ITEM_SCOPES 와 **차례가 같다**)."""
        return [label for _, label in Backend.ITEM_SCOPES]

    def _get_item_query(self) -> str:
        return self._grouped.query

    def _set_item_query(self, text: str) -> None:
        if (text or "") != self._grouped.query:
            self._grouped.set_query(text)
            self.itemFilterChanged.emit()

    itemQuery = Property(str, _get_item_query, _set_item_query, notify=itemFilterChanged)

    def _get_item_scope(self) -> int:
        """고르개의 차례 번호 (QML 이 ComboBox 에 바로 꽂는다)."""
        for i, (key, _) in enumerate(Backend.ITEM_SCOPES):
            if key == self._grouped.scope:
                return i
        return 0

    def _set_item_scope(self, index: int) -> None:
        i = int(index)
        if not (0 <= i < len(Backend.ITEM_SCOPES)):
            return
        key = Backend.ITEM_SCOPES[i][0]
        if key != self._grouped.scope:
            self._grouped.set_scope(key)
            self.itemFilterChanged.emit()

    itemScope = Property(int, _get_item_scope, _set_item_scope, notify=itemFilterChanged)

    @Property(int, notify=itemFilterChanged)
    def visibleItemCount(self) -> int:
        """지금 목록에 보이는 줄 수. 거르는 것이 없으면 itemCount 와 같다."""
        return self._grouped.rowCount()

    @Slot()
    def clearItemQuery(self) -> None:
        if self._grouped.query:
            self._grouped.set_query("")
            self.itemFilterChanged.emit()

    # ---- 장(페이지) ----
    #
    # 엑셀 시트처럼 항목을 나눠 담는 묶음이다. **계산에는 모든 장이 들어간다** —
    # 통째로 견주는 것은 시나리오가 하고, 장은 눈으로 나눠 보는 것이다.
    pagesChanged = Signal()

    @Property("QVariantList", notify=pagesChanged)
    def pages(self) -> list[str]:
        return self._plan.page_list()

    @Property("QVariantList", notify=pagesChanged)
    def pageCounts(self) -> list[int]:
        """장마다 항목이 몇 개인지 (탭에 작게 적는다). pages 와 같은 순서."""
        return [len(self._plan.items_on(p)) for p in self._plan.page_list()]

    def _get_active_page(self) -> str:
        return self._grouped.page

    def _set_active_page(self, page: str) -> None:
        page = (page or "").strip()
        if page and page not in self._plan.page_list():
            return
        if page != self._grouped.page:
            self._grouped.set_page(page)
            self.pagesChanged.emit()

    activePage = Property(str, _get_active_page, _set_active_page, notify=pagesChanged)

    @Slot(str, result=bool)
    @Slot(result=bool)
    @undoable("장 추가")
    def addPage(self, name: str = "") -> bool:
        """새 장을 만들고 그 장을 편다. 이름이 겹치면 뒤에 숫자를 붙인다."""
        base = (name or tr("새 장")).strip() or tr("새 장")
        have = set(self._plan.page_list())
        page = base
        n = 2
        while page in have:
            page = f"{base} {n}"
            n += 1
        self._plan.pages.append(page)
        self._mark_dirty()
        self._grouped.set_page(page)
        self.pagesChanged.emit()
        self._set_status(tr("장 추가: {page}").format(page=page))
        return True

    @Slot(str, str, result=bool)
    @undoable("장 이름 변경")
    def renamePage(self, old: str, new: str) -> bool:
        """장 이름 바꾸기. 그 장에 있던 항목도 함께 따라간다."""
        old, new = (old or "").strip(), (new or "").strip()
        if not old or not new or old == new:
            return False
        if new in self._plan.page_list():
            self._set_status(tr("'{page}' 은 이미 있는 장입니다.").format(page=new))
            return False
        if old == self._plan.first_page():
            # 첫 장은 이름표만 갈아 끼운다 (그 장의 항목은 page 가 빈 값이다)
            self._plan.page_title = "" if new == PAGE_DEFAULT else new
            for it in self._plan.items:
                if it.page == old:
                    it.page = ""
        else:
            self._plan.pages = [new if p == old else p for p in self._plan.pages]
            for it in self._plan.items:
                if it.page == old:
                    it.page = new
        self._mark_dirty()
        if self._grouped.page == old:
            self._grouped.set_page(new)
        self._items.refresh_all()
        self.pagesChanged.emit()
        self._set_status(tr("장 이름: {old} → {new}").format(old=old, new=new))
        return True

    @Slot(str, result=bool)
    @undoable("장 삭제")
    def removePage(self, page: str) -> bool:
        """장을 지운다. **항목은 지우지 않고** 첫 장으로 옮긴다.

        장은 보기 묶음이므로, 장을 지웠다고 계획에서 돈이 사라지면 안 된다.
        """
        page = (page or "").strip()
        # 첫 장은 지울 수 없다 — 지운 항목이 돌아갈 자리가 하나는 있어야 한다
        if not page or page == self._plan.first_page() or page not in self._plan.page_list():
            return False
        moved = 0
        for it in self._plan.items:
            if it.page == page:
                it.page = ""
                moved += 1
        self._plan.pages = [p for p in self._plan.pages if p != page]
        self._mark_dirty()
        if self._grouped.page == page:
            self._grouped.set_page(self._plan.first_page())
        self._items.refresh_all()
        self.pagesChanged.emit()
        self._set_status(tr("장 삭제: {page}").format(page=page)
                         + (" " + tr("(항목 {n}개는 '{page}' 으로)").format(
                             n=moved, page=self._plan.first_page()) if moved else ""))
        return True

    @Slot(int, str, result=bool)
    @undoable("장 옮기기")
    def setItemPage(self, row: int, page: str) -> bool:
        """항목 하나를 다른 장으로 옮긴다 (숫자는 하나도 바뀌지 않는다)."""
        if not (0 <= row < len(self._plan.items)):
            return False
        page = (page or "").strip()
        if page and page not in self._plan.page_list():
            return False
        it = self._plan.items[row]
        new = "" if page in ("", self._plan.first_page()) else page
        if it.page == new:
            return False
        it.page = new
        self._mark_dirty()
        self._items.refresh_all()
        self.pagesChanged.emit()
        self._set_status(tr("'{name}' → {page} 장").format(
            name=it.name, page=page or self._plan.first_page()))
        return True

    @Slot(int, result=int)
    def sourceRowAt(self, visible_row: int) -> int:
        """목록에서 보이는 N번째 줄이 원본에서 몇 번째인지. 없으면 -1.

        삭제·순서 변경처럼 되돌릴 수 없는 동작은 저장해 둔 번호 대신 이걸로 그 자리에서 확인한다.
        """
        idx = self._grouped.index(visible_row, 0)
        if not idx.isValid():
            return -1
        return self._grouped.mapToSource(idx).row()

    @Slot(int)
    def toggleGroup(self, cat_index: int) -> None:
        self._grouped.toggle(cat_index)
        self.groupsChanged.emit()

    @Slot(int, result=bool)
    def isGroupCollapsed(self, cat_index: int) -> bool:
        return self._grouped.is_collapsed(cat_index)

    @Slot(str, result="QVariantMap")
    def groupSummary(self, category_name: str) -> dict:
        """분류 이름 → {count, total(금액 합), monthly(월 환산 합), catIndex}."""
        try:
            cat = Category(category_name)
        except ValueError:
            return {"count": 0, "total": 0.0, "monthly": 0.0, "catIndex": -1, "group": ""}
        basis = self._plan.basis
        first = self._plan.first_page()
        # 지금 목록에 **보이는** 것만 센다 (장·검색어). 잣대는 프록시가 쥐고 있다
        all_items = [i for i in self._plan.items
                     if i.category == cat
                     and self._grouped.accepts(i.name, cat.value, i.page or first)]
        # 합계는 켜진 것만, 기준 통화로 바꿔서 (환율이 없는 항목은 계산처럼 뺀다)
        items = [c for c in (self._plan.in_base(i) for i in all_items if i.active) if c is not None]
        monthly = 0.0
        for it in items:
            net = it.monthly_net_at(0, basis)
            if it.category == Category.LOAN and it.include_principal:
                net -= it.regular_repay_at(0, basis)
            monthly += net
        return {
            "count": len(all_items),
            "off": sum(1 for i in all_items if not i.active),
            "total": sum(i.amount for i in items),
            "monthly": monthly,
            "catIndex": CATEGORY_LIST.index(cat),
            "group": group_of(cat),
        }

    # ---- 시나리오 ----
    @Property("QVariantList", notify=scenariosChanged)
    def scenarioNames(self) -> list[str]:
        return self._ws.names()

    @Property(int, notify=scenariosChanged)
    def scenarioCount(self) -> int:
        return len(self._ws.plans)

    def _get_active_scenario(self) -> int:
        return self._ws.active

    def _set_active_scenario(self, i: int) -> None:
        i = int(i)
        if 0 <= i < len(self._ws.plans) and i != self._ws.active:
            self._ws.active = i
            self._mark_dirty()                 # 어느 시나리오를 보고 있었는지도 파일에 들어간다
            self._replace_plan(self._ws.plan)
            self._set_status(tr("시나리오 전환: {name}").format(name=self._ws.plan.name))

    activeScenario = Property(int, _get_active_scenario, _set_active_scenario, notify=scenariosChanged)

    @Slot()
    @Slot(str)
    @undoable("시나리오 추가")
    def addScenario(self, name: str = "") -> None:
        """빈 시나리오를 추가하고 활성화. 기간·목표·기준일은 현재 것을 이어받는다."""
        p = self._ws.add(name)
        self._replace_plan(p)
        self._set_status(tr("시나리오 추가: {name}").format(name=p.name))

    @Slot()
    @undoable("시나리오 복제")
    def duplicateScenario(self) -> None:
        """현재 시나리오를 복제하고 복제본을 활성화."""
        p = self._ws.duplicate()
        self._replace_plan(p)
        self._set_status(tr("시나리오 복제: {name}").format(name=p.name))

    @Slot(int)
    @undoable("시나리오 삭제")
    def removeScenario(self, index: int) -> None:
        name = self._ws.plans[index].name if 0 <= index < len(self._ws.plans) else ""
        if not self._ws.remove(index):
            self.failed.emit(tr("시나리오는 최소 1개 있어야 합니다."))
            return
        self._replace_plan(self._ws.plan)
        self._set_status(tr("시나리오 삭제: {name}").format(name=name))

    @Slot(int, str)
    @undoable("시나리오 이름 바꾸기")
    def renameScenario(self, index: int, name: str) -> None:
        if self._ws.rename(index, name):
            self.scenariosChanged.emit()
            self._set_status(tr("시나리오 이름 변경: {name}").format(name=name.strip()))

    def _goal_text(self, plan: Plan) -> str:
        s = plan.summary()
        m = s.goal_month()
        if plan.target <= 0:
            return tr("목표 없음")
        if m is None:
            return tr("도달 불가")
        if m == 0:
            return tr("이미 달성")
        d = add_months(plan.basis, m)
        return tr("{y}년 {m}월").format(y=d.year, m=d.month) + " (" + tr("{n}개월").format(n=m) + ")"

    @Slot(int, result="QVariantList")
    def compareTrends(self, horizon: int) -> list[dict]:
        """모든 시나리오의 0..horizon 개월 순 자본. [{index, name, active, values, goalMonth}]"""
        key = f"cmp{max(1, horizon)}"
        if key in self._cache:
            return self._cache[key]
        out = []
        for i, p in enumerate(self._ws.plans):
            gm = p.summary().goal_month() if p.target > 0 else None
            out.append({
                "index": i,
                "name": p.name,
                "active": i == self._ws.active,
                "values": p.net_series(max(1, horizon)),
                "goalMonth": -1 if gm is None else gm,
            })
        self._cache[key] = out
        return out

    @Slot(result="QVariantList")
    def compareRows(self) -> list[dict]:
        """비교표: 현재 시나리오의 기간(N개월) 기준으로 모든 시나리오를 나란히.
        [{index, name, active, net, diff, monthlyNet, target, goalText}]"""
        if "rows" in self._cache:
            return self._cache["rows"]
        n = max(0, self._plan.months)
        base = self._plan.net_at(n)
        rows = []
        for i, p in enumerate(self._ws.plans):
            net = p.net_at(n)
            rows.append({
                "index": i,
                "name": p.name,
                "active": i == self._ws.active,
                "net": net,
                "diff": net - base,
                "monthlyNet": p.monthly_income_at(0) - p.monthly_cost_at(0),
                "target": p.target,
                "goalText": self._goal_text(p),
            })
        self._cache["rows"] = rows
        return rows

    @Property(str, notify=statusChanged)
    def status(self) -> str:
        return self._status

    @Property(str, notify=dataPathChanged)
    def dataPath(self) -> str:
        """현재 저장/불러오기에 쓰는 파일의 전체 경로."""
        return str(self._data_path)

    @Property(str, notify=dataPathChanged)
    def dataDirUrl(self) -> str:
        """파일 대화상자 시작 폴더 (file:// URL)."""
        return QUrl.fromLocalFile(str(self._data_path.parent)).toString()

    @staticmethod
    def _to_path(url_or_path: str) -> Path:
        u = QUrl(url_or_path)
        if u.isLocalFile():
            return Path(u.toLocalFile())
        return Path(url_or_path)

    @Property(str, constant=True)
    def noticesUrl(self) -> str:
        """오픈소스 라이선스 고지 파일의 주소. 없으면 빈 문자열.

        `packaging/build.ps1` 이 빌드한 exe 옆에 `THIRD_PARTY_NOTICES.txt` 를
        만든다. 소스에서 돌릴 때는 마지막으로 빌드한 `dist/CapitalCalc/` 것을 본다.
        """
        if getattr(sys, "frozen", False):
            base = Path(sys.executable).resolve().parent
        else:
            base = Path(__file__).resolve().parent.parent / "dist" / "CapitalCalc"
        f = base / "THIRD_PARTY_NOTICES.txt"
        return f.as_uri() if f.exists() else ""

    @Property(str, constant=True)
    def version(self) -> str:
        """판 번호 (화면 위쪽에 작게 보여 준다)."""
        from . import __version__

        return __version__

    # ---- 별점 부탁 ----
    # 창 상태 ini 의 [review] 에 적는다 — 재무 데이터가 아니고 '저장 안 됨' 도 안 붙는다.
    #   launches  켠 횟수          first  처음 켠 날 (YYYY-MM-DD)
    #   state     "" | later | done | never
    #   nextAt    later 일 때 다시 물어볼 켠 횟수
    @Slot(result=bool)
    def noteLaunch(self) -> bool:
        """앱을 한 번 켰다고 적고, 지금 별점을 물어봐도 되는지 돌려준다.

        main.py 가 **진짜로 켰을 때만**(두 번 뜨기를 막는 자리를 잡은 실행) 부른다 —
        테스트·스크린샷 실행은 세지 않는다."""
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        today = date.today()
        try:
            launches = int(st.value("review/launches", 0)) + 1
        except (TypeError, ValueError):
            launches = 1
        first = parse_date(str(st.value("review/first", "") or ""))
        if first is None:
            first = today
            st.setValue("review/first", today.isoformat())
        st.setValue("review/launches", launches)
        st.sync()
        try:
            next_at = int(st.value("review/nextAt", 0))
        except (TypeError, ValueError):
            next_at = 0
        state = str(st.value("review/state", "") or "")
        return store_installed() and review_due(launches, first, today, state, next_at)

    @Property(str, constant=True)
    def reviewUrl(self) -> str:
        """Microsoft Store 앱의 '별점 쓰기' 화면을 바로 여는 주소."""
        return f"ms-windows-store://review/?ProductId={STORE_PRODUCT_ID}"

    @Slot(str)
    def answerReview(self, choice: str) -> None:
        """별점 부탁에 어떻게 답했는지 적는다.

        rate → done (다시 안 묻는다) · never → never · 그 밖(later, 창을 그냥 닫음) →
        REVIEW_LATER_LAUNCHES 번 더 켠 뒤 한 번 더 묻는다."""
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        if choice == "rate":
            st.setValue("review/state", "done")
        elif choice == "never":
            st.setValue("review/state", "never")
        else:
            try:
                launches = int(st.value("review/launches", 0))
            except (TypeError, ValueError):
                launches = 0
            st.setValue("review/state", "later")
            st.setValue("review/nextAt", launches + REVIEW_LATER_LAUNCHES)
        st.sync()

    @Property("QVariantList", constant=True)
    def categories(self) -> list[str]:
        """2차 분류 이름들 — **번호(cat_index) 순서**다 (사람이 보는 순서가 아니다)."""
        return [c.value for c in CATEGORY_LIST]

    @Slot(result="QVariantList")
    def categoryChoices(self) -> list[dict]:
        """분류 고르는 목록을 1차 → 2차 두 단으로.

        [{index, label, group, first}] — index 는 addItem 이 받는 번호(cat_index)이고,
        줄 순서는 1차 순서다. first 가 켜진 줄 위에 1차 이름을 얹으면 두 단이 된다.
        번호와 줄 번호가 다르므로 팝업은 반드시 index 를 보고 말해야 한다.
        """
        out = []
        for group, cats in CATEGORY_TREE.items():
            for n, cat in enumerate(cats):
                out.append({"index": CATEGORY_LIST.index(cat), "label": cat.value,
                            "group": group, "first": n == 0})
        return out

    def _get_months(self) -> int:
        return self._plan.months

    def _set_months(self, v: int) -> None:
        v = capped_months(v)
        if v != self._plan.months:
            self._plan.months = v
            self._end_text = ""            # 슬라이더로 바꿨으니 기억해 둔 종료일은 버린다
            self._items.refresh_all()      # 목록의 'N개월 후 …' 표시가 기간을 따라간다
            self.monthsChanged.emit()
            self._mark_dirty()
            self._summary_changed()

    months = Property(int, _get_months, _set_months, notify=monthsChanged)

    @Property(int, constant=True)
    def maxMonths(self) -> int:
        """기간 칸이 쓰는 상한. 막는 것은 `_set_months` 지, 화면이 아니다."""
        return MAX_MONTHS

    def _get_end_date(self) -> str:
        """기간의 끝 날짜. 직접 친 날짜가 있으면 그대로, 아니면 기준일에서 months 개월 뒤."""
        if self._end_text:
            d = parse_date(self._end_text)
            if d and month_offset(self._plan.basis, d) == self._plan.months:
                return self._end_text          # 친 날짜가 지금 기간과 맞으면 그대로
        return add_months(self._plan.basis, self._plan.months).isoformat()

    def _set_end_date(self, v: str) -> None:
        """끝 날짜로 기간을 정한다 (개월 수를 거꾸로 계산). 친 날짜는 그대로 기억한다."""
        d = parse_date(v)
        if d is None:
            return
        # 상한을 넘기는 날짜는 상한까지만 받는다. 여기서 안 자르면 `self.months`
        # 가 잘라도 **값이 안 바뀌어 신호가 안 나가고**, 칸에는 친 날짜가 그대로
        # 남는다 (`_get_end_date` 는 그 날짜를 안 쓰는데도).
        months = capped_months(month_offset(self._plan.basis, d))
        if months == self._plan.months:
            self._end_text = d.isoformat()
            self._mark_dirty()
            self._summary_changed()         # 개월 수는 그대로여도 보여 줄 날짜가 바뀐다
        else:
            self.months = months               # 여기서 _end_text 를 비우므로
            self._end_text = d.isoformat()     # 친 날짜는 그 뒤에 기억한다

    # 기준일이 바뀌어도 끝 날짜가 달라지므로 summaryChanged 로 알린다 (둘 다에서 올라온다)
    endDate = Property(str, _get_end_date, _set_end_date, notify=summaryChanged)

    @Property(str, notify=summaryChanged)
    def endDateText(self) -> str:
        """'2029년 1월' — 기간 옆에 곁들여 보여 준다."""
        return self._month_text(self._plan.months)

    def _get_target(self) -> float:
        return self._plan.target

    def _set_target(self, v: float) -> None:
        v = max(0.0, float(v))
        if v != self._plan.target:
            self._plan.target = v
            self.targetChanged.emit()
            self._mark_dirty()
            self._summary_changed()

    target = Property(float, _get_target, _set_target, notify=targetChanged)

    def _get_basis_date(self) -> str:
        return self._plan.start_date

    def _set_basis_date(self, v: str) -> None:
        d = parse_date(v)
        if d is None:
            self.basisDateChanged.emit()      # 잘못된 입력: 화면을 원래 값으로 되돌리기 위해 신호만
            return
        iso = d.isoformat()
        if iso != self._plan.start_date:
            self._plan.start_date = iso
            self.basisDateChanged.emit()
            self._items.refresh_all()
            self._mark_dirty()
            self._summary_changed()

    basisDate = Property(str, _get_basis_date, _set_basis_date, notify=basisDateChanged)

    @Slot(str, result=bool)
    def isValidDate(self, v: str) -> bool:
        return v.strip() == "" or parse_date(v) is not None

    def _clear_cache(self) -> None:
        """계획이 바뀌었으니 담아 둔 계산 결과를 버린다 (summaryChanged 가 올 때마다)."""
        self._cache.clear()

    def _summary_changed(self) -> None:
        """요약이 달라졌다고 알린다. **알리기 전에** 담아 둔 계산을 버린다.

        QML 바인딩은 알림을 받는 그 자리에서 값을 다시 읽는데, QML 쪽 연결이
        파이썬 슬롯(_clear_cache)보다 먼저 불릴 수 있다. 그러면 캐시가 아직
        남아 있어 바뀌기 전 숫자를 그대로 읽어 간다 — 항목을 껐는데 요약은
        그대로인 것처럼 보였던 게 이것이다.
        """
        self._cache.clear()
        self.summaryChanged.emit()

    def _cached(self, key: str, make):
        v = self._cache.get(key)
        if v is None:
            v = self._cache[key] = make()
        return v

    # 요약 값들 (전부 summaryChanged 로 갱신)
    def _s(self):
        return self._cached("summary", self._plan.summary)

    def _sf(self):
        return self._cached("shortfall", self._plan.shortfall)

    def _pending(self):
        return self._cached("pending", self._plan.pending_inflows)

    def _series(self, upto: int) -> list[float]:
        """0..upto 개월 순 자본. 한 번 구해 두고 모자랄 때만 더 멀리까지 다시 구한다."""
        s = self._cache.get("series")
        if s is None or len(s) <= upto:
            s = self._cache["series"] = self._plan.net_series(max(upto, self._plan.months, 36))
        return s

    @Property(float, notify=summaryChanged)
    def capital(self) -> float:
        return self._s().capital

    def _get_inflation(self) -> float:
        return self._plan.inflation

    def _set_inflation(self, v: float) -> None:
        v = max(0.0, min(30.0, float(v or 0)))
        if v != self._plan.inflation:
            self._plan.inflation = v
            self._mark_dirty()
            self._summary_changed()

    inflation = Property(float, _get_inflation, _set_inflation, notify=summaryChanged)

    # ---- 목표 (중간 목표 + 최종) ----
    @Property("QVariantList", notify=summaryChanged)
    def goalRows(self) -> list[dict]:
        """목표 사다리. [{name, amount, final, reached, progress, gap, month, dateText}]

        month 는 그 금액에 처음 닿는 개월 (못 닿으면 -1). 기간 안이면 그대로,
        기간을 넘겨서 닿으면 '기간 뒤' 라는 뜻으로 함께 보여 준다.
        """
        net_now = self._s().net_at(0)
        rows = []
        for g in self._plan.goal_list():
            amount = g["amount"]
            m = self._plan.first_month_reaching(amount)
            rows.append({
                "name": g["name"], "amount": amount, "final": g["final"],
                "progress": (net_now / amount) if amount > 0 else 1.0,
                "gap": net_now - amount,
                "reached": m is not None and m <= 0,
                "month": -1 if m is None else m,
                "dateText": "" if m is None else self._month_text(m),
                "inPeriod": m is not None and m <= self._plan.months,
            })
        return rows

    @Property("QVariantList", notify=summaryChanged)
    def goalAmounts(self) -> list[float]:
        """그래프에 선으로 그릴 중간 목표 금액 (최종 목표는 따로 그린다)."""
        return [g["amount"] for g in self._plan.goal_list() if not g["final"]]

    @Property(int, notify=summaryChanged)
    def goalCount(self) -> int:
        return len(self._plan.goals)

    @Slot(str, float)
    @undoable("중간 목표 추가")
    def addGoal(self, name: str, amount: float) -> None:
        amount = max(0.0, float(amount or 0))
        if amount <= 0:
            self.failed.emit(tr("목표 금액을 넣어 주세요."))
            return
        self._plan.goals.append({"name": (name or "").strip() or "중간 목표", "amount": amount})
        self._summary_changed()
        self._set_status(tr("중간 목표 추가: {amount}").format(amount=won(amount)))

    @Slot(int, str, float)
    @undoable("중간 목표 수정")
    def updateGoal(self, index: int, name: str, amount: float) -> None:
        if not (0 <= index < len(self._plan.goals)):
            return
        amount = max(0.0, float(amount or 0))
        if amount <= 0:
            self.failed.emit(tr("목표 금액을 넣어 주세요."))
            return
        self._plan.goals[index] = {"name": (name or "").strip() or "중간 목표", "amount": amount}
        self._summary_changed()

    @Slot(int)
    @undoable("중간 목표 삭제")
    def removeGoal(self, index: int) -> None:
        if 0 <= index < len(self._plan.goals):
            gone = self._plan.goals.pop(index)
            self._summary_changed()
            self._set_status(tr("중간 목표 삭제: {name}").format(name=gone.get('name', '')))

    @Property("QVariantList", notify=summaryChanged)
    def goalEditRows(self) -> list[dict]:
        """목표 관리 팝업용 — 중간 목표만, 적어 둔 차례 그대로."""
        return [{"index": i, "name": str(g.get("name") or ""),
                 "amount": float(g.get("amount", 0) or 0)}
                for i, g in enumerate(self._plan.goals)]

    @Property(float, notify=summaryChanged)
    def netReal(self) -> float:
        """기간 끝의 순 자본을 **지금 돈** 으로 환산한 값 (물가 0 이면 그대로)."""
        return self._plan.real_value(self._s().net)

    @Property(float, notify=summaryChanged)
    def targetReal(self) -> float:
        """목표 금액도 지금 돈으로 (그 돈이 그때 얼마만큼인지)."""
        return self._plan.real_value(self._plan.target)

    @Property(float, notify=summaryChanged)
    def tiedCapital(self) -> float:
        """지금 보유 자금 가운데 보증금·매매가에 묶여 있는 돈 (자산으로 볼 때만)."""
        return self._plan.tied_capital_at(0)

    @Property(float, notify=summaryChanged)
    def capitalAtEnd(self) -> float:
        """기간이 끝나는 시점의 보유 자금. 적금이 쌓이고 예금 이자가 붙어 지금과 다르다."""
        return self._plan.capital_at(self._plan.months)

    @Property(float, notify=summaryChanged)
    def capitalGrowth(self) -> float:
        """보유 자금이 기간 동안 얼마나 늘었는지 (적금 적립·이자·대출 원금 유입)."""
        return self.capitalAtEnd - self._s().capital

    @Property(float, notify=summaryChanged)
    def onceCost(self) -> float:
        return self._s().once_cost

    @Property(float, notify=summaryChanged)
    def onceIncome(self) -> float:
        return self._s().once_income

    @Property(float, notify=summaryChanged)
    def monthlyCost(self) -> float:
        return self._s().monthly_cost

    @Property(float, notify=summaryChanged)
    def monthlyIncome(self) -> float:
        return self._s().monthly_income

    @Property(float, notify=summaryChanged)
    def monthlyNet(self) -> float:
        return self._s().monthly_net

    # ---- 기간을 반영한 월 수지 (기간 중에 시작하는 이자·월세까지 센다) ----
    @Property(float, notify=summaryChanged)
    def avgMonthlyCost(self) -> float:
        return self._s().avg_cost

    @Property(float, notify=summaryChanged)
    def avgMonthlyIncome(self) -> float:
        return self._s().avg_income

    @Property(float, notify=summaryChanged)
    def avgMonthlyNet(self) -> float:
        return self._s().avg_net

    @Property(float, notify=summaryChanged)
    def lastMonthlyCost(self) -> float:
        return self._s().last_cost

    @Property(float, notify=summaryChanged)
    def lastMonthlyIncome(self) -> float:
        return self._s().last_income

    @Property(float, notify=summaryChanged)
    def lastMonthlyNet(self) -> float:
        return self._s().last_net

    @Property(bool, notify=summaryChanged)
    def monthlyVaries(self) -> bool:
        """기간 중에 월 수지가 달라지는가 (달라지면 '지금 → 마지막 달' 을 같이 보여 준다)."""
        return self._s().monthly_varies

    @Property(float, notify=summaryChanged)
    def required(self) -> float:
        return self._s().required

    @Property(float, notify=summaryChanged)
    def periodIncome(self) -> float:
        return self._s().period_income

    @Property(float, notify=summaryChanged)
    def net(self) -> float:
        return self._s().net

    @Property(float, notify=summaryChanged)
    def gap(self) -> float:
        return self._s().gap

    @Property(float, notify=summaryChanged)
    def progress(self) -> float:
        return self._s().progress

    PENDING_LABELS = {"deposit": "돌려받을 보증금", "saving": "만기에 받을 적금", "loan": "받을 대출"}

    @Property("QVariantMap", notify=summaryChanged)
    def pendingInflow(self) -> dict:
        """기간이 끝난 뒤에 들어올 돈 (목표 바에 색을 달리해 이어 붙인다).

        {has, total, count, withNet, shortfall, progress, progressWith,
         groups: [{kind, label, total, count, month, dateText, name, progressTo}]}
        groups 의 progressTo 는 순 자본에 이 종류까지 더했을 때의 달성률이다 (바 구간 끝).
        """
        s = self._s()
        net, target = s.net, self._plan.target

        def frac(v: float) -> float:
            return max(0.0, v / target) if target > 0 else 1.0

        rows = self._pending()
        total = sum(r["amount"] for r in rows)
        if not rows or total <= 0:
            return {"has": False, "total": 0.0, "count": 0, "withNet": net,
                    "shortfall": max(0.0, target - net), "progress": s.progress,
                    "progressWith": s.progress, "groups": []}

        groups = []
        running = net
        for kind in ("deposit", "saving", "loan"):       # 바에 칠하는 순서
            part = [r for r in rows if r["kind"] == kind]
            if not part:
                continue
            part.sort(key=lambda d: d["month"])
            amount = sum(r["amount"] for r in part)
            running += amount
            first = part[0]
            groups.append({
                "kind": kind,
                "label": self.PENDING_LABELS[kind],
                "total": amount,
                "count": len(part),
                "month": first["month"],
                "dateText": self._month_text(first["month"]),
                "name": (first["name"] if len(part) == 1
                         else tr("{name} 외 {n}건").format(name=first["name"], n=len(part) - 1)),
                "progressTo": frac(running),
            })

        with_net = net + total
        return {
            "has": True,
            "total": total,
            "count": len(rows),
            "withNet": with_net,
            "shortfall": max(0.0, target - with_net),
            "progress": s.progress,
            "progressWith": frac(with_net),
            "groups": groups,
        }

    @Property(int, notify=summaryChanged)
    def monthsToGoal(self) -> int:
        """목표까지 추가로 필요한 개월. 이미 달성 0, 도달 불가 -1."""
        m = self._s().months_to_goal()
        return -1 if m is None else m

    # ---- 달성 예측 ----
    @Property(int, notify=summaryChanged)
    def goalMonth(self) -> int:
        """기준일로부터 목표에 처음 닿는 개월 (0 = 이미 달성). 50년 내 불가능이면 -1."""
        m = self._s().goal_month()
        return -1 if m is None else m

    @Property(str, notify=summaryChanged)
    def goalDateText(self) -> str:
        """달성 예상 시점 'YYYY년 M월'. 불가능이면 빈 문자열."""
        m = self._s().goal_month()
        if m is None:
            return ""
        d = add_months(self._plan.basis, m)
        return tr("{y}년 {m}월").format(y=d.year, m=d.month)

    @Property(float, notify=summaryChanged)
    def peakNet(self) -> float:
        """50년 내 순 자본 최댓값 (도달 불가일 때 '최대 얼마까지' 안내용)."""
        # `net_at(m)` 은 0..m-1 개월을 매번 처음부터 더한다. 600 달을 그렇게
        # 물으면 달 × 달 / 2 ≈ 18만 번 × 항목 수 — 예시 계획(항목 10개)에서
        # 1.09초였고, 한눈에 보기가 새로 뜰 때마다 이 값을 읽어 느렸다.
        # 한 번 훑어 쌓는 `_series()` 로 같은 값을 12ms 에 얻는다 (캐시도 된다).
        return max(self._series(self._s().MAX_LOOKAHEAD))

    @Property("QVariantList", notify=summaryChanged)
    def trend(self) -> list[float]:
        # net_at 을 달마다 부르면 제곱으로 는다 — 한 번 훑은 값을 쓴다
        n = self._s().months
        return self._series(n)[:n + 1]

    MILESTONE_MONTHS = (6, 12, 24, 36)

    @Property("QVariantList", notify=summaryChanged)
    def milestones(self) -> list[dict]:
        """6/12/24/36개월 시점 지표. 그래프 마커와 표에 사용."""
        s = self._s()
        series = self._series(max(self.MILESTONE_MONTHS))
        out = []
        for m in self.MILESTONE_MONTHS:
            net = series[m]
            out.append({
                "month": m,
                "net": net,
                "gap": net - s.target,
                "progress": (net / s.target) if s.target > 0 else 1.0,
                "reached": s.target <= 0 or net >= s.target,
            })
        return out

    @Slot(int, result="QVariantList")
    def trendFor(self, months: int) -> list[float]:
        """임의 기간의 월별 순 자본 (그래프 보기 기간 전환용)."""
        n = max(1, months)
        return self._series(n)[:n + 1]

    @Slot(int, result=float)
    def netAt(self, month: int) -> float:
        m = max(0, int(month))
        return self._series(m)[m]

    # ------------------------------------------------------------ 슬롯
    @Slot(float, int, result=str)
    @Slot(float, result=str)
    def compact(self, v: float, _rev: int = 0) -> str:
        """좁은 자리용 짧은 금액 (6,300만 · 1.2M). 두 번째 인자는 won() 과 같은 용도."""
        return i18n.compact(v)

    @Slot(float, int, result=str)
    @Slot(float, result=str)
    def won(self, v: float, _rev: int = 0) -> str:
        """돈 표시. 두 번째 인자(uiRev)는 쓰지 않는다 — QML 이
        `backend.won(x, backend.uiRev)` 로 물려 두면 통화·언어가 바뀔 때 다시 부른다."""
        return won(v)

    @Slot(int, result="QVariantMap")
    def categoryInfo(self, cat_index: int) -> dict:
        cat = CATEGORY_LIST[max(0, min(cat_index, len(CATEGORY_LIST) - 1))]
        info = CATEGORY_INFO[cat]
        return {
            "amountLabel": info["amount_label"],
            "usesRate": info["uses_rate"],
            "hint": info["hint"],
            "isLoan": cat == Category.LOAN,
            "dateMode": info["date_mode"],
            "usesDates": info["date_mode"] == "range",
            "group": info["group"],
            "returnable": bool(info.get("returnable")),
            "isHousing": bool(info.get("housing")),
            "usesGrowth": bool(info.get("uses_growth")),
            "usesSupport": bool(info.get("uses_support")),
            "usesPayDay": info["shape"] in MONTHLY_SHAPES,
            "canLock": cat == Category.SAVING,
            "isSaving": cat == Category.SAVING,
            "canBeAsset": cat == Category.DEPOSIT,
            "hasInterest": cat in INTEREST_CATEGORIES,
            "taxRate": INTEREST_TAX,
            "flow": info["flow"],
            "onceWord": "수입" if info["flow"] == "income" else "지출",
        }

    @Property("QVariantList", constant=True)
    def housingTypes(self) -> list[dict]:
        """주거 형태 [{value, label}] (팝업 콤보박스용)."""
        return [{"value": k, "label": v} for k, v in HOUSING_TYPE_LIST]

    @Slot(str, result="QVariantMap")
    def housingInfo(self, housing_type: str) -> dict:
        """주거 형태별 입력 안내. {label, amountLabel, returnable, hint}"""
        t = housing_type if housing_type in HOUSING_TYPES else "jeonse"
        info = HOUSING_INFO[t]
        return {
            "label": HOUSING_TYPES[t],
            "amountLabel": info["amount_label"],
            "returnable": info["returnable"],
            "hint": info["hint"],
        }

    @Property("QVariantList", constant=True)
    def repayMethods(self) -> list[dict]:
        """대출 상환 방식 [{value, label}] (팝업 콤보박스용)."""
        return [{"value": k, "label": v} for k, v in REPAY_METHOD_LIST]

    @Slot(float, float, str, str, str, float, str, result="QVariantMap")
    @Slot(float, float, str, str, str, float, result="QVariantMap")
    def loanPreview(self, amount: float, rate: float, method: str, start_date: str, end_date: str,
                    monthly_repay_rate: float, currency: str = "") -> dict:
        """loanPreview 를 그 항목의 통화로 적는다."""
        with i18n.using_currency(currency):
            return self._loan_preview(amount, rate, method, start_date, end_date, monthly_repay_rate)

    def _loan_preview(self, amount: float, rate: float, method: str,
                    start_date: str, end_date: str, monthly_repay_rate: float) -> dict:
        """팝업에서 보여줄 상환 미리보기. {method, months, needsEnd, first, last, totalInterest, text}"""
        basis = self._plan.basis
        sd, ed = parse_date(start_date), parse_date(end_date)
        it = Item("", Category.LOAN, max(0.0, amount), max(0.0, rate),
                  start_date=sd.isoformat() if sd else None,
                  end_date=ed.isoformat() if ed else None,
                  monthly_repay_rate=max(0.0, monthly_repay_rate),
                  repay_method=method if method in REPAY_METHODS else "")
        start_m, _end_m = it.active_range(basis)
        n = it.term_months(basis)
        needs_end = it.repay_method in TERM_METHODS and not n
        out = {"method": it.repay_method, "months": n or 0, "needsEnd": needs_end,
               "first": 0.0, "last": 0.0, "totalInterest": 0.0, "text": ""}
        if amount <= 0:
            out["text"] = tr("대출 원금을 입력하세요.")
            return out
        if needs_end:
            out["text"] = tr("원금 균등·원리금 균등은 종료일(만기)을 넣어야 월 상환액이 계산됩니다.")
            return out
        out["first"] = it.payment_at(start_m, basis)
        out["totalInterest"] = it.total_interest(basis)
        sep = "  ·  "
        total_interest = tr("총 이자 {amount}").format(amount=won(out["totalInterest"]))
        if it.repay_method == "bullet":
            out["text"] = (tr("매달 이자 {amount}").format(amount=won(it.interest_at(start_m, basis)))
                           + (sep + tr("{n}개월 뒤 만기에 원금 {amount} 일시 상환").format(n=n, amount=won(amount))
                              + sep + total_interest if n
                              else sep + tr("종료일이 없으면 이자만 계속 냅니다")))
        elif it.repay_method == "rate":
            per = it.monthly_repay_amount()
            if per <= 0:
                out["text"] = tr("상환율이 0% 이면 원금은 그대로이고 이자만 나갑니다.")
            else:
                k = it.months_to_payoff(basis)
                out["text"] = (tr("매달 원금 {amount} 상환").format(amount=won(per))
                               + sep + tr("첫 달 {amount} (원금+이자)").format(amount=won(out["first"]))
                               + (sep + tr("약 {n}개월 뒤 완납").format(n=k) if k else ""))
        else:
            out["last"] = it.payment_at(start_m + n - 1, basis)
            label = tr(REPAY_METHODS[it.repay_method])     # 보여 주기만 한다
            if it.repay_method == "equal_payment":
                out["text"] = (label
                               + sep + tr("{n}개월 동안 매달 {amount}").format(n=n, amount=won(out["first"]))
                               + sep + total_interest
                               + sep + tr("총 상환 {amount}").format(amount=won(amount + out["totalInterest"])))
            else:
                out["text"] = (label
                               + sep + tr("{n}개월").format(n=n)
                               + sep + tr("첫 달 {first} → 마지막 달 {last}").format(
                                   first=won(out["first"]), last=won(out["last"]))
                               + sep + total_interest)
        return out

    # ---- 현금 부족 경고 ----
    def _month_text(self, m: int) -> str:
        d = add_months(self._plan.basis, m)
        return tr("{y}년 {m}월").format(y=d.year, m=d.month)

    @Property("QVariantMap", notify=summaryChanged)
    def shortfall(self) -> dict:
        """**쓸 수 있는 돈**이 음수가 되는 구간. has 가 False 면 경고 없음.

        net·minNet 은 순 자본이 아니라 그 시점에 쓸 수 있는 돈이다
        (보증금을 자산으로 켜 두면 순 자본은 안 깎이므로 경고가 안 뜬다).
        """
        s = self._sf()
        m = s["month"]
        return {
            "has": m is not None,
            "month": -1 if m is None else m,
            "dateText": "" if m is None else self._month_text(m),
            "net": 0.0 if m is None else self._plan.spendable_at(m),
            "months": s["months"],
            "minMonth": s["min_month"],
            "minNet": s["min_net"],
            "minDateText": self._month_text(s["min_month"]),
            "horizon": s["horizon"],
        }

    # ---- '그때 목록' (오늘 목록 옆에 세우는 두 번째 칸) ----
    #
    # 여기서 **새로 셈하는 것은 없다**. model.py 가 이미 가지고 있는 시점별 값을
    # 모아서 줄 모양으로 돌려줄 뿐이다. 화면이 달마다 다시 부르므로 가볍게 둔다.
    @Slot(int, result="QVariantList")
    def itemsAt(self, m: int) -> list[dict]:
        """m개월 시점의 항목 줄들.

        [{name, sub, category, group, amountText, tail, tone, off}]
        tone 은 화면이 쓸 색 이름이다 — "plus"(들어옴) | "minus"(나감) |
        "warn"(묶임) | ""(그대로). off 가 참이면 흐리게 그린다.
        """
        b = self._plan.basis
        m = max(0, int(m))
        out: list[dict] = []
        for it in self._plan.items:
            with i18n.using_currency(it.currency):     # 그 항목의 숫자는 그 통화로
                info = CATEGORY_INFO[it.category]
                cat = it.category
                amount_text, tail, tone, sub_text = won(it.amount), "\u2014", "", ""
                off = not it.active

                if cat == Category.CASH:
                    sub_text = tr("날짜가 없는 항목 · 그대로")
                elif cat == Category.BANK:
                    v = it.bank_balance_at(m)
                    amount_text = won(v)
                    d = v - it.amount
                    if d > 0.5:
                        tail, tone = "+" + won(d), "plus"
                        sub_text = tr("이자가 붙어 불어남")
                elif cat == Category.SAVING:
                    v = it.saving_balance_at(m, b)
                    d = v - it.saving_balance_at(0, b)
                    amount_text = won(v)
                    sub_text = (tr("잔액 {amount}").format(amount=won(v))
                                + (" · " + tr("만기까지 묶임") if it.locked else ""))
                    if d > 0.5:
                        tail, tone = "+" + won(d), "plus"
                elif cat == Category.LOAN:
                    v = it.remaining_at(m, b)
                    amount_text = won(v)
                    d = v - it.remaining_at(0, b)
                    if v <= 0.5:
                        tail, tone, sub_text = tr("다 갚음"), "plus", tr("남은 원금 없음")
                    elif d < -0.5:
                        tail, tone, sub_text = "-" + won(-d), "plus", tr("원금이 줄어듦")
                    else:
                        sub_text = tr("이자만 내는 중 · 잔액 그대로")
                elif cat == Category.DEPOSIT:
                    paid = it.once_month(b)
                    r = it.return_month(b)
                    if m < paid:
                        amount_text, tail, off = "\u2014", tr("아직"), True
                        sub_text = tr("{n}개월 뒤 입주 · 아직 안 냄").format(n=paid - m)
                    elif r is not None and m >= r:
                        amount_text, tail, tone = "\u2014", tr("돌려받음"), "plus"
                        sub_text = tr("{month} 반환됨").format(month=(it.end_date or "")[:7])
                    else:
                        tail, tone = (tr("묶임"), "warn") if it.as_asset else (tr("일시"), "warn")
                        sub_text = (tr(it.housing_label) + " · "
                                    + (tr("순 자본에 자산으로 포함") if it.as_asset
                                       else tr("일시 지출로 나감")))
                elif info["shape"] in MONTHLY_SHAPES:
                    inc = it.monthly_income_at(m, b)
                    cost = it.monthly_cost_at(m, b)
                    v = inc if inc > 0 else cost
                    amount_text = won(v)
                    if m > 0:
                        total = sum(it.monthly_income_at(k, b) + it.monthly_cost_at(k, b)
                                    for k in range(m))
                        sub_text = (tr("{n}개월치 {amount} 들어옴") if inc > 0
                                    else tr("{n}개월치 {amount} 나감")).format(n=m, amount=won(total))
                    if inc > 0:
                        tone = "plus"
                    elif cost > 0:
                        tone = "minus"
                else:                                   # 일시 지출·수입
                    times = it.count_upto(m, b)
                    flow_in = it.once_income() > 0
                    if times <= 0:
                        first = it.first_month(b)
                        off = True
                        tail = tr("아직")
                        sub_text = (tr("{n}개월 뒤").format(n=first - m) if first is not None
                                    else tr("기준일 전에 지났음"))
                    else:
                        tail, tone = (("+" if flow_in else "-") + won(it.amount * times),
                                      "plus" if flow_in else "minus")
                        sub_text = (tr("{n}번 들어옴") if flow_in else tr("{n}번 나감")).format(n=times)

                out.append({
                    "name": it.name + ("  " + tr("(꺼짐)") if not it.active else ""),
                    "sub": sub_text,
                    "category": cat.value,
                    "group": info["group"],
                    "amountText": amount_text,
                    "tail": tail,
                    "tone": tone,
                    "off": off,
                })
        return out

    @Slot(int, result="QVariantMap")
    def monthSnapshot(self, m: int) -> dict:
        """그때 목록 밑에 세우는 숫자 — 그 시점의 보유 자금·묶인 돈·쓸 수 있는 돈·순 자본."""
        p = self._plan
        m = max(0, int(m))
        return {
            "month": m,
            "dateText": self._month_text(m),
            "capital": p.capital_at(m),
            "tied": p.tied_capital_at(m),
            "spendable": p.spendable_at(m),
            "net": p.net_at(m),
        }

    # ---- 모양 (색 모드) ----
    @Slot(result="QVariantMap")
    def appearance(self) -> dict:
        """저장해 둔 색 모드와 직접 고른 바탕색. 둘 다 비면 화면이 기본값을 쓴다.

        bg 는 '모드의 바탕색 대신 직접 고른 색' 이다 — 비어 있는 것이 보통이다.
        """
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        return {"bg": str(st.value("appearance/bg", "") or ""),
                "mode": str(st.value("appearance/mode", "") or "")}

    @Slot(str, str)
    @Slot(str)
    def saveAppearance(self, bg: str, mode: str = "") -> None:
        """색 설정을 창 상태와 같은 ini 에 적어 둔다 (계획 파일은 건드리지 않는다)."""
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        st.setValue("appearance/bg", (bg or "").strip())
        st.setValue("appearance/mode", (mode or "").strip())
        st.sync()

    @Slot(float, float, result=float)
    def monthlyInterest(self, amount: float, rate: float) -> float:
        return amount * rate / 100.0 / 12.0

    @Slot(float, float, result=int)
    def payoffMonths(self, amount: float, monthly_repay_rate: float) -> int:
        """원금의 월 상환율로 완납까지 걸리는 개월 (0 이면 정기 상환 없음)."""
        import math
        if amount <= 0 or monthly_repay_rate <= 0:
            return 0
        return math.ceil(100.0 / monthly_repay_rate)

    @staticmethod
    def _parse_repayments(repayments_json: str) -> list[dict]:
        """QML 에서 넘어온 JSON 문자열 → [{"date","amount"}]. 날짜가 잘못되거나 금액 0 이하는 버린다."""
        try:
            raw = json.loads(repayments_json or "[]")
        except ValueError:
            return []
        out = []
        for r in raw if isinstance(raw, list) else []:
            if not isinstance(r, dict):
                continue
            d = parse_date(str(r.get("date", "")))
            try:
                amt = float(r.get("amount", 0) or 0)
            except (TypeError, ValueError):
                amt = 0.0
            if d is not None and amt > 0:
                out.append({"date": d.isoformat(), "amount": amt})
        out.sort(key=lambda r: r["date"])
        return out

    def _make_item(self, name: str, cat_index: int, amount: float, rate: float, include_principal: bool,
                   start_date: str = "", end_date: str = "", repayments_json: str = "[]",
                   monthly_repay_rate: float = 0.0, repay_method: str = "",
                   housing_type: str = "", monthly: float = 0.0, growth: float = 0.0,
                   support: float = 0.0, locked: bool = False, every: int = 0,
                   ledger_category: str = "", after_tax: bool = False,
                   compound: bool = False, pay_day: int = 0,
                   as_asset: bool = False, currency: str = "") -> Item:
        cat = CATEGORY_LIST[max(0, min(cat_index, len(CATEGORY_LIST) - 1))]
        mode = CATEGORY_INFO[cat]["date_mode"]
        sd = parse_date(start_date) if mode in ("range", "once") else None   # once 면 지출일·수입일
        returnable = bool(CATEGORY_INFO[cat].get("returnable"))
        ed = parse_date(end_date) if mode == "range" or returnable else None   # 보증금이면 반환일
        return Item(
            name.strip() or cat.value, cat, max(0.0, amount), max(0.0, rate), include_principal,
            start_date=sd.isoformat() if sd else None,
            end_date=ed.isoformat() if ed else None,
            repayments=self._parse_repayments(repayments_json) if cat == Category.LOAN else [],
            monthly_repay_rate=max(0.0, float(monthly_repay_rate)) if cat == Category.LOAN else 0.0,
            repay_method=(repay_method if cat == Category.LOAN and repay_method in REPAY_METHODS else ""),
            housing_type=(housing_type if cat == Category.DEPOSIT else ""),
            # 주거의 월세 칸은 없앴다 (월세는 '월세' 분류로 선다). 자리만 남겨 둔다
            monthly=0.0,
            growth=max(0.0, float(growth)),
            support=max(0.0, float(support)),
            locked=bool(locked),
            # 되풀이는 일시 지출·수입에서만 (다른 분류는 이미 매달 오간다)
            every=max(0, int(every)) if cat in (Category.EXPENSE, Category.INCOME_ONCE) else 0,
            pay_day=max(0, min(31, int(pay_day))),
            ledger_category=(ledger_category or "").strip(),
            # 세금·복리는 이자가 붙는 분류에서만 뜻이 있다
            after_tax=bool(after_tax) and cat in INTEREST_CATEGORIES,
            compound=bool(compound) and cat in INTEREST_CATEGORIES,
            # 맡겨 둔 돈으로 보는 것은 보증금·매매가에서만 뜻이 있다
            as_asset=bool(as_asset) and cat == Category.DEPOSIT,
            # 기준 통화와 같으면 비운다 (= 기준 통화)
            currency=("" if (currency or "").upper() == self._ws.currency
                      or (currency or "").upper() not in i18n.CURRENCY_CODES else currency.upper()),
        )

    def _warn_unrated(self, item: Item) -> None:
        if item.currency and self._plan.rate_for(item.currency) is None:
            self._set_status(tr("{cur} 환율을 정하지 않아 '{name}' 은 계산에서 빠집니다. "
                                "설정 → 환율에서 넣으세요.").format(cur=item.currency, name=item.name))

    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool, int, bool, str)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool, int, bool)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool, int)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float, float)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float, float)
    @Slot(str, int, float, float, bool, str, str, str, float, str, str, float)
    @Slot(str, int, float, float, bool, str, str, str, float, str)
    @Slot(str, int, float, float, bool, str, str, str, float)
    @Slot(str, int, float, float, bool, str, str, str)
    @Slot(str, int, float, float, bool)
    @undoable("항목 추가")
    def addItem(self, name: str, cat_index: int, amount: float, rate: float, include_principal: bool,
                start_date: str = "", end_date: str = "", repayments_json: str = "[]",
                monthly_repay_rate: float = 0.0, repay_method: str = "",
                housing_type: str = "", monthly: float = 0.0, growth: float = 0.0,
                support: float = 0.0, locked: bool = False, every: int = 0,
                ledger_category: str = "", after_tax: bool = False,
                compound: bool = False, pay_day: int = 0, as_asset: bool = False,
                currency: str = "") -> None:
        item = self._make_item(name, cat_index, amount, rate, include_principal, start_date, end_date,
                               repayments_json, monthly_repay_rate, repay_method, housing_type, monthly,
                               growth, support, locked, every, ledger_category, after_tax, compound,
                               pay_day, as_asset, currency)
        # 지금 펴 둔 장에 들어간다 ('전체' 를 보고 있으면 첫 장)
        page = self._grouped.page
        item.page = "" if page in ("", self._plan.first_page()) else page
        self._items.add(item)
        self._set_status(tr("추가: {name}").format(name=item.name))
        self._warn_unrated(item)

    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool, int, bool, str)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool, int, bool)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool, int)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str, bool, bool)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int, str)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool, int)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float, bool)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float, float)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float, float)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str, str, float)
    @Slot(int, str, int, float, float, bool, str, str, str, float, str)
    @Slot(int, str, int, float, float, bool, str, str, str, float)
    @Slot(int, str, int, float, float, bool, str, str, str)
    @Slot(int, str, int, float, float, bool)
    @undoable("항목 수정")
    def updateItem(self, row: int, name: str, cat_index: int, amount: float, rate: float, include_principal: bool,
                   start_date: str = "", end_date: str = "", repayments_json: str = "[]",
                   monthly_repay_rate: float = 0.0, repay_method: str = "",
                   housing_type: str = "", monthly: float = 0.0, growth: float = 0.0,
                   support: float = 0.0, locked: bool = False, every: int = 0,
                   ledger_category: str = "", after_tax: bool = False,
                   compound: bool = False, pay_day: int = 0, as_asset: bool = False,
                   currency: str = "") -> None:
        item = self._make_item(name, cat_index, amount, rate, include_principal, start_date, end_date,
                               repayments_json, monthly_repay_rate, repay_method, housing_type, monthly,
                               growth, support, locked, every, ledger_category, after_tax, compound,
                               pay_day, as_asset, currency)
        old = self._plan.items[row] if 0 <= row < len(self._plan.items) else None
        item.active = old.active if old else True      # 꺼 둔 항목은 고쳐도 꺼진 채로
        item.page = old.page if old else ""            # 장도 그대로 (옮기기는 setItemPage 가 한다)
        self._items.update(row, item)
        self._set_status(tr("수정: {name}").format(name=item.name))
        self._warn_unrated(item)

    @Slot(int)
    @undoable("항목 삭제")
    def removeItem(self, row: int) -> None:
        removed = self._items.remove(row)
        if removed:
            self._set_status(tr("삭제: {name}").format(name=removed.name))

    @Slot(int, result=bool)
    @undoable("항목 끄기/켜기")
    def toggleItemActive(self, row: int) -> bool:
        """항목을 잠시 끄거나 다시 켠다 (지우지 않고 빼 보는 용도)."""
        if not (0 <= row < len(self._plan.items)):
            return False
        it = self._plan.items[row]
        self._items.set_active(row, not it.active)
        self._set_status((tr("다시 켰습니다: {name}") if it.active
                          else tr("껐습니다: {name}")).format(name=it.name))
        return True

    @Slot(int, int)
    @undoable("항목 순서 바꾸기")
    def moveItem(self, row: int, delta: int) -> None:
        self._items.move(row, delta)

    @Slot(int, int, result=bool)
    @undoable("항목 순서 바꾸기")
    def moveInGroup(self, row: int, delta: int) -> bool:
        """묶어 보기에서 ▲▼. 같은 분류 안의 위/아래 항목과 자리를 바꾼다.

        묶어 보면 보이는 차례와 원본 차례가 달라서, 이웃끼리 바꾸면 엉뚱한 데로 간다.
        같은 분류 항목만 찾아 그것과 맞바꾼다.
        """
        items = self._plan.items
        if not (0 <= row < len(items)):
            return False
        same = [k for k, x in enumerate(items) if x.category == items[row].category]
        at = same.index(row)
        to = at + (1 if delta > 0 else -1)
        if not (0 <= to < len(same)):
            return False
        return self._items.swap(row, same[to])

    @Slot()
    @undoable("항목 전체 삭제")
    def clearItems(self) -> None:
        self._items.clear()
        self._set_status(tr("모든 항목을 삭제했습니다."))

    # ---- 계획(항목) 가져오기 ----
    # 가계부 가져오기와 같은 흐름이다: 미리보기를 먼저 만들고(아직 넣지 않는다),
    # 무엇을 넣을지 사용자가 정한 다음에야 계획에 들어간다.
    PLAN_IMPORT_PREVIEW = 200

    def _plan_names(self) -> set:
        """지금 계획에 있는 항목 이름들 (앞뒤 공백·대소문자 무시)."""
        return {i.name.strip().casefold() for i in self._plan.items if i.name.strip()}

    def _plan_dupe_keys(self) -> set:
        return {(it.name.strip(), it.category.value, round(it.amount)) for it in self._plan.items}

    def _mark_plan_import(self, rows: list[dict], problems: list[str], how: str, source: str) -> dict:
        """읽어 온 항목에 '이미 있는 항목인가' 를 표시하고 미리보기를 만든다."""
        # 읽긴 읽었는데 한 줄도 못 건졌고 까닭도 없으면(그림 파일을 고른 때처럼)
        # 창에 아무 말도 안 뜬다. 그러면 사용자는 뭘 잘못했는지 알 수 없다.
        if not rows and not problems:
            problems = [tr("이름·분류·금액을 찾지 못했습니다 (머리글이 있는 파일인지 보세요)")]
        seen = self._plan_dupe_keys()
        names = self._plan_names()
        self._plan_import = []
        for r in rows:
            r = dict(r)
            key = (r["name"].strip(), r["category"], round(r["amount"]))
            name = r["name"].strip().casefold()
            r["dupe"] = key in seen
            # 똑같지는 않아도 **이름이 같으면** 이미 있는 항목으로 본다.
            # 가져온 뒤에 분류나 금액을 고쳐 두었다면 키가 어긋나서, 다시 가져올 때
            # 같은 항목이 하나 더 생긴다 (두 번 가져오면 쌓이던 까닭이 이것이다).
            r["sameName"] = (not r["dupe"]) and name in names
            seen.add(key)                 # 파일 안에서 같은 항목이 두 번 나오는 것도 중복으로 본다
            if name:
                names.add(name)
            self._plan_import.append(r)
        dupes = sum(1 for r in self._plan_import if r["dupe"] or r["sameName"])
        # 1차가 다섯이 되었으니 묶음 이름으로 더하지 않는다.
        # '자본으로 잡히는가 / 들어오는가 / 나가는가' 로 모은다
        sides = {SIDE_CAPITAL: 0.0, SIDE_INCOME: 0.0, SIDE_COST: 0.0}
        for r in self._plan_import:
            sides[side_of(Category(r["category"]))] += r["amount"]
        self._plan_import_info = {
            "ok": bool(self._plan_import),
            "source": source, "how": how,
            "count": len(self._plan_import), "dupes": dupes,
            "fresh": len(self._plan_import) - dupes,
            "capital": sides[SIDE_CAPITAL],
            "income": sides[SIDE_INCOME],
            "cost": sides[SIDE_COST],
            "problems": problems[:30], "problemCount": len(problems),
        }
        self.planImportChanged.emit()
        return self._plan_import_info

    # @Slot 은 하나만 둔다 — QML 은 파일만 넘기고(인자 하나), 비밀번호를 받은
    # 다시 읽기는 `retryPlanImportWithPassword` 를 거쳐 **파이썬 쪽에서** 부른다.
    # 오버로드를 둘 겹치면 QML 이 어느 쪽을 잡을지 헷갈린다 (0.20.0 에서 겪었다).
    @Slot(str, result="QVariantMap")
    def previewPlanImportFile(self, url_or_path: str, password: str = "") -> dict:
        """파일을 읽어 미리보기를 만든다 (아직 계획에 넣지 않는다)."""
        path = self._to_path(url_or_path)
        self._plan_import_path = path
        try:
            rows, problems, how = parse_plan_file(path, password=password)
        except Exception as e:                      # 파일이 깨졌거나 열 수 없을 때
            self._plan_import, self._plan_import_info = [], {
                "ok": False, "source": path.name, "how": "",
                "count": 0, "dupes": 0, "fresh": 0,
                "capital": 0.0, "income": 0.0, "cost": 0.0,
                "problems": [str(e)], "problemCount": 1,
                # 이 둘이 켜지면 화면이 비밀번호 칸을 띄운다
                "needsPassword": isinstance(e, (NeedsPassword, WrongPassword)),
                "wrongPassword": isinstance(e, WrongPassword),
            }
            self.planImportChanged.emit()
            self.failed.emit(tr("가져오기 실패: {file} — {error}").format(file=path.name, error=e))
            return self._plan_import_info
        return self._mark_plan_import(rows, problems, how, path.name)

    @Slot(str, result="QVariantMap")
    def previewPlanImportText(self, text: str) -> dict:
        """붙여넣은 글로 미리보기를 만든다."""
        rows, problems, how = parse_plan_text(text or "")
        return self._mark_plan_import(rows, problems, how, tr("붙여넣은 글"))

    @Property("QVariantMap", notify=planImportChanged)
    def planImportInfo(self) -> dict:
        return dict(self._plan_import_info)

    @Property("QVariantList", notify=planImportChanged)
    def planImportRows(self) -> list[dict]:
        """미리보기 줄 [{name, category, amount, amountText, tail, dupe, …}]"""
        out = []
        for r in self._plan_import[:self.PLAN_IMPORT_PREVIEW]:
            cat = Category(r["category"])
            info = CATEGORY_INFO[cat]
            bits = []
            if r["rate"]:
                bits.append(tr("연 {rate}%").format(rate=f"{r['rate']:g}"))
            if r["monthly"]:
                bits.append(tr("월세 {amount}").format(amount=won(r["monthly"])))
            if r["support"]:
                bits.append(tr("지원 {amount}").format(amount=won(r["support"])))
            if r["growth"]:
                bits.append(tr("+{rate}%/년").format(rate=f"{r['growth']:g}"))
            if r["every"]:
                bits.append(tr("{n}개월마다").format(n=r["every"]))
            if r["start"]:
                bits.append(r["start"] + (" ~ " + r["end"] if r["end"] else ""))
            if r.get("payDay"):
                bits.append(tr("매달 {day}일").format(day=r["payDay"]))
            if r.get("locked"):
                bits.append(tr("만기까지 묶음"))
            if r.get("asAsset"):
                bits.append(tr("자산으로 포함"))
            if cat == Category.LOAN and not r.get("includePrincipal", True):
                bits.append(tr("원금 자본 미포함"))
            if not r.get("active", True):
                bits.append(tr("꺼짐"))
            label = tr(cat.value)                       # 보여 주기만 한다 (category 는 그대로)
            if cat == Category.DEPOSIT and r["housing"]:
                label += f" ({tr(HOUSING_TYPES.get(r['housing'], ''))})"
            out.append({**r, "categoryLabel": label,
                        "group": info["group"], "side": side_of(cat),
                        "amountText": won(r["amount"]),
                        "tail": "  ·  ".join(bits)})
        return out

    @Slot(str, result="QVariantMap")
    def retryPlanImportWithPassword(self, password: str) -> dict:
        """암호가 걸려 못 읽은 파일을 비밀번호와 함께 다시 읽는다.

        비밀번호는 여기 머물지 않는다 — 넘겨서 쓰고 버린다. 상태 글이나 예외에
        섞이지 않게 `previewPlanImportFile` 쪽도 까닭만 적는다.
        """
        if self._plan_import_path is None:
            return self._plan_import_info
        return self.previewPlanImportFile(str(self._plan_import_path), password)

    @Slot()
    def cancelPlanImport(self) -> None:
        self._plan_import_path = None
        if self._plan_import or self._plan_import_info:
            self._plan_import, self._plan_import_info = [], {}
            self.planImportChanged.emit()

    @Slot(bool, bool, result=int)
    @Slot(bool, result=int)
    @Slot(result=int)
    @undoable("계획 가져오기")
    def applyPlanImport(self, skip_dupes: bool = True, replace: bool = False) -> int:
        """미리보기의 항목을 계획에 넣는다. 넣은 개수를 돌려준다.

        replace 가 참이면 지금 시나리오의 항목을 모두 지우고 새로 채운다
        (엑셀에서 고쳐 온 것을 통째로 되돌려 넣을 때). 이때는 중복이랄 게 없다.
        """
        if not self._plan_import:
            return 0
        rows = self._plan_import if (replace or not skip_dupes) else \
            [r for r in self._plan_import
             if not (r.get("dupe") or r.get("sameName"))]
        if not rows:
            self._set_status(tr("넣을 항목이 없습니다 (모두 이미 있는 항목)."))
            return 0
        if replace:
            self._items.clear()
        for r in rows:
            cat = Category(r["category"])
            self._items.add(Item(
                r["name"], cat, r["amount"], r["rate"],
                start_date=r["start"] or None,
                end_date=r["end"] or None,
                housing_type=r["housing"],
                growth=r["growth"],
                support=r["support"],
                every=r["every"],
                # 엑셀에 적어 둔 설정들. 칸이 없던 표에서는 미리보기가 기본값을
                # 채워 두므로, 손으로 적은 표를 읽어도 예전과 똑같이 들어온다.
                include_principal=r.get("includePrincipal", True),
                locked=r.get("locked", False),
                pay_day=r.get("payDay", 0),
                compound=r.get("compound", False),
                after_tax=r.get("afterTax", False),
                repay_method=r.get("repayMethod", ""),
                monthly_repay_rate=r.get("repayRate", 0.0),
                repayments=list(r.get("repayments") or []),
                active=r.get("active", True),
                ledger_category=r.get("ledgerCategory", ""),
                as_asset=r.get("asAsset", False),
                page=r.get("page", ""),
                currency=("" if r.get("currency", "") == self._ws.currency else r.get("currency", "")),
            ))
        n = len(rows)
        self._plan_import, self._plan_import_info = [], {}
        self.planImportChanged.emit()
        self._set_status((tr("계획을 {n}개 항목을 가져왔습니다.") if replace
                          else tr("계획으로 {n}개 항목을 가져왔습니다.")).format(n=n))
        return n

    @Slot()
    def save(self) -> None:
        """현재 경로에 저장."""
        self.saveTo(str(self._data_path))

    @Slot(str)
    def saveTo(self, url_or_path: str, auto: bool = False) -> None:
        """지정한 경로(file:// URL 또는 로컬 경로)에 저장하고 그 경로를 기본 경로로 삼는다."""
        path = self._to_path(url_or_path)
        if path.suffix.lower() != ".json":
            path = path.with_suffix(".json")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._ws.save(path)
        except Exception as e:
            self._autosave_timer.stop()          # 저장이 안 되는데 계속 두드리지 않는다
            self._set_status(tr("저장 실패: {error}").format(error=e))
            self.failed.emit(tr("저장 실패: {error}").format(error=e))
            return
        self._saved_at = datetime.now().strftime("%H:%M")
        self._autosave_path_ok = True
        self._clear_dirty()
        self._set_data_path(path)
        self.dirtyChanged.emit()      # 저장 시각·자동 저장 여부도 이 신호로 알린다
        if auto:
            self._set_status(tr("자동 저장 {time}").format(time=self._saved_at))
            return
        self._set_status(tr("저장됨: {path}").format(path=path))
        self.saved.emit(str(path))

    @Slot()
    def load(self) -> None:
        """현재 경로에서 불러오기."""
        self.loadFrom(str(self._data_path))

    @Slot(str)
    @undoable("파일 불러오기")
    def loadFrom(self, url_or_path: str) -> None:
        path = self._to_path(url_or_path)
        try:
            ws = Workspace.load(path)
        except Exception as e:
            self._set_status(tr("불러오기 실패: {error}").format(error=e))
            self.failed.emit(tr("불러오기 실패: {file} — {error}").format(file=path.name, error=e))
            return
        self._ws = ws
        self._autosave_path_ok = True
        self._sync_currency()
        self._replace_plan(ws.plan)
        applied = self._reset_ledger()
        self._set_data_path(path)
        self._clear_dirty()               # 막 불러왔으니 파일과 같다
        if applied:
            # …단, 그 사이 적힌 고정 내역은 **아직 파일에 없다**. 여기서 되살리지
            # 않으면 화면에는 있는 내역이 '저장됨' 으로 보이고 영영 안 들어간다.
            self._mark_dirty()
        self._set_status(tr("불러옴: {path}").format(path=path))
        self.loaded.emit(str(path))

    @Slot(str)
    def exportExcel(self, url_or_path: str) -> None:
        """엑셀(.xlsx)로 내보내기."""
        path = self._to_path(url_or_path)
        try:
            out = export_plan(self._plan, path, scenarios=self._ws.plans, ledger=self._ws.ledger)
        except Exception as e:
            self._set_status(tr("엑셀 내보내기 실패: {error}").format(error=e))
            self.failed.emit(tr("엑셀 내보내기 실패: {error}").format(error=e))
            return
        self._set_status(tr("엑셀로 내보냄: {path}").format(path=out))
        self.exported.emit(str(out))

    @Property(str, notify=dataPathChanged)
    def excelDefaultUrl(self) -> str:
        """엑셀 저장 대화상자의 기본 파일 (file:// URL)."""
        return QUrl.fromLocalFile(str(self._data_path.with_suffix(".xlsx"))).toString()

    @Property(str, notify=dataPathChanged)
    def pdfDefaultUrl(self) -> str:
        return QUrl.fromLocalFile(str(self._data_path.with_suffix(".pdf"))).toString()

    @Property(str, notify=dataPathChanged)
    def pngDefaultUrl(self) -> str:
        return QUrl.fromLocalFile(str(self._data_path.with_suffix(".png"))).toString()

    @Slot(str, result=str)
    def toLocalPath(self, url_or_path: str) -> str:
        """file:// URL 을 실제 경로로 (QML 의 grabToImage 가 경로만 받는다)."""
        return str(self._to_path(url_or_path))

    @Slot(result=str)
    def tempImagePath(self) -> str:
        """그래프를 잠깐 담아 둘 파일. PDF 에 끼운 뒤 지운다."""
        import tempfile
        fd, path = tempfile.mkstemp(prefix="capital_chart_", suffix=".png")
        os.close(fd)
        return path

    @Slot(str, str, result=str)
    @Slot(str, result=str)
    def exportPdf(self, url_or_path: str, chart_png: str = "") -> str:
        """요약·목표·그래프·항목을 A4 한 장으로. 잘되면 빈 문자열, 아니면 까닭."""
        path = self._to_path(url_or_path)
        chart = (chart_png or "").strip()
        if chart.startswith("file:"):
            chart = str(self._to_path(chart))
        try:
            out = export_summary(self._plan, path, chart or None, self.compareRows())
        except Exception as e:
            self._set_status(tr("PDF 내보내기 실패: {error}").format(error=e))
            self.failed.emit(tr("PDF 내보내기 실패: {error}").format(error=e))
            return str(e)
        finally:
            if chart and Path(chart).name.startswith("capital_chart_"):
                try:
                    Path(chart).unlink()
                except OSError:
                    pass
        self._set_status(tr("PDF 로 내보냄: {path}").format(path=out))
        self.exported.emit(str(out))
        return ""

    @Slot(str, result=str)
    def pngSaved(self, url_or_path: str) -> str:
        """QML 이 그림을 저장한 뒤 알려 준다 (상태줄·토스트용)."""
        path = self._to_path(url_or_path)
        self._set_status(tr("그림으로 내보냄: {path}").format(path=path))
        self.exported.emit(str(path))
        return str(path)

    # ---- 창 상태 (크기·위치·마지막 화면) ----
    @Slot(result="QVariantMap")
    def windowState(self) -> dict:
        """지난번에 쓰던 창 크기·위치·화면. 없으면 빈 값(=기본값 쓰라는 뜻)."""
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)

        def num(key: str) -> int:
            try:
                return int(st.value(f"window/{key}", -1))
            except (TypeError, ValueError):
                return -1

        mode = str(st.value("window/mode", "plan"))
        return {
            "x": num("x"), "y": num("y"),
            "width": num("width"), "height": num("height"),
            "maximized": str(st.value("window/maximized", "false")).lower() == "true",
            "mode": mode if mode in ("plan", "ledger", "overview") else "plan",
            "has": num("width") > 0 and num("height") > 0,
        }

    @Slot(result="QVariantMap")
    def itemWindowState(self) -> dict:
        """항목 목록을 따로 띄워 두었는지, 그 창은 어디에 얼마만 했는지.

        가계부 창과 같은 방식이다 — 계획 파일이 아니라 창 상태 ini 에 적는다.
        """
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)

        def num(key: str) -> int:
            try:
                return int(st.value(f"itemwin/{key}", -1))
            except (TypeError, ValueError):
                return -1

        return {
            "x": num("x"), "y": num("y"),
            "width": num("width"), "height": num("height"),
            "popped": str(st.value("itemwin/popped", "false")).lower() == "true",
            "has": num("width") > 0 and num("height") > 0,
        }

    @Slot(int, int, int, int, bool)
    @Slot(bool)
    def saveItemWindowState(self, x: int = -1, y: int = -1, w: int = -1, h: int = -1,
                            popped: bool = False) -> None:
        """항목 창을 닫거나 본 창을 닫을 때 QML 이 불러 준다."""
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        if w > 200 and h > 200:
            st.setValue("itemwin/x", int(x))
            st.setValue("itemwin/y", int(y))
            st.setValue("itemwin/width", int(w))
            st.setValue("itemwin/height", int(h))
        st.setValue("itemwin/popped", "true" if popped else "false")
        st.sync()

    @Slot(result="QVariantMap")
    def ledgerWindowState(self) -> dict:
        """가계부를 따로 띄워 두었는지, 그 창은 어디에 얼마만 했는지."""
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)

        def num(key: str) -> int:
            try:
                return int(st.value(f"ledger/{key}", -1))
            except (TypeError, ValueError):
                return -1

        return {
            "x": num("x"), "y": num("y"),
            "width": num("width"), "height": num("height"),
            "popped": str(st.value("ledger/popped", "false")).lower() == "true",
            "has": num("width") > 0 and num("height") > 0,
        }

    @Slot(int, int, int, int, bool)
    def saveLedgerWindowState(self, x: int = -1, y: int = -1, w: int = -1, h: int = -1,
                              popped: bool = False) -> None:
        """가계부 창을 닫거나 본 창을 닫을 때 QML 이 불러 준다.

        크기만 따로 적어 두므로, 띄워 둔 채 끄고 다시 켜면 그 자리에 그대로 뜬다.
        """
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        if w > 200 and h > 200:
            st.setValue("ledger/x", int(x))
            st.setValue("ledger/y", int(y))
            st.setValue("ledger/width", int(w))
            st.setValue("ledger/height", int(h))
        st.setValue("ledger/popped", "true" if popped else "false")
        st.sync()

    @Slot(int, int, int, int, bool, str)
    def saveWindowState(self, x: int, y: int, w: int, h: int,
                        maximized: bool, mode: str) -> None:
        """창을 닫을 때 QML 이 불러 준다."""
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        # 최대화 상태에서는 그때의 크기가 아니라 '원래 크기' 가 들어와야 하므로
        # 말이 안 되는 값은 적지 않는다
        if w > 200 and h > 200:
            st.setValue("window/x", int(x))
            st.setValue("window/y", int(y))
            st.setValue("window/width", int(w))
            st.setValue("window/height", int(h))
        st.setValue("window/maximized", "true" if maximized else "false")
        st.setValue("window/mode", mode if mode in ("plan", "ledger", "overview") else "plan")
        st.sync()

    # ---- 계획 화면의 큰 카드 높이 (가름대를 끌어 정한 값) ----
    # 데이터 파일이 아니라 창 상태 파일(`_window.ini`)에 둔다 — 화면 취향이지
    # 재무 데이터가 아니고, 고쳐도 '저장 안 됨' 이 붙으면 안 된다.
    @Slot(result=int)
    def heroHeight(self) -> int:
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        try:
            return int(st.value("plan/heroHeight", -1))
        except (TypeError, ValueError):
            return -1

    @Slot(int)
    def saveHeroHeight(self, h: int) -> None:
        if h < 100:
            return
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        st.setValue("plan/heroHeight", int(h))
        st.sync()

    # ---- 저장 상태 ----
    AUTOSAVE_MS = 4000               # 마지막 손길 뒤 이만큼 지나면 저장한다

    def _mark_dirty(self) -> None:
        if not self._dirty:
            self._dirty = True
            self.dirtyChanged.emit()
        if self.autosaveOn:
            self._autosave_timer.start()       # 또 고치면 다시 처음부터 센다

    def _clear_dirty(self) -> None:
        self._autosave_timer.stop()
        if self._dirty:
            self._dirty = False
            self.dirtyChanged.emit()

    def _autosave_now(self) -> None:
        if self._dirty and self.autosaveOn:
            self.saveTo(str(self._data_path), auto=True)

    @Property(bool, notify=dirtyChanged)
    def dirty(self) -> bool:
        """저장하지 않은 변경이 있는가."""
        return self._dirty

    @Property(str, notify=dirtyChanged)
    def savedAt(self) -> str:
        """마지막으로 저장한 시각 (HH:MM). 아직 저장한 적이 없으면 빈 문자열."""
        return self._saved_at

    @Property(bool, notify=dirtyChanged)
    def autosaveOn(self) -> bool:
        """자동 저장이 돌고 있는가.

        이 실행에서 **실제로 불러왔거나 저장한** 파일이어야 한다. 파일이 거기
        있다는 것만으로 쓰기 시작하지는 않는다.
        """
        return self._autosave and self._autosave_path_ok and self._data_path.exists()

    @Slot(bool)
    def setAutosave(self, on: bool) -> None:
        self._autosave = bool(on)
        if not self._autosave:
            self._autosave_timer.stop()
        elif self._dirty and self.autosaveOn:
            self._autosave_timer.start()
        self.dirtyChanged.emit()
        self._set_status(tr("자동 저장을 켰습니다.") if on else tr("자동 저장을 껐습니다."))

    @Slot(result=bool)
    def saveIfDirty(self) -> bool:
        """저장 안 된 변경이 있으면 저장한다 (창을 닫을 때 쓴다)."""
        if not self._dirty:
            return False
        self.save()
        return True

    # ---- 되돌리기 ----
    UNDO_LIMIT = 30                # 이만큼만 기억한다 (메모리에만 있다)

    def _push_undo(self, label: str, data: dict, path: Path) -> None:
        self._undo.append((label, data, path))
        if len(self._undo) > self.UNDO_LIMIT:
            self._undo.pop(0)
        self._redo.clear()         # 되돌린 뒤 새로 뭔가 했으면 '다시 실행' 은 버린다
        self.undoChanged.emit()

    def _restore(self, data: dict, path: Path) -> None:
        """찍어 둔 상태로 통째로 돌아간다. 보고 있던 달은 가능하면 그대로 둔다."""
        year, month = self._ledger_year, self._ledger_month
        self._ws = Workspace.from_dict(data)
        self._sync_currency()
        self._selected.clear()
        self.selectionChanged.emit()
        self._replace_plan(self._ws.plan)
        self._ledger_model.set_ledger(self._ws.ledger)
        months = self._ws.ledger.months()
        if year and year in self._ws.ledger.years():
            self._ledger_year, self._ledger_month = year, month
        elif months:
            self._ledger_year, self._ledger_month = months[0][:4], int(months[0][5:7])
        else:
            self._ledger_year, self._ledger_month = "", 0
        # 여기서 고정 항목을 다시 적지는 않는다. 어느 달을 적었는지도 함께 되돌아가므로
        # 되돌린 직후에 밀린 달이 다시 생겨나면 되돌린 보람이 없다.
        self._apply_period()
        self.budgetsChanged.emit()
        self.fixedChanged.emit()
        self._set_data_path(path)

    @Property(bool, notify=undoChanged)
    def canUndo(self) -> bool:
        return bool(self._undo)

    @Property(bool, notify=undoChanged)
    def canRedo(self) -> bool:
        return bool(self._redo)

    @Property(str, notify=undoChanged)
    def undoLabel(self) -> str:
        """되돌리면 무엇이 취소되는지 (단추 설명용)."""
        # 더미에는 한국어 이름(@undoable 의 상수)이 그대로 있고, 보여 줄 때만 옮긴다
        return tr(self._undo[-1][0]) if self._undo else ""

    @Property(str, notify=undoChanged)
    def redoLabel(self) -> str:
        return tr(self._redo[-1][0]) if self._redo else ""

    @Slot(result=bool)
    def undo(self) -> bool:
        if not self._undo:
            self._set_status(tr("되돌릴 것이 없습니다."))
            return False
        label, data, path = self._undo.pop()
        self._redo.append((label, self._ws.to_dict(), self._data_path))
        self._restore(data, path)
        self.undoChanged.emit()
        self._mark_dirty()
        self._set_status(tr("되돌렸습니다: {label}").format(label=tr(label)))
        return True

    @Slot(result=bool)
    def redo(self) -> bool:
        if not self._redo:
            self._set_status(tr("다시 실행할 것이 없습니다."))
            return False
        label, data, path = self._redo.pop()
        self._undo.append((label, self._ws.to_dict(), self._data_path))
        self._restore(data, path)
        self.undoChanged.emit()
        self._mark_dirty()
        self._set_status(tr("다시 실행: {label}").format(label=tr(label)))
        return True

    # ---- 비중 ----
    # @Slot 을 겹쳐 쓰지 않는다 — 오버로드가 둘이면 QML 이 인자 하나짜리를 잡아
    # m 을 버릴 수 있다. 파이썬에서 하나만 주고 부르는 자리는 기본값이 받는다.
    @Slot(str, int, result="QVariantList")
    def compositionOf(self, group: str, m: int = 0) -> list[dict]:
        """m개월 시점의 '보유 자금'|'월 지출'|'월 수입' 비중 [{label, value, share}] (큰 순).

        m 을 안 주면 오늘이다. 화면의 비중 카드는 '미래 보기' 로 고른 시점을 넘긴다.
        """
        entries = composition(self._plan, m).get(group, [])
        total = sum(v for _, v in entries)
        entries = sorted(entries, key=lambda x: -x[1])
        return [{"label": n, "value": v, "share": (v / total) if total else 0.0} for n, v in entries]

    @Slot(str, int, result=float)
    def compositionTotal(self, group: str, m: int = 0) -> float:
        return sum(v for _, v in composition(self._plan, m).get(group, []))

    @Slot(int, result=str)
    def monthText(self, m: int) -> str:
        """m개월 뒤가 몇 년 몇 월인지 (비중 카드 머리처럼 시점만 적을 때 쓴다)."""
        return self._month_text(max(0, int(m)))

    def _set_data_path(self, path: Path) -> None:
        if path != self._data_path:
            self._data_path = path
            self.dataPathChanged.emit()
            self.dirtyChanged.emit()      # 자동 저장이 도는지는 이 경로에 파일이 있는가에 달렸다

    @Slot()
    @undoable("예시 데이터 불러오기")
    def loadSample(self) -> None:
        """현재 시나리오를 예시 데이터로 바꾼다 (다른 시나리오는 그대로). 가계부도 예시로 채운다."""
        p = sample_plan()
        p.name = self._ws.plan.name
        self._ws.plans[self._ws.active] = p
        self._replace_plan(p)
        self._ws.ledger = sample_ledger(p.basis)
        self._reset_ledger()
        self._set_status(tr("예시 데이터를 불러왔습니다."))

    # ------------------------------------------------------------ 가계부
    def _apply_fixed(self) -> int:
        """이번 달까지 아직 안 적힌 고정 지출·수입을 적는다. 적은 건수를 돌려준다."""
        n = len(self._ws.ledger.apply_fixed(month_key(date.today())))
        if n:
            self._mark_dirty()           # 저절로 적힌 내역도 저장해야 남는다
        return n

    def _reset_ledger(self) -> int:
        """가계부가 통째로 바뀐 뒤 (불러오기·예시) 기간을 최신으로 맞춘다.

        밀린 고정 항목을 적은 건수를 돌려준다 — 부른 쪽이 '저장해야 한다' 를
        되살릴 수 있게 (`loadFrom` 이 바로 뒤에서 `_clear_dirty()` 를 부른다).
        """
        self._clear_selection()
        applied = self._apply_fixed()    # 안 쓴 동안 밀린 고정 지출·수입을 먼저 적는다
        self._ledger_model.set_ledger(self._ws.ledger)
        months = self._ws.ledger.months()
        if months:                                   # 가장 최근 달을 보여준다
            self._ledger_year, self._ledger_month = months[0][:4], int(months[0][5:7])
        else:
            self._ledger_year, self._ledger_month = "", 0
        self._apply_period()
        return applied

    def _apply_period(self) -> None:
        if self._ledger_category and self._ledger_category not in self._ws.ledger.categories_used(self.ledgerPeriod):
            self._ledger_category = ""
        if self._ledger_pay and self._ledger_pay not in self._ws.ledger.pays_used(self.ledgerPeriod):
            self._ledger_pay = ""
        self._ledger_model.set_period(self.ledgerPeriod)
        self._ledger_model.set_filters(self._ledger_query, self._ledger_kind,
                                       self._ledger_category, self._ledger_pay,
                                       self._ledger_min, self._ledger_max)
        self.ledgerChanged.emit()
        self.budgetsChanged.emit()
        self.fixedChanged.emit()

    def _apply_filters(self) -> None:
        self._ledger_model.set_filters(self._ledger_query, self._ledger_kind,
                                       self._ledger_category, self._ledger_pay,
                                       self._ledger_min, self._ledger_max)
        self.ledgerChanged.emit()

    def _clear_selection(self) -> None:
        """줄을 지우거나 가계부를 갈아 끼우면 번호가 밀리므로 고른 것을 푼다."""
        if self._selected:
            self._selected.clear()
            self._ledger_model.refresh_selection()
            self.selectionChanged.emit()

    def _ledger_touched(self) -> None:
        # 줄만 새로 고치지 않고 **기간도 다시 민다.** 내역이 바뀌면 보고 있는
        # 기간도 다시 따져야 하고, 어디선가 모델의 기간이 화면과 어긋나 있었다면
        # (제목은 99건인데 목록은 '기록이 없습니다') 여기서 제자리로 온다.
        # 기간이 같으면 `set_period` 는 아무 일도 하지 않는다.
        self._ledger_model.set_period(self.ledgerPeriod)
        self._ledger_model.refresh()
        self.ledgerChanged.emit()
        self.budgetsChanged.emit()

    # ---- 검색 / 필터 ----
    @Property(str, notify=ledgerChanged)
    def ledgerQuery(self) -> str:
        return self._ledger_query

    @ledgerQuery.setter
    def ledgerQuery(self, q: str) -> None:
        q = str(q)
        if q != self._ledger_query:
            self._ledger_query = q
            self._apply_filters()

    @Property(str, notify=ledgerChanged)
    def ledgerKindFilter(self) -> str:
        """"" = 전체 | income | cost"""
        return self._ledger_kind

    @ledgerKindFilter.setter
    def ledgerKindFilter(self, k: str) -> None:
        k = k if k in ("income", "cost") else ""
        if k != self._ledger_kind:
            self._ledger_kind = k
            self._apply_filters()

    @Property(str, notify=ledgerChanged)
    def ledgerCategoryFilter(self) -> str:
        return self._ledger_category

    @ledgerCategoryFilter.setter
    def ledgerCategoryFilter(self, c: str) -> None:
        c = "" if c in ("", "전체") else str(c)
        if c != self._ledger_category:
            self._ledger_category = c
            self._apply_filters()

    @Property(str, notify=ledgerChanged)
    def ledgerPayFilter(self) -> str:
        """"" = 전체"""
        return self._ledger_pay

    @ledgerPayFilter.setter
    def ledgerPayFilter(self, v: str) -> None:
        v = "" if v in ("전체", "모두") else v
        if v != self._ledger_pay:
            self._ledger_pay = v
            self._apply_filters()

    @Property(float, notify=ledgerChanged)
    def ledgerMinAmount(self) -> float:
        """이 금액 이상만 보기 (0 = 제한 없음). 부호는 보지 않는다."""
        return self._ledger_min

    @ledgerMinAmount.setter
    def ledgerMinAmount(self, v: float) -> None:
        v = max(0.0, float(v or 0))
        if v != self._ledger_min:
            self._ledger_min = v
            self._apply_filters()

    @Property(float, notify=ledgerChanged)
    def ledgerMaxAmount(self) -> float:
        """이 금액 이하만 보기 (0 = 제한 없음)."""
        return self._ledger_max

    @ledgerMaxAmount.setter
    def ledgerMaxAmount(self, v: float) -> None:
        v = max(0.0, float(v or 0))
        if v != self._ledger_max:
            self._ledger_max = v
            self._apply_filters()

    @Property(str, notify=ledgerChanged)
    def ledgerSort(self) -> str:
        """"date"(날짜순) | "amount"(금액순)"""
        return self._ledger_sort

    @Property(bool, notify=ledgerChanged)
    def ledgerSortDesc(self) -> bool:
        """큰 것·최신이 위인가."""
        return self._ledger_desc

    @Slot(str)
    def sortLedgerBy(self, how: str) -> None:
        """정렬 기준을 바꾼다. 같은 기준을 다시 누르면 오름/내림을 뒤집는다."""
        how = "amount" if how == "amount" else "date"
        if how == self._ledger_sort:
            self._ledger_desc = not self._ledger_desc
        else:
            self._ledger_sort, self._ledger_desc = how, True
        self._ledger_model.set_sort(self._ledger_sort, self._ledger_desc)
        self.ledgerChanged.emit()

    @Property(str, notify=ledgerChanged)
    def ledgerDay(self) -> str:
        """하루만 보고 있으면 'YYYY-MM-DD', 아니면 빈 문자열."""
        return self._ledger_day if len(self.ledgerPeriod) == 10 else ""

    @Slot(str)
    def showLedgerDay(self, day: str) -> None:
        """달력에서 하루를 눌렀을 때. 같은 날을 또 누르면 그 달 전체로 돌아간다."""
        day = (day or "")[:10]
        if day and day == self._ledger_day:
            day = ""
        if day and len(day) == 10:
            self._ledger_year, self._ledger_month = day[:4], int(day[5:7])
        self._ledger_day = day
        self._ledger_model.set_period(self.ledgerPeriod)
        self._apply_filters()

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerCalendar(self) -> list[dict]:
        """달력 한 장 (앞뒤 빈칸까지 채운 7칸 × 줄).

        [{date, day, inMonth, isToday, isChosen, income, cost, net, count}]
        """
        if not self._ledger_year or self._ledger_month <= 0:
            return []
        ym = f"{self._ledger_year}-{self._ledger_month:02d}"
        days = self._ws.ledger.month_days(ym)
        if not days:
            return []
        first = date(int(ym[:4]), int(ym[5:7]), 1)
        lead = (first.weekday() + 1) % 7          # 일요일부터 시작하는 달력
        today = date.today().isoformat()
        cells: list[dict] = [{"date": "", "day": 0, "inMonth": False, "isToday": False,
                              "isChosen": False, "income": 0.0, "cost": 0.0,
                              "net": 0.0, "count": 0} for _ in range(lead)]
        for d in days:
            cells.append({**d, "inMonth": True, "isToday": d["date"] == today,
                          "isChosen": d["date"] == self._ledger_day})
        while len(cells) % 7:
            cells.append({"date": "", "day": 0, "inMonth": False, "isToday": False,
                          "isChosen": False, "income": 0.0, "cost": 0.0,
                          "net": 0.0, "count": 0})
        return cells

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerUsedPays(self) -> list[str]:
        """그 기간에 실제로 쓴 결제수단 (거르기 목록용)."""
        return ["전체"] + self._ws.ledger.pays_used(self.ledgerPeriod)

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerPays(self) -> list[str]:
        """고를 수 있는 결제수단 (팝업용). 직접 적은 이름도 목록에 남는다."""
        return self._ws.ledger.pays()

    @Slot(str, result="QVariantList")
    def ledgerByPay(self, kind: str) -> list[dict]:
        """결제수단별 합계 [{label, value, share}] — 지금 보고 있는 기간."""
        rows = self._ws.ledger.by_pay(self.ledgerPeriod, kind if kind in ("income", "cost") else "cost")
        total = sum(v for _, v in rows)
        # label 은 보여 주기만 한다 (원래 이름은 name)
        return [{"name": n, "label": tr(n), "value": v, "share": (v / total) if total else 0.0}
                for n, v in rows]

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerUsedCategories(self) -> list[str]:
        """현재 기간에 실제로 쓴 분류 (필터 콤보박스용, 맨 앞에 '전체')."""
        return ["전체"] + self._ws.ledger.categories_used(self.ledgerPeriod)

    @Property(bool, notify=ledgerChanged)
    def ledgerFiltered(self) -> bool:
        return bool(self._ledger_query or self._ledger_kind or self._ledger_category
                    or self._ledger_pay or self._ledger_min or self._ledger_max
                    or self.ledgerDay)

    @Slot()
    def clearLedgerFilters(self) -> None:
        if self.ledgerFiltered:
            self._ledger_query = self._ledger_kind = self._ledger_category = ""
            self._ledger_pay = ""
            self._ledger_min = self._ledger_max = 0.0
            self._ledger_day = ""
            self._ledger_model.set_period(self.ledgerPeriod)
            self._apply_filters()

    @Property("QVariantMap", notify=ledgerChanged)
    def ledgerFilteredSummary(self) -> dict:
        """걸러진 내역만의 {income, cost, net, count} (필터가 없으면 기간 전체와 같다)."""
        income = cost = 0.0
        count = 0
        for e in self._ws.ledger.entries:
            if not self._ws.ledger.matches(e, self.ledgerPeriod, self._ledger_query,
                                           self._ledger_kind, self._ledger_category,
                                           self._ledger_pay, self._ledger_min,
                                           self._ledger_max):
                continue
            count += 1
            if e.is_income:
                income += e.amount
            else:
                cost += e.amount
        return {"income": income, "cost": cost, "net": income - cost, "count": count}

    # ---- 지난 기간 대비 ----
    @Property("QVariantMap", notify=ledgerChanged)
    def ledgerPrev(self) -> dict:
        """직전 기간(지난달 또는 작년)과의 비교.
        {has, label, income, cost, net, costDiff, incomeDiff, costPct, incomePct}"""
        prev = prev_period(self.ledgerPeriod)
        s = self._ws.ledger.summary(self.ledgerPeriod)
        # 비교할 게 없어도 칸은 모두 채워서 돌려준다 (QML 바인딩이 undefined 를 보지 않게)
        empty = {"has": False, "label": "", "income": 0.0, "cost": 0.0, "net": 0.0,
                 "incomeDiff": 0.0, "costDiff": 0.0, "incomePct": 0.0, "costPct": 0.0}
        if not prev:
            return empty
        p = self._ws.ledger.summary(prev)
        if p["count"] == 0:
            return empty
        label = tr("작년") if len(prev) == 4 else tr("지난달")

        def pct(now: float, before: float) -> float:
            return ((now - before) / before * 100.0) if before > 0 else 0.0

        return {
            "has": True, "label": label,
            "income": p["income"], "cost": p["cost"], "net": p["net"],
            "incomeDiff": s["income"] - p["income"], "costDiff": s["cost"] - p["cost"],
            "incomePct": pct(s["income"], p["income"]), "costPct": pct(s["cost"], p["cost"]),
        }

    # ---- 날짜 구분 헤더 ----
    @Slot(str, result="QVariantMap")
    def ledgerDayInfo(self, day: str) -> dict:
        """날짜 구분줄에 쓸 {label, net}"""
        d = parse_date(day)
        if not d:
            return {"label": day, "net": 0.0}
        return {"label": _day_text(d) + " " + tr(_WEEKDAY_PAREN[d.weekday()]),
                "net": self._ws.ledger.day_total(day)}

    # ---- 반복 / 복사 ----
    @Slot(str, str, float, str, str, int, str)
    @Slot(str, str, float, str, str, int)
    @undoable("가계부 내역 반복 추가")
    def addEntryRepeat(self, date_str: str, category: str, amount: float,
                       name: str, note: str, months: int, pay: str = "") -> None:
        """같은 내역을 months 달 동안 (이번 달 포함) 넣는다."""
        months = max(1, min(60, int(months)))
        e = Entry(date_str, category, amount, name.strip(),
                  kind=self._ws.ledger.kind_of(category), note=note.strip(), pay=pay.strip())
        self._ws.ledger.add(e)
        made = self._ws.ledger.repeat(e, months)
        if not self._ledger_year:
            self._ledger_year, self._ledger_month = e.year, e.day.month
        self._ledger_model.set_period(self.ledgerPeriod)
        self._ledger_touched()
        self._set_status(tr("가계부 추가: {category} {amount}").format(
                             category=tr(e.category), amount=won(e.amount))
                         + (" · " + tr("{n}개월 반복").format(n=len(made) + 1) if made else ""))

    @Slot()
    @undoable("지난달 복사")
    def copyPreviousMonth(self) -> None:
        """지난달 내역을 이번 달로 복사한다 (월을 고른 상태에서만)."""
        if self._ledger_month <= 0:
            self._set_status(tr("월을 고른 뒤에 쓸 수 있습니다."))
            return
        dst = self.ledgerPeriod
        src = shift_month(dst, -1)
        made = self._ws.ledger.copy_month(src, dst)
        if not made:
            self._set_status(tr("{month} 에 복사할 내역이 없습니다.").format(month=src))
            return
        self._ledger_touched()
        self._set_status(tr("지난달({month}) 내역 {n}건을 복사했습니다.").format(month=src, n=len(made)))

    # ---- 계획 항목을 가계부로 ----
    #   계획의 분류 → 가계부 분류. 없는 분류(현금·예금)는 기록할 거리가 아니다
    PLAN_TO_LEDGER = {
        # 가계부 주거 1차가 갈라진 뒤로는 이름이 그대로 맞아떨어진다
        Category.RENT: "월세",
        Category.MAINT: "관리비",
        Category.DEPOSIT: "보증금",
        Category.FIXED: "기타 지출",
        Category.EXPENSE: "기타 지출",
        Category.INCOME: "급여",
        Category.INCOME_ONCE: "기타 수입",
        Category.LOAN: "대출 상환",
        Category.SAVING: "저축/투자",
    }

    def _ledger_cat(self, it: Item) -> str:
        """이 항목을 가계부의 어느 분류로 볼지. 직접 정해 두었으면 그것이 먼저다."""
        want = (it.ledger_category or "").strip()
        if want and want in self._ws.ledger.categories():
            return want
        return self.PLAN_TO_LEDGER.get(it.category, "")

    @Slot(int, result="QVariantList")
    @Slot(result="QVariantList")
    def ledgerCategoryChoices(self, cat_index: int = -1) -> list[dict]:
        """항목 팝업의 '가계부 분류' 목록 — 맨 앞은 자동(분류표대로)."""
        auto = ""
        if 0 <= cat_index < len(CATEGORY_LIST):
            auto = self.PLAN_TO_LEDGER.get(CATEGORY_LIST[cat_index], "")
        head = tr("자동 ({auto})").format(auto=tr(auto)) if auto else tr("자동 (기록 안 함)")
        return [{"value": "", "label": head}] + [
            {"value": c, "label": c} for c in self._ws.ledger.categories()]

    def _ledger_month_key(self) -> str:
        """가계부에 넣을 달 ('YYYY-MM'). 가계부에서 달을 골라 놨으면 그 달, 아니면 이번 달."""
        if self._ledger_year and self._ledger_month > 0:
            return f"{self._ledger_year}-{self._ledger_month:02d}"
        return month_key(date.today())

    @staticmethod
    def _ym_text(ym: str) -> str:
        return tr("{y}년 {m}월").format(y=ym[:4], m=int(ym[5:7]))

    def _ledger_plan(self, it: Item) -> tuple[float, str, str]:
        """이 항목을 가계부의 그 달에 넣는다면 (금액, 날짜, 못 넣는 까닭).

        예전에는 금액을 늘 **기준일 달(0개월)** 로 셌고, 일시 수입·지출은
        **날짜를 안 보고** 총액을 넣었다. 그래서 내년 6월에 시작하는 월급은
        고른 달이 6월이어도 '오고 가는 돈이 없다' 로 거절됐고, 석 달 뒤에 들어올
        일시 수입은 이번 달 가계부에 통째로 들어갔다. 이제 **넣을 달** 로 센다.
        """
        conv = self._plan.in_base(it)          # 가계부는 기준 통화로 적는다
        if conv is None:
            return 0.0, "", tr("{cur} 환율을 정하지 않았습니다").format(cur=it.currency)
        it = conv
        ym = self._ledger_month_key()
        b = self._plan.basis
        day = it.pay_day if it.pay_day > 0 else date.today().day
        when = same_day_in(ym, day)

        # 매달 오고 가는 돈 — 그 날짜가 계획의 몇 개월째인지로 센다
        m = month_offset(b, parse_date(when))
        if it.category == Category.LOAN:
            monthly = it.payment_at(m, b)
        else:
            monthly = it.monthly_cost_at(m, b) or it.monthly_income_at(m, b)
        if monthly > 0:
            return monthly, when, ""

        # 일시 수입·지출 — 그 달에 실제로 오가는 것만
        once = it.once_cost() or it.once_income()
        if once > 0:
            d = parse_date(it.start_date) if it.date_mode == "once" else None
            if d is None:                       # 날짜를 안 정한 일시 돈: 고른 달에 넣는다
                return once, when, ""
            dk = month_key(d)
            diff = (int(ym[:4]) * 12 + int(ym[5:7])) - (d.year * 12 + d.month)
            hit = diff == 0
            if it.repeats and diff > 0 and diff % it.every == 0:
                ed = parse_date(it.end_date)
                hit = ed is None or ym <= month_key(ed)
            if hit:
                return once, same_day_in(ym, d.day), ""
            how = (tr("{month}부터 {n}개월마다").format(month=self._ym_text(dk), n=it.every)
                   if it.repeats else self._ym_text(dk))
            return 0.0, "", tr("'{name}' 은(는) {how} 오고 가는 돈이라 {month} 가계부에는 넣지 않았습니다."
                               ).format(name=it.name, how=how, month=self._ym_text(ym))

        sd, ed = parse_date(it.start_date), parse_date(it.end_date)
        if it.uses_dates and sd and month_key(sd) > ym:
            return 0.0, "", tr("'{name}' 은(는) {start}부터라 {month}에는 오고 가는 돈이 없습니다.").format(
                name=it.name, start=self._ym_text(month_key(sd)), month=self._ym_text(ym))
        if it.uses_dates and ed and month_key(ed) < ym:
            return 0.0, "", tr("'{name}' 은(는) {end}에 끝나서 {month}에는 오고 가는 돈이 없습니다.").format(
                name=it.name, end=self._ym_text(month_key(ed)), month=self._ym_text(ym))
        return 0.0, "", tr("'{name}' 은(는) {month}에는 오고 가는 돈이 없습니다.").format(
            name=it.name, month=self._ym_text(ym))

    @Slot(int, result=bool)
    @undoable("계획에서 가져오기")
    def toLedger(self, source_row: int) -> bool:
        """계획 항목 하나를 가계부에 기록한다. 같은 이름이 이미 있으면 넣지 않는다."""
        if not (0 <= source_row < len(self._plan.items)):
            return False
        it = self._plan.items[source_row]
        cat = self._ledger_cat(it)
        if not cat:
            self.failed.emit(tr("'{category}' 분류는 가계부에 기록할 수 없습니다.").format(
                category=tr(it.category.value)))
            return False
        amount, day, why = self._ledger_plan(it)
        if amount <= 0:
            self.failed.emit(why)
            return False

        period = day[:7]
        if self._ws.ledger.has_name(period, it.name):
            self.failed.emit(tr("'{name}' 은(는) 이미 {month} 가계부에 있습니다.").format(
                name=it.name, month=self._ym_text(period)))
            return False

        self._ws.ledger.add(Entry(day, cat, amount, it.name, note=tr("계획에서 가져옴")))
        if not self._ledger_year:
            self._ledger_year, self._ledger_month = period[:4], int(period[5:7])
            self._ledger_model.set_period(self.ledgerPeriod)
        self._ledger_touched()
        msg = (tr("가계부 {month} {day}일에 기록했습니다").format(
                   month=self._ym_text(period), day=int(day[8:10]))
               + f"  ·  {it.name} {won(amount)}")
        self._set_status(msg)
        # 상태 줄은 본 창 아래에만 있다 — 따로 띄운 항목 창에서 누르면 아무
        # 표시도 없어서 들어갔는지 알 수 없었다. 창마다 알림으로 띄우게 알린다.
        self.ledgerRecorded.emit(msg)
        return True

    @Slot(result=int)
    @undoable("계획에서 가져오기")
    def importPlanToLedger(self) -> int:
        """계획 항목을 한꺼번에 가계부에 기록한다. 이름이 겹치는 것은 건너뛴다."""
        period = self._ledger_month_key()
        added = skipped = 0
        for it in list(self._plan.items):
            cat = self._ledger_cat(it)
            amount, day, _why = self._ledger_plan(it) if cat else (0.0, "", "")
            if amount <= 0:
                continue
            if self._ws.ledger.has_name(period, it.name):
                skipped += 1
                continue
            # 항목마다 제 날짜로 (월급 25일, 월세 1일 …)
            self._ws.ledger.add(Entry(day, cat, amount, it.name, note=tr("계획에서 가져옴")))
            added += 1

        if not added and not skipped:
            self.failed.emit(tr("가계부에 기록할 항목이 없습니다."))
            return 0
        if not added:
            self.failed.emit(tr("{n}건 모두 이미 가계부에 있습니다.").format(n=skipped))
            return 0
        if not self._ledger_year:
            self._ledger_year, self._ledger_month = period[:4], int(period[5:7])
            self._ledger_model.set_period(self.ledgerPeriod)
        self._ledger_touched()
        msg = (tr("계획에서 {n}건을 가계부 {month}에 기록했습니다.").format(
                   n=added, month=self._ym_text(period))
               + (" " + tr("({n}건은 이미 있어 건너뜀)").format(n=skipped) if skipped else ""))
        self._set_status(msg)
        self.ledgerRecorded.emit(msg)
        return added

    # ---- 여러 건 한꺼번에 ----
    @Property(int, notify=selectionChanged)
    def selectedCount(self) -> int:
        return len(self._selected)

    @Property("QVariantMap", notify=selectionChanged)
    def selectionSummary(self) -> dict:
        """고른 줄의 {count, income, cost, net}."""
        income = cost = 0.0
        for i in sorted(self._selected):
            if not (0 <= i < len(self._ws.ledger.entries)):
                continue
            e = self._ws.ledger.entries[i]
            if e.is_income:
                income += e.amount
            else:
                cost += e.amount
        return {"count": len(self._selected), "income": income, "cost": cost,
                "net": income - cost}

    @Slot(int)
    def toggleEntrySelected(self, row: int) -> None:
        """한 줄을 골랐다 풀었다 한다 (row 는 Ledger.entries 번호)."""
        if not (0 <= row < len(self._ws.ledger.entries)):
            return
        self._selected.discard(row) if row in self._selected else self._selected.add(row)
        self._ledger_model.refresh_selection()
        self.selectionChanged.emit()

    @Slot()
    def selectVisibleEntries(self) -> None:
        """지금 걸러져 보이는 줄을 모두 고른다. 이미 다 골랐으면 모두 푼다."""
        rows = set(self._ledger_model.visible_sources())
        if rows and rows <= self._selected:
            self._selected -= rows
        else:
            self._selected |= rows
        self._ledger_model.refresh_selection()
        self.selectionChanged.emit()

    @Slot()
    def clearSelection(self) -> None:
        self._clear_selection()

    @Slot(result=int)
    @undoable("가계부 내역 여러 건 삭제")
    def removeSelectedEntries(self) -> int:
        """고른 줄을 한꺼번에 지운다. 지운 건수를 돌려준다."""
        rows = sorted(self._selected, reverse=True)      # 뒤에서부터 지워야 번호가 안 밀린다
        gone = 0
        for i in rows:
            if self._ws.ledger.remove(i):
                gone += 1
        if not gone:
            return 0
        self._clear_selection()
        self._ledger_touched()
        self._set_status(tr("가계부 내역 {n}건을 지웠습니다.").format(n=gone))
        return gone

    @Slot(str, result=int)
    @undoable("가계부 분류 여러 건 바꾸기")
    def setSelectedCategory(self, category: str) -> int:
        """고른 줄의 분류를 한꺼번에 바꾼다. 수입/지출도 새 분류를 따라간다."""
        if not category:
            return 0
        kind = self._ws.ledger.kind_of(category)
        changed = 0
        for i in sorted(self._selected):
            if not (0 <= i < len(self._ws.ledger.entries)):
                continue
            e = self._ws.ledger.entries[i]
            if e.category == category:
                continue
            e.category, e.kind = category, kind
            changed += 1
        if not changed:
            return 0
        self._ledger_touched()
        self._set_status(tr("{n}건의 분류를 '{category}' 로 바꿨습니다.").format(
            n=changed, category=tr(category)))
        return changed

    @Slot(str, result=int)
    @undoable("결제수단 여러 건 바꾸기")
    def setSelectedPay(self, pay: str) -> int:
        """고른 줄의 결제수단을 한꺼번에 바꾼다 ('지정 안 함' 이면 비운다)."""
        want = "" if pay in ("지정 안 함", "전체") else (pay or "").strip()
        changed = 0
        for i in sorted(self._selected):
            if not (0 <= i < len(self._ws.ledger.entries)):
                continue
            e = self._ws.ledger.entries[i]
            if e.pay == want:
                continue
            e.pay = want
            changed += 1
        if not changed:
            return 0
        self._ledger_touched()
        self._set_status(tr("{n}건의 결제수단을 '{pay}' 으로 바꿨습니다.").format(
            n=changed, pay=tr(want) if want else tr("지정 안 함")))
        return changed

    # ---- 가져오기 (CSV · 엑셀 · 메모장 · 붙여넣기) ----
    IMPORT_PREVIEW = 200                 # 미리보기에 보여 줄 최대 줄 수

    def _dupe_keys(self) -> set:
        return {(e.date, round(e.amount), e.name.strip(), e.kind) for e in self._ws.ledger.entries}

    def _mark_import(self, rows: list[dict], problems: list[str], how: str, source: str) -> dict:
        """읽어 온 줄에 '이미 있는 내역인가' 를 표시하고 미리보기를 만든다."""
        seen = self._dupe_keys()
        self._import = []
        for r in rows:
            key = (r["date"], round(r["amount"]), (r.get("name") or "").strip(), r["kind"])
            r = dict(r)
            r["dupe"] = key in seen
            seen.add(key)                 # 파일 안에서 같은 줄이 두 번 나오는 것도 중복으로 본다
            self._import.append(r)
        dupes = sum(1 for r in self._import if r["dupe"])
        income = sum(r["amount"] for r in self._import if r["kind"] == "income")
        cost = sum(r["amount"] for r in self._import if r["kind"] != "income")
        self._import_info = {
            "ok": bool(self._import),
            "source": source, "how": how,
            "count": len(self._import), "dupes": dupes, "fresh": len(self._import) - dupes,
            "income": income, "cost": cost,
            "problems": problems[:30], "problemCount": len(problems),
            "from": min((r["date"] for r in self._import), default=""),
            "to": max((r["date"] for r in self._import), default=""),
        }
        self.importChanged.emit()
        return self._import_info

    # @Slot 하나만 (위 previewPlanImportFile 의 까닭과 같다)
    @Slot(str, result="QVariantMap")
    def previewImportFile(self, url_or_path: str, password: str = "") -> dict:
        """파일을 읽어 미리보기를 만든다 (아직 가계부에 넣지 않는다)."""
        path = self._to_path(url_or_path)
        self._import_path = path
        try:
            rows, problems, how = parse_file(path, password=password)
        except Exception as e:                      # 파일이 깨졌거나 열 수 없을 때
            self._import, self._import_info = [], {
                "ok": False, "source": path.name, "how": "",
                "count": 0, "dupes": 0, "fresh": 0, "income": 0.0, "cost": 0.0,
                "problems": [str(e)], "problemCount": 1, "from": "", "to": "",
                # 이 둘이 켜지면 화면이 비밀번호 칸을 띄운다
                "needsPassword": isinstance(e, (NeedsPassword, WrongPassword)),
                "wrongPassword": isinstance(e, WrongPassword),
            }
            self.importChanged.emit()
            self.failed.emit(tr("가져오기 실패: {file} — {error}").format(file=path.name, error=e))
            return self._import_info
        return self._mark_import(rows, problems, how, path.name)

    @Slot(str, result="QVariantMap")
    def previewImportText(self, text: str) -> dict:
        """붙여넣은 글로 미리보기를 만든다."""
        rows, problems, how = parse_text(text or "")
        return self._mark_import(rows, problems, how, tr("붙여넣은 글"))

    @Property("QVariantMap", notify=importChanged)
    def importInfo(self) -> dict:
        return dict(self._import_info)

    @Property("QVariantList", notify=importChanged)
    def importRows(self) -> list[dict]:
        """미리보기 줄 [{date, amount, amountText, kind, name, category, pay, note, dupe}]"""
        out = []
        for r in self._import[:self.IMPORT_PREVIEW]:
            out.append({**r, "amountText": ("+" if r["kind"] == "income" else "-") + won(r["amount"])})
        return out

    @Slot(str, result="QVariantMap")
    def retryImportWithPassword(self, password: str) -> dict:
        """암호가 걸려 못 읽은 파일을 비밀번호와 함께 다시 읽는다.

        비밀번호는 여기 머물지 않는다 — 넘겨서 쓰고 버린다.
        """
        if self._import_path is None:
            return self._import_info
        return self.previewImportFile(str(self._import_path), password)

    @Slot()
    def cancelImport(self) -> None:
        self._import_path = None
        if self._import or self._import_info:
            self._import, self._import_info = [], {}
            self.importChanged.emit()

    def _import_category(self, name: str, kind: str) -> tuple[str, str]:
        """파일에 적힌 분류를 쓸 수 있는 분류로. (분류, 메모에 덧붙일 말)"""
        lg = self._ws.ledger
        name = (name or "").strip()
        fallback = "기타 수입" if kind == "income" else "기타 지출"
        if not name:
            return fallback, ""
        if name in lg.categories():
            return name, ""
        if lg.add_category(name, kind) == "":       # 없는 분류는 만들어 준다
            return name, ""
        return fallback, tr("원래 분류: {name}").format(name=name)

    @Slot(bool, str, result=int)
    @Slot(bool, result=int)
    @Slot(result=int)
    @undoable("가계부 가져오기")
    def applyImport(self, skip_dupes: bool = True, default_pay: str = "") -> int:
        """미리보기의 줄을 가계부에 넣는다. 넣은 건수를 돌려준다."""
        if not self._import:
            return 0
        added = 0
        months: dict[str, int] = {}       # 실제로 넣은 줄이 어느 달에 몇 건 떨어졌나
        for r in self._import:
            if skip_dupes and r.get("dupe"):
                continue
            cat, extra = self._import_category(r.get("category", ""), r["kind"])
            note = (r.get("note") or "").strip()
            if extra:
                note = f"{note} ({extra})".strip() if note else extra
            self._ws.ledger.add(Entry(r["date"], cat, r["amount"], (r.get("name") or "").strip(),
                                      kind=r["kind"], note=note,
                                      pay=(r.get("pay") or default_pay).strip()))
            ym = str(r["date"])[:7]
            months[ym] = months.get(ym, 0) + 1
            added += 1
        if not added:
            self._set_status(tr("넣을 내역이 없습니다 (모두 이미 있는 내역)."))
            return 0
        self._import, self._import_info = [], {}
        self.importChanged.emit()
        # **넣은 것이 보이는 기간으로 맞춘다.** 전에는 보고 있던 기간이 이미
        # 있으면 그대로 두고, 없을 때만 '가장 최근 달' 로 갔다. 그래서 두 가지가
        # 생겼다: (1) 넣은 내역이 보고 있던 기간 밖이면 한 줄도 안 보이고,
        # (2) 11월 98건 + 12월 1건을 넣으면 12월로 가서 **1건만** 보였다
        # (토스뱅크 거래내역이 그랬다). 한 달에 몰려 있으면 그 달, 여러 달에
        # 걸쳐 있으면 그 해 전체로 간다.
        #
        # 해가 둘로 갈리면(12월~1월. 연말 내려받기에서 아주 흔하다) **많이 들어온
        # 해**로 간다. '해 전체' 라는 자리는 없다 — `_ledger_year` 를 비우면
        # 제목이 '기록 없음' 으로 읽히고 해 고르는 칸에도 그 자리가 없다. 대신
        # 지금 안 보이는 것이 몇 건인지 상태 줄에 적어 준다.
        rest = 0
        if months:
            per_year: dict[str, int] = {}
            for ym, n in months.items():
                per_year[ym[:4]] = per_year.get(ym[:4], 0) + n
            year = max(sorted(per_year, reverse=True), key=lambda y: per_year[y])
            yms = [ym for ym in months if ym[:4] == year]
            rest = added - per_year[year]
            self._ledger_year = year
            self._ledger_month = int(yms[0][5:7]) if len(yms) == 1 else 0
            self._ledger_day = ""
            self._apply_period()
        self._ledger_touched()
        msg = tr("가계부로 {n}건을 가져왔습니다.").format(n=added)
        if rest:
            msg += "  ·  " + tr("{n}건은 다른 해에 있습니다 — 해를 바꿔 보세요.").format(n=rest)
        self._set_status(msg)
        return added

    # ---- 분류별 예산 ----
    @Property(bool, notify=budgetsChanged)
    def hasBudgets(self) -> bool:
        return self._ws.ledger.has_budgets()

    @Property(int, notify=budgetsChanged)
    def budgetMonths(self) -> int:
        """지금 보고 있는 기간이 몇 달치인가 (월=1, 연=12)."""
        return self._ws.ledger.period_months(self.ledgerPeriod)

    @Property("QVariantList", notify=budgetsChanged)
    def ledgerBudgets(self) -> list[dict]:
        """분류별 예산 현황 [{category, limit, spent, left, ratio, over}]"""
        return self._ws.ledger.budget_rows(self.ledgerPeriod)

    @Property("QVariantMap", notify=budgetsChanged)
    def ledgerBudgetTotals(self) -> dict:
        return self._ws.ledger.budget_totals(self.ledgerPeriod)

    @Property("QVariantList", notify=budgetsChanged)
    def budgetEditRows(self) -> list[dict]:
        """예산 설정 팝업용 — 지출 분류 전체와 지금 정해진 한 달 예산."""
        return [{"category": c, "limit": self._ws.ledger.budget_of(c)}
                for c in self._ws.ledger.cost_categories()]

    @Slot(str, float)
    def setBudget(self, category: str, amount: float) -> None:
        """예산만 바꾼다. 내역·집계는 그대로이므로 budgetsChanged 만 보낸다 (슬라이더를 끌 때 가볍게)."""
        self._ws.ledger.set_budget(category, amount)
        self._mark_dirty()
        self.budgetsChanged.emit()

    @Slot()
    @undoable("예산 지우기")
    def clearBudgets(self) -> None:
        self._ws.ledger.budgets.clear()
        self.budgetsChanged.emit()
        self._set_status(tr("예산을 모두 지웠습니다."))

    @Slot()
    @undoable("실적으로 예산 채우기")
    def fillBudgetsFromPeriod(self) -> None:
        """지금 보고 있는 기간에 실제로 쓴 금액(월평균)을 예산으로 채운다."""
        n = self._ws.ledger.budget_from_period(self.ledgerPeriod)
        self.budgetsChanged.emit()
        self._set_status(tr("{period} 실적으로 예산 {n}개를 채웠습니다.").format(
                             period=self.ledgerPeriodText, n=n)
                         if n else tr("채울 지출 기록이 없습니다."))

    # ---- 고정 지출·수입 ----
    @Property("QVariantList", notify=fixedChanged)
    def fixedRows(self) -> list[dict]:
        """고정 지출·수입 규칙 목록 (수입 먼저, 그 다음 금액이 큰 것부터)."""
        lg = self._ws.ledger
        rows = []
        for f in lg.fixed:
            rows.append({
                "rid": f.rid, "name": f.name, "label": f.label,
                "category": f.category, "amount": f.amount,
                "amountText": ("+" if f.is_income else "-") + won(f.amount),
                "day": f.day, "kind": f.kind, "note": f.note, "pay": f.pay,
                "start": f.start, "end": f.end, "active": f.active,
                "made": len(lg.fixed_entries(f.rid)),
                "periodText": (f.start or "") + " ~ " + (f.end or tr("계속")),
            })
        rows.sort(key=lambda r: (r["kind"] != "income", -r["amount"]))
        return rows

    @Property("QVariantMap", notify=fixedChanged)
    def fixedTotals(self) -> dict:
        """쉬지 않는 규칙의 한 달 합계 {income, cost, net, count}."""
        return self._ws.ledger.fixed_totals()

    @Property(int, notify=fixedChanged)
    def fixedCount(self) -> int:
        return len(self._ws.ledger.fixed)

    def _fixed_touched(self, status: str = "") -> None:
        n = self._apply_fixed()
        if not self._ledger_year and self._ws.ledger.entries:
            m = self._ws.ledger.months()[0]
            self._ledger_year, self._ledger_month = m[:4], int(m[5:7])
            self._ledger_model.set_period(self.ledgerPeriod)
        self.fixedChanged.emit()
        self._ledger_touched()
        if status:
            self._set_status(status + (" · " + tr("내역 {n}건 적음").format(n=n) if n else ""))

    @Slot(str, str, float, int, str, str, str, str, result=str)
    @Slot(str, str, float, int, str, str, str, result=str)
    @Slot(str, str, float, int, str, str, result=str)
    @Slot(str, str, float, int, str, result=str)
    @Slot(str, str, float, int, result=str)
    @undoable("고정 항목 추가")
    def addFixed(self, name: str, category: str, amount: float, day: int,
                 note: str = "", start: str = "", end: str = "", pay: str = "") -> str:
        """고정 지출·수입을 하나 만든다. 만들었으면 빈 문자열, 아니면 까닭을 돌려준다."""
        why = self._check_fixed(category, amount, start, end)
        if why:
            self.failed.emit(why)
            return why
        f = self._ws.ledger.add_fixed(Fixed(name=name, category=category, amount=amount,
                                            day=day, note=note.strip(), pay=pay.strip(),
                                            start=start[:7], end=end[:7]))
        self._fixed_touched((tr("고정 수입 추가: {label} {amount}") if f.is_income
                             else tr("고정 지출 추가: {label} {amount}")).format(
                                 label=tr(f.label), amount=won(f.amount)))
        return ""

    @Slot(str, str, str, float, int, str, str, str, str, result=str)
    @Slot(str, str, str, float, int, str, str, str, result=str)
    @Slot(str, str, str, float, int, str, str, result=str)
    @Slot(str, str, str, float, int, str, result=str)
    @Slot(str, str, str, float, int, result=str)
    @undoable("고정 항목 수정")
    def updateFixed(self, rid: str, name: str, category: str, amount: float, day: int,
                    note: str = "", start: str = "", end: str = "", pay: str = "") -> str:
        """규칙 내용을 바꾼다 (이미 적어 둔 내역은 그대로 둔다)."""
        why = self._check_fixed(category, amount, start, end)
        if why:
            self.failed.emit(why)
            return why
        ok = self._ws.ledger.update_fixed(rid, Fixed(name=name, category=category,
                                                     amount=amount, day=day,
                                                     note=note.strip(), pay=pay.strip(),
                                                     start=start[:7], end=end[:7]))
        if not ok:
            return tr("없는 규칙입니다.")
        self._fixed_touched(tr("고정 항목 수정"))
        return ""

    def _check_fixed(self, category: str, amount: float, start: str, end: str) -> str:
        if not category:
            return tr("분류를 골라 주세요.")
        if not amount or float(amount) <= 0:
            return tr("금액을 넣어 주세요.")
        s, e = (start or "")[:7], (end or "")[:7]
        for v in (s, e):
            if v and (len(v) != 7 or not v[:4].isdigit() or not v[5:7].isdigit()):
                return tr("달은 2026-03 처럼 적어 주세요.")
        if s and e and s > e:
            return tr("끝나는 달이 시작하는 달보다 앞설 수 없습니다.")
        return ""

    @Slot(str, result=bool)
    @undoable("고정 항목 쉬기/돌리기")
    def toggleFixed(self, rid: str) -> bool:
        """쉬게 하거나 다시 돌린다. 다시 돌리면 밀린 달도 그때 적는다."""
        f = self._ws.ledger.fixed_of(rid)
        if f is None:
            return False
        self._ws.ledger.set_fixed_active(rid, not f.active)
        self._fixed_touched((tr("{label} 고정 항목을 다시 돌립니다.") if f.active
                             else tr("{label} 고정 항목을 쉬게 했습니다.")).format(label=tr(f.label)))
        return True

    @Slot(str, bool, result=int)
    @Slot(str, result=int)
    @undoable("고정 항목 삭제")
    def removeFixed(self, rid: str, purge: bool = False) -> int:
        """규칙을 지운다. purge 면 그 규칙이 적어 둔 내역까지 지운다. 지운 내역 수."""
        f = self._ws.ledger.fixed_of(rid)
        if f is None:
            return -1
        label = f.label
        gone = self._ws.ledger.remove_fixed(rid, purge)
        if gone:
            self._clear_selection()
        self.fixedChanged.emit()
        self._ledger_touched()
        self._set_status(tr("고정 항목 삭제: {label}").format(label=tr(label))
                         + (" · " + tr("내역 {n}건도 지움").format(n=gone) if gone else ""))
        return gone

    @Slot(int, result=str)
    @undoable("고정 항목 등록")
    def fixedFromEntry(self, row: int) -> str:
        """적어 둔 내역 하나를 고정 항목으로 올린다 (그 달은 이미 적혀 있으니 다음 달부터)."""
        if not (0 <= row < len(self._ws.ledger.entries)):
            return tr("없는 내역입니다.")
        e = self._ws.ledger.entries[row]
        if e.rule:
            why = tr("이미 고정 항목이 적어 준 내역입니다.")
            self.failed.emit(why)
            return why
        f = self._ws.ledger.add_fixed(Fixed(name=e.name, category=e.category, amount=e.amount,
                                            day=e.day.day, kind=e.kind, note=e.note,
                                            pay=e.pay, start=shift_month(e.ym, 1)))
        self._fixed_touched(tr("고정 항목 등록: {label} {amount}").format(
                                label=tr(f.label), amount=won(f.amount))
                            + " (" + tr("매달 {day}일").format(day=f.day) + ")")
        return ""

    @Slot(result=int)
    @undoable("고정 항목 적용")
    def applyFixedNow(self) -> int:
        """밀린 고정 항목을 지금 적는다 (보통은 앱을 열 때 저절로 적힌다)."""
        n = self._apply_fixed()
        if n:
            self._fixed_touched("")
            self._set_status(tr("고정 항목으로 내역 {n}건을 적었습니다.").format(n=n))
        else:
            self._set_status(tr("밀린 고정 항목이 없습니다."))
        return n

    # ---- 계획 대비 실적 ----
    def _period_months(self, period: str) -> list[str]:
        """'2026-03' → ['2026-03'], '2026' → 1~12월."""
        if len(period) == 7:
            return [period]
        if len(period) == 4:
            return [f"{period}-{m:02d}" for m in range(1, 13)]
        return []

    @Slot(result="QVariantMap")
    def planVsActual(self) -> dict:
        """지금 보고 있는 기간의 계획과 가계부 실적 비교.
        {has, scenario, months, planIn, planOut, planNet, actIn, actOut, actNet,
         inDiff, outDiff, netDiff, outPct}"""
        return self._plan_vs_actual(self.ledgerPeriod)

    @Slot(str, result="QVariantMap")
    def planVsActualFor(self, period: str) -> dict:
        """기간을 직접 주고 비교한다 ('2026-11' 또는 '2026')."""
        return self._plan_vs_actual(period)

    def _plan_vs_actual(self, period: str) -> dict:
        empty = {
            "has": False, "scenario": self._plan.name, "months": 0,
            "planIn": 0.0, "planOut": 0.0, "planNet": 0.0,
            "actIn": 0.0, "actOut": 0.0, "actNet": 0.0,
            "inDiff": 0.0, "outDiff": 0.0, "netDiff": 0.0, "outPct": 0.0,
        }
        if not period:
            return empty
        basis = self._plan.basis
        plan_in = plan_out = 0.0
        counted = 0
        for ym in self._period_months(period):
            m = month_offset(basis, date(int(ym[:4]), int(ym[5:7]), 1))
            if m < 0:
                continue                      # 기준일 이전은 계획이 없다
            counted += 1
            plan_in += self._plan.planned_in_at(m)
            plan_out += self._plan.planned_out_at(m)
        if counted == 0 or (plan_in <= 0 and plan_out <= 0):
            return empty

        s = self._ws.ledger.summary(period)   # noqa: E501
        plan_net = plan_in - plan_out
        return {
            "has": True,
            "scenario": self._plan.name,
            "months": counted,
            "planIn": plan_in, "planOut": plan_out, "planNet": plan_net,
            "actIn": s["income"], "actOut": s["cost"], "actNet": s["net"],
            "inDiff": s["income"] - plan_in,
            "outDiff": s["cost"] - plan_out,
            "netDiff": s["net"] - plan_net,
            "outPct": ((s["cost"] - plan_out) / plan_out * 100.0) if plan_out > 0 else 0.0,
        }

    # ---- 한눈에 보기 (대시보드) ----
    OVERVIEW_MONTHS = 12

    def _recent_yms(self) -> list[str]:
        """대시보드가 보는 기간 — 이번 달까지 최근 12개월."""
        last = month_key(date.today())
        return [shift_month(last, -i) for i in range(self.OVERVIEW_MONTHS - 1, -1, -1)]

    @Property("QVariantMap", notify=summaryChanged)
    def overviewPlan(self) -> dict:
        """계획 쪽 한눈 요약. 숫자는 모두 지금 고른 시나리오 기준이다."""
        p = self._plan
        s = self._s()
        sf = self.shortfall
        return {
            "scenario": p.name, "months": p.months,
            "basis": p.start_date, "end": self.endDate,
            "capital": s.capital, "capitalAtEnd": self.capitalAtEnd,
            "tied": self.tiedCapital,
            "required": s.required, "periodIncome": s.period_income,
            "net": s.net, "target": p.target, "gap": self.gap,
            "progress": self.progress, "peak": self.peakNet,
            "goalMonth": self.goalMonth, "goalDateText": self.goalDateText,
            "monthlyNet": self.monthlyNet, "avgMonthlyNet": self.avgMonthlyNet,
            "itemCount": self.itemCount,
            "shortfallMonth": sf.get("month", -1) if sf.get("has") else -1,
            "shortfallText": sf.get("dateText", ""),
        }

    @Property("QVariantList", notify=ledgerChanged)
    def overviewMonths(self) -> list[dict]:
        """최근 12개월의 가계부 수입·지출·수지 (오래된 달이 앞)."""
        rows = self._recent_month_rows()
        this = month_key(date.today())
        for r in rows:
            r["isThis"] = r["ym"] == this
        return rows

    def _recent_month_rows(self) -> list[dict]:
        """ledger.recent_months 에 화면 말로 된 달 이름(label)을 얹는다."""
        rows = self._ws.ledger.recent_months(self.OVERVIEW_MONTHS)
        for r in rows:
            r["label"] = _month_short(int(r["ym"][5:7]))
        return rows

    @Property("QVariantMap", notify=ledgerChanged)
    def overviewLedger(self) -> dict:
        """최근 12개월 가계부 합계와 월평균. 기록이 있는 달만으로 평균을 낸다."""
        yms = self._recent_yms()
        s = self._ws.ledger.range_summary(yms)
        rows = [r for r in self._recent_month_rows() if r["count"] > 0]
        n = len(rows) or 1
        best = max(rows, key=lambda r: r["net"], default=None)
        worst = min(rows, key=lambda r: r["net"], default=None)
        return {
            "has": s["count"] > 0,
            "from": yms[0], "to": yms[-1], "months": len(rows),
            "income": s["income"], "cost": s["cost"], "net": s["net"], "count": s["count"],
            "avgIncome": s["income"] / n, "avgCost": s["cost"] / n, "avgNet": s["net"] / n,
            "bestLabel": best["label"] if best else "", "bestNet": best["net"] if best else 0.0,
            "worstLabel": worst["label"] if worst else "", "worstNet": worst["net"] if worst else 0.0,
        }

    @Slot(str, result="QVariantList")
    def overviewByCategory(self, kind: str) -> list[dict]:
        """최근 12개월 분류별 합계 [{label, value, share}] — 도넛용."""
        rows = self._ws.ledger.range_by_category(self._recent_yms(), kind)
        total = sum(v for _, v in rows)
        # label 은 보여 주기만 한다 (원래 분류 이름은 name)
        return [{"name": n, "label": tr(n), "value": v, "share": (v / total) if total else 0.0}
                for n, v in rows]

    @Slot(str, result="QVariantList")
    def trendCategories(self, kind: str) -> list[dict]:
        """최근 12개월에 실제로 쓴 분류 [{category, total}] — 많이 쓴 것부터."""
        rows = self._ws.ledger.range_by_category(self._recent_yms(),
                                                 "income" if kind == "income" else "cost")
        return [{"category": c, "total": v} for c, v in rows]

    @Slot(str, str, result="QVariantMap")
    def categoryTrend(self, category: str, kind: str) -> dict:
        """한 분류의 최근 12개월 흐름.

        {has, category, rows, total, avg, last, recent, before, changePct, up, months}
        rows 는 막대 그래프가 그대로 먹는 모양이다 ({label, income, cost, net, isThis}).
        '늘고 있는가' 는 **최근 3개월 평균과 그 앞 3개월 평균**을 견준다 — 한 달만
        보면 큰 지출 한 번에 휘둘리고, 전체 평균과 견주면 흐름이 늦게 드러난다.
        """
        kind = "income" if kind == "income" else "cost"
        yms = self._recent_yms()
        empty = {"has": False, "category": category, "rows": [], "total": 0.0, "avg": 0.0,
                 "last": 0.0, "recent": 0.0, "before": 0.0, "changePct": 0.0,
                 "up": False, "months": 0}
        if not category:
            return empty
        values = self._ws.ledger.category_months(category, yms, kind)
        if not any(values):
            return empty

        this = month_key(date.today())
        rows = []
        for ym, v in zip(yms, values):
            rows.append({"ym": ym, "label": _month_short(int(ym[5:7])),
                         "income": v if kind == "income" else 0.0,
                         "cost": 0.0 if kind == "income" else v,
                         "net": v if kind == "income" else -v,
                         "count": 0, "isThis": ym == this})

        used = [v for v in values if v > 0]
        recent = sum(values[-3:]) / 3.0
        before = sum(values[-6:-3]) / 3.0
        return {
            "has": True, "category": category, "rows": rows,
            "total": sum(values), "avg": (sum(used) / len(used)) if used else 0.0,
            "last": values[-1], "recent": recent, "before": before,
            "changePct": ((recent - before) / before * 100.0) if before > 0 else 0.0,
            "up": recent > before, "months": len(used),
        }

    @Property("QVariantList", notify=budgetsChanged)
    def overviewBudgets(self) -> list[dict]:
        """이번 달 예산 현황 (예산을 정한 분류만, 많이 쓴 순)."""
        rows = self._ws.ledger.budget_rows(month_key(date.today()))
        return [r for r in rows if r["limit"] > 0]

    @Property("QVariantMap", notify=ledgerChanged)
    def overviewThisMonth(self) -> dict:
        """이번 달 가계부 {ym, label, income, cost, net, count} 와 계획 대비."""
        ym = month_key(date.today())
        s = self._ws.ledger.summary(ym)
        return {"ym": ym, "label": tr("{y}년 {m}월").format(y=int(ym[:4]), m=int(ym[5:7])), **s,
                "vsPlan": self._plan_vs_actual(ym)}

    @Slot(result="QVariantList")
    def planVsActualByCategory(self) -> list[dict]:
        """지금 보고 있는 기간의 **분류별** 계획 대비 실적.

        계획 항목은 '가계부에서 볼 분류' 로 묶는다 (팝업에서 정해 두지 않았으면
        분류표대로). 계획에 없던 분류는 계획 0 으로 함께 보여 준다 — 그게 바로
        '계획에 없던 지출' 이기 때문이다.
        [{category, kind, plan, actual, diff, pct, inPlan}] — 계획이 큰 것부터
        """
        period = self.ledgerPeriod
        if not period:
            return []
        basis = self._plan.basis
        months = [m for m in (month_offset(basis, date(int(ym[:4]), int(ym[5:7]), 1))
                              for ym in self._period_months(period)) if m >= 0]
        if not months:
            return []

        plan_out: dict[str, float] = {}
        plan_in: dict[str, float] = {}
        for it in self._plan.live:
            cat = self._ledger_cat(it)
            if not cat:
                continue                       # 현금·예금은 오가는 돈이 아니다
            out = sum(it.planned_out_at(m, basis) for m in months)
            inc = sum(it.planned_in_at(m, basis) for m in months)
            if out > 0:
                plan_out[cat] = plan_out.get(cat, 0.0) + out
            if inc > 0:
                plan_in[cat] = plan_in.get(cat, 0.0) + inc

        rows = []
        for kind, planned in (("cost", plan_out), ("income", plan_in)):
            actual = dict(self._ws.ledger.by_category(period, kind))
            for cat in set(planned) | set(actual):
                p, a = planned.get(cat, 0.0), actual.get(cat, 0.0)
                rows.append({
                    "category": cat, "kind": kind,
                    "plan": p, "actual": a, "diff": a - p,
                    "pct": ((a - p) / p * 100.0) if p > 0 else 0.0,
                    "inPlan": p > 0,
                })
        rows.sort(key=lambda r: (r["kind"] != "cost", -max(r["plan"], r["actual"])))
        return rows

    @Property(bool, notify=ledgerChanged)
    def canCopyPreviousMonth(self) -> bool:
        if self._ledger_month <= 0:
            return False
        return self._ws.ledger.summary(shift_month(self.ledgerPeriod, -1))["count"] > 0

    @Property(QObject, constant=True)
    def ledgerItems(self) -> QObject:
        """가계부 내역 모델 (현재 기간)."""
        return self._ledger_model

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerCategories(self) -> list[dict]:
        """가계부 분류 [{value, kind, custom, group, first}] — 1차 → 2차 두 단.

        안 쓰는 예전 이름(주거/관리비)은 여기 안 나온다. 쓰고 있으면 나온다.
        """
        return self._ws.ledger.category_rows()

    @Slot(str, str, str, result=str)
    @Slot(str, str, result=str)
    @undoable("분류 추가")
    def addLedgerCategory(self, name: str, kind: str, group: str = "") -> str:
        """분류를 직접 만든다. 만들었으면 빈 문자열, 못 만들었으면 까닭을 돌려준다.

        group(1차)을 비우면 '기타'(수입이면 '수입')에 붙는다.
        """
        why = self._ws.ledger.add_category(name, kind, group)
        if why:
            self.failed.emit(why)
        else:
            self._ledger_touched()
            self._set_status(tr("분류 추가: {name}").format(name=name.strip()))
        return why

    @Slot(str, result=str)
    @undoable("분류 삭제")
    def removeLedgerCategory(self, name: str) -> str:
        """직접 만든 분류를 지운다 (그 분류로 적어 둔 내역이 있으면 거절)."""
        why = self._ws.ledger.remove_category(name)
        if why:
            self.failed.emit(why)
        else:
            self._ledger_touched()
            self._set_status(tr("분류 삭제: {name}").format(name=name))
        return why

    @Property(str, constant=True)
    def today(self) -> str:
        """오늘 날짜 'YYYY-MM-DD' (가계부 입력 기본값)."""
        return date.today().isoformat()

    @Property(str, notify=ledgerChanged)
    def ledgerPeriod(self) -> str:
        """'YYYY' · 'YYYY-MM' · 'YYYY-MM-DD'. 기록이 없으면 빈 문자열.

        하루를 고르면 그것도 '기간' 이다 — 그래야 집계·목록·도넛이 한 자리만
        고치면 모두 그 날 것으로 따라온다.
        """
        if not self._ledger_year:
            return ""
        if self._ledger_month <= 0:
            return self._ledger_year
        ym = f"{self._ledger_year}-{self._ledger_month:02d}"
        return self._ledger_day if self._ledger_day.startswith(ym) else ym

    @Property(str, notify=ledgerChanged)
    def ledgerPeriodText(self) -> str:
        if not self._ledger_year:
            return tr("기록 없음")
        y, m = self._ledger_year, self._ledger_month
        if m <= 0:
            return tr("{y}년").format(y=y)
        if len(self.ledgerPeriod) == 10:
            return tr("{y}년 {m}월 {d}일").format(y=y, m=m, d=int(self._ledger_day[8:10]))
        return tr("{y}년 {m}월").format(y=y, m=m)

    @Property(str, notify=ledgerChanged)
    def ledgerYear(self) -> str:
        return self._ledger_year

    @ledgerYear.setter
    def ledgerYear(self, y: str) -> None:
        # 하루 선택을 지우는 것도 **기간이 바뀌는 일**이다. 전에는 이 줄이 if
        # 바깥에 있어서, 같은 해를 다시 고르면 하루만 풀리고 모델은 그 하루에
        # 머물렀다 — 그 하루에 내역이 없으면 목록이 통째로 비어 보였다.
        y = str(y).strip()
        if y != self._ledger_year or self._ledger_day:
            self._ledger_day = ""
            self._ledger_year = y
            self._apply_period()

    @Property(int, notify=ledgerChanged)
    def ledgerMonth(self) -> int:
        """0 이면 그 해 전체."""
        return self._ledger_month

    @ledgerMonth.setter
    def ledgerMonth(self, m: int) -> None:
        m = max(0, min(12, int(m)))
        if m != self._ledger_month or self._ledger_day:    # 위 ledgerYear 와 같은 까닭
            self._ledger_day = ""
            self._ledger_month = m
            self._apply_period()

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerYears(self) -> list[str]:
        return self._ws.ledger.years()

    @Property("QVariantMap", notify=ledgerChanged)
    def ledgerSummary(self) -> dict:
        """현재 기간의 {income, cost, net, count}"""
        return self._ws.ledger.summary(self.ledgerPeriod)

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerYearMonths(self) -> list[dict]:
        """선택한 해의 1~12월 {month, ym, income, cost, net, count, label}"""
        if not self._ledger_year:
            return []
        rows = self._ws.ledger.year_months(self._ledger_year)
        for r in rows:
            r["label"] = _month_short(r["month"])
        return rows

    @Property("QVariantList", notify=ledgerChanged)
    def ledgerYearTotals(self) -> list[dict]:
        """해마다 {year, income, cost, net, count}"""
        return self._ws.ledger.totals_by_year()

    @Slot(str, result="QVariantList")
    def ledgerByCategory(self, kind: str) -> list[dict]:
        """현재 기간의 분류별 합계 [{label, value, share}] (큰 순)."""
        rows = self._ws.ledger.by_category(self.ledgerPeriod, kind if kind in ("income", "cost") else "cost")
        total = sum(v for _, v in rows)
        # label 은 보여 주기만 한다 (원래 분류 이름은 name)
        return [{"name": n, "label": tr(n), "value": v, "share": (v / total) if total else 0.0}
                for n, v in rows]

    @Slot(float, float, int, str, result="QVariantMap")
    @Slot(float, float, int, result="QVariantMap")
    def growthPreview(self, amount: float, growth: float, years: int, currency: str = "") -> dict:
        with i18n.using_currency(currency):
            return self._growth_preview(amount, growth, years)

    def _growth_preview(self, amount: float, growth: float, years: int) -> dict:
        """해마다 growth% 씩 오르면 years 년 뒤에 얼마가 되는지. {amount, text}"""
        years = max(1, min(40, int(years)))
        later = max(0.0, amount) * ((1.0 + max(0.0, growth) / 100.0) ** years)
        if growth <= 0 or amount <= 0:
            return {"amount": amount, "text": tr("오르지 않습니다")}
        return {"amount": later,
                "text": tr("{years}년 뒤 {amount} (지금보다 +{diff})").format(
                    years=years, amount=won(later), diff=won(later - amount))}

    @Slot(str, result=str)
    def ledgerKindOf(self, category: str) -> str:
        return self._ws.ledger.kind_of(category)

    @Slot(str, str, float, str, str, str)
    @Slot(str, str, float, str, str)
    @Slot(str, str, float, str)
    @Slot(str, str, float)
    @undoable("가계부 내역 추가")
    def addEntry(self, date_str: str, category: str, amount: float, name: str = "",
                 note: str = "", pay: str = "") -> None:
        e = Entry(date_str, category, amount, name.strip(),
                  kind=self._ws.ledger.kind_of(category), note=note.strip(), pay=pay.strip())
        self._ws.ledger.add(e)
        if not self._ledger_year:                 # 첫 기록이면 그 달로 맞춘다
            self._ledger_year, self._ledger_month = e.year, e.day.month
        self._ledger_model.set_period(self.ledgerPeriod)
        self._ledger_touched()
        self._set_status(tr("가계부 추가: {category} {amount}").format(
            category=tr(e.category), amount=won(e.amount)))

    @Slot(int, str, str, float, str, str, str)
    @Slot(int, str, str, float, str, str)
    @Slot(int, str, str, float, str)
    @Slot(int, str, str, float)
    @undoable("가계부 내역 수정")
    def updateEntry(self, row: int, date_str: str, category: str, amount: float,
                    name: str = "", note: str = "", pay: str = "") -> None:
        old = self._ws.ledger.entries[row] if 0 <= row < len(self._ws.ledger.entries) else None
        if self._ws.ledger.update(row, Entry(date_str, category, amount, name.strip(),
                                            kind=self._ws.ledger.kind_of(category),
                                            note=note.strip(),
                                            rule=old.rule if old else "",
                                            pay=pay.strip())):
            self._ledger_touched()
            self._set_status(tr("가계부 수정"))

    @Slot(int)
    @undoable("가계부 내역 삭제")
    def removeEntry(self, row: int) -> None:
        e = self._ws.ledger.remove(row)
        if e:
            self._clear_selection()
            self._ledger_touched()
            self._set_status(tr("가계부 삭제: {category} {amount}").format(
                category=tr(e.category), amount=won(e.amount)))

    @Slot()
    @undoable("가계부 비우기")
    def clearLedger(self) -> None:
        self._clear_selection()
        self._ws.ledger.clear()
        self._reset_ledger()
        self._set_status(tr("가계부를 비웠습니다."))

    def _replace_plan(self, plan: Plan) -> None:
        plan.months = capped_months(plan.months)      # 불러오기·시나리오 갈아타기
        self._plan = plan
        self._cache.clear()
        self._items.set_plan(plan)
        self._grouped.expand_all()
        self.monthsChanged.emit()
        self.targetChanged.emit()
        self.basisDateChanged.emit()
        self._summary_changed()
        self.itemsChanged.emit()
        self.scenariosChanged.emit()
        self.ratesChanged.emit()
