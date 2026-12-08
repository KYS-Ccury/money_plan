"""수정 팝업이 항상 선택한 행의 값을 보여주는지 (슬라이더로 값을 바꾼 뒤에도) 확인."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QMetaObject, QObject, QUrl, Q_ARG, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

from capital_calc.backend import Backend  # noqa: E402
from capital_calc.model import Category, Item, Plan  # noqa: E402
from qml_tree import find_item  # noqa: E402


def _cat_row(backend, name: str) -> int:
    """분류 팝업 콤보에서 그 분류가 몇 번째 줄인지.

    줄 번호는 1차 순서(CATEGORY_TREE)라서 분류 번호(cat_index)와 다르다.
    테스트가 숫자를 외우지 않도록 이름으로 찾는다.
    """
    rows = [c["label"] for c in backend.categoryChoices()]
    assert name in rows, f"{name} 이 목록에 없음: {rows}"
    return rows.index(name)


def _settle(app, ms: int = 400):
    """한눈에 화면의 '잠깐 기다렸다 한 번만' 갱신을 기다린다."""
    from PySide6.QtCore import QEventLoop, QTimer

    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    app.processEvents()


def _load():
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    plan = Plan(months=12, target=1_000_000)
    plan.add(Item("보유 현금", Category.CASH, 60_000_000))
    plan.add(Item("관리비", Category.MAINT, 150_000))
    plan.add(Item("대출", Category.LOAN, 12_000_000, rate=10.0, start_date="2026-04-01", end_date="2026-10-01",
                  repayments=[{"date": "2026-07-01", "amount": 6_000_000}], monthly_repay_rate=2.5))
    backend = Backend(plan)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    return app, engine, backend, win


def test_edit_dialog_shows_selected_row_after_slider_edit():
    app, engine, backend, win = _load()
    dlg = win.findChild(QObject, "itemDialog")
    amount_input = dlg.findChild(QObject, "amountInput")
    assert dlg is not None and amount_input is not None

    # 1) 관리비(150,000) 수정 팝업을 열고 슬라이더로 값을 바꾼다 (commit 호출 = 드래그와 동일 경로)
    QMetaObject.invokeMethod(win, "openEditDialog", Q_ARG("QVariant", 1))
    app.processEvents()
    assert dlg.property("amount") == 150_000
    QMetaObject.invokeMethod(amount_input, "commit", Q_ARG("QVariant", 200_000))
    app.processEvents()
    assert dlg.property("amount") == 200_000
    assert amount_input.property("value") == 200_000
    QMetaObject.invokeMethod(dlg, "close")
    app.processEvents()

    # 2) 다른 행(보유 현금 60,000,000)을 열면 그 행의 값이 보여야 한다
    QMetaObject.invokeMethod(win, "openEditDialog", Q_ARG("QVariant", 0))
    app.processEvents()
    assert dlg.property("amount") == 60_000_000
    assert amount_input.property("value") == 60_000_000, "이전 값이 남아 있음 (바인딩 끊김)"

    engine.deleteLater()


def test_edit_dialog_loads_dates_and_repayments_and_saves():
    from PySide6.QtCore import Q_RETURN_ARG
    app, engine, backend, win = _load()
    dlg = win.findChild(QObject, "itemDialog")

    QMetaObject.invokeMethod(win, "openEditDialog", Q_ARG("QVariant", 2))
    app.processEvents()
    assert dlg.property("startDate") == "2026-04-01"
    assert dlg.property("endDate") == "2026-10-01"
    assert dlg.property("monthlyRepayRate") == 2.5
    reps = QMetaObject.invokeMethod(dlg, "repaymentsJson", Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"))
    assert json.loads(reps) == [{"date": "2026-07-01", "amount": 6_000_000}]

    # 종료일을 비우고 저장 → 무기한
    dlg.setProperty("endDate", "")
    QMetaObject.invokeMethod(dlg, "submit")
    app.processEvents()
    m = backend.items
    idx = m.index(2)
    assert m.data(idx, m.EndDateRole) == ""
    assert m.data(idx, m.StartDateRole) == "2026-04-01"
    assert m.data(idx, m.RepaymentsRole) == [{"date": "2026-07-01", "amount": 6_000_000.0}]
    assert m.data(idx, m.MonthlyRepayRateRole) == 2.5                # 저장 후에도 유지
    engine.deleteLater()


def test_edit_dialog_repay_method_requires_end_date():
    from PySide6.QtCore import Q_RETURN_ARG
    app, engine, backend, win = _load()
    dlg = win.findChild(QObject, "itemDialog")

    QMetaObject.invokeMethod(win, "openEditDialog", Q_ARG("QVariant", 2))
    app.processEvents()
    assert dlg.property("repayMethod") == "rate"            # 상환율만 있던 예전 항목

    # 원리금 균등으로 바꾸고 종료일을 비우면 저장이 막힌다
    QMetaObject.invokeMethod(dlg, "setRepayMethod", Q_ARG("QVariant", "equal_payment"))
    dlg.setProperty("endDate", "")
    app.processEvents()
    assert dlg.property("loanInfo")["needsEnd"] is True
    valid = QMetaObject.invokeMethod(dlg, "datesValid", Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"))
    assert valid is False

    dlg.setProperty("endDate", "2027-04-01")                # 12개월 만기
    app.processEvents()
    info = dlg.property("loanInfo")
    assert not info["needsEnd"] and info["months"] == 12
    assert "원리금 균등" in info["text"] and info["first"] > 0

    QMetaObject.invokeMethod(dlg, "submit")
    app.processEvents()
    m = backend.items
    idx = m.index(2)
    assert m.data(idx, m.RepayMethodRole) == "equal_payment"
    assert m.data(idx, m.MonthlyRepayRateRole) == 0.0       # rate 방식이 아니면 상환율은 버린다
    engine.deleteLater()


def test_ledger_delete_asks_first():
    """가계부의 ✕ 는 바로 지우지 않고 확인 팝업을 띄운다 (되돌릴 수 없으므로)."""
    from capital_calc.ledger import Entry, Ledger
    from capital_calc.model import Workspace

    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    ws = Workspace(plans=[Plan(months=12)])
    ws.ledger = Ledger([
        Entry("2026-11-05", "식비", 30_000, "점심"),
        Entry("2026-11-06", "교통", 1_500, "버스"),
    ])
    backend = Backend(ws)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    win.setProperty("mode", "ledger")
    app.processEvents()

    view = win.findChild(QObject, "ledgerView")
    dlg = view.findChild(QObject, "removeEntryDialog")
    assert view is not None and dlg is not None
    assert not dlg.property("visible")

    before = len(ws.ledger.entries)
    QMetaObject.invokeMethod(view, "confirmRemove",
                             Q_ARG("QVariant", 0), Q_ARG("QVariant", "11월 5일"),
                             Q_ARG("QVariant", "점심"), Q_ARG("QVariant", "식비"),
                             Q_ARG("QVariant", "-30,000원"))
    app.processEvents()
    assert dlg.property("visible"), "확인 팝업이 안 떴다"
    assert "점심" in dlg.property("message")
    assert len(ws.ledger.entries) == before, "묻기도 전에 지워졌다"

    # 확인을 눌러야 지워진다
    QMetaObject.invokeMethod(dlg, "accepted")
    app.processEvents()
    assert len(ws.ledger.entries) == before - 1


def test_entry_dialog_can_make_a_category():
    """팝업의 ＋ 로 분류를 만들면 바로 그 분류가 골라지고, 수입/지출 표시도 따라간다."""
    from capital_calc.ledger import Ledger
    from capital_calc.model import Workspace

    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    ws = Workspace(plans=[Plan(months=12)])
    ws.ledger = Ledger()
    backend = Backend(ws)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    win.setProperty("mode", "ledger")
    app.processEvents()

    dlg = win.findChild(QObject, "entryDialog")
    QMetaObject.invokeMethod(dlg, "openForAdd", Q_ARG("QVariant", "2026-11-11"))
    app.processEvents()
    assert dlg.property("kind") == "cost"
    assert dlg.property("categoryIsCustom") is False

    name = dlg.findChild(QObject, "newCategoryName")
    toggle = dlg.findChild(QObject, "newCategoryToggle")
    assert name is not None and toggle is not None

    # 수입으로 '부모님 용돈' 을 만든다
    toggle.setProperty("checked", True)
    dlg.setProperty("newCatKind", "income")
    name.setProperty("text", "부모님 용돈")
    QMetaObject.invokeMethod(dlg, "createCategory")
    app.processEvents()

    assert "부모님 용돈" in ws.ledger.income_categories()
    assert dlg.property("category") == "부모님 용돈", "만든 분류가 바로 골라져야 한다"
    assert dlg.property("kind") == "income", "수입으로 기록된다고 보여야 한다"
    assert dlg.property("categoryIsCustom") is True
    assert not toggle.property("checked"), "만들고 나면 입력칸이 닫힌다"

    # 그 분류로 적으면 수입으로 들어간다
    backend.addEntry("2026-11-11", "부모님 용돈", 300_000, "엄마")
    assert ws.ledger.summary("")["income"] == 300_000

    # 쓰고 있는 분류는 못 지운다
    assert backend.removeLedgerCategory("부모님 용돈") != ""
    assert "부모님 용돈" in ws.ledger.income_categories()


def test_fixed_dialog_creates_a_rule():
    """고정 팝업의 칸을 채우고 '추가' 를 누르면 규칙이 생기고 내역이 적힌다."""
    from datetime import date

    from capital_calc.ledger import Ledger, month_key
    from capital_calc.model import Workspace

    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    ws = Workspace(plans=[Plan(months=12)])
    ws.ledger = Ledger()
    backend = Backend(ws)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    win.setProperty("mode", "ledger")
    app.processEvents()

    dlg = win.findChild(QObject, "fixedDialog")
    assert dlg is not None
    QMetaObject.invokeMethod(dlg, "openNew")
    app.processEvents()
    assert dlg.property("formOpen") is True

    this_month = month_key(date.today())
    dlg.findChild(QObject, "fixedName").setProperty("text", "월세")
    dlg.findChild(QObject, "fixedAmount").setProperty("text", "600000")
    dlg.findChild(QObject, "fixedDay").setProperty("value", 5)
    dlg.findChild(QObject, "fixedStart").setProperty("text", this_month)
    QMetaObject.invokeMethod(dlg, "save")
    app.processEvents()

    assert backend.fixedCount == 1
    row = backend.fixedRows[0]
    assert (row["name"], row["amount"], row["day"]) == ("월세", 600_000, 5)
    assert dlg.property("formOpen") is False               # 저장하면 칸이 닫힌다
    # 이번 달치가 바로 적혔고, 그 줄에 규칙 번호가 남는다
    assert [e.ym for e in ws.ledger.entries] == [this_month]
    assert ws.ledger.entries[0].rule == row["rid"]

    # 금액이 비면 거절하고 칸은 열린 채로 둔다
    QMetaObject.invokeMethod(dlg, "openNew")
    app.processEvents()
    dlg.findChild(QObject, "fixedAmount").setProperty("text", "")
    QMetaObject.invokeMethod(dlg, "save")
    app.processEvents()
    assert backend.fixedCount == 1
    assert dlg.property("formOpen") is True


def test_overview_page_loads_with_every_chart():
    """'한눈에' 화면이 뜨고, 추이·막대·도넛이 모두 값을 받는지."""
    app, engine, backend, win = _load()
    backend.loadSample()
    QMetaObject.invokeMethod(win, "openOverview")
    # 한눈에 화면의 Loader 는 `asynchronous: true` 다 — processEvents 한 번으로는
    # 아직 Ready 가 아니어서 overviewView 가 없다
    _settle(app)
    assert win.property("mode") == "overview"

    view = win.findChild(QObject, "overviewView")
    assert view is not None and view.property("visible") is True

    trend = win.findChild(QObject, "overviewTrend")
    bars = win.findChild(QObject, "overviewBars")
    pie = win.findChild(QObject, "overviewPie")
    assert trend is not None and bars is not None and pie is not None

    assert len(trend.property("values")) == backend.months + 1
    rows = bars.property("rows")
    assert len(rows) == 12 and rows[-1]["isThis"]
    slices = pie.property("slices")
    assert slices and abs(sum(s["share"] for s in slices) - 1.0) < 1e-6

    # 계획을 바꾸면 그래프도 따라간다.
    # 한눈에 화면은 슬라이더를 끄는 동안 매번 다시 그리지 않고 잠깐 기다렸다가
    # 한 번만 새로 뜨므로, 여기서도 그만큼 기다려 준다.
    before = list(trend.property("values"))
    backend.setProperty("months", backend.months + 6)
    _settle(app)
    assert len(trend.property("values")) == len(before) + 6


def test_undo_button_follows_the_stack():
    """되돌리기·다시 실행 단추는 할 것이 있을 때만 켜진다.

    다시 실행은 예전에는 그때만 **보였는데**, 위 한 줄(`TopBar`)로 올라가며
    늘 제자리에 서고 흐리게만 바뀐다 — 시안이 그렇고, 나타났다 사라지면 옆
    아이콘들이 들썩인다. 그래서 `visible` 이 아니라 `enabled` 를 본다.
    """
    app, engine, backend, win = _load()
    undo = win.findChild(QObject, "undoButton")
    redo = win.findChild(QObject, "redoButton")
    assert undo is not None and redo is not None
    app.processEvents()
    assert undo.property("enabled") is False
    assert redo.property("enabled") is False

    backend.addEntry("2026-11-11", "식비", 12_000, "점심", "")
    app.processEvents()
    assert undo.property("enabled") is True
    assert backend.undoLabel == "가계부 내역 추가"

    backend.undo()
    app.processEvents()
    assert undo.property("enabled") is False
    assert redo.property("enabled") is True


def test_selection_bar_appears_and_acts_on_every_chosen_row():
    """줄을 고르면 띠가 나오고, 거기서 분류 바꾸기·삭제가 한꺼번에 먹는다."""
    from capital_calc.ledger import Entry, Ledger
    from capital_calc.model import Workspace

    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    ws = Workspace(plans=[Plan(months=12)])
    ws.ledger = Ledger()
    for d, c, a in (("2026-11-02", "식비", 12_000), ("2026-11-03", "식비", 9_000),
                    ("2026-11-04", "교통", 1_500)):
        ws.ledger.add(Entry(d, c, a))
    backend = Backend(ws)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    win.setProperty("mode", "ledger")
    app.processEvents()

    bar = win.findChild(QObject, "selectionBar")
    assert bar is not None and bar.property("visible") is False

    backend.toggleEntrySelected(0)
    app.processEvents()
    assert bar.property("visible") is True

    view = win.findChild(QObject, "ledgerView")
    QMetaObject.invokeMethod(view, "applyBulkCategory", Q_ARG("QVariant", "교통"))
    app.processEvents()
    assert ws.ledger.entries[0].category == "교통"

    # 삭제는 묻고 나서
    backend.selectVisibleEntries()
    app.processEvents()
    assert backend.selectedCount == 3
    QMetaObject.invokeMethod(view, "confirmRemoveSelected")
    app.processEvents()
    dlg = win.findChild(QObject, "removeSelectedDialog")
    assert dlg is not None and dlg.property("visible") is True
    assert "3건" in dlg.property("message")
    assert len(ws.ledger.entries) == 3              # 아직 안 지웠다

    QMetaObject.invokeMethod(dlg, "accepted")
    app.processEvents()
    assert ws.ledger.entries == []
    assert bar.property("visible") is False


def test_summary_text_follows_an_item_being_switched_off():
    """항목을 끄면 요약 숫자도 그 자리에서 따라와야 한다 (담아 둔 계산을 읽어 가지 않게)."""
    app, engine, backend, win = _load()
    backend.loadSample()
    app.processEvents()

    # 예전에는 `AnimatedMoney` 를 다 모아 **첫째**를 보유 자금이라 여겼다.
    # 화면 차례가 바뀌면(큰 카드가 생기는 등) 엉뚱한 칸을 읽는다 — 이름으로 집는다.
    # 화면에 찍히는 text 는 굴러가는 중이라 아직 옛 숫자다. 바인딩이 받은 value 를 본다.
    cap = find_item(win, "tileCapitalValue")
    net = find_item(win, "heroNet")
    assert cap is not None and net is not None
    net_before = net.property("value")

    loan = next(i for i, it in enumerate(backend._ws.plan.items)
                if it.category.value == "대출/이자")
    backend.toggleItemActive(loan)
    app.processEvents()

    assert backend.offCount == 1
    assert cap.property("value") == backend.capital      # 보유 자금이 바로 새 값
    assert net.property("value") == backend.net          # 순 자본도
    assert net.property("value") != net_before           # 대출을 끄면 순 자본이 달라진다


def test_entry_dialog_keeps_the_pay_method():
    """팝업의 결제수단 칸이 저장되고, 수정할 때 그대로 다시 올라온다."""
    from capital_calc.ledger import Ledger
    from capital_calc.model import Workspace

    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    ws = Workspace(plans=[Plan(months=12)])
    ws.ledger = Ledger()
    backend = Backend(ws)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    win.setProperty("mode", "ledger")
    app.processEvents()

    dlg = win.findChild(QObject, "entryDialog")
    QMetaObject.invokeMethod(dlg, "openForAdd", Q_ARG("QVariant", "2026-11-13"))
    app.processEvents()
    pay = dlg.findChild(QObject, "entryPay")
    assert pay is not None
    assert pay.property("editText") == ""                  # 지난번 값을 기억하지 않는다

    pay.setProperty("editText", "신한카드")                 # 목록에 없는 이름도 직접
    dlg.setProperty("amount", 12_000)
    QMetaObject.invokeMethod(dlg, "submit")
    app.processEvents()

    assert ws.ledger.entries[0].pay == "신한카드"
    assert "신한카드" in backend.ledgerPays

    # 고쳐 열면 그 결제수단이 칸에 올라와 있다
    QMetaObject.invokeMethod(dlg, "openForEdit",
                             Q_ARG("QVariant", 0), Q_ARG("QVariant", "2026-11-13"),
                             Q_ARG("QVariant", "식비"), Q_ARG("QVariant", 12_000),
                             Q_ARG("QVariant", ""), Q_ARG("QVariant", ""),
                             Q_ARG("QVariant", "신한카드"))
    app.processEvents()
    assert pay.property("editText") == "신한카드"


def test_import_dialog_reads_pasted_text_and_puts_it_in():
    """가져오기 팝업: 붙여넣고 읽기 → 미리보기 → 가져오기."""
    from capital_calc.ledger import Ledger
    from capital_calc.model import Workspace

    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    ws = Workspace(plans=[Plan(months=12)])
    ws.ledger = Ledger()
    backend = Backend(ws)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    win.setProperty("mode", "ledger")
    app.processEvents()

    view = win.findChild(QObject, "ledgerView")
    QMetaObject.invokeMethod(view, "openImport")
    app.processEvents()
    dlg = win.findChild(QObject, "importDialog")
    assert dlg is not None and dlg.property("visible") is True

    area = dlg.findChild(QObject, "importPasteArea")
    area.setProperty("text", "2026-11-03 점심 12,000 카드\n2026-11-04 커피 4500")
    QMetaObject.invokeMethod(dlg, "readPasted")
    app.processEvents()

    assert backend.importInfo["count"] == 2
    assert len(backend.importRows) == 2
    assert ws.ledger.entries == []                    # 아직 넣지 않았다

    QMetaObject.invokeMethod(dlg, "apply")
    app.processEvents()
    assert [(e.date, e.amount, e.pay) for e in ws.ledger.entries] == [
        ("2026-11-03", 12_000, "카드"), ("2026-11-04", 4_500, "")]
    # 넣고 나면 미리보기를 치우고 팝업을 닫는다 (닫히는 애니메이션이 있어 visible 은 조금 남는다)
    assert backend.importInfo == {}


def test_item_dialog_can_set_a_repeat():
    """항목 팝업의 '되풀이' 를 고르면 그대로 저장되고, 다시 열면 그 값이 올라온다."""
    app, engine, backend, win = _load()
    app.processEvents()
    before = backend.itemCount

    dlg = win.findChild(QObject, "itemDialog")
    assert dlg is not None
    QMetaObject.invokeMethod(win, "openAddDialog")
    app.processEvents()

    cat = dlg.findChild(QObject, "itemCategory")
    cat.setProperty("currentIndex", _cat_row(backend, "일시 지출"))
    app.processEvents()
    assert dlg.property("canRepeat") is True

    dlg.setProperty("amount", 500_000)
    dlg.setProperty("onceDate", "2026-12-02")
    dlg.setProperty("every", 12)
    QMetaObject.invokeMethod(dlg, "submit")
    app.processEvents()

    assert backend.itemCount == before + 1
    it = backend._ws.plan.items[-1]
    assert it.every == 12 and it.repeats

    QMetaObject.invokeMethod(win, "openEditDialog", Q_ARG("QVariant", backend.itemCount - 1))
    app.processEvents()
    assert dlg.property("every") == 12              # 열면 고른 주기가 그대로

    # 매달 오가는 분류로 바꾸면 되풀이 칸 자체가 없다
    cat.setProperty("currentIndex", 6)              # 월세
    app.processEvents()
    assert dlg.property("canRepeat") is False


def test_item_dialog_pins_a_ledger_category():
    """항목 팝업의 '가계부 분류' 가 저장되고 다시 열면 그대로 올라온다."""
    app, engine, backend, win = _load()
    app.processEvents()

    dlg = win.findChild(QObject, "itemDialog")
    QMetaObject.invokeMethod(win, "openAddDialog")
    app.processEvents()

    box = dlg.findChild(QObject, "itemLedgerCategory")
    assert box is not None
    assert dlg.property("ledgerCategory") == ""        # 기본은 자동

    cat = dlg.findChild(QObject, "itemCategory")
    cat.setProperty("currentIndex", _cat_row(backend, "고정 지출"))
    app.processEvents()
    dlg.setProperty("amount", 800_000)
    QMetaObject.invokeMethod(dlg, "setLedgerCategory", Q_ARG("QVariant", "식비"))
    app.processEvents()
    assert dlg.property("ledgerCategory") == "식비"
    QMetaObject.invokeMethod(dlg, "submit")
    app.processEvents()

    assert backend._ws.plan.items[-1].ledger_category == "식비"

    QMetaObject.invokeMethod(win, "openEditDialog", Q_ARG("QVariant", backend.itemCount - 1))
    app.processEvents()
    assert dlg.property("ledgerCategory") == "식비"


def test_save_button_and_exit_dialog_follow_dirty(tmp_path):
    """저장 안 된 변경이 있으면 단추에 표시가 붙고, 닫을 때 묻는 팝업이 준비되어 있다."""
    app, engine, backend, win = _load()
    backend.saveTo(str(tmp_path / "data.json"))       # 진짜 파일은 건드리지 않는다
    app.processEvents()

    btn = win.findChild(QObject, "saveButton")
    state = win.findChild(QObject, "saveState")
    exit_dlg = win.findChild(QObject, "exitDialog")
    assert btn is not None and state is not None and exit_dlg is not None
    # 단추는 이제 아이콘(↓)이다 — '저장 안 됨' 은 점(●)으로 붙는다
    assert "●" not in btn.property("text")
    assert "자동 저장" in state.property("text")
    assert exit_dlg.property("visible") is False

    backend.addEntry("2026-11-13", "식비", 9_000, "커피", "", "")
    app.processEvents()
    assert "●" in btn.property("text")
    assert state.property("text") == "● 저장 안 됨"

    # 팝업의 '저장하고 닫기' 가 실제로 저장한다
    QMetaObject.invokeMethod(exit_dlg, "saveAndClose")
    app.processEvents()
    assert backend.dirty is False
    assert win.property("forceClose") is True         # 다시 닫을 때는 막지 않는다


def test_item_dialog_tax_and_compound_checkboxes():
    """예금·적금에만 세후·복리 칸이 보이고, 새 항목은 세후가 기본이다."""
    app, engine, backend, win = _load()
    app.processEvents()

    dlg = win.findChild(QObject, "itemDialog")
    QMetaObject.invokeMethod(win, "openAddDialog")
    app.processEvents()

    cat = dlg.findChild(QObject, "itemCategory")
    cat.setProperty("currentIndex", _cat_row(backend, "은행 예금"))
    app.processEvents()

    tax = dlg.findChild(QObject, "itemAfterTax")
    comp = dlg.findChild(QObject, "itemCompound")
    assert tax is not None and comp is not None
    assert dlg.property("afterTax") is True            # 새로 넣는 예금은 세후가 기본
    assert dlg.property("compound") is False

    dlg.setProperty("amount", 10_000_000)
    dlg.setProperty("rate", 4.0)
    dlg.setProperty("compound", True)
    QMetaObject.invokeMethod(dlg, "submit")
    app.processEvents()

    it = backend._ws.plan.items[-1]
    assert (it.after_tax, it.compound) == (True, True)

    # 현금으로 바꾸면 칸이 사라진다
    QMetaObject.invokeMethod(win, "openAddDialog")
    app.processEvents()
    cat.setProperty("currentIndex", 0)
    app.processEvents()
    assert dlg.property("info")["hasInterest"] is False


def test_summary_shows_todays_money_when_inflation_is_set():
    app, engine, backend, win = _load()
    field = win.findChild(QObject, "inflationField")
    assert field is not None
    app.processEvents()
    assert field.property("text") == ""                # 안 넣으면 비어 있다

    backend.inflation = 3.0
    app.processEvents()
    assert field.property("text") == "3"
    assert backend.netReal < backend.net               # 지금 돈으로는 더 적다


def test_window_restores_the_last_size_and_screen():
    """지난번 창 크기·화면을 그대로 띄운다."""
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    backend = Backend(Plan(months=12))
    backend.saveWindowState(0, 0, 1333, 777, False, "ledger")

    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    app.processEvents()

    assert win.property("width") == 1333
    assert win.property("height") == 777
    assert win.property("mode") == "ledger"

    # 다음 테스트가 영향받지 않게 치운다
    backend.saveWindowState(0, 0, 1280, 840, False, "plan")


def test_shortcuts_are_wired():
    """Ctrl+N · Ctrl+F · Ctrl+1/2/3 이 실제로 걸려 있는지 (시퀀스 목록으로 확인)."""
    app, engine, backend, win = _load()
    app.processEvents()
    seqs = set()
    for o in win.findChildren(QObject):
        # 앞선 테스트의 엔진이 이 사이에 수거되면 그 QML 타입의 메타오브젝트가
        # 같이 죽어, 남은 껍데기를 건드리는 순간 shiboken 이 터진다. 죽은 것은
        # 이 창의 단축키가 아니므로 그냥 넘긴다 (한 판에 엔진을 여러 번 띄우는
        # 테스트 모음이라 수거 시점이 그때그때 다르다).
        try:
            cls = o.metaObject().className()
        except RuntimeError:
            continue
        if "Shortcut" in cls:
            v = o.property("sequences")
            seqs |= {str(x) for x in (v if isinstance(v, list) else [v])}
    for key in ("Ctrl+Z", "Ctrl+S", "Ctrl+N", "Ctrl+F", "Ctrl+1", "Ctrl+2", "Ctrl+3"):
        assert key in seqs, f"{key} 가 없습니다: {sorted(seqs)}"


def test_goals_dialog_adds_and_removes():
    """중간 목표 팝업에서 넣고 지우면 목표 사다리가 따라온다."""
    app, engine, backend, win = _load()
    backend.target = 30_000_000
    app.processEvents()

    btn = win.findChild(QObject, "goalsButton")
    dlg = win.findChild(QObject, "goalsDialog")
    assert btn is not None and dlg is not None
    assert btn.property("text") == "중간 목표"

    dlg.findChild(QObject, "newGoalName").setProperty("text", "1차 전세금")
    dlg.findChild(QObject, "newGoalAmount").setProperty("text", "20,000,000")
    QMetaObject.invokeMethod(dlg, "addGoal")
    app.processEvents()

    assert backend.goalCount == 1
    assert [g["name"] for g in backend.goalRows] == ["1차 전세금", "최종 목표"]
    assert btn.property("text") == "중간 목표 1"
    assert dlg.findChild(QObject, "newGoalAmount").property("text") == ""   # 칸을 비워 준다

    backend.removeGoal(0)
    app.processEvents()
    assert backend.goalCount == 0 and btn.property("text") == "중간 목표"


def test_calendar_view_toggle():
    """달력 단추로 바꾸면 달력이 뜨고, 날을 누르면 그 날 목록으로 돌아온다."""
    from capital_calc.ledger import Entry, Ledger
    from capital_calc.model import Workspace

    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    ws = Workspace(plans=[Plan(months=12)])
    ws.ledger = Ledger()
    ws.ledger.add(Entry("2026-11-05", "식비", 12_000, "점심"))
    ws.ledger.add(Entry("2026-11-25", "급여", 2_000_000, "회사"))
    backend = Backend(ws)
    backend.ledgerYear, backend.ledgerMonth = "2026", 11

    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    win.setProperty("mode", "ledger")
    app.processEvents()

    view = win.findChild(QObject, "ledgerView")
    cal = win.findChild(QObject, "ledgerCalendar")
    assert view is not None and cal is not None
    assert cal.property("visible") is False            # 기본은 목록

    view.setProperty("viewMode", "calendar")
    app.processEvents()
    assert cal.property("visible") is True

    QMetaObject.invokeMethod(view, "pickDay", Q_ARG("QVariant", "2026-11-25"))
    app.processEvents()
    assert backend.ledgerDay == "2026-11-25"
    assert view.property("viewMode") == "list"         # 고른 날 내역을 보여 준다
    assert backend.ledgerItems.rowCount() == 1

    # 달 전체를 보면 달력 자체가 뜻이 없다
    backend.ledgerMonth = 0
    view.setProperty("viewMode", "calendar")
    app.processEvents()
    assert view.property("calendarOn") is False and cal.property("visible") is False


def test_yearly_button_moves_a_monthly_item_to_a_once_a_year_one():
    """'해마다로 바꾸기' 가 분류를 일시 지출로 옮기고 되풀이를 12개월로 세우는지.

    자동차 보험처럼 1년에 한 번 내는 돈을 고정 지출로 적으면 달마다 나가는
    셈이 된다. 그 길을 한 번에 건너게 해 주는 단추다.
    """
    app, engine, backend, win = _load()
    dlg = win.findChild(QObject, "itemDialog")
    assert dlg is not None
    QMetaObject.invokeMethod(win, "openAddDialog")
    app.processEvents()

    cat = dlg.findChild(QObject, "itemCategory")
    cat.setProperty("currentIndex", _cat_row(backend, "고정 지출"))
    app.processEvents()
    assert dlg.property("canRepeat") is False          # 매달 나가는 분류에는 되풀이가 없다
    assert win.findChild(QObject, "makeYearlyButton") is not None

    dlg.setProperty("amount", 1_200_000)
    QMetaObject.invokeMethod(dlg, "makeYearly")
    app.processEvents()

    assert dlg.property("every") == 12
    assert dlg.property("canRepeat") is True

    before = backend.itemCount
    QMetaObject.invokeMethod(dlg, "submit")
    app.processEvents()
    assert backend.itemCount == before + 1
    it = backend._ws.plan.items[-1]
    assert it.category.value == "일시 지출" and it.every == 12 and it.repeats
    assert it.amount == 1_200_000


def test_item_search_box_and_the_dimmed_popped_list():
    """항목 목록의 검색칸·범위 고르개가 서고, 떼어내면 자리가 흐려지며 막힌다."""
    app, engine, backend, win = _load()

    box = win.findChild(QObject, "itemScopeBox")
    field = win.findChild(QObject, "itemSearchField")
    blocker = win.findChild(QObject, "itemsPoppedBlocker")
    pane = win.findChild(QObject, "itemListPane")
    # 흐리게 하는 것은 감싼 Item 이다 — Card 는 뜰 때 제 `opacity` 를 손으로
    # 적어서 바깥에서 건 묶음을 끊어 버린다 (그래서 목록 자신에게는 못 건다)
    dim = win.findChild(QObject, "itemsDimWrap")
    assert box is not None and field is not None
    assert blocker is not None and pane is not None and dim is not None

    # 평소에는 덮개가 없고 목록은 또렷하다
    assert blocker.property("visible") is False
    assert pane.property("enabled") is True
    assert dim.property("opacity") == 1.0

    # 검색하면 칸에 글자가 비치고 줄이 걸러진다
    backend.setProperty("itemQuery", "관리")
    app.processEvents()
    assert field.property("text") == "관리"
    assert backend.visibleItemCount == 1
    assert backend.itemCount == 3                 # 센 수는 그대로
    backend.clearItemQuery()
    app.processEvents()
    assert field.property("text") == ""

    # 떼어내면 목록은 남아 있되 흐려지고 손이 닿지 않는다
    QMetaObject.invokeMethod(win, "toggleItemWindow")
    # 흐려지는 것은 `Behavior on opacity` 로 160ms 걸쳐 간다 — processEvents
    # 한 번 뒤에는 아직 0.8 쯤이라 다 식기를 기다려야 한다
    _settle(app)
    assert win.property("itemsPopped") is True
    assert blocker.property("visible") is True
    assert pane.property("enabled") is False
    assert dim.property("opacity") < 0.5

    QMetaObject.invokeMethod(win, "popItemsIn")
    app.processEvents()
    assert win.property("itemsPopped") is False
    assert blocker.property("visible") is False
    assert pane.property("enabled") is True


def test_detach_icons_sit_next_to_the_tabs():
    """계획·가계부 탭에 ⧉ 가 붙고, '한눈에' 에는 서지 않는다. 떼어내면 진해진다."""
    app, engine, backend, win = _load()

    # ⧉ 는 맨 위 한 줄(`TopBar.qml`)의 탭 알약 안에 붙박이로 선다.
    # Repeater 델리게이트는 findChild 로 안 잡힌다 (tests/qml_tree.py 를 보라)
    nav_plan = find_item(win, "navPopIcon_plan")
    nav_ledger = find_item(win, "navPopIcon_ledger")
    assert nav_plan is not None and nav_ledger is not None

    # **늘 보인다.** 예전에는 마우스를 올려야 떴는데, 그러면 떼어내기가 있다는
    # 것 자체를 알 수 없었다 — 화면만 봐서는 아무것도 안 바뀐 것처럼 보였다.
    # 시안은 탭 알약 안에 세워 두었고, 그래서 떼어내기 전에도 서 있어야 한다.
    assert nav_plan.property("visible") is True
    assert nav_ledger.property("visible") is True

    QMetaObject.invokeMethod(win, "toggleItemWindow")
    app.processEvents()
    assert win.property("itemsPopped") is True         # 정말로 떼어졌나
    assert nav_plan.property("visible") is True        # 떼어낸 뒤에도 그대로 선다

    # '한눈에' 는 뗄 것이 없다 — 델리게이트는 세 탭에 다 만들어지지만 그 탭의
    # ⧉ 는 `canPop` 이 false 라 **한 번도 서지 않는다.**
    nav_over = find_item(win, "navPopIcon_overview")
    assert nav_over is None or nav_over.property("visible") is False

    QMetaObject.invokeMethod(win, "popItemsIn")
    app.processEvents()
    assert win.property("itemsPopped") is False        # 되돌아왔나
    assert nav_plan.property("visible") is True        # ⧉ 는 그대로 서 있다


def test_plan_screen_is_the_dashboard_layout():
    """계획 화면 맨 위가 시안 '대시보드형' 의 큰 카드 + 타일 셋이다.

    예전 `HeroSummary` 와 오른쪽 '요약' 카드는 없어졌고, 그 숫자들은 여기로
    옮겨 왔다. 새로 세는 것은 없으니 같은 `Backend` 속성을 읽는지만 본다.
    """
    app, engine, backend, win = _load()
    app.processEvents()
    hero = win.findChild(QObject, "heroDash")
    tiles = win.findChild(QObject, "sideTiles")
    assert hero is not None and tiles is not None
    assert win.findChild(QObject, "heroSummary") is None

    # 큰 카드가 타일보다 넓다 (7 : 5)
    assert hero.property("width") > tiles.property("width") > 0

    # 슬라이드 셋을 돌아 다시 처음으로
    assert hero.property("slide") == 0
    for want in (1, 2, 0):
        hero.setProperty("slide", want)
        app.processEvents()
        assert hero.property("slide") == want
    assert find_item(win, "heroTrend") is not None
    assert find_item(win, "heroPie") is not None

    # 물가 칸은 타일 안으로 들어갔다 (이름은 그대로)
    field = win.findChild(QObject, "inflationField")
    assert field is not None
    # QObject 부모가 아니라 **보이는 부모**(`parent` 속성)를 따라 올라간다
    p = field.property("parent")
    while p is not None and p.objectName() != "sideTiles":
        p = p.property("parent")
    assert p is not None, "물가 칸이 타일 셋 안에 있지 않다"

    # 수입 : 지출 막대 — 이 계획은 수입이 없으니 다 지출 쪽이다
    bar = find_item(win, "ratioBar")
    assert bar is not None
    assert bar.property("incShare") == 0.0


def test_old_narrow_rows_are_gone():
    """좁은 창용 제목·탭·시나리오 줄은 걷어 냈다 — 그 일은 `TopBar` 가 한다."""
    app, engine, backend, win = _load()
    app.processEvents()
    assert win.property("sideBarShown") is None
    assert find_item(win, "popIcon_plan") is None
    assert find_item(win, "navPopIcon_plan") is not None


def test_trend_can_be_stretched_vertically():
    """큰 카드의 꺾은선은 세로로 늘였다 줄였다 할 수 있다.

    축은 0 과 목표까지 늘 품어서, 목표가 멀면 선이 납작하게 깔렸다.
    ↕(맞춤) 은 선이 움직이는 폭만 보이게 하고, ⟲ 은 처음으로 돌린다.
    """
    app, engine, backend, win = _load()
    app.processEvents()
    chart = find_item(win, "heroTrend")
    assert chart is not None
    assert chart.property("zoomed") is False
    full = chart.property("yHi") - chart.property("yLo")

    QMetaObject.invokeMethod(chart, "fitData")
    app.processEvents()
    assert chart.property("zoomed") is True
    assert chart.property("yHi") - chart.property("yLo") < full

    QMetaObject.invokeMethod(chart, "resetZoom")
    app.processEvents()
    assert chart.property("zoomed") is False
    assert chart.property("yHi") - chart.property("yLo") == full


def test_hero_height_follows_the_splitter():
    """큰 카드와 목록 사이 가름대로 큰 카드 높이를 바꾼다."""
    app, engine, backend, win = _load()
    app.processEvents()
    split = find_item(win, "heroSplitter")
    row = find_item(win, "heroRow")
    assert split is not None and row is not None
    assert split.property("visible") is True
    assert win.property("heroHeight") == win.property("heroDefault")

    # 바닥: 글씨가 가려지기 전에 멈춘다 (큰 카드 내용·타일 셋 중 높은 쪽)
    floor = row.property("minH")
    hero = find_item(win, "heroDash")
    tiles = find_item(win, "sideTiles")
    assert floor >= hero.property("minHeight")
    assert floor >= tiles.property("implicitHeight")

    win.setProperty("heroHeight", 0)                  # 아무리 올려도
    app.processEvents()
    assert row.property("height") == floor            # 바닥에서 멈춘다
    win.setProperty("height", 1200)                   # 목록 자리까지 넉넉히
    win.setProperty("heroHeight", floor + 80)
    app.processEvents()
    assert row.property("height") == floor + 80


def names(hero):
    """`slideNames` 는 QML 안에서 `concat()` 으로 만든 배열이라 파이썬에는
    QJSValue 로 온다 (그대로 견주면 늘 다르다). 리스트로 풀어 본다."""
    v = hero.property("slideNames")
    return list(v.toVariant()) if hasattr(v, "toVariant") else list(v)


def test_old_right_column_lives_in_the_hero_slides():
    """예전 오른쪽 세로 칸의 카드들이 큰 카드의 4번째 장부터로 들어왔다.

    그 칸은 큰 카드 줄이 생긴 뒤 높이가 모자라 작은 스크롤 상자가 됐고,
    카드마다 위아래가 잘려 보였다. 이제 항목 목록이 창 폭을 다 쓴다.
    """
    app, engine, backend, win = _load()
    app.processEvents()
    hero = win.findChild(QObject, "heroDash")
    assert win.findChild(QObject, "rightFlick") is None
    assert names(hero) == ["자산 추이", "기간 요약", "지출 현황",
                           "목표", "비중", "기간별 추이"]

    goal = find_item(win, "goalSlide")
    pie = find_item(win, "pieSlide")
    chart = find_item(win, "chartCard")
    assert goal is not None and pie is not None and chart is not None

    # 한 번에 한 장만 선다
    for i, want in ((3, goal), (4, pie), (win.property("chartSlide"), chart)):
        hero.setProperty("slide", i)
        app.processEvents()
        shown = [c for c in (goal, pie, chart) if c.property("visible")]
        assert shown == [want], f"{i}번째 장에서 다른 카드가 보인다"

    # 시나리오가 둘이 되면 '시나리오 비교' 장이 붙고, 하나로 줄면 빠진다
    backend.addScenario("")
    app.processEvents()
    assert names(hero)[-1] == "시나리오 비교"
    hero.setProperty("slide", 6)
    app.processEvents()
    backend.removeScenario(backend.activeScenario)
    app.processEvents()
    assert hero.property("slideCount") == 6
    assert hero.property("slide") == 0                 # 없는 장에 머물지 않는다
