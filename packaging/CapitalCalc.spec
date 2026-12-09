# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 설정 — `packaging/build.ps1` 이 부른다. 손으로 돌릴 때:
#     py -3.12 -m PyInstaller packaging/CapitalCalc.spec --noconfirm --distpath dist --workpath build
#
# 한 파일(onefile)이 아니라 **폴더(onedir)** 로 만든다. 스토어(MSIX)에 넣을 때는
# 폴더째 담고, onefile 은 켤 때마다 임시 폴더에 풀어서 느리고 백신이 자주 걸린다.
from pathlib import Path

ROOT = Path(SPECPATH).parent          # SPECPATH = 이 파일이 있는 폴더 (packaging/)

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[
        # main.py 가 `QML_DIR = <main.py 옆>/qml` 로 찾는다. 묶으면 main.py 는
        # 번들 폴더(_internal) 안에 있는 셈이라, 그 아래 qml/ 로 넣는다.
        (str(ROOT / "qml"), "qml"),
        # bank_formats.py 가 제 옆에서 읽는다 (은행 내려받기 양식)
        (str(ROOT / "capital_calc" / "bank_formats.json"), "capital_calc"),
        # i18n.py 가 제 옆 locales/<언어>/*.json 을 읽는다 (번역표)
        (str(ROOT / "capital_calc" / "locales"), "capital_calc/locales"),
    ],
    hiddenimports=[],
    excludes=[
        # 옛 ImGui 판(main_imgui.py, capital_calc/app.py) 쪽 — 새 앱은 안 쓴다
        "capital_calc.app", "imgui_bundle", "glfw", "OpenGL", "numpy",
        # 시험·그림용
        "PIL", "pytest", "tkinter",
        # 파이썬 쪽에서 안 부르는 PySide6 모듈 (아래 DROP 과 짝)
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
        "PySide6.Qt3DCore", "PySide6.QtQuick3D", "PySide6.QtCharts", "PySide6.QtPdf",
        "PySide6.QtMultimedia", "PySide6.QtSql", "PySide6.QtTest",
    ],
    noarchive=False,
)

# ── 쓰지 않는 Qt 덩어리를 빼낸다 ──
# PySide6 의 QML 훅은 깔린 QML 모듈을 **전부** 담는다. 그래서 처음 빌드는 442MB
# 였고, 그중 195MB 가 Qt6WebEngineCore.dll(내장 브라우저)이었다. 이 앱의 QML 이
# 쓰는 것은 QtQuick · Controls(Material) · Dialogs · Layouts · Shapes · Window,
# 파이썬이 쓰는 것은 QtCore · QtGui · QtNetwork · QtQml 뿐이다.
# PDF 내보내기는 QtGui 의 QPdfWriter 라서 Qt6Pdf(PDF 보기용)는 없어도 된다.
DROP = (
    "WebEngine", "WebChannel", "WebSockets", "WebView",
    "Quick3D", "Qt3D", "Qt63D", "ShaderTools",
    "Charts", "Graphs", "DataVisualization",
    "Qt6Pdf", "QtPdf",
    "Multimedia", "SpatialAudio", "TextToSpeech",
    "Positioning", "Location", "Sensors",
    "Scxml", "StateMachine", "RemoteObjects",
    "Qt5Compat", "Bluetooth", "Nfc", "SerialPort", "VirtualKeyboard",
    "Qt6Designer", "QtDesigner", "Qt6Help", "QtHelp",
    "Qt6Test", "QtTest", "Qt6Sql", "QtSql", "Lottie",
)


def _keep(entry) -> bool:
    name = str(entry[0]).replace("\\", "/")
    return not any(k in name for k in DROP)


a.binaries = [b for b in a.binaries if _keep(b)]
a.datas = [d for d in a.datas if _keep(d)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CapitalCalc",
    console=False,                    # 검은 창 없이
    icon=str(ROOT / "packaging" / "assets" / "app.ico"),
    upx=False,                        # UPX 로 누르면 백신 오탐이 잦다
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="CapitalCalc",
    upx=False,
)
