"""별점 부탁: 언제 묻는지, 답을 어떻게 적는지, 팝업이 뜨고 닫히는지."""
import time
import os
import sys
from datetime import date, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QMetaObject, QObject, QSettings, QUrl  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

from capital_calc import backend as bk  # noqa: E402
from capital_calc.backend import Backend, review_due  # noqa: E402
from capital_calc.model import Plan  # noqa: E402

TODAY = date(2026, 12, 9)
WEEK_AGO = TODAY - timedelta(days=7)


def _ini() -> QSettings:
    return QSettings(str(bk._window_file()), QSettings.Format.IniFormat)


def _clear_review() -> None:
    st = _ini()
    st.remove("review")
    st.sync()


def test_review_waits_for_enough_launches_and_days():
    assert not review_due(4, WEEK_AGO, TODAY, "", 0)            # 아직 4번
    assert not review_due(5, TODAY - timedelta(days=6), TODAY, "", 0)   # 아직 6일
    assert review_due(5, WEEK_AGO, TODAY, "", 0)


def test_review_never_asks_again_after_rate_or_never():
    assert not review_due(50, WEEK_AGO, TODAY, "done", 0)
    assert not review_due(50, WEEK_AGO, TODAY, "never", 0)


def test_review_later_waits_until_next_at():
    assert not review_due(14, WEEK_AGO, TODAY, "later", 15)
    assert review_due(15, WEEK_AGO, TODAY, "later", 15)


def test_note_launch_counts_and_only_asks_in_store_builds(monkeypatch):
    _clear_review()
    b = Backend(Plan())
    monkeypatch.setattr(bk, "store_installed", lambda: True)
    st = _ini()
    st.setValue("review/first", (date.today() - timedelta(days=30)).isoformat())
    st.sync()
    answers = [b.noteLaunch() for _ in range(5)]
    assert answers == [False, False, False, False, True]
    assert int(_ini().value("review/launches")) == 5

    # 스토어로 깐 앱이 아니면 때가 돼도 묻지 않는다
    monkeypatch.setattr(bk, "store_installed", lambda: False)
    assert b.noteLaunch() is False
    _clear_review()


def test_answer_review_records_choice(monkeypatch):
    _clear_review()
    b = Backend(Plan())
    monkeypatch.setattr(bk, "store_installed", lambda: True)
    st = _ini()
    st.setValue("review/first", (date.today() - timedelta(days=30)).isoformat())
    st.setValue("review/launches", 6)
    st.sync()

    b.answerReview("later")
    assert _ini().value("review/state") == "later"
    assert int(_ini().value("review/nextAt")) == 6 + bk.REVIEW_LATER_LAUNCHES
    assert b.noteLaunch() is False            # 7번째 — 아직 이르다

    b.answerReview("rate")
    assert _ini().value("review/state") == "done"
    st = _ini()
    st.setValue("review/launches", 100)
    st.sync()
    assert b.noteLaunch() is False            # 별점 화면을 연 사람에게는 다시 안 묻는다

    b.answerReview("never")
    assert _ini().value("review/state") == "never"
    _clear_review()


def test_review_url_opens_the_store_rating_page():
    b = Backend(Plan())
    assert b.reviewUrl == f"ms-windows-store://review/?ProductId={bk.STORE_PRODUCT_ID}"


def test_review_prompt_opens_and_closing_counts_as_later():
    _clear_review()
    QQuickStyle.setStyle("Material")
    app = QGuiApplication.instance() or QGuiApplication([])
    backend = Backend(Plan())
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    assert engine.rootObjects(), "QML 로드 실패"
    win = engine.rootObjects()[0]
    dlg = win.findChild(QObject, "reviewDialog")
    assert dlg is not None

    QMetaObject.invokeMethod(win, "openReviewPrompt")
    app.processEvents()
    assert dlg.property("visible") is True

    # '별점 남기기' 는 누르지 않는다 — 진짜 스토어 화면이 열린다. 그냥 닫으면 '나중에' 다.
    QMetaObject.invokeMethod(dlg, "close")
    # 닫힐 때 사라지는 애니메이션(exit)이 끝나야 closed 가 온다 — 한 번 돌려서는 모자란다.
    deadline = time.monotonic() + 3
    while dlg.property("visible") and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    assert dlg.property("visible") is False
    assert _ini().value("review/state") == "later"
    engine.deleteLater()
    _clear_review()
