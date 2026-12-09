"""QML 의 qsTr() 이 i18n 번역표를 읽게 하는 QTranslator.

.ts/.qm 파일을 만들려면 Qt 도구(lupdate·lrelease)를 돌려야 하는데, 이 저장소는
JSON 번역표 하나로 파이썬과 QML 을 함께 옮긴다. 그래서 translate() 를 직접 채운다.

번역이 없으면 원문을 그대로 돌려준다 (빈 문자열은 Qt 가 '빈 글자로 번역됨' 으로 읽는다).
"""
from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QTranslator

from . import i18n


class CatalogTranslator(QTranslator):
    def translate(self, context, sourceText, disambiguation=None, n=-1):  # noqa: N802 (Qt 이름)
        # 모를 때는 **원문을 그대로** 돌려준다. "" 를 돌려주면 PySide 가 '비었지만
        # null 이 아닌' QString 으로 바꾸고, Qt 는 그것을 '빈 글자로 번역됨' 으로
        # 읽는다 — 그래서 한국어 화면의 qsTr 이 모조리 빈칸이 됐다.
        return i18n.lookup(sourceText or "") or (sourceText or "")

    def isEmpty(self) -> bool:  # noqa: N802
        return False


_installed: CatalogTranslator | None = None


def install() -> None:
    """앱에 번역기를 한 번만 단다 (Backend 를 여러 번 만들어도 하나)."""
    global _installed
    app = QCoreApplication.instance()
    if app is None or _installed is not None:
        return
    _installed = CatalogTranslator(app)
    app.installTranslator(_installed)
