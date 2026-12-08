import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

// 시안('Capital Clarity' — 대시보드형)의 맨 위 한 줄. **사이드바를 대신한다.**
//
// 시안의 `<header class="... h-16 ...">` 그대로다:
//   왼쪽  — 로고·이름·판 번호 │ 시나리오 알약 ＋ │ 파일 아이콘 다섯
//   가운데 — 계획 ⧉ · 가계부 ⧉ · 한눈에  (알약 하나에 담긴 분절 메뉴)
//   오른쪽 — ⋯ (내보내기·설정)
//
// **⧉ 는 늘 보인다.** 사이드바에서는 마우스를 올려야 떴는데, 그러면 떼어내기가
// 있다는 것 자체를 모른다. 시안은 탭 알약 안에 붙박이로 세워 두었다.
//
// 글자 아이콘은 **이미 이 앱에서 멀쩡히 그려지는 것만** 쓴다 (▤ ▦ ◎ ⧉ ↶ ↷ ↓ ▾
// ↑ ⊕ ⋯ ＋). 시안의 Material Symbols 는 글꼴이 없으면 네모(두부)가 된다.
Rectangle {
    id: bar

    property string mode: "plan"
    property bool ledgerPopped: false
    property bool itemsPopped: false

    signal modePicked(string m)
    signal ledgerPopRequested()
    signal itemsPopRequested()
    signal renameRequested(int index, string name)
    signal removeScenarioRequested()
    signal settingsRequested()

    // 왼쪽 아이콘 줄
    signal undoRequested()
    signal redoRequested()
    signal saveRequested()
    signal saveAsRequested()
    signal openRequested()
    signal importRequested()

    // 오른쪽 ⋯ 메뉴
    signal excelRequested()
    signal pngRequested()
    signal pdfRequested()
    signal sampleRequested()
    signal clearRequested()

    implicitHeight: 64
    color: Theme.sidebar                       // surface-container-lowest

    // 아래를 1px 실선으로 끊는다 (시안: border-b border-outline-variant)
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 1
        color: Theme.cardBorder
    }

    // ── 되풀이되는 아이콘 단추 ──
    component IconBtn: Rectangle {
        id: ib
        property string glyph: ""
        // 단추가 아이콘이 된 뒤에도 '무엇이 적혀 있나' 는 `text` 로 묻는다
        readonly property string text: glyph
        property string tip: ""
        property bool accented: false
        property int box: 32
        signal activated()

        implicitWidth: box
        implicitHeight: box
        radius: Theme.radiusBtn
        color: ibHover.hovered && ib.enabled ? Theme.row : "transparent"
        Behavior on color { ColorAnimation { duration: Theme.fast } }

        Text {
            anchors.centerIn: parent
            text: ib.glyph
            font.pixelSize: Theme.szTitle
            color: !ib.enabled ? Qt.rgba(Theme.textDim.r, Theme.textDim.g, Theme.textDim.b, 0.4)
                               : (ib.accented ? Theme.accent
                                              : (ibHover.hovered ? Theme.text : Theme.textDim))
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        HoverHandler { id: ibHover }
        TapHandler { onTapped: ib.activated() }
        ToolTip.visible: ibHover.hovered && ib.tip !== ""
        ToolTip.delay: 400
        ToolTip.text: ib.tip
    }

    // 세로 가름선
    component Sep: Rectangle {
        implicitWidth: 1
        implicitHeight: 20
        color: Theme.cardBorder
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: Theme.padLg        // page-margin 24
        anchors.rightMargin: Theme.padLg
        anchors.bottomMargin: 1                // 아래 실선을 덮지 않게
        spacing: Theme.padSm

        // ───────── 왼쪽: 로고 · 시나리오 · 파일 아이콘 ─────────
        RowLayout {
            spacing: Theme.padSm
            Layout.minimumWidth: 0

            // 로고 네모 + 이름 + 판 번호
            RowLayout {
                spacing: Theme.padXs
                Rectangle {
                    width: 32; height: 32
                    radius: Theme.radiusBtn
                    color: Theme.lime                      // primary-container
                    Text {
                        anchors.centerIn: parent
                        text: "₩"
                        color: "#ffffff"
                        font.pixelSize: Theme.szTitle
                        font.bold: true
                    }
                }
                Text {
                    text: "자본금 계산기"
                    color: Theme.text
                    font.pixelSize: Theme.szTitle
                    font.bold: true
                    visible: bar.width >= 1180             // 시안: hidden xl:flex
                }
                Text {
                    text: "v" + backend.version
                    color: Theme.textDim
                    font.pixelSize: Theme.szLabelSm
                    visible: bar.width >= 1180
                    ToolTip.visible: verHover.hovered
                    ToolTip.delay: 500
                    ToolTip.text: "무엇이 바뀌었는지는 CHANGELOG.md 에 적혀 있습니다"
                    HoverHandler { id: verHover }
                }
            }

            Sep { visible: bar.width >= 760 }

            // ── 시나리오 알약 ──
            RowLayout {
                spacing: Theme.padXs
                Rectangle {
                    objectName: "scenarioPill"
                    implicitHeight: 28
                    implicitWidth: pillRow.implicitWidth + Theme.padSm * 2
                    radius: Theme.radiusPill
                    color: pillHover.hovered ? Theme.rowHover : Theme.row
                    border.width: 1
                    border.color: Theme.cardBorder
                    Behavior on color { ColorAnimation { duration: Theme.fast } }

                    RowLayout {
                        id: pillRow
                        anchors.centerIn: parent
                        spacing: Theme.padXs
                        // 그래프에서 이 시나리오가 쓰는 그 색이다
                        Rectangle {
                            width: 8; height: 8; radius: 4
                            color: Theme.scenarioColor(backend.activeScenario)
                        }
                        Text {
                            text: backend.scenarioNames.length > 0
                                  ? backend.scenarioNames[backend.activeScenario] : "시나리오"
                            color: Theme.text
                            font.pixelSize: Theme.szLabel
                            font.bold: true
                            elide: Text.ElideRight
                            Layout.maximumWidth: 150
                        }
                        Text { text: "▾"; color: Theme.textDim; font.pixelSize: Theme.szTitleSm }
                    }
                    HoverHandler { id: pillHover }
                    TapHandler { onTapped: scenarioMenu.popup() }
                    ToolTip.visible: pillHover.hovered
                    ToolTip.delay: 500
                    ToolTip.text: "시나리오 고르기 · 이름 바꾸기"
                }
                IconBtn {
                    glyph: "＋"
                    box: 28
                    tip: "새 시나리오 추가"
                    onActivated: backend.addScenario("")
                }
            }

            Sep { visible: bar.width >= 980 }

            // ── 파일 아이콘 다섯 (시안: 되돌리기·저장·다른 이름·불러오기·가져오기) ──
            RowLayout {
                spacing: Theme.padXs
                visible: bar.width >= 980                  // 시안: hidden lg:flex
                IconBtn {
                    objectName: "undoButton"
                    glyph: "↶"
                    enabled: backend.canUndo
                    tip: backend.canUndo ? "되돌리기 (Ctrl+Z)  ·  방금 한 일: " + backend.undoLabel
                                         : "되돌릴 것이 없습니다"
                    onActivated: bar.undoRequested()
                }
                IconBtn {
                    objectName: "redoButton"
                    glyph: "↷"
                    enabled: backend.canRedo
                    tip: backend.canRedo ? "다시 실행 (Ctrl+Shift+Z)  ·  " + backend.redoLabel
                                         : "다시 실행할 것이 없습니다"
                    onActivated: bar.redoRequested()
                }
                IconBtn {
                    objectName: "saveButton"
                    // 저장 안 된 변경이 있으면 점이 붙는다
                    glyph: backend.dirty ? "↓●" : "↓"
                    accented: backend.dirty
                    tip: "현재 파일에 저장 (Ctrl+S)\n" + backend.dataPath
                    onActivated: bar.saveRequested()
                }
                IconBtn {
                    objectName: "saveAsButton"
                    glyph: "▾"
                    tip: "다른 이름으로 저장 (Ctrl+Shift+S)"
                    onActivated: bar.saveAsRequested()
                }
                IconBtn {
                    objectName: "openButton"
                    glyph: "↑"
                    tip: "JSON 파일 불러오기 (Ctrl+O)"
                    onActivated: bar.openRequested()
                }
                IconBtn {
                    objectName: "planImportButton"
                    glyph: "⊕"
                    tip: bar.mode === "ledger" ? "가계부로 가져오기 (엑셀·CSV·은행 내려받기)"
                                               : "항목 가져오기 (엑셀·CSV)"
                    onActivated: bar.importRequested()
                }
            }
        }

        Item { Layout.fillWidth: true }

        // ───────── 가운데: 화면 탭 (떼어내기 ⧉ 붙박이) ─────────
        Rectangle {
            objectName: "navPill"
            visible: bar.width >= 700                      // 시안: hidden md:flex
            implicitHeight: 36
            implicitWidth: navRow.implicitWidth + 8
            radius: Theme.radiusPill
            color: Theme.row
            border.width: 1
            border.color: Theme.cardBorder

            RowLayout {
                id: navRow
                anchors.centerIn: parent
                spacing: Theme.padXs

                Repeater {
                    model: [{ m: "plan", t: "계획", g: "▤" },
                            { m: "ledger", t: "가계부", g: "▦" },
                            { m: "overview", t: "한눈에", g: "◎" }]
                    delegate: Rectangle {
                        id: nav
                        required property var modelData
                        // 떼어낼 수 있는 화면만 ⧉ 를 단다. '한눈에' 는 뗄 것이 없다.
                        readonly property bool canPop: modelData.m === "plan" || modelData.m === "ledger"
                        readonly property bool out: modelData.m === "ledger" ? bar.ledgerPopped
                                                  : (modelData.m === "plan" ? bar.itemsPopped : false)
                        // 따로 띄워 둔 가계부는 본 창의 '화면' 이 아니지만 켜져 있다는 건 보여 준다
                        readonly property bool popped: modelData.m === "ledger" && bar.ledgerPopped
                        readonly property bool on: bar.mode === modelData.m || popped

                        implicitHeight: 28
                        implicitWidth: navInner.implicitWidth + Theme.padSm * 2
                        radius: Theme.radiusPill
                        // 고른 탭만 바탕에서 떠오른다 (시안: bg-surface-container-lowest + border)
                        color: on ? Theme.sidebar : "transparent"
                        border.width: on ? 1 : 0
                        border.color: Theme.cardBorder
                        Behavior on color { ColorAnimation { duration: Theme.fast } }

                        RowLayout {
                            id: navInner
                            anchors.centerIn: parent
                            spacing: Theme.padXs

                            Text {
                                text: nav.modelData.g
                                font.pixelSize: Theme.szTitleSm
                                color: nav.on ? Theme.accent : Theme.textDim
                                Behavior on color { ColorAnimation { duration: Theme.fast } }
                            }
                            Text {
                                text: nav.modelData.t
                                font.pixelSize: Theme.szLabel
                                font.bold: nav.on
                                color: nav.on ? Theme.accent
                                              : (navHover.hovered ? Theme.text : Theme.textDim)
                                Behavior on color { ColorAnimation { duration: Theme.fast } }
                            }
                            // ── 떼어내기 ⧉ — **늘 보인다** ──
                            Rectangle {
                                objectName: "navPopIcon_" + nav.modelData.m
                                visible: nav.canPop
                                Layout.preferredWidth: 22
                                Layout.preferredHeight: 22
                                radius: Theme.radiusPill
                                color: popHover.hovered ? Theme.rowHover : "transparent"
                                Behavior on color { ColorAnimation { duration: Theme.fast } }
                                Text {
                                    anchors.centerIn: parent
                                    text: "⧉"
                                    font.pixelSize: Theme.szBodySm
                                    // 떼어내 둔 동안에는 진하게 — 지금 밖에 있다는 표시다
                                    color: nav.out ? Theme.accent
                                                   : (popHover.hovered ? Theme.text : Theme.textDim)
                                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                                }
                                HoverHandler { id: popHover }
                                TapHandler {
                                    onTapped: {
                                        if (nav.modelData.m === "ledger") bar.ledgerPopRequested()
                                        else bar.itemsPopRequested()
                                    }
                                }
                                ToolTip.visible: popHover.hovered
                                ToolTip.delay: 400
                                ToolTip.text: nav.modelData.m === "ledger"
                                              ? (nav.out ? "가계부를 본 창으로 되돌리기 (Ctrl+Shift+2)"
                                                         : "가계부 따로 띄우기 (Ctrl+Shift+2)")
                                              : (nav.out ? "항목 목록을 본 창으로 되돌리기 (Ctrl+Shift+1)"
                                                         : "항목 목록 따로 띄우기 (Ctrl+Shift+1)")
                            }
                        }
                        HoverHandler { id: navHover }
                        // **탭 글자를 누르면 그 화면으로 간다.** ⧉ 는 제 TapHandler 가
                        // 먼저 먹으므로 여기까지 오지 않는다.
                        TapHandler { onTapped: bar.modePicked(nav.modelData.m) }
                    }
                }
            }
        }

        Item { Layout.fillWidth: true }

        // ───────── 오른쪽: ⋯ ─────────
        Rectangle {
            objectName: "moreButton"
            implicitWidth: 36
            implicitHeight: 36
            radius: Theme.radiusBtn
            color: moreHover.hovered ? Theme.rowHover : Theme.row
            border.width: 1
            border.color: Theme.cardBorder
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            Text {
                anchors.centerIn: parent
                text: "⋯"
                font.pixelSize: Theme.szHeadlineMd
                color: moreHover.hovered ? Theme.text : Theme.textDim
            }
            HoverHandler { id: moreHover }
            TapHandler { onTapped: moreMenu.popup() }
            ToolTip.visible: moreHover.hovered
            ToolTip.delay: 400
            ToolTip.text: "내보내기 · 설정"
        }
    }

    // ── 시나리오 메뉴 ──
    Menu {
        id: scenarioMenu
        Repeater {
            model: backend.scenarioNames
            delegate: MenuItem {
                required property int index
                required property string modelData
                text: (backend.activeScenario === index ? "●  " : "○  ") + modelData
                onTriggered: backend.activeScenario = index
            }
        }
        MenuSeparator {}
        MenuItem {
            text: "이름 바꾸기…"
            onTriggered: bar.renameRequested(backend.activeScenario,
                                             backend.scenarioNames[backend.activeScenario])
        }
        MenuItem {
            text: "새 시나리오 추가"
            onTriggered: backend.addScenario("")
        }
        // 예전 본문의 시나리오 줄에 있던 둘 — 그 줄을 걷어 내며 여기로 옮겼다
        MenuItem {
            text: "지금 것 복제 (항목까지)"
            onTriggered: backend.duplicateScenario()
        }
        MenuItem {
            text: "이 시나리오 삭제…"
            enabled: backend.scenarioCount > 1
            onTriggered: bar.removeScenarioRequested()
        }
    }

    // ── ⋯ 메뉴 (시안: 내보내기 · 설정 · 예시 데이터) ──
    Menu {
        id: moreMenu
        MenuItem { objectName: "excelButton"; text: "엑셀로 내보내기"; onTriggered: bar.excelRequested() }
        MenuItem {
            objectName: "pngButton"
            // 그래프가 없는 화면에서는 내놓지 않는다. **`visible` 로 묻지 말 것** —
            // 메뉴가 닫혀 있으면 그 안의 것은 무조건 false 로 읽힌다(조상까지 곱한
            // 값이라서). 규칙은 이 이름으로 묻는다.
            readonly property bool offered: bar.mode === "plan"
            visible: offered
            text: "그림(PNG)으로 내보내기"
            onTriggered: bar.pngRequested()
        }
        MenuItem { objectName: "pdfButton"; text: "PDF 로 내보내기"; onTriggered: bar.pdfRequested() }
        MenuSeparator {}
        MenuItem { objectName: "themeButton"; text: "설정 · 바탕색"; onTriggered: bar.settingsRequested() }
        MenuItem { text: "예시 데이터 넣기"; onTriggered: bar.sampleRequested() }
        MenuSeparator {}
        MenuItem {
            text: "전체 삭제"
            onTriggered: bar.clearRequested()
            Material.foreground: Theme.red
        }
    }
}
