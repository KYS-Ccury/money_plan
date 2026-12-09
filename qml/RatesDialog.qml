import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 환율 — 이 시나리오에서 다른 통화 1 이 기준 통화로 얼마인가.
//
// 항목마다 통화를 고를 수 있다(해외에서 받는 달러 급여 등). 계산은 기준 통화
// 하나로 하므로, 다른 통화 항목은 여기 적은 환율로 바꿔서 센다. 앱이 인터넷에
// 붙지 않으므로 환율은 사람이 적는다. 시나리오마다 따로 들어서 '환율이 오르면?'
// 을 시나리오로 견줄 수 있다. 고친 값은 칸을 떠날 때 들어가고 되돌리기가 된다.
Popup {
    id: dlg
    objectName: "ratesDialog"

    function start() { open() }

    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    width: 560
    padding: Theme.pad + 4
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    background: Rectangle {
        color: Theme.card; radius: Theme.radius
        border.color: Theme.cardBorder; border.width: 1
    }
    Overlay.modal: Rectangle { color: "#99000000" }

    contentItem: ColumnLayout {
        spacing: 12

        Text { text: qsTr("환율"); color: Theme.text; font.pixelSize: 18; font.bold: true }
        Text {
            Layout.fillWidth: true
            text: qsTr("다른 통화로 넣은 항목을 기준 통화(%1)로 바꿔 계산할 때 씁니다. 인터넷에서 가져오지 않으니 직접 적으세요. 시나리오마다 따로 정할 수 있습니다.")
                  .arg(backend.currency)
            color: Theme.textDim; font.pixelSize: 12; wrapMode: Text.Wrap
        }

        Repeater {
            model: backend.rates
            delegate: RowLayout {
                id: rateRow
                required property var modelData
                Layout.fillWidth: true
                spacing: 8
                Text {
                    text: "1 " + rateRow.modelData.code + "  " + rateRow.modelData.symbol
                    color: Theme.text; font.pixelSize: 14; font.bold: true
                    Layout.preferredWidth: 90
                }
                Text { text: "="; color: Theme.textDim; font.pixelSize: 14 }
                TextField {
                    objectName: "rate_" + rateRow.modelData.code
                    Layout.preferredWidth: 140
                    horizontalAlignment: Text.AlignRight
                    text: rateRow.modelData.rate > 0 ? String(rateRow.modelData.rate) : ""
                    placeholderText: qsTr("안 정함")
                    // 소수점은 . 이나 , 하나만 (천 단위 쉼표는 받지 않는다 — 1380 처럼 적는다)
                    validator: RegularExpressionValidator { regularExpression: /^[0-9]*([.,][0-9]{0,4})?$/ }
                    onEditingFinished: backend.setRate(rateRow.modelData.code,
                                                       parseFloat(text.replace(",", ".")) || 0)
                }
                Text { text: backend.currencyUnit; color: Theme.textDim; font.pixelSize: 14 }
                Item { Layout.fillWidth: true }
                Text {
                    visible: rateRow.modelData.used > 0
                    text: rateRow.modelData.rate > 0
                          ? qsTr("항목 %1개").arg(rateRow.modelData.used)
                          : qsTr("⚠ 항목 %1개가 계산에서 빠짐").arg(rateRow.modelData.used)
                    color: rateRow.modelData.rate > 0 ? Theme.textDim : Theme.yellow
                    font.pixelSize: 12
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            Button { text: qsTr("닫기"); highlighted: true; onClicked: dlg.close() }
        }
    }
}
