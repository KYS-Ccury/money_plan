import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Window

ApplicationWindow {
    id: win
    visible: true
    width: 1280; height: 840
    minimumWidth: 1100; minimumHeight: 640
    title: qsTr("자본금 계산기")
    color: Theme.bg

    // 화면 전환: "plan"(계획) | "ledger"(가계부) | "overview"(한눈에)
    property string mode: "plan"
    // 한눈에 보기를 한 번이라도 만들었는가. 한 번 만들면 안 지운다 (아래 Loader)
    property bool overviewReady: false

    // 어느 길로 들어와도 (탭·단축키·저장해 둔 화면) 그때 만들어진다
    onModeChanged: if (win.mode === "overview") win.overviewReady = true

    // 계획 화면 큰 카드의 높이 — 가름대(`heroSplitter`)로 바꾼다.
    // 처음 한 번 지난번 값을 읽고, 그 뒤로는 끌 때마다 대입한다.
    readonly property int heroDefault: 360
    readonly property int heroMin: 240
    property real heroHeight: heroDefault      // 지난번 값은 아래 onCompleted 에서

    // 이름·화면 전환·시나리오는 위 한 줄(`TopBar`)이 **늘** 맡는다. 예전에는
    // 창이 좁으면 사이드바가 접히고 본문 위쪽에 같은 것들이 다시 섰는데,
    // 그 줄들은 걷어 냈다 (그 줄들을 숨기던 참/거짓 값도 함께 없앴다).

    // 미래 보기를 켜 두었는가. 이제 칸을 따로 세우지 않고 목록의 줄에
    // '그때 금액 · 달라지는 만큼' 두 칸이 더해진다.
    property bool futureOpen: false

    // ───────────── 가계부를 따로 띄우기
    // 계획을 고치면서 가계부를 같이 봐야 할 때가 있다. 그래서 가계부만 떼어
    // 다른 창으로 내보낸다. 같은 backend 를 보므로 양쪽 숫자가 저절로 맞는다.
    // 띄워 둔 동안에는 본 창 안의 가계부를 숨긴다 (같은 것이 두 군데 보이면 헷갈린다).
    property bool ledgerPopped: false
    property var ledgerWindow: null
    Component { id: ledgerWindowComp; LedgerWindow { } }

    // ── 항목 목록 따로 띄우기 ──
    // 본 창 안에서는 요약·그래프와 자리를 나눠 쓰느라 목록이 몇 줄뿐이다.
    // 항목이 많아지면 목록만 큰 창으로 떼어 낸다 (가계부와 같은 방식).
    property bool itemsPopped: false
    property var itemWindow: null
    Component { id: itemWindowComp; ItemWindow { } }

    // 항목 목록이 지금 어디에 있든 그것을 가리킨다
    function itemPane() {
        if (win.itemsPopped && win.itemWindow)
            return win.itemWindow.pane
        return itemListPane
    }

    function focusItemWindow() {
        if (win.itemsPopped && win.itemWindow)
            win.itemWindow.focusHere()
    }

    // gx, gy 를 주면 (끌어서 떼어 냈을 때) 그 자리에 창을 띄운다.
    function popItemsOut(gx, gy) {
        if (win.itemsPopped)
            return
        if (!win.itemWindow) {
            win.itemWindow = itemWindowComp.createObject(win)
            if (!win.itemWindow) {             // 못 만들면 그냥 본 창에 둔다
                toast.show(qsTr("항목 창을 띄우지 못했습니다."), "error")
                return
            }
            win.itemWindow.putBack.connect(win.popItemsIn)
            var st = backend.itemWindowState()
            if (st.has) {
                win.itemWindow.width = Math.max(win.itemWindow.minimumWidth, st.width)
                win.itemWindow.height = Math.max(win.itemWindow.minimumHeight, st.height)
                var scr = win.screen
                if (st.x > -10000 && st.y > -10000 && scr
                    && st.x + 100 < scr.virtualX + scr.desktopAvailableWidth
                    && st.y + 60 < scr.virtualY + scr.desktopAvailableHeight
                    && st.x + st.width > scr.virtualX && st.y + st.height > scr.virtualY) {
                    win.itemWindow.x = st.x
                    win.itemWindow.y = st.y
                }
            }
        }
        // 끌어서 떼어 냈으면 손이 놓인 자리에 창을 둔다 (화면 밖으로는 안 나가게).
        // 좌표를 못 받았으면(단추로 띄운 경우) 지난번 자리를 그대로 쓴다.
        if (gx !== undefined && gy !== undefined && gx > 0 && gy > 0) {
            var scr = win.screen
            var x = gx - win.itemWindow.width / 2
            var y = gy - 28
            if (scr) {
                x = Math.max(scr.virtualX + 10,
                             Math.min(x, scr.virtualX + scr.desktopAvailableWidth
                                         - win.itemWindow.width - 10))
                y = Math.max(scr.virtualY + 10,
                             Math.min(y, scr.virtualY + scr.desktopAvailableHeight
                                         - win.itemWindow.height - 10))
            }
            win.itemWindow.x = x
            win.itemWindow.y = y
        }
        win.itemsPopped = true
        win.mode = "plan"                      // 본 창은 계획 화면에 둔다
        win.itemWindow.focusHere()
        win.rememberItemWindow(true)
    }

    function popItemsIn() {
        if (!win.itemsPopped && !win.itemWindow)
            return
        win.rememberItemWindow(false)
        win.itemsPopped = false
        if (win.itemWindow) {
            var old = win.itemWindow
            win.itemWindow = null
            old.hide()
            old.destroy(1)      // 제 신호(putBack) 안에서 불릴 수 있어 한 박자 뒤에 지운다
        }
    }

    function toggleItemWindow() {
        if (win.itemsPopped)
            win.popItemsIn()
        else
            win.popItemsOut()
    }

    function rememberItemWindow(popped) {
        if (win.itemWindow)
            backend.saveItemWindowState(win.itemWindow.x, win.itemWindow.y,
                                        win.itemWindow.width, win.itemWindow.height, popped)
        else
            backend.saveItemWindowState(popped)
    }

    // 가계부가 지금 어디에 있든 그것을 가리킨다 (단축키·외부 호출은 이것만 쓴다)
    function ledgerPane() {
        if (win.ledgerPopped && win.ledgerWindow)
            return win.ledgerWindow.view
        return ledgerView
    }

    function showLedger() {
        if (win.ledgerPopped && win.ledgerWindow)
            win.ledgerWindow.focusHere()
        else
            win.mode = "ledger"
    }

    function popLedgerOut() {
        if (win.ledgerPopped)
            return
        if (!win.ledgerWindow) {
            win.ledgerWindow = ledgerWindowComp.createObject(win)
            if (!win.ledgerWindow) {           // 못 만들면 그냥 본 창에 둔다
                toast.show(qsTr("가계부 창을 띄우지 못했습니다."), "error")
                win.mode = "ledger"
                return
            }
            win.ledgerWindow.putBack.connect(win.popLedgerIn)
            var st = backend.ledgerWindowState()
            if (st.has) {
                win.ledgerWindow.width = Math.max(win.ledgerWindow.minimumWidth, st.width)
                win.ledgerWindow.height = Math.max(win.ledgerWindow.minimumHeight, st.height)
                var scr = win.screen
                if (st.x > -10000 && st.y > -10000 && scr
                    && st.x + 100 < scr.virtualX + scr.desktopAvailableWidth
                    && st.y + 60 < scr.virtualY + scr.desktopAvailableHeight
                    && st.x + st.width > scr.virtualX && st.y + st.height > scr.virtualY) {
                    win.ledgerWindow.x = st.x
                    win.ledgerWindow.y = st.y
                }
            }
        }
        win.ledgerPopped = true
        if (win.mode === "ledger")             // 본 창은 빈 자리가 되지 않게 계획으로
            win.mode = "plan"
        win.ledgerWindow.focusHere()
        win.rememberLedgerWindow(true)
    }

    function popLedgerIn() {
        if (!win.ledgerPopped && !win.ledgerWindow)
            return
        win.rememberLedgerWindow(false)
        win.ledgerPopped = false
        win.mode = "ledger"
        if (win.ledgerWindow) {
            var old = win.ledgerWindow
            win.ledgerWindow = null
            old.hide()
            old.destroy(1)      // 제 신호(putBack) 안에서 불릴 수 있어 한 박자 뒤에 지운다
        }
    }

    function toggleLedgerWindow() {
        if (win.ledgerPopped)
            win.popLedgerIn()
        else
            win.popLedgerOut()
    }

    function rememberLedgerWindow(popped) {
        var it = win.ledgerWindow
        if (it)
            backend.saveLedgerWindowState(it.x, it.y, it.width, it.height, popped)
        else
            backend.saveLedgerWindowState(-1, -1, -1, -1, popped)
    }

    // 지난번 창 크기·위치·화면을 그대로 띄운다.
    // 모니터를 바꿨을 수도 있으니 화면 밖으로 나가면 가운데로 되돌린다.
    Component.onCompleted: {
        // 큰 카드 높이도 먼저 — 아래에서 일찍 빠져나가도 들어가야 한다
        var heroH = backend.heroHeight()
        if (heroH >= win.heroMin) win.heroHeight = heroH
        // 색 먼저 — 창 상태가 없어서 아래에서 일찍 빠져나가도 색은 들어가야 한다
        var look = backend.appearance()
        if (look.mode)
            Theme.mode = look.mode
        Theme.customBg = look.bg || ""

        var st = backend.windowState()
        if (!st.has)
            return
        win.width = Math.max(win.minimumWidth, st.width)
        win.height = Math.max(win.minimumHeight, st.height)
        var scr = win.screen
        if (st.x > -10000 && st.y > -10000 && scr
            && st.x + 100 < scr.virtualX + scr.desktopAvailableWidth
            && st.y + 60 < scr.virtualY + scr.desktopAvailableHeight
            && st.x + st.width > scr.virtualX && st.y + st.height > scr.virtualY) {
            win.x = st.x
            win.y = st.y
        }
        if (st.maximized)
            win.visibility = Window.Maximized
        win.mode = st.mode
        if (backend.ledgerWindowState().popped)   // 지난번에 띄워 두었으면 그대로 띄운다
            win.popLedgerOut()
        if (backend.itemWindowState().popped)
            win.popItemsOut()
    }

    function rememberWindow() {
        var maxed = win.visibility === Window.Maximized || win.visibility === Window.FullScreen
        backend.saveWindowState(win.x, win.y, win.width, win.height, maxed, win.mode)
        win.rememberLedgerWindow(win.ledgerPopped)
        win.rememberItemWindow(win.itemsPopped)
    }

    Material.theme: Theme.light ? Material.Light : Material.Dark
    Material.accent: Theme.accent
    Material.primary: Theme.accent
    Material.background: Theme.bg
    Material.foreground: Theme.text

    function openAddDialog() { win.itemPane().openAdd() }   // 테스트/외부 호출용
    function showToast(msg) { toast.show(msg, "ok") }       // 테스트/외부 호출용
    function openEditDialog(row) {                          // 테스트/외부 호출용: 해당 행의 수정 팝업
        win.itemPane().openEdit(row)
    }

    function openEntryDialog() {                            // 테스트/외부 호출용
        win.showLedger()
        win.ledgerPane().openAdd()
    }
    function openBudgetDialog() {                           // 테스트/외부 호출용
        win.showLedger()
        win.ledgerPane().openBudget()
    }
    function openOverview() {                               // 테스트/외부 호출용
        win.overviewReady = true
        win.mode = "overview"
    }
    function openReviewPrompt() { reviewDialog.open() }     // main.py 가 때가 되면 부른다

    GoalsDialog { id: goalsDialog }
    ThemeDialog { id: themeDialog }
    RatesDialog { id: ratesDialog }
    ReviewDialog { id: reviewDialog }

    // 단축키 (창 어디서나)
    Shortcut { sequences: ["Ctrl+Z"]; onActivated: backend.undo() }
    Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; onActivated: backend.redo() }
    Shortcut { sequences: ["Ctrl+S"]; onActivated: backend.save() }
    Shortcut { sequences: ["Ctrl+Shift+S"]; onActivated: saveDialog.open() }
    Shortcut { sequences: ["Ctrl+O"]; onActivated: openDialog.open() }
    // 가져오기: 계획 화면에서는 항목을, 가계부 화면에서는 내역을 가져온다
    Shortcut {
        sequences: ["Ctrl+I"]
        onActivated: {
            if (win.mode === "ledger") win.ledgerPane().openImport()
            else planImportDialog.start()
        }
    }
    // 지금 보고 있는 화면에 맞는 '새로 추가'
    Shortcut {
        sequences: ["Ctrl+N"]
        onActivated: {
            if (win.mode === "ledger") win.ledgerPane().openAdd()
            else if (win.mode === "plan") win.itemPane().openAdd()
        }
    }
    // 보고 있는 화면의 검색칸으로. 계획이면 항목 목록, 가계부면 가계부 —
    // Ctrl+N('새로 추가') 이 이미 이렇게 갈라져 있어 같은 몸짓으로 맞춘다.
    Shortcut {
        sequences: ["Ctrl+F"]
        onActivated: {
            if (win.mode === "ledger") { win.showLedger(); win.ledgerPane().focusSearch() }
            else {
                // 목록을 떼어 냈으면 그 창을 앞으로 — 안 그러면 안 보이는 창의
                // 칸에 글자가 들어간다
                if (win.itemsPopped) win.focusItemWindow()
                else win.mode = "plan"
                win.itemPane().focusSearch()
            }
        }
    }
    Shortcut { sequences: ["Ctrl+1"]; onActivated: win.mode = "plan" }
    Shortcut { sequences: ["Ctrl+2"]; onActivated: win.showLedger() }
    Shortcut { sequences: ["Ctrl+3"]; onActivated: win.openOverview() }
    // 가계부를 따로 띄우기 / 본 창으로 되돌리기
    Shortcut { sequences: ["Ctrl+Shift+2"]; onActivated: win.toggleLedgerWindow() }
    Shortcut { sequences: ["Ctrl+Shift+1"]; onActivated: win.toggleItemWindow() }

    // 저장 안 된 채로 닫으려 할 때. forceClose 를 세워 두고 다시 닫는다
    property bool forceClose: false
    onClosing: function(close) {
        win.rememberWindow()
        if (backend.dirty && !win.forceClose) {
            close.accepted = false
            exitDialog.open()
            return
        }
        // 따로 띄운 가계부 창이 남아 있으면 프로그램이 끝나지 않는다
        if (win.ledgerWindow) {
            var old = win.ledgerWindow
            win.ledgerWindow = null
            old.hide()
            old.destroy(1)
        }
    }

    Popup {
        id: exitDialog
        objectName: "exitDialog"
        modal: true
        focus: true
        anchors.centerIn: Overlay.overlay
        padding: Theme.pad + 4
        closePolicy: Popup.CloseOnEscape
        background: Rectangle {
            color: Theme.card; radius: Theme.radius
            border.color: Theme.cardBorder; border.width: 1
        }
        Overlay.modal: Rectangle { color: "#99000000" }

        function saveAndClose() {
            backend.saveIfDirty()
            win.forceClose = true
            exitDialog.close()
            win.close()
        }
        function closeAnyway() {
            win.forceClose = true
            exitDialog.close()
            win.close()
        }

        ColumnLayout {
            spacing: 14
            Text { text: qsTr("저장하지 않고 닫을까요?"); color: Theme.text; font.pixelSize: 17; font.bold: true }
            Text {
                text: qsTr("저장 안 된 변경이 있습니다.\n%1").arg(backend.dataPath)
                color: Theme.textDim; font.pixelSize: 13
                wrapMode: Text.Wrap; Layout.maximumWidth: 420
            }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                spacing: 8
                Button { text: qsTr("취소"); flat: true; onClicked: exitDialog.close() }
                Button {
                    objectName: "closeAnyway"
                    text: qsTr("저장 않고 닫기"); flat: true
                    Material.foreground: Theme.red
                    onClicked: exitDialog.closeAnyway()
                }
                Button {
                    objectName: "saveAndClose"
                    text: qsTr("저장하고 닫기"); highlighted: true
                    onClicked: exitDialog.saveAndClose()
                }
            }
        }
    }

    Toast { id: toast }

    // 저장/불러오기 결과를 토스트로 알림
    Connections {
        target: backend
        function onSaved(path) { toast.show(qsTr("저장되었습니다  ·  %1").arg(path), "ok") }
        function onLoaded(path) { toast.show(qsTr("불러왔습니다  ·  %1").arg(path), "info") }
        function onExported(path) { toast.show(qsTr("엑셀로 내보냈습니다  ·  %1").arg(path), "ok") }
        function onFailed(msg) { toast.show(msg, "error") }
        function onLedgerRecorded(msg) { toast.show(msg, "ok") }
    }

    FileDialog {
        id: saveDialog
        title: qsTr("다른 이름으로 저장")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("JSON 파일 (*.json)")]
        defaultSuffix: "json"
        currentFolder: backend.dataDirUrl
        onAccepted: backend.saveTo(selectedFile.toString())
    }
    // ── 그림(PNG) · PDF 로 내보내기 ──
    // 그래프는 QML 이 그린 것을 그대로 떠서 쓴다 (다시 그리면 화면과 달라진다).
    FileDialog {
        id: pngDialog
        title: qsTr("그래프를 그림으로 저장")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("PNG 그림 (*.png)")]
        defaultSuffix: "png"
        currentFolder: backend.dataDirUrl
        selectedFile: backend.pngDefaultUrl
        onAccepted: win.grabChart(backend.toLocalPath(selectedFile.toString()), function (ok, path) {
            if (ok) backend.pngSaved(path)
        })
    }
    FileDialog {
        id: pdfDialog
        title: qsTr("요약·그래프를 PDF 로 저장")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("PDF 문서 (*.pdf)")]
        defaultSuffix: "pdf"
        currentFolder: backend.dataDirUrl
        selectedFile: backend.pdfDefaultUrl
        onAccepted: {
            var target = selectedFile.toString()
            var tmp = backend.tempImagePath()
            win.grabChart(tmp, function (ok, path) {
                backend.exportPdf(target, ok ? path : "")
            })
        }
    }

    // 큰 카드에서 '기간별 추이' 가 몇 번째 장인가 (0 부터)
    readonly property int chartSlide: 5

    // 그래프는 큰 카드의 한 장이라 닫혀 있으면 `grabToImage` 가 뜰 것이 없다.
    // 잠깐 그 장을 펴고, 한 번 그려진 뒤(타이머) 뜨고, 보던 장으로 되돌린다.
    Timer {
        id: chartGrabTimer
        interval: 80
        property string path: ""
        property var done: null
        property int back: -1
        onTriggered: {
            var b = back, cb = done
            back = -1
            win.grabChartNow(path, function (ok, p) {
                if (b >= 0) heroDash.slide = b
                cb(ok, p)
            })
        }
    }

    // 그래프 카드를 그림 파일로 뜬다. 계획 화면이 아니면 그래프 없이 넘어간다.
    function grabChart(path, done) {
        if (win.mode !== "plan") {
            done(false, path)
            return
        }
        chartGrabTimer.back = heroDash.slide !== win.chartSlide ? heroDash.slide : -1
        heroDash.slide = win.chartSlide
        chartGrabTimer.path = path
        chartGrabTimer.done = done
        chartGrabTimer.restart()
    }

    function grabChartNow(path, done) {
        var card = win.mode === "plan" ? chartCard : null
        if (!card || card.width <= 0) {
            done(false, path)
            return
        }
        // 화면보다 두 배 크게 떠서 인쇄·확대에 견디게 한다
        var ok = card.grabToImage(function (result) {
            done(result.saveToFile(path), path)
        }, Qt.size(card.width * 2, card.height * 2))
        if (!ok)
            done(false, path)
    }

    FileDialog {
        id: excelDialog
        title: qsTr("엑셀로 내보내기")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("Excel 파일 (*.xlsx)")]
        defaultSuffix: "xlsx"
        currentFolder: backend.dataDirUrl
        selectedFile: backend.excelDefaultUrl
        onAccepted: backend.exportExcel(selectedFile.toString())
    }
    FileDialog {
        id: openDialog
        title: qsTr("불러오기")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("JSON 파일 (*.json)")]
        currentFolder: backend.dataDirUrl
        onAccepted: backend.loadFrom(selectedFile.toString())
    }
    ConfirmDialog {
        id: removeScenarioDialog
        title: qsTr("시나리오 삭제")
        okText: qsTr("삭제")
        message: qsTr("\"%1\" 시나리오와 그 안의 항목을 모두 삭제할까요?").arg(backend.shown(backend.scenarioNames[backend.activeScenario] || "", backend.uiRev))
        onAccepted: backend.removeScenario(backend.activeScenario)
    }
    Popup {
        id: renameDialog
        property int row: -1
        modal: true; focus: true
        anchors.centerIn: Overlay.overlay
        width: 380
        padding: Theme.pad + 4
        background: Rectangle { color: Theme.card; radius: Theme.radius; border.color: Theme.cardBorder; border.width: 1 }
        Overlay.modal: Rectangle { color: "#99000000" }
        enter: Transition {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.fast }
            NumberAnimation { property: "scale"; from: 0.92; to: 1; duration: Theme.normal; easing.type: Easing.OutBack }
        }
        exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast } }
        function openFor(i, name) { row = i; nameField.text = name; open(); nameField.forceActiveFocus(); nameField.selectAll() }
        function commit() { if (nameField.text.trim().length > 0) { backend.renameScenario(row, nameField.text); close() } }
        ColumnLayout {
            anchors.fill: parent
            spacing: 12
            Text { text: qsTr("시나리오 이름 변경"); color: Theme.text; font.pixelSize: 17; font.bold: true }
            TextField { id: nameField; Layout.fillWidth: true; placeholderText: qsTr("예: 월세 유지 / 전세 이사"); onAccepted: renameDialog.commit() }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                spacing: 8
                Button { text: qsTr("취소"); flat: true; onClicked: renameDialog.close() }
                Button { text: qsTr("저장"); highlighted: true; enabled: nameField.text.trim().length > 0; onClicked: renameDialog.commit() }
            }
        }
    }
    PlanImportDialog { id: planImportDialog }
    ConfirmDialog {
        id: clearDialog
        title: qsTr("전체 삭제")
        okText: qsTr("전체 삭제")
        message: qsTr("모든 항목을 삭제할까요? (목표·기간은 유지됩니다)")
        onAccepted: backend.clearItems()
    }

    // 맨 위 한 줄 + 본문. 스티치 시안('대시보드형')처럼 **사이드바를 없애고**
    // 화면 전환·시나리오·파일 아이콘을 위 한 줄에 모은다.
    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        TopBar {
            id: topBar
            objectName: "topBar"
            Layout.fillWidth: true
            Layout.preferredHeight: 64
            mode: win.mode
            ledgerPopped: win.ledgerPopped
            itemsPopped: win.itemsPopped
            onModePicked: (m) => {
                if (m === "ledger") win.showLedger()
                else win.mode = m
            }
            onItemsPopRequested: win.toggleItemWindow()
            onLedgerPopRequested: win.toggleLedgerWindow()
            onRenameRequested: (i, n) => renameDialog.openFor(i, n)
            onRemoveScenarioRequested: removeScenarioDialog.open()
            onSettingsRequested: themeDialog.start()
            onRatesRequested: ratesDialog.start()
            onUndoRequested: backend.undo()
            onRedoRequested: backend.redo()
            onSaveRequested: backend.save()
            onSaveAsRequested: saveDialog.open()
            onOpenRequested: openDialog.open()
            onImportRequested: {
                if (win.mode === "ledger") importDialog.start()
                else planImportDialog.start()
            }
            onExcelRequested: excelDialog.open()
            onPngRequested: pngDialog.open()
            onPdfRequested: pdfDialog.open()
            onSampleRequested: backend.loadSample()
            onClearRequested: clearDialog.open()
        }
        ColumnLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.margins: Theme.pad
        spacing: 12

        // ───────────── 상단 바: 제목 + 버튼, 그 아래 슬라이더 입력
        Card {
            objectName: "headerCard"
            // 안에 든 것(＋ 항목 추가, 기준일·기간·목표)이 모두 계획 화면 것이다.
            // 저장 상태 글자가 위 한 줄로 간 뒤로는 다른 화면에서 빈 카드만 남았다.
            visible: win.mode === "plan"
            Layout.fillWidth: true
            Layout.preferredHeight: headerCol.implicitHeight + Theme.pad * 2
            // 창이 낮아지면 이 카드가 눌려서 **맨 아랫줄(목표 자본금)이 잘렸다.**
            // 최소 높이를 정해 두면 대신 아래쪽(목록·그래프)이 줄어든다.
            Layout.minimumHeight: headerCol.implicitHeight + Theme.pad * 2
            ColumnLayout {
                id: headerCol
                anchors.fill: parent
                spacing: 10

                // 단추 줄. Flow 라서 창이 좁아지면 **다음 줄로 내려간다** —
                // RowLayout 이던 때는 줄바꿈이 없어 오른쪽 단추가 창 밖으로 밀려 잘렸다.
                Flow {
                    objectName: "toolbarFlow"
                    Layout.fillWidth: true
                    spacing: 4
                    // 되돌리기·다시·저장 상태는 **위 한 줄**(`TopBar.qml`) 에, 다른
                    // 이름·불러오기·가져오기·내보내기는 그 줄의 `파일 ▾` 메뉴에,
                    // 설정·예시 데이터·전체 삭제는 `⋯` 메뉴에 있다. 저장 상태 글자
                    // (`saveState`)도 여기 있었는데, 위 한 줄의 저장 단추가 같은 글자를
                    // 보여 주게 되어 걷어 냈다 — 같은 것이 두 군데 서지 않게.
                    Button {
                        text: qsTr("＋ 항목 추가"); highlighted: true
                        visible: win.mode === "plan"
                        onClicked: win.itemPane().openAdd()
                    }
                }

                // 기준일 · 종료일 · 기간 · 목표 자본금.
                // 창이 좁아지면 넷 → 둘 → 하나로 줄을 나눠 내려앉는다
                // (GridLayout 은 columns 가 바뀌면 알아서 다시 배치한다).
                GridLayout {
                    objectName: "settingsGrid"
                    Layout.fillWidth: true
                    visible: win.mode === "plan"
                    columns: win.width >= 1180 ? 4 : (win.width >= 820 ? 2 : 1)
                    columnSpacing: 24
                    rowSpacing: 10
                    DateField {
                        label: qsTr("기준일 (0개월)")
                        objectName: "basisField"
                        Layout.fillWidth: false
                        Layout.preferredWidth: 150
                        Layout.alignment: Qt.AlignBottom
                        value: backend.basisDate
                        onEdited: (v) => backend.basisDate = v
                    }
                    DateField {
                        label: qsTr("종료일")
                        objectName: "endField"
                        Layout.fillWidth: false
                        Layout.preferredWidth: 150
                        Layout.alignment: Qt.AlignBottom
                        value: backend.endDate
                        onEdited: (v) => backend.endDate = v
                    }
                    // 기간은 기준일과 종료일 사이에서 나온다. 칸 하나가 `backend.months` 를
                    // 밀고, 그러면 종료일이 따라 움직인다.
                    //
                    // 칸 자체는 PeriodField.qml 에 있다 — **떼어 낸 항목 목록 창에도
                    // 같은 칸이 서야** 해서다. 기간이 미래 보기 시점까지 겸하는데,
                    // 그 창에는 바꿀 자리가 없어 목록의 안내 글이 없는 단추를
                    // 가리키고 있었다.
                    PeriodField {
                        Layout.fillWidth: false
                        Layout.alignment: Qt.AlignBottom
                    }
                    SliderInput {
                        label: qsTr("목표 자본금")
                        value: backend.target
                        from: 0; to: 1000000000; stepSize: 1000000
                        money: true
                        suffix: backend.currencyUnit
                        fieldWidth: 150
                        Layout.preferredWidth: 2
                        onEdited: (v) => backend.target = v
                    }
                }
            }
        }

        // ───────────── 본문 (계획)
        // ───────────── 현금 부족 경고
        Card {
            id: warnCard
            readonly property var sf: backend.shortfall
            visible: sf.has && win.mode === "plan"
            Layout.fillWidth: true
            Layout.preferredHeight: visible ? warnCol.implicitHeight + Theme.pad * 2 + 30 : 0
            title: qsTr("⚠  현금 부족 경고")
            border.color: Theme.red

            ColumnLayout {
                id: warnCol
                anchors.fill: parent
                spacing: 6

                Text {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    text: qsTr("%1 (%2개월 뒤) 부터 쓸 수 있는 돈이 마이너스입니다").arg(warnCard.sf.dateText).arg(warnCard.sf.month)
                    color: Theme.red; font.pixelSize: 14; font.bold: true
                }
                StatRow {
                    label: qsTr("그 시점 쓸 수 있는 돈")
                    value: warnCard.sf.net
                    valueColor: Theme.red
                }
                StatRow {
                    label: qsTr("최저 %1 (%2개월 뒤)").arg(warnCard.sf.minDateText).arg(warnCard.sf.minMonth)
                    value: warnCard.sf.minNet
                    valueColor: Theme.red
                    emphasis: true
                }
                Text {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    text: qsTr("%1개월 중 %2개월이 부족합니다.  ").arg(warnCard.sf.horizon).arg(warnCard.sf.months)
                          + (backend.tiedCapital > 0
                             ? qsTr("보증금에 묶인 돈은 여기서 빼고 셉니다. 입주 시점을 미루거나 보증금을 줄여 보세요.")
                             : qsTr("대출 상환 시점을 미루거나 월 지출을 줄여 보세요."))
                    color: Theme.textDim; font.pixelSize: 11
                }
            }
        }

        // ───────────── 맨 위: 큰 카드(그래프 + 슬라이드) | 타일 셋
        // 스티치 시안 '대시보드형' 의 7 : 5. 높이는 못 박는다 — 안 그러면
        // ColumnLayout 이 남는 자리를 여기에도 나눠 주어 **목록이 두 줄만 보였다.**
        // 그 높이는 아래 가름대(`heroSplitter`)를 끌어 바꾼다.
        RowLayout {
            id: heroRow
            objectName: "heroRow"
            Layout.fillWidth: true
            Layout.fillHeight: false
            // 글씨가 가려지기 전에 멈춘다: 큰 카드가 다 보이는 높이와 타일 셋을
            // 쌓은 높이 중 큰 것이 바닥이다
            readonly property real minH: Math.max(win.heroMin, heroDash.minHeight, sideTiles.implicitHeight)
            Layout.minimumHeight: minH
            Layout.preferredHeight: Math.max(win.heroHeight, minH)
            visible: win.mode === "plan"
            spacing: Theme.pad

            // 예전 오른쪽 세로 칸(목표·비중·그래프·시나리오 비교)은 이 카드의
            // 4번째 장부터로 들어왔다. 그 칸은 큰 카드 줄이 생긴 뒤로 높이가 모자라
            // 작은 스크롤 상자가 되어 카드마다 위아래가 잘렸다.
            HeroDash {
                id: heroDash
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 7
                extraNames: [qsTr("목표"), qsTr("비중"), qsTr("기간별 추이")]
                            .concat(backend.scenarioCount > 1 ? [qsTr("시나리오 비교")] : [])

                Card {
                    objectName: "goalSlide"
                    visible: heroDash.slide === 3
                    Layout.fillWidth: true
                    Layout.preferredHeight: goalCol.implicitHeight + Theme.pad * 2 + 30
                    // 큰 카드 안의 한 장이라 테두리·바탕을 또 두르지 않는다
                    color: "transparent"
                    border.width: 0
                    Layout.fillHeight: true
                    title: qsTr("목표")
                    ColumnLayout {
                        id: goalCol
                        anchors.fill: parent
                        spacing: 8

                        RowLayout {
                            Layout.fillWidth: true
                            StatRow { label: qsTr("목표 자본금"); value: backend.target; Layout.fillWidth: true }
                            Button {
                                objectName: "goalsButton"
                                text: backend.goalCount > 0 ? qsTr("중간 목표 %1").arg(backend.goalCount) : qsTr("중간 목표")
                                flat: true; leftPadding: 8; rightPadding: 8
                                Material.foreground: backend.goalCount > 0 ? Theme.accent : Theme.textDim
                                onClicked: goalsDialog.open()
                                ToolTip.visible: hovered; ToolTip.delay: 500
                                ToolTip.text: qsTr("'1차 전세금' 처럼 거쳐 갈 지점을 적어 둡니다")
                            }
                        }

                        // 진행 바
                        Rectangle {
                            Layout.fillWidth: true
                            height: 26; radius: 13
                            color: Theme.row
                            border.color: Theme.cardBorder
                            Rectangle {
                                id: bar
                                property real frac: Math.min(1, backend.progress)
                                Behavior on frac { NumberAnimation { duration: 800; easing.type: Easing.OutCubic } }
                                width: Math.max(height, parent.width * frac)
                                height: parent.height; radius: height / 2
                                color: backend.gap >= 0 ? Theme.green : (backend.progress >= 0.7 ? Theme.yellow : Theme.red)
                                Behavior on color { ColorAnimation { duration: Theme.normal } }
                                // 흐르는 하이라이트
                                Rectangle {
                                    id: shine
                                    width: 60; height: parent.height; radius: parent.radius
                                    opacity: 0.25
                                    gradient: Gradient {
                                        orientation: Gradient.Horizontal
                                        GradientStop { position: 0; color: "transparent" }
                                        GradientStop { position: 0.5; color: "white" }
                                        GradientStop { position: 1; color: "transparent" }
                                    }
                                    SequentialAnimation on x {
                                        loops: Animation.Infinite
                                        NumberAnimation { from: -60; to: bar.width; duration: 1800; easing.type: Easing.InOutSine }
                                        PauseAnimation { duration: 1200 }
                                    }
                                }
                            }
                            // 아직 묶여 있지만 돌려받을 보증금 — 다른 색으로 이어 붙인다
                            // 아직 안 들어왔지만 들어올 돈 — 종류마다 색을 달리해 이어 붙인다
                            Repeater {
                                model: backend.pendingInflow.groups
                                delegate: Rectangle {
                                    required property var modelData
                                    required property int index
                                    readonly property var pi: backend.pendingInflow
                                    readonly property real fromFrac:
                                        Math.min(1, index === 0 ? pi.progress : pi.groups[index - 1].progressTo)
                                    readonly property real toFrac: Math.min(1, modelData.progressTo)
                                    visible: backend.target > 0 && toFrac > fromFrac
                                    x: Math.max(bar.width, parent.width * fromFrac)
                                    width: Math.max(0, parent.width * toFrac - x)
                                    height: parent.height
                                    radius: height / 2
                                    color: Theme.pendingColor(modelData.kind)
                                    opacity: 0.5
                                    Behavior on width { NumberAnimation { duration: 800; easing.type: Easing.OutCubic } }
                                }
                            }
                            Text {
                                anchors.centerIn: parent
                                text: backend.target <= 0 ? qsTr("목표 자본금을 입력하세요")
                                    : backend.pendingInflow.has
                                      ? (backend.progress * 100).toFixed(1) + "%  →  "
                                        + (backend.pendingInflow.progressWith * 100).toFixed(1) + "%"
                                      : (backend.progress * 100).toFixed(1) + "%"
                                color: Theme.text; font.pixelSize: 13; font.bold: true
                                style: Text.Outline; styleColor: "#80000000"
                            }
                        }

                        // ── 앞으로 들어올 돈 ──
                        ColumnLayout {
                            readonly property var pi: backend.pendingInflow
                            Layout.fillWidth: true
                            visible: pi.has && backend.target > 0
                            spacing: 3

                            Repeater {
                                model: backend.pendingInflow.groups
                                delegate: ColumnLayout {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 0

                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 6
                                        Rectangle {
                                            width: 10; height: 10; radius: 2
                                            color: Theme.pendingColor(modelData.kind); opacity: 0.6
                                        }
                                        Text {
                                            text: backend.tr(modelData.label, backend.uiRev)
                                            color: Theme.textDim; font.pixelSize: 12
                                        }
                                        Item { Layout.fillWidth: true }
                                        Text {
                                            text: "+" + backend.won(modelData.total, backend.uiRev)
                                            color: Theme.pendingColor(modelData.kind)
                                            font.pixelSize: 13; font.bold: true
                                        }
                                    }
                                    Text {
                                        text: qsTr("%1  ·  %2 (%3개월 뒤)").arg(modelData.name).arg(modelData.dateText).arg(modelData.month)
                                        color: Theme.textDim; font.pixelSize: 11
                                        elide: Text.ElideRight
                                        Layout.fillWidth: true; Layout.preferredWidth: 1
                                        Layout.bottomMargin: 2
                                    }
                                }
                            }

                            Text {
                                text: parent.pi.shortfall <= 0
                                      ? qsTr("다 들어오면 목표를 넘어섭니다")
                                      : qsTr("다 들어와도 %1 모자랍니다").arg(backend.won(parent.pi.shortfall, backend.uiRev))
                                color: parent.pi.shortfall <= 0 ? Theme.green : Theme.text
                                font.pixelSize: 12
                                wrapMode: Text.Wrap
                                Layout.fillWidth: true; Layout.preferredWidth: 1
                                Layout.topMargin: 2
                            }
                        }

                        StatRow {
                            visible: backend.target > 0
                            label: backend.gap >= 0 ? qsTr("목표 초과") : qsTr("목표 부족")
                            value: Math.abs(backend.gap)
                            prefix: backend.gap >= 0 ? "+" : "-"
                            valueColor: backend.gap >= 0 ? Theme.green : Theme.red
                        }
                        // ── 목표 사다리 (중간 목표가 있을 때만) ──
                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.topMargin: 4
                            visible: backend.goalCount > 0
                            spacing: 5

                            Repeater {
                                model: backend.goalRows
                                delegate: ColumnLayout {
                                    id: ladderRow
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 1

                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 6
                                        Rectangle {
                                            width: 7; height: 7; radius: 4
                                            color: ladderRow.modelData.reached ? Theme.green
                                                 : (ladderRow.modelData.inPeriod ? Theme.accent : Theme.textDim)
                                        }
                                        Text {
                                            text: ladderRow.modelData.name
                                            color: ladderRow.modelData.final ? Theme.text : Theme.textDim
                                            font.pixelSize: 12
                                            font.bold: ladderRow.modelData.final
                                            Layout.preferredWidth: 96; elide: Text.ElideRight
                                        }
                                        Text {
                                            text: backend.won(ladderRow.modelData.amount, backend.uiRev)
                                            color: Theme.textDim; font.pixelSize: 11
                                            Layout.fillWidth: true; horizontalAlignment: Text.AlignRight
                                        }
                                        Text {
                                            text: ladderRow.modelData.month < 0 ? qsTr("못 닿음")
                                                : ladderRow.modelData.reached ? qsTr("이미 달성")
                                                : qsTr("%1 (%2개월)").arg(ladderRow.modelData.dateText).arg(ladderRow.modelData.month)
                                            color: ladderRow.modelData.month < 0 ? Theme.red
                                                 : (ladderRow.modelData.inPeriod ? Theme.green : Theme.yellow)
                                            font.pixelSize: 11
                                            Layout.preferredWidth: 150
                                            horizontalAlignment: Text.AlignRight
                                            elide: Text.ElideRight
                                        }
                                    }
                                    Rectangle {
                                        Layout.fillWidth: true
                                        height: 4; radius: 2; color: Theme.row
                                        Rectangle {
                                            width: parent.width * Math.max(0, Math.min(1, ladderRow.modelData.progress))
                                            height: parent.height; radius: 2
                                            color: ladderRow.modelData.reached ? Theme.green : Theme.accent
                                            Behavior on width { NumberAnimation { duration: Theme.normal } }
                                        }
                                    }
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                text: qsTr("노랑은 기간(%1개월) 뒤에 닿는 목표입니다.").arg(backend.months)
                                color: Theme.textDim; font.pixelSize: 10
                                visible: backend.goalRows.some(function (g) { return !g.inPeriod && g.month >= 0 })
                            }
                        }

                        // ── 달성 예측 ──
                        Rectangle {
                            visible: backend.target > 0
                            Layout.fillWidth: true
                            Layout.topMargin: 4
                            implicitHeight: predCol.implicitHeight + 20
                            radius: 8
                            color: backend.goalMonth < 0 ? Theme.redSoft
                                 : (backend.goalMonth <= backend.months ? Theme.greenSoft : Theme.row)
                            border.color: backend.goalMonth < 0 ? Theme.red : (backend.goalMonth <= backend.months ? Theme.green : Theme.yellow)
                            Behavior on color { ColorAnimation { duration: Theme.normal } }
                            Behavior on border.color { ColorAnimation { duration: Theme.normal } }

                            ColumnLayout {
                                id: predCol
                                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                                spacing: 3
                                Text {
                                    text: qsTr("달성 예측")
                                    color: Theme.textDim; font.pixelSize: 11
                                }
                                Text {
                                    Layout.fillWidth: true
                                    wrapMode: Text.Wrap
                                    font.pixelSize: 16; font.bold: true
                                    color: parent.parent.border.color
                                    text: backend.goalMonth < 0 ? qsTr("현재 입력으로는 50년 안에 도달하지 못합니다")
                                        : backend.goalMonth === 0 ? qsTr("이미 목표를 달성했습니다")
                                        : qsTr("%1 달성 예상").arg(backend.goalDateText)
                                }
                                Text {
                                    Layout.fillWidth: true
                                    wrapMode: Text.Wrap
                                    font.pixelSize: 12
                                    color: Theme.textDim
                                    text: backend.goalMonth < 0
                                          ? qsTr("최대 %1까지 모입니다. 월 순수입을 %2 이상 늘리면 기간 안에 도달합니다.")
                                                .arg(backend.won(backend.peakNet, backend.uiRev))
                                                .arg(backend.won(Math.max(0, -backend.gap) / Math.max(1, backend.months), backend.uiRev))
                                        : backend.goalMonth === 0 ? qsTr("기준일 %1 시점에 이미 목표 이상입니다.").arg(backend.basisDate)
                                        : qsTr("기준일 %1 로부터 %2개월 뒤").arg(backend.basisDate).arg(backend.goalMonth)
                                          + (backend.goalMonth <= backend.months ? qsTr("  ·  설정 기간(%1개월) 안에 달성").arg(backend.months)
                                                                               : qsTr("  ·  설정 기간보다 %1개월 더 필요").arg(backend.goalMonth - backend.months))
                                }
                            }
                        }
                    }
                }

                Card {
                    id: pieCard
                    property string group: "목표 구성"

                    // 미래 보기를 켜 두면 그 시점의 비중을 그린다. 끄면 오늘.
                    //
                    // 시점은 위쪽 '기간' 하나로 모았다 — 큰 숫자(`n개월 후 순 자본`)·
                    // 요약·그래프가 보는 달과 같은 달을 본다. 머리에 몇 월 기준인지
                    // 적어 두어 '오늘 것' 으로 잘못 읽지 않게 한다.
                    readonly property int atMonth: win.futureOpen ? backend.months : 0
                    // '목표 구성' 은 기간 전체(앞으로 들어올 돈까지)를 그리는 그림이라
                    // 한 달을 집어 봐야 뜻이 없다 — 시점을 따르지 않는다.
                    readonly property bool followsMonth: pieCard.group !== "목표 구성"
                    objectName: "pieSlide"
                    visible: heroDash.slide === 4
                    Layout.fillWidth: true
                    Layout.preferredHeight: 310
                    // 큰 카드 안의 한 장이라 테두리·바탕을 또 두르지 않는다
                    color: "transparent"
                    border.width: 0
                    Layout.fillHeight: true
                    title: qsTr("비중")

                    // 고르는 칩·가운데 글씨에 보일 이름. `group` 값 자체는 백엔드로
                    // 넘기는 열쇠라 그대로 두고, 보일 때만 옮긴다.
                    function groupLabel(g) {
                        if (g === "목표 구성") return qsTr("목표 구성")
                        if (g === "보유 자금") return qsTr("보유 자금")
                        if (g === "월 지출") return qsTr("월 지출")
                        return backend.tr(g, backend.uiRev)
                    }

                    // 목표를 무엇으로 채우는지 — 목표 바와 같은 색을 쓴다
                    function goalSlices() {
                        var pi = backend.pendingInflow
                        var out = []
                        var net = Math.max(0, backend.net)
                        if (net > 0)
                            out.push({ label: qsTr("순 자본"), value: net, color: Theme.green })
                        // 범례 칸이 좁아 짧은 이름을 쓴다
                        var shortName = { deposit: qsTr("보증금 반환"), saving: qsTr("적금 만기"), loan: qsTr("받을 대출") }
                        for (var i = 0; i < pi.groups.length; i++)
                            out.push({ label: shortName[pi.groups[i].kind] || backend.tr(pi.groups[i].label, backend.uiRev),
                                       value: pi.groups[i].total,
                                       color: Theme.pendingColor(pi.groups[i].kind) })
                        if (pi.shortfall > 0)
                            out.push({ label: qsTr("아직 모자람"), value: pi.shortfall, color: Theme.cardBorder })
                        var total = 0
                        for (var j = 0; j < out.length; j++) total += out[j].value
                        for (var k = 0; k < out.length; k++)
                            out[k].share = total > 0 ? out[k].value / total : 0
                        return out
                    }
                    function goalTotal() {
                        var t = 0
                        var sl = goalSlices()
                        for (var i = 0; i < sl.length; i++) t += sl[i].value
                        return t
                    }

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            Text { text: qsTr("구성"); color: Theme.textDim; font.pixelSize: 12 }
                            Text {
                                visible: pieCard.atMonth > 0
                                // backend.net 을 끼워 둔다 — 기준일이 바뀌면 이 글씨도 따라가야 한다
                                text: pieCard.followsMonth
                                      ? qsTr("%1 기준").arg((backend.net, backend.monthText(pieCard.atMonth)))
                                      : qsTr("기간 전체")
                                color: pieCard.followsMonth ? Theme.accent : Theme.textDim
                                font.pixelSize: 11
                                elide: Text.ElideRight
                                Layout.maximumWidth: 120
                            }
                            Item { Layout.fillWidth: true }
                            Repeater {
                                model: ["목표 구성", "보유 자금", "월 지출", "월 수입"]
                                delegate: Rectangle {
                                    required property string modelData
                                    readonly property bool on: pieCard.group === modelData
                                    width: pieChipText.implicitWidth + 18; height: 24; radius: 12
                                    color: on ? Theme.accent : "transparent"
                                    border.color: on ? Theme.accent : Theme.cardBorder
                                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                                    Text { id: pieChipText; anchors.centerIn: parent; text: pieCard.groupLabel(modelData); color: on ? "white" : Theme.textDim; font.pixelSize: 11 }
                                    TapHandler { onTapped: pieCard.group = modelData }
                                }
                            }
                        }

                        PieChart {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            // backend.net 참조로 요약이 바뀔 때마다 다시 계산
                            slices: pieCard.group === "목표 구성"
                                    ? (backend.net, backend.target, pieCard.goalSlices())
                                    : (backend.net, backend.compositionOf(pieCard.group, pieCard.atMonth))
                            total: pieCard.group === "목표 구성"
                                   ? (backend.net, backend.target, pieCard.goalTotal())
                                   : (backend.net, backend.compositionTotal(pieCard.group, pieCard.atMonth))
                            // 모자랄 때는 조각 합이 목표와 같고, 넘칠 때는 목표보다 크다
                            centerTitle: pieCard.followsMonth
                                       ? (pieCard.atMonth > 0
                                          ? qsTr("%1 (%2개월 뒤)").arg(pieCard.groupLabel(pieCard.group)).arg(pieCard.atMonth)
                                          : pieCard.groupLabel(pieCard.group))
                                       : (backend.pendingInflow.shortfall > 0 ? qsTr("목표") : qsTr("다 모으면"))
                        }

                        // 그 시점에 셀 것이 하나도 없으면 도넛이 빈다 — 왜 비었는지 적는다
                        Text {
                            visible: pieCard.followsMonth && pieCard.atMonth > 0
                                     && backend.compositionTotal(pieCard.group, pieCard.atMonth) <= 0
                            text: qsTr("%1 에는 %2 으로 잡히는 항목이 없습니다.")
                                  .arg((backend.net, backend.monthText(pieCard.atMonth)))
                                  .arg(pieCard.groupLabel(pieCard.group))
                            color: Theme.textDim; font.pixelSize: 11
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                        }

                        // 목표가 없으면 도넛이 비므로 그때만 안내한다
                        Text {
                            visible: pieCard.group === "목표 구성" && backend.target <= 0
                            text: qsTr("목표 자본금을 넣으면 무엇으로 채우는지 보여 줍니다.")
                            color: Theme.textDim; font.pixelSize: 11
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                        }
                    }
                }

                Card {
                    id: chartCard
                    objectName: "chartCard"
                    property int horizon: Math.max(12, backend.months)   // 그래프 보기 기간
                    visible: heroDash.slide === win.chartSlide
                    Layout.fillWidth: true
                    Layout.preferredHeight: 400
                    // 큰 카드 안의 한 장이라 테두리·바탕을 또 두르지 않는다
                    color: "transparent"
                    border.width: 0
                    Layout.fillHeight: true
                    title: backend.scenarioCount > 1 ? qsTr("월별 순 자본 추이  ·  시나리오 비교") : qsTr("월별 순 자본 추이")

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8

                        // 보기 기간 선택 칩
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            Text { text: qsTr("보기 기간"); color: Theme.textDim; font.pixelSize: 12 }
                            Item { Layout.fillWidth: true }
                            Repeater {
                                model: [6, 12, 24, 36]
                                delegate: Rectangle {
                                    required property int modelData
                                    readonly property bool on: chartCard.horizon === modelData
                                    width: chipText.implicitWidth + 18; height: 24; radius: 12
                                    color: on ? Theme.accent : "transparent"
                                    border.color: on ? Theme.accent : Theme.cardBorder
                                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                                    Text { id: chipText; anchors.centerIn: parent; text: qsTr("%1개월").arg(modelData); color: on ? "white" : Theme.textDim; font.pixelSize: 11 }
                                    TapHandler { onTapped: chartCard.horizon = modelData }
                                }
                            }
                        }

                        TrendChart {
                            objectName: "trendChart"
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.minimumHeight: 180
                            // backend.net 을 참조해 요약이 바뀔 때마다 다시 계산되게 한다
                            values: (backend.net, backend.trendFor(chartCard.horizon))
                            lineColor: Theme.scenarioColor(backend.activeScenario)
                            series: {
                                var dep = backend.net + backend.scenarioCount          // 요약·시나리오 변경 시 다시 계산
                                var s = backend.compareTrends(chartCard.horizon)
                                for (var i = 0; i < s.length; i++) s[i].color = Theme.scenarioColor(s[i].index)
                                return s
                            }
                            target: backend.target
                            goalMonth: backend.goalMonth
                            shortfallMonth: backend.shortfall.has ? backend.shortfall.month : -1
                            goals: (backend.net, backend.goalAmounts)
                            markers: [6, 12, 24, 36].filter(function(m) { return m <= chartCard.horizon })
                        }

                        // 시점별 지표 표: 6 / 12 / 24 / 36 개월
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: backend.milestones
                                delegate: Rectangle {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    height: 58; radius: 8
                                    color: modelData.month === chartCard.horizon ? Theme.accentSoft : Theme.row
                                    border.color: modelData.month === chartCard.horizon ? Theme.accent : Theme.cardBorder
                                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                                    TapHandler { onTapped: chartCard.horizon = modelData.month }
                                    Column {
                                        anchors.centerIn: parent
                                        spacing: 2
                                        Text { anchors.horizontalCenter: parent.horizontalCenter; text: qsTr("%1개월").arg(modelData.month); color: Theme.textDim; font.pixelSize: 11 }
                                        AnimatedMoney {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            value: modelData.net
                                            font.pixelSize: 13
                                            color: modelData.net >= 0 ? Theme.text : Theme.red
                                        }
                                        Text {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            visible: backend.target > 0
                                            text: (modelData.reached ? qsTr("달성 +%1") : qsTr("부족 -%1")).arg(backend.won(Math.abs(modelData.gap), backend.uiRev))
                                            color: modelData.reached ? Theme.green : Theme.red
                                            font.pixelSize: 10
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // ───────────── 시나리오 비교표 (2개 이상일 때)
                Card {
                    id: compareCard
                    visible: backend.scenarioCount > 1 && heroDash.slide === 6
                    // 큰 카드 안의 한 장이라 테두리·바탕을 또 두르지 않는다
                    color: "transparent"
                    border.width: 0
                    Layout.fillHeight: true
                    Layout.fillWidth: true
                    Layout.preferredHeight: visible ? compareCol.implicitHeight + 20 + 10 + Theme.pad * 2 : 0
                    title: qsTr("시나리오 비교  (%1개월 후 기준)").arg(backend.months)

                    ColumnLayout {
                        id: compareCol
                        anchors.fill: parent
                        spacing: 4

                        Repeater {
                            model: (backend.net, backend.scenarioCount, backend.compareRows())
                            delegate: Rectangle {
                                required property var modelData
                                Layout.fillWidth: true
                                height: 56; radius: 8
                                color: modelData.active ? Theme.accentSoft : (cmpHover.hovered ? Theme.rowHover : "transparent")
                                border.color: modelData.active ? Theme.scenarioColor(modelData.index) : "transparent"
                                Behavior on color { ColorAnimation { duration: Theme.fast } }
                                HoverHandler { id: cmpHover }
                                TapHandler { onTapped: backend.activeScenario = modelData.index }
                                ColumnLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10; anchors.rightMargin: 10
                                    anchors.topMargin: 6; anchors.bottomMargin: 6
                                    spacing: 3
                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 8
                                        Rectangle { width: 10; height: 10; radius: 5; color: Theme.scenarioColor(modelData.index) }
                                        Text { text: modelData.name; color: Theme.text; font.pixelSize: 13; font.bold: modelData.active; elide: Text.ElideRight; Layout.fillWidth: true }
                                        AnimatedMoney { value: modelData.net; font.pixelSize: 14; font.bold: true; color: modelData.net >= 0 ? Theme.text : Theme.red }
                                    }
                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 10
                                        Text {
                                            text: modelData.active ? qsTr("현재 보는 시나리오")
                                                                   : qsTr("현재 대비 %1%2").arg(modelData.diff >= 0 ? "+" : "-").arg(backend.won(Math.abs(modelData.diff), backend.uiRev))
                                            color: modelData.active ? Theme.textDim : (modelData.diff >= 0 ? Theme.green : Theme.red)
                                            font.pixelSize: 11
                                        }
                                        Text {
                                            text: qsTr("월 %1%2").arg(modelData.monthlyNet >= 0 ? "+" : "-").arg(backend.won(Math.abs(modelData.monthlyNet), backend.uiRev))
                                            color: Theme.textDim; font.pixelSize: 11
                                        }
                                        Item { Layout.fillWidth: true }
                                        Text { text: qsTr("달성 %1").arg(modelData.goalText); color: Theme.textDim; font.pixelSize: 11; elide: Text.ElideLeft }
                                    }
                                }
                            }
                        }
                        Text {
                            text: qsTr("행을 누르면 그 시나리오로 전환됩니다. '현재 대비' 는 지금 보고 있는 시나리오와의 순 자본 차이입니다.")
                            color: Theme.textDim; font.pixelSize: 11
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                            wrapMode: Text.Wrap
                        }
                    }
                }
            }
            SideTiles {
                id: sideTiles
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 5
                Layout.minimumWidth: 300
                Layout.maximumWidth: 460
            }
        }

        // ───────────── 가름대: 위아래로 끌면 큰 카드와 목록의 높이가 바뀐다
        // 두 번 누르면 처음 높이로. 놓을 때 창 상태 파일에 적어 다음에도 쓴다.
        Item {
            id: heroSplitter
            objectName: "heroSplitter"
            Layout.fillWidth: true
            Layout.preferredHeight: 12
            // 위아래 간격(12)을 잡아먹어 가름대가 있어도 틈이 넓어지지 않게
            Layout.topMargin: -8
            Layout.bottomMargin: -8
            visible: win.mode === "plan"
            z: 5

            Rectangle {
                anchors.centerIn: parent
                width: splitHover.hovered || splitDrag.active ? 72 : 40
                height: 4
                radius: 2
                color: splitDrag.active ? Theme.accent
                       : (splitHover.hovered ? Theme.textDim : Theme.cardBorder)
                Behavior on width { NumberAnimation { duration: Theme.fast } }
                Behavior on color { ColorAnimation { duration: Theme.fast } }
            }
            HoverHandler { id: splitHover; cursorShape: Qt.SizeVerCursor }
            DragHandler {
                id: splitDrag
                target: null
                xAxis.enabled: false
                cursorShape: Qt.SizeVerCursor
                property real startH: 0
                property real maxH: 0
                onActiveChanged: {
                    if (active) {
                        startH = heroRow.height
                        // 목록이 200 아래로 찌그러지지 않을 만큼만 내린다
                        maxH = heroRow.height + planListRow.height - 200
                    } else {
                        backend.saveHeroHeight(Math.round(win.heroHeight))
                    }
                }
                onTranslationChanged: win.heroHeight =
                    Math.max(heroRow.minH, Math.min(maxH, startH + translation.y))
            }
            TapHandler {
                onDoubleTapped: {
                    win.heroHeight = win.heroDefault
                    backend.saveHeroHeight(win.heroDefault)
                }
            }
            ToolTip.visible: splitHover.hovered && !splitDrag.active
            ToolTip.delay: 600
            ToolTip.text: qsTr("끌어서 위아래 크기 조절 · 두 번 누르면 처음대로")
        }

        RowLayout {
            id: planListRow
            Layout.fillWidth: true
            Layout.fillHeight: true
            // 남는 세로 자리는 전부 목록 줄이 갖는다
            Layout.minimumHeight: 200
            visible: win.mode === "plan"
            spacing: 12

            // 왼쪽: 항목 리스트.
            //
            // 따로 띄워 두면 **지우지 않고 흐리게 둔다.** 전에는 안내 카드로
            // 통째로 바꿔치웠는데, 그러면 목록이 사라진 자리가 텅 비어 창이
            // 다른 앱처럼 보였다. 흐리게 두면 무엇이 어디 있었는지 그대로
            // 보이고, 손은 못 댄다 (`enabled: false` + 덮개).
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                // 흐리게 하는 일은 **감싼 Item** 이 한다. ItemListPane 자신에게
                // `opacity` 를 걸면 아무 일도 안 일어난다 — Card.qml 이 뜰 때
                // `Component.onCompleted: { opacity = 1 }` 로 제 손으로 값을
                // 적는데, 그 **대입이 바깥에서 건 묶음을 끊어 버린다.**
                // (테스트가 opacity 1.0 으로 잡아낸 것이 이것이다.)
                Item {
                    objectName: "itemsDimWrap"
                    anchors.fill: parent
                    opacity: win.itemsPopped ? 0.28 : 1
                    Behavior on opacity { NumberAnimation { duration: Theme.fast } }

                    ItemListPane {
                        id: itemListPane
                        objectName: "itemListPane"
                        anchors.fill: parent
                        enabled: !win.itemsPopped
                        futureOpen: win.futureOpen
                        onFutureToggled: (on) => win.futureOpen = on
                        detachable: true
                        onDetachRequested: (gx, gy) => win.popItemsOut(gx, gy)
                    }
                }

                // 덮개 — 흐린 목록에 손이 닿지 않게 한다. `enabled: false` 만으로도
                // 눌리지는 않지만, 휠이 밑으로 새어 목록이 스크롤되는 것까지 막는다.
                MouseArea {
                    objectName: "itemsPoppedBlocker"
                    anchors.fill: parent
                    visible: win.itemsPopped
                    hoverEnabled: true
                    acceptedButtons: Qt.AllButtons
                    onWheel: (wheel) => wheel.accepted = true
                }

                // 안내와 단추는 덮개보다 **뒤에 적어** 위에 오게 한다
                ColumnLayout {
                    anchors.centerIn: parent
                    visible: win.itemsPopped
                    spacing: 10
                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: qsTr("항목 목록은 따로 띄운 창에 있습니다.")
                        color: Theme.text; font.pixelSize: 13
                    }
                    Button {
                        Layout.alignment: Qt.AlignHCenter
                        text: qsTr("그 창으로 가기")
                        flat: true
                        onClicked: win.focusItemWindow()
                    }
                    Button {
                        Layout.alignment: Qt.AlignHCenter
                        text: qsTr("본 창으로 되돌리기")
                        highlighted: true
                        onClicked: win.popItemsIn()
                    }
                }
            }

        }

        // ───────────── 본문 (한눈에 보기)
        //
        // 예전에는 보지 않을 때 아예 지웠다 (active: mode === "overview").
        // 그러면 들어갈 때마다 카드 열몇 개와 그래프 세 개를 **한 프레임에** 다
        // 만들고 백엔드를 열두 번 부르느라 창이 멈춘다.
        //
        // 그래서 지우지 않고, 대신 OverviewView 가 **안 보이는 동안에는 값을
        // 새로 뜨지 않는다**. 숨겨만 두면 느려졌던 까닭이 그 '다시 계산' 이었으므로
        // 둘을 같이 해야 뜻이 있다.
        Loader {
            id: overviewLoader
            Layout.fillWidth: true
            Layout.fillHeight: true
            asynchronous: true                 // 한 프레임에 몰아 만들지 않는다
            active: win.overviewReady
            visible: win.mode === "overview"
            sourceComponent: OverviewView { }
        }

        // 아직 만들어지는 중일 때 (거의 첫 실행 한 번뿐이다)
        Text {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: win.mode === "overview" && overviewLoader.status !== Loader.Ready
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            text: qsTr("한눈에 보기를 준비하는 중…")
            color: Theme.textDim; font.pixelSize: 13
        }

        // 시작하고 조금 뒤에 조용히 미리 만들어 둔다. 안 보이는 동안에는 값을
        // 새로 뜨지 않으니 셈하는 값은 없고, 처음 들어갈 때도 바로 뜬다.
        Timer {
            interval: 1500
            running: !win.overviewReady
            onTriggered: win.overviewReady = true
        }

        // ───────────── 본문 (가계부)
        LedgerView {
            objectName: "ledgerView"
            id: ledgerView
            Layout.fillWidth: true
            Layout.fillHeight: true
            // 따로 띄워 두었으면 본 창 안에서는 숨는다 (같은 것이 두 군데 보이면 헷갈린다)
            visible: win.mode === "ledger" && !win.ledgerPopped
        }

        // 가계부를 따로 띄운 동안 '가계부' 자리에 뜨는 안내
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: win.mode === "ledger" && win.ledgerPopped
            Item { Layout.fillHeight: true }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: qsTr("가계부는 따로 띄운 창에 있습니다")
                color: Theme.textDim; font.pixelSize: 14
            }
            Button {
                Layout.alignment: Qt.AlignHCenter
                text: qsTr("본 창으로 다시 넣기")
                flat: true
                onClicked: win.popLedgerIn()
            }
            Item { Layout.fillHeight: true }
        }

        // ───────────── 상태 표시줄 (메시지가 바뀔 때 살짝 깜빡)
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Text {
                text: qsTr("파일: %1").arg(backend.dataPath)
                color: Theme.textDim
                font.pixelSize: 12
                elide: Text.ElideMiddle
                Layout.maximumWidth: 520
                ToolTip.visible: pathHover.hovered; ToolTip.text: backend.dataPath
                HoverHandler { id: pathHover }
            }
        Text {
            id: statusText
            Layout.fillWidth: true
            text: backend.status
            color: Theme.textDim
            font.pixelSize: 12
            elide: Text.ElideMiddle
            Connections {
                target: backend
                function onStatusChanged() { statusFlash.restart() }
            }
            SequentialAnimation {
                id: statusFlash
                NumberAnimation { target: statusText; property: "opacity"; to: 0.2; duration: 80 }
                NumberAnimation { target: statusText; property: "opacity"; to: 1; duration: 300 }
            }
        }
        }
        }
    }
}
