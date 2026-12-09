import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

// 시안('Capital Clarity' — 대시보드형)의 맨 위 한 줄. **사이드바를 대신한다.**
//
// 시안의 `<header class="... h-16 ...">` 그대로다:
//   왼쪽  — 로고·이름·판 번호 │ 시나리오 알약 ＋ │ ↶ ↷ 저장 상태
//   가운데 — 계획 ⧉ · 가계부 ⧉ · 한눈에  (알약 하나에 담긴 분절 메뉴)
//   오른쪽 — 파일 ▾ (저장·불러오기·가져오기·내보내기) · ⋯ (설정·예시·전체 삭제)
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
    signal ratesRequested()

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
                    text: qsTr("자본금 계산기")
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
                    ToolTip.text: qsTr("무엇이 바뀌었는지는 CHANGELOG.md 에 적혀 있습니다")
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
                                  ? backend.shown(backend.scenarioNames[backend.activeScenario], backend.uiRev) : qsTr("시나리오")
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
                    ToolTip.text: qsTr("시나리오 고르기 · 이름 바꾸기")
                }
                IconBtn {
                    glyph: "＋"
                    box: 28
                    tip: qsTr("새 시나리오 추가")
                    onActivated: backend.addScenario("")
                }
            }

            Sep {}

            // ── 되돌리기 · 다시 · 저장 상태 ──
            // 자주 쓰는 셋만 늘 세운다. 다른 이름으로 저장·불러오기·가져오기·
            // 내보내기는 드물게 쓰므로 오른쪽 `파일 ▾` 메뉴에 글자로 들어갔다.
            // 예전에는 여섯이 같은 크기의 기호(↶ ↷ ↓ ▾ ↑ ⊕)로 서서, 마우스를
            // 올려 보기 전에는 ↓ 와 ↑ 와 ▾ 가 무엇인지 알 수 없었다.
            // (예전 `visible: bar.width >= 980` 은 걷어 냈다 — 본 창의 최소 너비가
            // 1100 이라 한 번도 숨은 적이 없다.)
            RowLayout {
                spacing: Theme.padXs
                IconBtn {
                    objectName: "undoButton"
                    glyph: "↶"
                    enabled: backend.canUndo
                    tip: backend.canUndo ? qsTr("되돌리기 (Ctrl+Z)  ·  방금 한 일: %1").arg(backend.undoLabel)
                                         : qsTr("되돌릴 것이 없습니다")
                    onActivated: bar.undoRequested()
                }
                IconBtn {
                    objectName: "redoButton"
                    glyph: "↷"
                    enabled: backend.canRedo
                    tip: backend.canRedo ? qsTr("다시 실행 (Ctrl+Shift+Z)  ·  %1").arg(backend.redoLabel)
                                         : qsTr("다시 실행할 것이 없습니다")
                    onActivated: bar.redoRequested()
                }
                // ── 저장 상태 — 글자로 보이고, 누르면 저장한다 ──
                // 예전에는 ↓ 아이콘 옆의 작은 점(↓●)이 전부였고, 같은 뜻의 글자는
                // 본문 카드 단추 줄(`saveState`)에 따로 있었다. 둘을 이 하나로 합쳤다.
                Rectangle {
                    id: saveChip
                    objectName: "saveButton"
                    // '무엇이 적혀 있나' 는 `text` 로 묻는다 (테스트도 이것을 본다)
                    readonly property string text: backend.dirty ? qsTr("● 저장 안 됨")
                        : (backend.savedAt !== ""
                           ? (backend.autosaveOn ? qsTr("자동 저장 %1") : qsTr("저장 %1")).arg(backend.savedAt)
                           : qsTr("저장"))
                    Layout.leftMargin: Theme.padXs
                    implicitHeight: 28
                    implicitWidth: saveLabel.implicitWidth + Theme.padSm * 2
                    radius: Theme.radiusPill
                    color: backend.dirty
                           ? Qt.rgba(Theme.yellow.r, Theme.yellow.g, Theme.yellow.b,
                                     saveHover.hovered ? 0.26 : 0.14)
                           : (saveHover.hovered ? Theme.row : "transparent")
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    Text {
                        id: saveLabel
                        anchors.centerIn: parent
                        text: saveChip.text
                        font.pixelSize: Theme.szLabel
                        font.bold: backend.dirty
                        color: backend.dirty ? Theme.yellow
                                             : (saveHover.hovered ? Theme.text : Theme.textDim)
                        Behavior on color { ColorAnimation { duration: Theme.fast } }
                    }
                    HoverHandler { id: saveHover }
                    TapHandler { onTapped: bar.saveRequested() }
                    ToolTip.visible: saveHover.hovered
                    ToolTip.delay: 400
                    // 경로는 `.arg()` 로 넣지 않는다 — 경로에 '%2' 같은 글자가 있으면 어긋난다
                    ToolTip.text: qsTr("지금 저장 (Ctrl+S)") + "\n" + backend.dataPath + "\n"
                                  + (backend.autosaveOn
                                     ? qsTr("고치고 몇 초 지나면 저절로 저장합니다.")
                                     : qsTr("아직 저장한 파일이 없어 자동 저장이 꺼져 있습니다. 한 번 저장하면 켜집니다."))
                }
            }

            Sep {}

            // ── 설정 · 언어/통화 ──
            // 예전에는 오른쪽 끝의 글자 없는 ⋯ 하나 안에 있어서 찾기 어려웠다.
            // 글자로 세우고, 지금 언어와 통화가 늘 보이게 한다.
            RowLayout {
                spacing: Theme.padXs
                Rectangle {
                    id: setChip
                    objectName: "moreButton"
                    implicitHeight: 28
                    implicitWidth: setLabel.implicitWidth + Theme.padSm * 2
                    radius: Theme.radiusPill
                    color: setHover.hovered ? Theme.rowHover : Theme.row
                    border.width: 1
                    border.color: Theme.cardBorder
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    Text {
                        id: setLabel
                        anchors.centerIn: parent
                        text: "⚙  " + qsTr("설정") + (backend.unratedCount > 0 ? "  ⚠" : "") + "  ▾"
                        font.pixelSize: Theme.szLabel
                        font.bold: true
                        color: setHover.hovered ? Theme.text : Theme.textDim
                    }
                    HoverHandler { id: setHover }
                    TapHandler { onTapped: moreMenu.popup(setChip, 0, setChip.height + 4) }
                    ToolTip.visible: setHover.hovered
                    ToolTip.delay: 400
                    ToolTip.text: qsTr("설정 · 예시 데이터 · 전체 삭제")
                }
                Rectangle {
                    id: langChip
                    objectName: "langCurrencyButton"
                    // 지금 언어 이름 (그 언어로 적힌 이름: 한국어, English, 日本語…)
                    readonly property string langName: {
                        var l = backend.languages
                        for (var i = 0; i < l.length; ++i)
                            if (l[i].code === backend.language) return l[i].name
                        return backend.language
                    }
                    implicitHeight: 28
                    implicitWidth: langLabel.implicitWidth + Theme.padSm * 2
                    radius: Theme.radiusPill
                    color: langHover.hovered ? Theme.rowHover : Theme.row
                    border.width: 1
                    border.color: Theme.cardBorder
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    Text {
                        id: langLabel
                        anchors.centerIn: parent
                        text: langChip.langName + "  ▾"
                        font.pixelSize: Theme.szLabel
                        color: langHover.hovered ? Theme.text : Theme.textDim
                    }
                    HoverHandler { id: langHover }
                    TapHandler { onTapped: langMenu.popup(langChip, 0, langChip.height + 4) }
                    ToolTip.visible: langHover.hovered
                    ToolTip.delay: 400
                    // 못 읽는 말로 잘못 골랐을 때도 알아보게 영어를 붙인다
                    ToolTip.text: backend.language === "en" ? "Language"
                                  : qsTr("언어") + "  (Language)"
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
                    model: [{ m: "plan", t: qsTr("계획"), g: "▤" },
                            { m: "ledger", t: qsTr("가계부"), g: "▦" },
                            { m: "overview", t: qsTr("한눈에"), g: "◎" }]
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
                                              ? (nav.out ? qsTr("가계부를 본 창으로 되돌리기 (Ctrl+Shift+2)")
                                                         : qsTr("가계부 따로 띄우기 (Ctrl+Shift+2)"))
                                              : (nav.out ? qsTr("항목 목록을 본 창으로 되돌리기 (Ctrl+Shift+1)")
                                                         : qsTr("항목 목록 따로 띄우기 (Ctrl+Shift+1)"))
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

        // ───────── 오른쪽: 파일 ▾ ─────────
        Rectangle {
            objectName: "fileButton"
            implicitWidth: fileLabel.implicitWidth + Theme.padSm * 2
            implicitHeight: 36
            radius: Theme.radiusBtn
            color: fileHover.hovered ? Theme.rowHover : Theme.row
            border.width: 1
            border.color: Theme.cardBorder
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            Text {
                id: fileLabel
                anchors.centerIn: parent
                text: qsTr("파일") + "  ▾"
                font.pixelSize: Theme.szLabel
                font.bold: true
                color: fileHover.hovered ? Theme.text : Theme.textDim
            }
            HoverHandler { id: fileHover }
            TapHandler { onTapped: fileMenu.popup() }
            ToolTip.visible: fileHover.hovered
            ToolTip.delay: 400
            ToolTip.text: qsTr("저장 · 불러오기 · 가져오기 · 내보내기")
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
                text: (backend.activeScenario === index ? "●  " : "○  ") + backend.shown(modelData, backend.uiRev)
                onTriggered: backend.activeScenario = index
            }
        }
        MenuSeparator {}
        MenuItem {
            text: qsTr("이름 바꾸기…")
            onTriggered: bar.renameRequested(backend.activeScenario,
                                             backend.scenarioNames[backend.activeScenario])
        }
        MenuItem {
            text: qsTr("새 시나리오 추가")
            onTriggered: backend.addScenario("")
        }
        // 예전 본문의 시나리오 줄에 있던 둘 — 그 줄을 걷어 내며 여기로 옮겼다
        MenuItem {
            text: qsTr("지금 것 복제 (항목까지)")
            onTriggered: backend.duplicateScenario()
        }
        MenuItem {
            text: qsTr("이 시나리오 삭제…")
            enabled: backend.scenarioCount > 1
            onTriggered: bar.removeScenarioRequested()
        }
    }

    // ── 파일 메뉴 — 드물게 쓰는 것을 글자와 단축키로 ──
    // 단축키는 `Action.shortcut` 으로 달지 않고 글자로만 적는다. 같은 키가
    // `Main.qml` 의 `Shortcut` 에도 있어서, 둘이 겹치면 Qt 는 **어느 쪽도**
    // 부르지 않는다(모호한 단축키).
    Menu {
        id: fileMenu
        MenuItem { text: qsTr("저장  (Ctrl+S)"); onTriggered: bar.saveRequested() }
        MenuItem {
            objectName: "saveAsButton"
            text: qsTr("다른 이름으로 저장…  (Ctrl+Shift+S)")
            onTriggered: bar.saveAsRequested()
        }
        MenuItem {
            objectName: "openButton"
            text: qsTr("불러오기…  (Ctrl+O)")
            onTriggered: bar.openRequested()
        }
        MenuSeparator {}
        MenuItem {
            objectName: "planImportButton"
            text: bar.mode === "ledger" ? qsTr("가계부로 가져오기…  (Ctrl+I)") : qsTr("항목 가져오기…  (Ctrl+I)")
            onTriggered: bar.importRequested()
        }
        MenuSeparator {}
        MenuItem { objectName: "excelButton"; text: qsTr("엑셀로 내보내기"); onTriggered: bar.excelRequested() }
        MenuItem {
            objectName: "pngButton"
            // 그래프가 없는 화면에서는 내놓지 않는다. **`visible` 로 묻지 말 것** —
            // 메뉴가 닫혀 있으면 그 안의 것은 무조건 false 로 읽힌다(조상까지 곱한
            // 값이라서). 규칙은 이 이름으로 묻는다.
            readonly property bool offered: bar.mode === "plan"
            visible: offered
            text: qsTr("그림(PNG)으로 내보내기")
            onTriggered: bar.pngRequested()
        }
        MenuItem { objectName: "pdfButton"; text: qsTr("PDF 로 내보내기"); onTriggered: bar.pdfRequested() }
    }

    // ── 언어 메뉴 (왼쪽의 '한국어' 칩). 언어만 바꾼다 — 통화는 설정과 항목에서 ──
    Menu {
        id: langMenu
        MenuItem { text: "Language"; enabled: false }
        Repeater {
            model: backend.languages
            delegate: MenuItem {
                required property var modelData
                text: (backend.language === modelData.code ? "●  " : "○  ") + modelData.name
                onTriggered: backend.setLanguage(modelData.code)
            }
        }
    }

    // ── 설정 메뉴 (설정 · 예시 데이터 · 전체 삭제) ──
    Menu {
        id: moreMenu
        MenuItem { objectName: "themeButton"; text: qsTr("설정 · 바탕색"); onTriggered: bar.settingsRequested() }
        // 언어 — 잘못 골라 못 읽는 말이 되어도 찾을 수 있게 영어 'Language' 를 늘 붙인다
        Menu {
            objectName: "languageMenu"
            title: backend.language === "en" ? "Language" : qsTr("언어") + " · Language"
            Repeater {
                model: backend.languages
                delegate: MenuItem {
                    required property var modelData
                    text: (backend.language === modelData.code ? "●  " : "○  ") + modelData.name
                    onTriggered: backend.setLanguage(modelData.code)
                }
            }
        }
        // 통화 — 숫자는 그대로 두고 표시만 바꾼다 (환율 계산 없음). 계획 파일에 적힌다.
        Menu {
            objectName: "currencyMenu"
            title: qsTr("기준 통화 (%1)").arg(backend.currency)
            Repeater {
                model: backend.currencies
                delegate: MenuItem {
                    required property var modelData
                    text: (backend.currency === modelData.code ? "●  " : "○  ")
                          + modelData.code + "  " + modelData.symbol
                    onTriggered: backend.setCurrency(modelData.code)
                }
            }
        }
        MenuItem { objectName: "ratesButton"; text: qsTr("환율…"); onTriggered: bar.ratesRequested() }
        MenuSeparator {}
        MenuItem { text: qsTr("예시 데이터 넣기"); onTriggered: bar.sampleRequested() }
        // 배포본에 함께 담긴 Qt·파이썬·라이브러리의 라이선스 (LGPL 이 '보이게 알려라' 고 한다)
        MenuItem {
            objectName: "noticesButton"
            text: qsTr("오픈소스 라이선스")
            enabled: backend.noticesUrl !== ""
            onTriggered: Qt.openUrlExternally(backend.noticesUrl)
        }
        MenuSeparator {}
        MenuItem {
            text: qsTr("전체 삭제")
            onTriggered: bar.clearRequested()
            Material.foreground: Theme.red
        }
    }
}
