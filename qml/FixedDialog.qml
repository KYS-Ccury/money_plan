import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.Material

// 고정 지출·수입 팝업: 달마다 저절로 적히는 내역을 관리한다
Popup {
    id: dlg
    objectName: "fixedDialog"

    property string editRid: ""              // 비어 있으면 '새로 만들기'
    property string formKind: "cost"         // 지금 고른 분류가 수입인지 지출인지 (표시용)
    property bool formOpen: false

    function thisMonth() {
        return backend.today.substring(0, 7)
    }

    function openNew() {
        dlg.editRid = ""
        nameField.text = ""
        setCategory("주거/관리비")
        amountField.text = ""
        dayBox.value = 1
        noteField.text = ""
        payBox.editText = ""
        startField.text = dlg.thisMonth()
        endField.text = ""
        dlg.formOpen = true
        if (!dlg.visible) open()
        nameField.forceActiveFocus()
    }

    function openEdit(row) {
        dlg.editRid = row.rid
        nameField.text = row.name
        setCategory(row.category)
        amountField.text = String(row.amount)
        dayBox.value = row.day
        noteField.text = row.note
        payBox.editText = row.pay
        startField.text = row.start
        endField.text = row.end
        dlg.formOpen = true
        if (!dlg.visible) open()
        amountField.forceActiveFocus()
    }

    function setCategory(c) {
        var i = catBox.indexOfValue(c)
        catBox.currentIndex = i >= 0 ? i : 0
        dlg.formKind = backend.ledgerKindOf(catBox.currentValue)
    }

    function save() {
        var amount = parseFloat(amountField.text.replace(/,/g, "")) || 0
        var pay = payBox.editText.trim()
        var why = dlg.editRid === ""
            ? backend.addFixed(nameField.text, String(catBox.currentValue), amount,
                               dayBox.value, noteField.text, startField.text, endField.text, pay)
            : backend.updateFixed(dlg.editRid, nameField.text, String(catBox.currentValue), amount,
                                  dayBox.value, noteField.text, startField.text, endField.text, pay)
        if (why !== "") return
        dlg.formOpen = false
        dlg.editRid = ""
    }

    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    width: 560
    padding: Theme.pad + 4
    closePolicy: Popup.CloseOnEscape

    background: Rectangle {
        color: Theme.card; radius: Theme.radius
        border.color: Theme.cardBorder; border.width: 1
    }
    Overlay.modal: Rectangle { color: "#99000000" }

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.fast }
        NumberAnimation { property: "scale"; from: 0.92; to: 1; duration: Theme.normal; easing.type: Easing.OutBack }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast }
        NumberAnimation { property: "scale"; from: 1; to: 0.95; duration: Theme.fast }
    }

    // 규칙을 지울 때. 이미 적어 둔 내역을 함께 지울지 고를 수 있다.
    Popup {
        id: removeFixedDialog
        objectName: "removeFixedDialog"
        property string rid: ""
        property string label: ""
        property int made: 0
        modal: true
        focus: true
        anchors.centerIn: Overlay.overlay
        padding: Theme.pad + 4
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        background: Rectangle {
            color: Theme.card; radius: Theme.radius
            border.color: Theme.cardBorder; border.width: 1
        }
        Overlay.modal: Rectangle { color: "#99000000" }

        function ask(row) {
            removeFixedDialog.rid = row.rid
            removeFixedDialog.label = row.label
            removeFixedDialog.made = row.made
            purgeBox.checked = false
            open()
        }

        ColumnLayout {
            spacing: 14
            Text { text: qsTr("고정 항목 삭제"); color: Theme.text; font.pixelSize: 17; font.bold: true }
            Text {
                text: qsTr("'%1' 을 더 이상 자동으로 적지 않습니다.").arg(removeFixedDialog.label)
                color: Theme.textDim; font.pixelSize: 14
                wrapMode: Text.Wrap; Layout.maximumWidth: 360
            }
            CheckBox {
                id: purgeBox
                objectName: "purgeFixedEntries"
                visible: removeFixedDialog.made > 0
                text: qsTr("이미 적어 둔 내역 %1건도 함께 지우기").arg(removeFixedDialog.made)
            }
            Text {
                visible: removeFixedDialog.made > 0 && !purgeBox.checked
                text: qsTr("그냥 지우면 지금까지 적힌 내역은 실제로 쓴 돈이므로 그대로 남습니다.")
                color: Theme.textDim; font.pixelSize: 11
                wrapMode: Text.Wrap; Layout.maximumWidth: 360
            }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                spacing: 8
                Button { text: qsTr("취소"); flat: true; onClicked: removeFixedDialog.close() }
                Button {
                    text: qsTr("삭제"); highlighted: true
                    Material.accent: Theme.red
                    onClicked: {
                        backend.removeFixed(removeFixedDialog.rid, purgeBox.checked)
                        removeFixedDialog.close()
                    }
                }
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: 12

        Text { text: qsTr("고정 지출·수입"); color: Theme.text; font.pixelSize: 18; font.bold: true }
        Text {
            text: qsTr("월세·통신비·급여처럼 달마다 똑같이 오가는 돈입니다. 한 번 적어 두면 달이 바뀔 때마다 가계부에 저절로 적힙니다 (앱을 열 때 밀린 달까지 한꺼번에).")
            color: Theme.textDim; font.pixelSize: 12
            wrapMode: Text.Wrap; Layout.fillWidth: true
        }

        // 한 달 합계
        RowLayout {
            Layout.fillWidth: true
            visible: backend.fixedTotals.count > 0
            spacing: 12
            Text {
                text: qsTr("한 달 %1건").arg(backend.fixedTotals.count)
                color: Theme.textDim; font.pixelSize: 12
            }
            Item { Layout.fillWidth: true }
            Text {
                visible: backend.fixedTotals.income > 0
                text: "+" + backend.won(backend.fixedTotals.income, backend.uiRev)
                color: Theme.green; font.pixelSize: 13
            }
            Text {
                visible: backend.fixedTotals.cost > 0
                text: "-" + backend.won(backend.fixedTotals.cost, backend.uiRev)
                color: Theme.red; font.pixelSize: 13
            }
            Text {
                text: (backend.fixedTotals.net >= 0 ? "+" : "") + backend.won(backend.fixedTotals.net, backend.uiRev)
                color: backend.fixedTotals.net >= 0 ? Theme.green : Theme.red
                font.pixelSize: 14; font.bold: true
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.cardBorder }

        Text {
            visible: backend.fixedCount === 0
            Layout.fillWidth: true
            text: qsTr("아직 고정 항목이 없습니다. 아래 '＋ 고정 항목 추가' 로 만들거나, 가계부 내역의 ⟳ 를 눌러 그 내역을 고정으로 올릴 수 있습니다.")
            color: Theme.textDim; font.pixelSize: 12; wrapMode: Text.Wrap
        }

        // 규칙 목록
        Flickable {
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(fixedCol.implicitHeight, 300)
            visible: backend.fixedCount > 0
            contentHeight: fixedCol.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            ColumnLayout {
                id: fixedCol
                width: parent.width
                spacing: 4

                Repeater {
                    model: backend.fixedRows
                    delegate: Rectangle {
                        id: fixedRow
                        required property var modelData
                        Layout.fillWidth: true
                        implicitHeight: 46
                        radius: 8
                        color: fixedHover.hovered ? Theme.rowHover : Theme.row
                        opacity: modelData.active ? 1 : 0.55
                        HoverHandler { id: fixedHover }
                        TapHandler { onDoubleTapped: dlg.openEdit(fixedRow.modelData) }

                        Rectangle {
                            width: 4; radius: 2
                            anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: 8 }
                            color: fixedRow.modelData.kind === "income" ? Theme.green : Theme.red
                        }

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 18
                            anchors.rightMargin: 8
                            spacing: 8

                            Rectangle {
                                radius: 10
                                color: Theme.accentSoft
                                implicitWidth: fixedCat.implicitWidth + 14
                                implicitHeight: 22
                                Text {
                                    id: fixedCat
                                    anchors.centerIn: parent
                                    text: backend.tr(fixedRow.modelData.category, backend.uiRev)
                                    color: Theme.text; font.pixelSize: 11
                                }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                Text {
                                    text: fixedRow.modelData.active
                                          ? fixedRow.modelData.label
                                          : qsTr("%1  (쉬는 중)").arg(fixedRow.modelData.label)
                                    color: Theme.text; font.pixelSize: 13
                                    elide: Text.ElideRight; Layout.fillWidth: true
                                }
                                Text {
                                    text: qsTr("매달 %1일  ·  %2").arg(fixedRow.modelData.day)
                                                                     .arg(fixedRow.modelData.periodText)
                                          + (fixedRow.modelData.made > 0
                                             ? qsTr("  ·  적은 내역 %1건").arg(fixedRow.modelData.made) : "")
                                    color: Theme.textDim; font.pixelSize: 10
                                    elide: Text.ElideRight; Layout.fillWidth: true
                                }
                            }
                            Text {
                                text: fixedRow.modelData.amountText
                                color: fixedRow.modelData.kind === "income" ? Theme.green : Theme.red
                                font.pixelSize: 14; font.bold: true
                            }
                            ToolButton {
                                text: fixedRow.modelData.active ? "⏸" : "▶"
                                implicitWidth: 30; implicitHeight: 30
                                ToolTip.visible: hovered; ToolTip.delay: 600
                                ToolTip.text: fixedRow.modelData.active
                                              ? qsTr("잠시 쉬게 합니다 (지우지는 않습니다)")
                                              : qsTr("다시 돌립니다 (밀린 달도 적습니다)")
                                onClicked: backend.toggleFixed(fixedRow.modelData.rid)
                            }
                            ToolButton {
                                text: qsTr("수정")
                                font.pixelSize: 11
                                implicitWidth: 44; implicitHeight: 30
                                ToolTip.visible: hovered; ToolTip.delay: 600
                                ToolTip.text: qsTr("이 고정 항목을 고칩니다")
                                onClicked: dlg.openEdit(fixedRow.modelData)
                            }
                            ToolButton {
                                text: "✕"
                                implicitWidth: 30; implicitHeight: 30
                                Material.foreground: Theme.red
                                ToolTip.visible: hovered; ToolTip.delay: 600
                                ToolTip.text: qsTr("이 고정 항목을 지웁니다")
                                onClicked: removeFixedDialog.ask(fixedRow.modelData)
                            }
                        }
                    }
                }
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.cardBorder; visible: dlg.formOpen }

        // 만들기 / 고치기
        ColumnLayout {
            Layout.fillWidth: true
            visible: dlg.formOpen
            spacing: 10

            Text {
                text: dlg.editRid === "" ? qsTr("새 고정 항목") : qsTr("고정 항목 고치기")
                color: Theme.text; font.pixelSize: 14; font.bold: true
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                TextField {
                    id: nameField
                    objectName: "fixedName"
                    Layout.fillWidth: true
                    placeholderText: qsTr("이름 (월세, 통신비 …)")
                }
                ComboBox {
                    id: catBox
                    objectName: "fixedCategory"
                    Layout.preferredWidth: 150
                    model: backend.ledgerCategories
                    textRole: "value"
                    valueRole: "value"
                    // 값은 원문 그대로 두고(비교·되돌려 보내는 값), 보이는 글자만 옮긴다
                    displayText: backend.tr(currentText, backend.uiRev)
                    delegate: CategoryItem { box: catBox }
                    onActivated: dlg.formKind = backend.ledgerKindOf(String(currentValue))
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                TextField {
                    id: amountField
                    objectName: "fixedAmount"
                    Layout.fillWidth: true
                    placeholderText: qsTr("금액")
                    horizontalAlignment: Text.AlignRight
                    inputMethodHints: Qt.ImhDigitsOnly
                    onAccepted: dlg.save()
                }
                Text { text: qsTr("%1  ·  매달").arg(backend.currencyUnit); color: Theme.textDim; font.pixelSize: 12 }
                SpinBox {
                    id: dayBox
                    objectName: "fixedDay"
                    from: 1; to: 31; value: 1
                    editable: true
                    Layout.preferredWidth: 130
                }
                Text { text: qsTr("일"); color: Theme.textDim; font.pixelSize: 12 }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Text { text: qsTr("기간"); color: Theme.textDim; font.pixelSize: 12 }
                TextField {
                    id: startField
                    objectName: "fixedStart"
                    Layout.preferredWidth: 110
                    placeholderText: "2026-11"
                    maximumLength: 7
                }
                Text { text: "~"; color: Theme.textDim; font.pixelSize: 12 }
                TextField {
                    id: endField
                    objectName: "fixedEnd"
                    Layout.preferredWidth: 110
                    placeholderText: qsTr("비우면 계속")
                    maximumLength: 7
                }
                Text { text: qsTr("결제수단"); color: Theme.textDim; font.pixelSize: 12 }
                ComboBox {
                    id: payBox
                    objectName: "fixedPay"
                    Layout.preferredWidth: 120
                    editable: true
                    model: backend.ledgerPays
                    // 목록에는 옮긴 이름을 보이되, 고르면 원문이 칸에 들어간다 (저장되는 값)
                    delegate: ItemDelegate {
                        required property var modelData
                        required property int index
                        width: payBox.width
                        text: backend.tr(modelData, backend.uiRev)
                        highlighted: payBox.highlightedIndex === index
                    }
                    ToolTip.visible: hovered; ToolTip.delay: 600
                    ToolTip.text: qsTr("결제수단 (선택). 적어 주는 내역에 그대로 붙습니다")
                }
                TextField {
                    id: noteField
                    objectName: "fixedNote"
                    Layout.fillWidth: true
                    placeholderText: qsTr("메모 (없어도 됩니다)")
                }
            }

            Text {
                Layout.fillWidth: true
                text: qsTr("말일을 넘는 날짜는 그 달의 말일로 맞춥니다 (31일 → 2월 28일). 적힌 내역을 지우면 그 달은 다시 적지 않습니다.")
                color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Item { Layout.fillWidth: true }
                Button {
                    text: qsTr("취소"); flat: true
                    onClicked: { dlg.formOpen = false; dlg.editRid = "" }
                }
                Button {
                    objectName: "fixedSave"
                    text: dlg.editRid === "" ? qsTr("추가") : qsTr("저장")
                    highlighted: true
                    onClicked: dlg.save()
                }
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.cardBorder }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Button {
                objectName: "fixedAddToggle"
                text: qsTr("＋ 고정 항목 추가")
                flat: true; leftPadding: 10; rightPadding: 10
                Material.foreground: Theme.accent
                visible: !dlg.formOpen || dlg.editRid !== ""
                onClicked: dlg.openNew()
            }
            Item { Layout.fillWidth: true }
            Button { text: qsTr("닫기"); highlighted: true; onClicked: dlg.close() }
        }
    }
}
