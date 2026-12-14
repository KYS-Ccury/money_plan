import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 별점 부탁. 스토어로 깐 앱을 몇 번 쓴 뒤에 한 번 뜬다 (언제 뜨는지는 Backend.noteLaunch).
// 어떻게 닫든 답을 backend.answerReview 로 알린다 — Esc·바깥 누름은 '나중에' 로 본다.
Popup {
    id: dlg
    objectName: "reviewDialog"
    property bool answered: false

    function answer(choice) {
        answered = true
        if (choice === "rate")
            Qt.openUrlExternally(backend.reviewUrl)
        backend.answerReview(choice)
        close()
    }

    onOpened: answered = false
    onClosed: if (!answered) backend.answerReview("later")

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

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.fast }
        NumberAnimation { property: "scale"; from: 0.92; to: 1; duration: Theme.normal; easing.type: Easing.OutBack }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast }
        NumberAnimation { property: "scale"; from: 1; to: 0.95; duration: Theme.fast }
    }

    ColumnLayout {
        spacing: 14
        Text {
            text: "★★★★★"
            color: Theme.accent; font.pixelSize: 22
        }
        Text {
            text: qsTr("자본금 계산기가 쓸 만한가요?")
            color: Theme.text; font.pixelSize: 17; font.bold: true
        }
        Text {
            text: qsTr("도움이 됐다면 Microsoft Store 에 별점을 남겨 주세요. 혼자 만드는 앱이라, 별점 하나가 다른 사람이 이 앱을 찾는 데 큰 힘이 됩니다.")
            color: Theme.textDim; font.pixelSize: 14
            wrapMode: Text.Wrap; Layout.maximumWidth: 380; Layout.preferredWidth: 380
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            spacing: 8
            Button { objectName: "reviewNever"; text: qsTr("다시 묻지 않기"); flat: true; onClicked: dlg.answer("never") }
            Button { objectName: "reviewLater"; text: qsTr("나중에"); flat: true; onClicked: dlg.answer("later") }
            Button { objectName: "reviewRate"; text: qsTr("별점 남기기"); highlighted: true; onClicked: dlg.answer("rate") }
        }
    }
}
