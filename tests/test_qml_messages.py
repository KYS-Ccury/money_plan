"""화면·팝업을 한 번씩 열어 보고 QML 이 투덜대는지 본다.

바인딩은 visible 과 상관없이 계산되므로, '아직 아무것도 안 읽은' 팝업이
없는 값을 건드리면 그 자리에서 TypeError 가 난다 (가져오기 팝업이 그랬다).
눈으로는 멀쩡해 보여서 이런 건 이렇게 잡아 두는 게 낫다.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QMetaObject, QObject, QUrl, Q_ARG, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

from capital_calc.backend import Backend  # noqa: E402
from qml_tree import find_item, visual_tree  # noqa: E402

BAD = ("TypeError", "ReferenceError", "is not a function",
       "Unable to assign", "overrides a member")


def _settle(app, ms: int = 400):
    """'잠깐 기다렸다 한 번만' 갱신하는 타이머가 지나가도록 기다린다."""
    from PySide6.QtCore import QEventLoop, QTimer

    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    app.processEvents()


def test_no_qml_complaints_while_opening_everything():
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    msgs: list[str] = []
    qInstallMessageHandler(lambda mode, ctx, text: msgs.append(text))
    try:
        backend = Backend()
        backend.loadSample()
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(ROOT))
        engine.rootContext().setContextProperty("backend", backend)
        engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
        assert engine.rootObjects(), "QML 로드 실패"
        win = engine.rootObjects()[0]
        app.processEvents()

        def child(name):
            obj = win.findChild(QObject, name)
            assert obj is not None, f"{name} 을 못 찾음"
            return obj

        ledger = child("ledgerView")
        for mode in ("ledger", "overview", "plan"):
            win.setProperty("mode", mode)
            app.processEvents()

        win.setProperty("mode", "ledger")
        for method in ("openImport", "openFixed", "openBudget", "openAdd"):
            QMetaObject.invokeMethod(ledger, method)
            app.processEvents()
        for name in ("importDialog", "fixedDialog", "budgetDialog", "entryDialog"):
            child(name).setProperty("visible", False)
            app.processEvents()

        ledger.setProperty("viewMode", "calendar")
        app.processEvents()

        win.setProperty("mode", "plan")
        QMetaObject.invokeMethod(win, "openAddDialog")
        app.processEvents()
        child("itemDialog").setProperty("visible", False)
        QMetaObject.invokeMethod(win, "openEditDialog", Q_ARG("QVariant", 2))
        app.processEvents()
        child("itemDialog").setProperty("visible", False)
        child("goalsDialog").setProperty("visible", True)
        app.processEvents()
        child("goalsDialog").setProperty("visible", False)

        # 계획 가져오기: 아직 아무것도 안 읽은 채로 열어 본다 (info 가 {} 인 상태)
        plan_import = child("planImportDialog")
        QMetaObject.invokeMethod(plan_import, "start")
        app.processEvents()
        QMetaObject.invokeMethod(plan_import, "readPasted")
        app.processEvents()
        plan_import.setProperty("visible", False)
        app.processEvents()
    finally:
        qInstallMessageHandler(None)

    bad = [m for m in msgs if any(w in m for w in BAD)]
    assert not bad, "QML 이 투덜댑니다:\n" + "\n".join(bad)


def test_export_buttons_exist():
    """그림·PDF 단추가 달려 있고, 그림 단추는 계획 화면에서만 보인다."""
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    backend = Backend()
    backend.loadSample()
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    app.processEvents()

    # 내보내기는 맨 위 한 줄의 `⋯` 메뉴 안으로 들어갔다 (`TopBar.qml`).
    png = win.findChild(QObject, "pngButton")
    pdf = win.findChild(QObject, "pdfButton")
    card = win.findChild(QObject, "chartCard")
    assert png is not None and pdf is not None and card is not None

    # **`visible` 로 묻지 않는다.** 메뉴가 닫혀 있는 동안 그 안의 항목은 조상까지
    # 곱한 값이 false 라, 무엇을 걸어도 통과해 버린다. 규칙은 `offered` 로 묻는다.
    assert png.property("offered") is True

    win.setProperty("mode", "ledger")
    app.processEvents()
    assert png.property("offered") is False      # 그래프가 없는 화면에서는 안 내놓는다


def test_ledger_can_be_popped_out_into_its_own_window():
    """가계부를 따로 띄우고 본 창으로 되돌리는 동안 QML 이 투덜대지 않는지."""
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    msgs: list[str] = []
    qInstallMessageHandler(lambda mode, ctx, text: msgs.append(text))
    try:
        backend = Backend()
        backend.loadSample()
        backend.saveLedgerWindowState(-1, -1, -1, -1, False)   # 닫힌 상태에서 시작
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(ROOT))
        engine.rootContext().setContextProperty("backend", backend)
        engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
        assert engine.rootObjects(), "QML 로드 실패"
        win = engine.rootObjects()[0]
        app.processEvents()

        pane = win.findChild(QObject, "ledgerView")
        assert pane is not None
        assert win.property("ledgerPopped") is False
        assert win.findChild(QObject, "ledgerWindow") is None

        QMetaObject.invokeMethod(win, "popLedgerOut")
        app.processEvents()
        assert win.property("ledgerPopped") is True
        popped = win.findChild(QObject, "ledgerWindow")
        assert popped is not None, "따로 띄운 가계부 창을 못 찾음"
        assert popped.findChild(QObject, "ledgerWindowView") is not None
        assert pane.property("visible") is False          # 본 창 안에서는 숨는다
        assert backend.ledgerWindowState()["popped"] is True

        # 띄워 둔 채로 화면을 돌려 본다 (바인딩이 둘이 되는 자리다)
        for mode in ("plan", "overview", "ledger"):
            win.setProperty("mode", mode)
            app.processEvents()

        QMetaObject.invokeMethod(win, "popLedgerIn")
        app.processEvents()
        assert win.property("ledgerPopped") is False
        assert win.property("mode") == "ledger"
        assert pane.property("visible") is True
        assert backend.ledgerWindowState()["popped"] is False

        QMetaObject.invokeMethod(win, "toggleLedgerWindow")   # 단축키가 쓰는 길
        app.processEvents()
        assert win.property("ledgerPopped") is True
        QMetaObject.invokeMethod(win, "toggleLedgerWindow")
        app.processEvents()
        assert win.property("ledgerPopped") is False
    finally:
        qInstallMessageHandler(None)
        backend.saveLedgerWindowState(-1, -1, -1, -1, False)

    bad = [m for m in msgs if any(w in m for w in BAD)]
    assert not bad, "QML 이 투덜댑니다:\n" + "\n".join(bad)


def test_overview_is_kept_alive_but_goes_quiet_while_hidden():
    """한눈에 보기가 (1) 미리 만들어지고 (2) 안 보이는 동안 값을 새로 뜨지 않는지.

    들어갈 때마다 다시 만들면 한 프레임에 카드·그래프를 다 만들어 창이 멈춘다.
    그렇다고 숨겨만 두면 안 보이는 값이 계속 다시 계산돼 슬라이더가 느려진다.
    둘 다 아니어야 한다 — 만들어는 두고, 안 보이면 셈하지 않는다.
    """
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    msgs: list[str] = []
    qInstallMessageHandler(lambda mode, ctx, text: msgs.append(text))
    try:
        backend = Backend()
        backend.loadSample()
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(ROOT))
        engine.rootContext().setContextProperty("backend", backend)
        engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
        assert engine.rootObjects(), "QML 로드 실패"
        win = engine.rootObjects()[0]
        app.processEvents()

        def overview():
            return win.findChild(QObject, "overviewView")

        QMetaObject.invokeMethod(win, "openOverview")
        for _ in range(60):                     # asynchronous 로 만들어지는 것을 기다린다
            app.processEvents()
            if overview() is not None:
                break
        view = overview()
        assert view is not None, "한눈에 보기가 만들어지지 않음"
        assert win.property("overviewReady") is True
        assert view.property("visible") is True
        assert view.property("stale") is False          # 보이는 동안에는 값이 새것이다

        # 다른 화면으로 가도 **지워지지 않는다** (다시 들어갈 때 바로 떠야 한다)
        win.setProperty("mode", "plan")
        app.processEvents()
        assert overview() is view
        assert view.property("visible") is False

        # 안 보이는 동안 계획이 바뀌어도 그 자리에서 셈하지 않고 '나중에' 로 둔다
        backend.months = backend.months + 1
        for _ in range(3):
            app.processEvents()
        _settle(app, 400)                               # 250ms 타이머가 지나가도록
        assert view.property("stale") is True, "안 보이는데 값을 새로 떴다"

        # 다시 들어가면 그때 한 번 새로 뜬다
        win.setProperty("mode", "overview")
        app.processEvents()
        assert view.property("stale") is False
    finally:
        qInstallMessageHandler(None)

    bad = [m for m in msgs if any(w in m for w in BAD)]
    assert not bad, "QML 이 투덜댑니다:\n" + "\n".join(bad)


def test_header_keeps_its_room_and_rearranges_when_the_window_is_small():
    """창을 줄여도 상단 바가 눌려 잘리지 않고, 설정 줄이 나뉘어 내려앉는지.

    목표 자본금 칸이 창 아래쪽에서 잘려 보이던 일이 있었다 — 상단 카드에
    최소 높이가 없어서 세로로 눌렸기 때문이다.
    """
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    msgs: list[str] = []
    qInstallMessageHandler(lambda mode, ctx, text: msgs.append(text))
    try:
        backend = Backend()
        backend.loadSample()
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(ROOT))
        engine.rootContext().setContextProperty("backend", backend)
        engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
        assert engine.rootObjects(), "QML 로드 실패"
        win = engine.rootObjects()[0]
        app.processEvents()

        card = win.findChild(QObject, "headerCard")
        grid = win.findChild(QObject, "settingsGrid")
        bar = win.findChild(QObject, "toolbarFlow")
        assert card is not None and grid is not None and bar is not None

        # 단추 줄에는 이제 '저장 상태' 와 '＋ 항목 추가' 둘만 남았다 (나머지는
        # 위 한 줄 `TopBar` 로 갔다). 줄바꿈할 거리가 없으니 **넘치지만 않는지** 본다.
        win.setProperty("width", 700)
        app.processEvents()
        assert bar.property("width") <= card.property("width")

        for w, h, cols in ((1400, 900, 4), (1000, 700, 2), (760, 560, 1)):
            win.setProperty("width", w)
            win.setProperty("height", h)
            app.processEvents()
            assert grid.property("columns") == cols, f"{w}px 에서 {cols}줄이 아니다"
            # 눌려서 안의 내용보다 작아지면 아랫줄이 잘린다
            inner = grid.property("y") + grid.property("height")
            assert card.property("height") >= inner, f"{w}x{h} 에서 상단 바가 눌렸다"
    finally:
        qInstallMessageHandler(None)

    bad = [m for m in msgs if any(w in m for w in BAD)]
    assert not bad, "QML 이 투덜댑니다:\n" + "\n".join(bad)


def test_item_row_folds_its_narrow_columns_instead_of_pushing_the_delete_button_out():
    """줄이 좁아지면 연이율·▲▼ 가 접히고, ✕(삭제) 는 줄 안에 남는지.

    예전에는 칸들이 줄보다 넓어져 오른쪽 끝의 ✕ 가 잘려 나갔다 (줄은 clip 이다).
    """
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    msgs: list[str] = []
    # 메시지 처리기는 **불러오기가 끝난 뒤에** 단다 (아래 fresh_window).
    # 단 채로 `loadData()` 를 부르면, QML 을 읽는 Qt 의 다른 스레드가 경고를
    # 파이썬 처리기로 보내려고 GIL 을 기다리고, GIL 을 쥔 메인 스레드는
    # 그 스레드가 다 읽기를 기다려서 **둘이 서로 막힌다.** 이 테스트만 따로
    # 돌리면 333줄(loadData)에서 CPU 를 안 쓰고 멈춰 있던 까닭이 이것이다
    # (faulthandler 로 찍어 확인). 불러오는 동안의 오류는 `engine.warnings`
    # 로 받는다 — 그 신호는 메인 스레드에서 온다.
    # **폭마다 창을 새로 띄운다.** 한 창을 넓혔다 좁혔다 하면 안 된다 —
    # `ListView` 는 화면에서 밀려난 델리게이트를 지우지 않고 **재활용으로 들고
    # 있고**, 그것들은 보이는 트리에 그대로 달려 있는데 기하는 **옛날에 멈춰
    # 있다.** 목록이 90px 로 찌그러져도 547px 라고 적혀 있는 줄이 남는다.
    # 그래서 `roomy` 를 가진 것 중 아무거나 집으면 묵은 숫자를 읽는다 — 창 폭
    # 셋에서 똑같이 646 이 나오던 까닭이 이것이고, 창은 멀쩡히 줄고 있었다.
    #
    # 게다가 넓히는 것과 좁히는 것이 **대칭이 아니다.** 1280 → 1500 은 한
    # 번의 processEvents 로 줄까지 따라오는데, 1500 → 1280 은 목록만 576 으로
    # 돌아오고 그 폭의 줄은 하나도 안 생긴다. 한 창을 오르내리며 재는 것을
    # 아예 그만둔다 — 폭마다 새로 띄우면 잴 것은 늘 갓 놓인 줄이다.
    # **목록만 띄운다.** 사이드바가 없어진 뒤로 본 창의 목록은 창을 가장
    # 좁혀도(1100) 600 을 넘어 접힐 일이 없다 — 접히는 것은 따로 띄운 좁은
    # 창에서다. 그래서 창 폭을 거치지 않고 `ItemListPane` 을 정한 폭으로 바로
    # 띄운다. 폭은 처음부터 정해 두고 바꾸지 않는다 (위의 비대칭 때문).
    PANE_QML = (
        "import QtQuick\n"
        "import QtQuick.Window\n"
        "Window {{ width: {w}; height: 700; visible: true\n"
        "  ItemListPane {{ objectName: \"itemListPane\"; anchors.fill: parent }} }}\n"
    )

    def fresh_window(w: int):
        backend = Backend()
        backend.loadSample()
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(ROOT))
        engine.rootContext().setContextProperty("backend", backend)
        engine.warnings.connect(
            lambda errs: msgs.extend(e.toString() for e in errs))
        qInstallMessageHandler(None)
        # 기준 URL 을 qml/ 안으로 주어야 같은 폴더의 ItemListPane 이 잡힌다
        engine.loadData(PANE_QML.format(w=w).encode("utf-8"),
                        QUrl.fromLocalFile(str(ROOT / "qml" / "_pane_test.qml")))
        assert engine.rootObjects(), "QML 로드 실패:\n" + "\n".join(msgs)
        qInstallMessageHandler(lambda mode, ctx, text: msgs.append(text))
        win = engine.rootObjects()[0]
        _settle(app)
        return backend, engine, win

    def a_row(win):
        """지금 목록에 놓여 있는 줄 하나 (roomy 를 가진 것이 줄이다)."""
        # ListView 델리게이트는 QObject 트리에 없다 — `findChildren()`
        # 으로는 한 줄도 안 잡힌다 (tests/qml_tree.py 를 보라)
        pane = find_item(win, "itemListPane")
        assert pane is not None, "항목 목록 패널을 못 찾음"
        pw = pane.property("width")
        # 줄은 목록보다 패딩만큼 좁다 (목록 576 이면 줄 547). 한참 다른 것은
        # 묵은 것이니 버린다.
        fresh = [o for o in visual_tree(win)
                 if o.property("roomy") is not None
                 and o.property("name") is not None
                 and abs(o.property("width") - pw) < 60]
        return (fresh[0] if fresh else None), pw

    # 접는 기준은 `ItemListPane.qml` 의 `roomy: width > 600` 이다.
    # 900 은 넉넉하고, 560 은 따로 띄운 창의 최소 폭(`ItemWindow.minimumWidth`)이다.
    kept = []
    try:
        for w, roomy in ((900, True), (560, False)):
            kept.append(fresh_window(w))          # 엔진을 살려 둬야 창이 안 죽는다
            win = kept[-1][2]
            row, pw = a_row(win)
            assert row is not None, f"창 {w} (목록 {pw}) 에서 지금 쓰이는 줄을 못 찾음"
            rw = row.property("width")
            # 먼저 **목록이 따라왔는지**를 본다. 안 따라왔으면 roomy 를 따지는
            # 것은 뜻이 없다 — 네 판을 그 둘을 못 가려서 헤맸다.
            assert (rw > 600) is roomy, \
                f"창 {w} · 목록 {pw} · 줄 {rw} — 줄이 목록을 안 따라간다"
            assert row.property("roomy") is roomy, \
                f"{w}px (목록 {pw}) 에서 roomy={roomy} 가 아니다 (줄 폭 {rw})"
            # 칸들이 줄보다 넓으면 ✕ 가 밖으로 밀린다
            def overflowing():
                return [c for c in visual_tree(row)
                        if c.property("x") is not None and c.property("width") is not None
                        and c.property("visible") is True
                        and c.property("x") + c.property("width") > rw + 1]

            def cells(lay):
                """줄 안쪽 RowLayout 의 칸들 — 무엇이 얼마를 가져갔는지."""
                out = []
                for c in lay.childItems():
                    if c.property("visible") is not True:
                        continue
                    t = c.property("text")
                    out.append(f"{c.metaObject().className().replace('QQuick', '')}"
                               f"{'(' + str(t)[:8] + ')' if t else ''}"
                               f"@{c.property('x'):.0f}+{c.property('width'):.0f}")
                return " ".join(out)

            wide = overflowing()
            first = ""
            if wide:
                # 배치가 옛 폭에 멈춘 것인지, 정말 칸이 모자란 것인지 가른다:
                # 한 번 더 기다려서 다시 놓이면 앞의 것이다.
                par = wide[0].property("parent")
                first = (f"처음: 부모 폭 {par.property('width')} · {cells(par)}")
                _settle(app, 1000)
                wide = overflowing()
            def who(c):
                par = c.property("parent")
                try:
                    cls = c.metaObject().className()
                    pcls = par.metaObject().className() if par is not None else "-"
                except RuntimeError:
                    cls = pcls = "?"
                return (f"{cls} name={c.objectName()!r} text={c.property('text')!r} "
                        f"x={c.property('x')} w={c.property('width')} "
                        f"/ 부모 {pcls} w={par.property('width') if par is not None else '-'}")
            assert not wide, (f"{w}px (줄 {rw}) 에서 줄 밖으로 삐져나온 것이 있다: "
                              + " | ".join(who(c) for c in wide)
                              + f"\n  {first}"
                              + "\n  1초 더 기다린 뒤: 부모 폭 "
                              f"{wide[0].property('parent').property('width')} · "
                              f"{cells(wide[0].property('parent'))}")
    finally:
        qInstallMessageHandler(None)
        # 띄운 창과 엔진을 **여기서** 닫는다. 실패하면 traceback 이 이 함수의
        # 지역변수(kept)를 쥐고 있어서 엔진이 pytest 가 끝날 때까지 산다 —
        # 그러면 파이썬이 내려가면서 QGuiApplication 과 엔진을 아무 순서로나
        # 지우게 된다.
        # **엔진을 backend 보다 먼저** 없앤다. 거꾸로 하면 backend 가 먼저
        # 지워지면서 아직 살아 있는 바인딩들이 `backend` 를 null 로 읽어
        # TypeError 를 수십 줄 쏟는다 (아래 BAD 검사도 그것에 걸린다).
        # deleteLater 는 processEvents 로는 처리되지 않으니 직접 보낸다.
        from PySide6.QtCore import QCoreApplication, QEvent
        for _backend, engine, win in kept:
            try:
                win.setProperty("visible", False)
            except RuntimeError:
                pass
            engine.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()
        kept.clear()

    bad = [m for m in msgs if any(w in m for w in BAD)]
    assert not bad, "QML 이 투덜댑니다:\n" + "\n".join(bad)
