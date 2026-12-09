import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.Controls.Material

// 가계부 가져오기: CSV · 엑셀 · 메모장 파일, 또는 그냥 붙여넣은 글
Popup {
    id: dlg
    objectName: "importDialog"

    property bool skipDupes: true
    property string defaultPay: ""
    readonly property var info: backend.importInfo

    function start() {
        backend.cancelImport()
        pasteArea.text = ""
        pwField.text = ""
        dlg.skipDupes = true
        dlg.defaultPay = ""
        open()
    }

    // 비밀번호를 받아 그 파일을 다시 읽는다. 칸은 바로 비운다 — 틀렸으면
    // 다시 치게 하는 편이, 비밀번호를 화면에 남겨 두는 것보다 낫다.
    function unlock() {
        if (pwField.text.length === 0) return
        backend.retryImportWithPassword(pwField.text)
        pwField.text = ""
    }

    function readPasted() {
        if (pasteArea.text.trim() !== "")
            backend.previewImportText(pasteArea.text)
    }

    function apply() {
        if (backend.applyImport(dlg.skipDupes, dlg.defaultPay) > 0)
            close()
    }

    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    width: 760
    padding: Theme.pad + 4
    closePolicy: Popup.CloseOnEscape
    onClosed: backend.cancelImport()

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

    FileDialog {
        id: fileDialog
        title: qsTr("가계부 내역 가져오기")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("가져올 수 있는 파일 (*.csv *.xlsx *.xlsm *.xls *.txt *.tsv)"),
                      "CSV (*.csv)", qsTr("엑셀 (*.xlsx *.xlsm *.xls)"), qsTr("텍스트 (*.txt *.tsv)"),
                      qsTr("모든 파일 (*)")]
        onAccepted: backend.previewImportFile(selectedFile.toString())
    }

    contentItem: ColumnLayout {
        spacing: 12

        Text { text: qsTr("가계부 가져오기"); color: Theme.text; font.pixelSize: 18; font.bold: true }
        Text {
            Layout.fillWidth: true
            text: qsTr("은행·카드사에서 내려받은 CSV·엑셀, 메모장에 적어 둔 글을 그대로 읽습니다. 머리글(날짜·금액·내용…)을 찾아 짝지어 읽고, 머리글이 없으면 줄마다 날짜와 금액을 찾습니다.")
            color: Theme.textDim; font.pixelSize: 12; wrapMode: Text.Wrap
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Button {
                objectName: "importPickFile"
                text: qsTr("파일 고르기…")
                highlighted: true
                onClicked: fileDialog.open()
            }
            Text {
                Layout.fillWidth: true
                text: dlg.info.source ? dlg.info.source + "  ·  " + (dlg.info.how || "")
                                      : qsTr("CSV · 엑셀(.xlsx) · 텍스트(.txt)")
                color: Theme.textDim; font.pixelSize: 12; elide: Text.ElideRight
            }
        }

        // 붙여넣기
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4
            RowLayout {
                Layout.fillWidth: true
                Text { text: qsTr("또는 그냥 붙여넣기"); color: Theme.text; font.pixelSize: 13 }
                Item { Layout.fillWidth: true }
                Button {
                    objectName: "importReadPasted"
                    text: qsTr("읽기"); flat: true; leftPadding: 10; rightPadding: 10
                    enabled: pasteArea.text.trim() !== ""
                    onClicked: dlg.readPasted()
                }
            }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 72
                radius: 8
                color: Theme.row
                border.color: Theme.cardBorder
                ScrollView {
                    anchors.fill: parent
                    anchors.margins: 6
                    TextArea {
                        id: pasteArea
                        objectName: "importPasteArea"
                        placeholderText: qsTr("11/13  점심  12,000  카드\n11/14  커피  4500")
                        placeholderTextColor: Theme.textDim
                        color: Theme.text
                        font.pixelSize: 12
                        wrapMode: TextArea.NoWrap
                        background: null
                    }
                }
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.cardBorder }

        // 읽은 결과
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            visible: dlg.info.count > 0
            Text {
                text: qsTr("%1건").arg(dlg.info.count)
                color: Theme.text; font.pixelSize: 15; font.bold: true
            }
            Text {
                text: qsTr("새로 %1건").arg(dlg.info.fresh)
                      + (dlg.info.dupes > 0 ? qsTr("  ·  이미 있는 %1건").arg(dlg.info.dupes) : "")
                color: Theme.textDim; font.pixelSize: 12
            }
            Text {
                text: dlg.info.from + " ~ " + dlg.info.to
                color: Theme.textDim; font.pixelSize: 12
            }
            Item { Layout.fillWidth: true }
            Text {
                visible: dlg.info.income > 0
                text: "+" + backend.won(dlg.info.income, backend.uiRev); color: Theme.green; font.pixelSize: 13
            }
            Text {
                visible: dlg.info.cost > 0
                text: "-" + backend.won(dlg.info.cost, backend.uiRev); color: Theme.red; font.pixelSize: 13
            }
        }

        Text {
            Layout.fillWidth: true
            visible: dlg.info.ok === false && dlg.info.problemCount > 0
            // 바인딩은 visible 과 상관없이 계산된다. 아직 아무것도 안 읽었으면
            // info 가 {} 라서 problems 가 없다 — 그래서 늘 있는지 보고 꺼낸다
            text: qsTr("읽지 못했습니다. %1")
                  .arg(dlg.info.problems && dlg.info.problems.length > 0 ? dlg.info.problems[0] : "")
            color: Theme.red; font.pixelSize: 12; wrapMode: Text.Wrap
        }

        // 암호가 걸린 엑셀일 때만 선다. 비밀번호는 **아무 데도 저장하지 않는다** —
        // 넘기고 바로 칸을 비우고, 백엔드도 들고 있지 않는다 (파일 경로만 기억한다).
        ColumnLayout {
            Layout.fillWidth: true
            visible: dlg.info.needsPassword === true
            spacing: 4
            RowLayout {
                spacing: 8
                Text {
                    text: qsTr("비밀번호"); color: Theme.text; font.pixelSize: 13
                }
                TextField {
                    id: pwField
                    objectName: "importPassword"
                    Layout.preferredWidth: 240
                    implicitHeight: 34
                    echoMode: TextInput.Password
                    placeholderText: qsTr("엑셀 파일 비밀번호")
                    font.pixelSize: 13
                    onAccepted: dlg.unlock()          // 엔터로도 열린다
                }
                Button {
                    objectName: "importUnlock"
                    text: qsTr("열기")
                    highlighted: true
                    enabled: pwField.text.length > 0
                    onClicked: dlg.unlock()
                }
                Text {
                    Layout.fillWidth: true
                    // '틀렸다' 와 '아직 안 넣었다' 가 같아 보이면 안 된다.
                    // backend 가 wrongPassword 로 구분해 준다.
                    text: dlg.info.wrongPassword === true
                          ? qsTr("비밀번호가 맞지 않습니다 — 다시 넣어 주세요")
                          : qsTr("비밀번호는 저장하지 않습니다 (이 창에서만 씁니다)")
                    color: dlg.info.wrongPassword === true ? Theme.red : Theme.textDim
                    font.pixelSize: 11
                    elide: Text.ElideRight
                }
            }
        }

        // 미리보기
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 240
            visible: dlg.info.count > 0
            radius: 8
            color: Theme.row
            border.color: Theme.cardBorder

            ListView {
                id: previewList
                objectName: "importPreview"
                anchors.fill: parent
                anchors.margins: 6
                clip: true
                spacing: 2
                model: backend.importRows
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                delegate: Rectangle {
                    required property var modelData
                    width: previewList.width - 8
                    height: 28
                    radius: 6
                    color: modelData.dupe ? "transparent" : Theme.rowHover
                    opacity: modelData.dupe && dlg.skipDupes ? 0.45 : 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 8; anchors.rightMargin: 8
                        spacing: 8
                        Text {
                            text: modelData.date; color: Theme.textDim; font.pixelSize: 11
                            Layout.preferredWidth: 80
                        }
                        Text {
                            text: modelData.category !== "" ? backend.tr(modelData.category, backend.uiRev) : "—"
                            color: modelData.category !== "" ? Theme.text : Theme.textDim
                            font.pixelSize: 11; Layout.preferredWidth: 90; elide: Text.ElideRight
                        }
                        Text {
                            text: modelData.name
                            color: Theme.text; font.pixelSize: 12
                            Layout.fillWidth: true; elide: Text.ElideRight
                        }
                        Text {
                            text: backend.tr(modelData.pay, backend.uiRev)
                            color: Theme.textDim; font.pixelSize: 11
                            Layout.preferredWidth: 80; elide: Text.ElideRight
                        }
                        Text {
                            visible: modelData.dupe
                            text: qsTr("이미 있음"); color: Theme.yellow; font.pixelSize: 10
                        }
                        Text {
                            text: modelData.amountText
                            color: modelData.kind === "income" ? Theme.green : Theme.red
                            font.pixelSize: 12; font.bold: true
                        }
                    }
                }
            }
        }

        // 못 읽은 줄
        ColumnLayout {
            Layout.fillWidth: true
            visible: dlg.info.problemCount > 0 && dlg.info.count > 0
            spacing: 2
            Text {
                text: qsTr("못 읽은 줄 %1개 (그냥 건너뜁니다)").arg(dlg.info.problemCount)
                color: Theme.yellow; font.pixelSize: 11
            }
            Repeater {
                model: dlg.info.problems ? dlg.info.problems.slice(0, 3) : []
                delegate: Text {
                    required property string modelData
                    Layout.fillWidth: true
                    text: "· " + modelData
                    color: Theme.textDim; font.pixelSize: 10; elide: Text.ElideRight
                }
            }
        }

        // 고르기
        RowLayout {
            Layout.fillWidth: true
            visible: dlg.info.count > 0
            spacing: 10
            CheckBox {
                objectName: "importSkipDupes"
                text: qsTr("이미 있는 내역은 건너뛰기")
                checked: dlg.skipDupes
                onToggled: dlg.skipDupes = checked
            }
            Item { Layout.fillWidth: true }
            Text { text: qsTr("결제수단이 비어 있으면"); color: Theme.textDim; font.pixelSize: 12 }
            ComboBox {
                id: payBox
                objectName: "importDefaultPay"
                Layout.preferredWidth: 130
                editable: true
                model: backend.ledgerPays
                // 목록은 원문 그대로 두고(고른 값은 editText 로 백엔드에 간다) 펼친 목록의 글자만 옮긴다
                delegate: ItemDelegate {
                    required property var modelData
                    required property int index
                    width: payBox.width
                    text: backend.tr(modelData, backend.uiRev)
                    highlighted: payBox.highlightedIndex === index
                }
                onAccepted: dlg.defaultPay = editText.trim()
                onActivated: dlg.defaultPay = editText.trim()
                Component.onCompleted: payBox.editText = ""
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Text {
                Layout.fillWidth: true
                visible: dlg.info.count > 0
                text: qsTr("없는 분류는 새로 만들어 넣습니다 (이름이 길거나 겹치면 '기타' 로 넣고 메모에 남깁니다).")
                color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
            }
            Button { text: qsTr("취소"); flat: true; onClicked: dlg.close() }
            Button {
                objectName: "importApply"
                text: {
                    var n = dlg.skipDupes ? dlg.info.fresh : dlg.info.count
                    return n > 0 ? qsTr("%1건 가져오기").arg(n) : qsTr("가져오기")
                }
                highlighted: true
                enabled: (dlg.skipDupes ? dlg.info.fresh : dlg.info.count) > 0
                onClicked: dlg.apply()
            }
        }
    }
}
