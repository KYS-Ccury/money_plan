import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 시안('대시보드형')의 오른쪽 타일 셋 — `<!-- Right (5 cols) -->`.
//   1. 지금 보유 자금 — 무엇으로 들고 있는지 한 줄
//   2. 월 순수입 (평균) — 수입 : 지출 비율 막대
//   3. 만기 예정 적금 — 기간 뒤에 들어올 돈 + 물가 칸
//
// 예전 오른쪽 '요약' 카드의 줄들이 여기와 `HeroDash` 의 '기간 요약' 슬라이드로
// 나뉘어 들어왔다. 물가 칸은 `objectName: "inflationField"` 를 그대로 가져왔다
// (테스트가 그 이름으로 찾는다).
ColumnLayout {
    id: tiles
    objectName: "sideTiles"
    spacing: Theme.pad

    // 6,300만 · 1.2억 처럼 짧게 (타일의 둘째 줄은 좁다)
    function man(v) {
        var a = Math.abs(v)
        var s = a >= 1e8 ? (a / 1e8).toFixed(a >= 1e9 ? 0 : 1).replace(/\.0$/, "") + "억"
                         : Math.round(a / 1e4).toLocaleString(Qt.locale("ko_KR"), "f", 0) + "만"
        return (v < 0 ? "-" : "") + s
    }

    // 타일 한 장의 껍데기
    component Tile: Rectangle {
        default property alias content: body.data
        property string label: ""
        Layout.fillWidth: true
        Layout.fillHeight: true
        implicitHeight: body.implicitHeight + Theme.pad * 2 + labelText.implicitHeight + Theme.padXs
        // 글씨보다 낮아지지 않는다 — 가름대를 올려도 타일이 줄을 먹지 않게
        Layout.minimumHeight: implicitHeight
        color: Theme.card
        radius: Theme.radius
        border.width: 1
        border.color: Theme.cardBorder
        Text {
            id: labelText
            x: Theme.pad + 4; y: Theme.pad
            text: parent.label
            color: Theme.textDim
            font.pixelSize: Theme.szLabel
            font.bold: true
        }
        ColumnLayout {
            id: body
            anchors.left: parent.left; anchors.right: parent.right
            anchors.top: labelText.bottom
            anchors.leftMargin: Theme.pad + 4; anchors.rightMargin: Theme.pad + 4
            anchors.topMargin: Theme.padXs
            spacing: Theme.padXs
        }
    }

    // ───────── 1. 지금 보유 자금
    Tile {
        objectName: "tileCapital"
        label: "지금 보유 자금"
        AnimatedMoney {
            objectName: "tileCapitalValue"
            value: backend.capital
            horizontalAlignment: Text.AlignLeft
            font.pixelSize: Theme.szHeadline
            color: Theme.text
        }
        Text {
            Layout.fillWidth: true
            // 큰 것부터 셋 — 나머지는 '외 N' 로 접는다
            text: {
                var parts = (backend.net, backend.compositionOf("보유 자금", 0))
                var out = []
                for (var i = 0; i < Math.min(3, parts.length); i++)
                    out.push(parts[i].label + " " + tiles.man(parts[i].value))
                if (parts.length > 3) out.push("외 " + (parts.length - 3))
                return out.length ? out.join(" · ") : "보유 자금 항목이 없습니다"
            }
            color: Theme.textDim
            font.pixelSize: Theme.szBodySm
            elide: Text.ElideRight
        }
        // 보증금을 자산으로 보면 보유 자금에 그 돈이 들어 있다 — 다 현금인 줄
        // 알면 계획을 잘못 세우므로 갈라 적는다 (예전 '요약' 카드에서 옮겨 옴).
        Text {
            visible: backend.tiedCapital > 0
            Layout.fillWidth: true
            text: "쓸 수 있는 돈 " + tiles.man(backend.capital - backend.tiedCapital)
                  + " · 보증금에 묶인 돈 " + tiles.man(backend.tiedCapital)
            color: Theme.textDim
            font.pixelSize: Theme.szLabelSm
            elide: Text.ElideRight
        }
    }

    // ───────── 2. 월 순수입 (평균)
    Tile {
        objectName: "tileMonthly"
        label: backend.monthlyVaries ? "월 순수입 (평균)" : "월 순수입"
        AnimatedMoney {
            value: backend.avgMonthlyNet
            prefix: backend.avgMonthlyNet >= 0 ? "+" : "-"
            // won() 은 부호를 안 붙이니 절댓값을 굴린다
            shown: Math.abs(value)
            horizontalAlignment: Text.AlignLeft
            font.pixelSize: Theme.szHeadline
            color: backend.avgMonthlyNet >= 0 ? Theme.green : Theme.red
        }
        // 수입 : 지출 비율 막대 (시안의 h-2.5 rounded-full)
        Rectangle {
            id: ratioBar
            objectName: "ratioBar"
            readonly property real inc: Math.max(0, backend.avgMonthlyIncome)
            readonly property real cost: Math.max(0, backend.avgMonthlyCost)
            readonly property real incShare: (inc + cost) > 0 ? inc / (inc + cost) : 0.5
            Layout.fillWidth: true
            Layout.topMargin: Theme.padXs
            implicitHeight: 10
            radius: Theme.radiusPill
            color: Theme.redSoft
            clip: true
            Rectangle {
                width: parent.width * ratioBar.incShare
                height: parent.height
                radius: Theme.radiusPill
                color: Theme.green
                Behavior on width { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Text {
                text: "수입 +" + backend.won(backend.avgMonthlyIncome)
                color: Theme.green
                font.pixelSize: Theme.szBodySm
            }
            Item { Layout.fillWidth: true }
            Text {
                text: "지출 -" + backend.won(backend.avgMonthlyCost)
                color: Theme.red
                font.pixelSize: Theme.szBodySm
            }
        }
        // 기간 중에 달라지면 시작과 끝을 같이 보여 준다
        Text {
            visible: backend.monthlyVaries && backend.months > 0
            Layout.fillWidth: true
            text: "지금 " + (backend.monthlyNet >= 0 ? "+" : "-") + tiles.man(Math.abs(backend.monthlyNet))
                  + " → " + backend.months + "개월째 "
                  + (backend.lastMonthlyNet >= 0 ? "+" : "-") + tiles.man(Math.abs(backend.lastMonthlyNet))
            color: Theme.textDim
            font.pixelSize: Theme.szLabelSm
            elide: Text.ElideRight
        }
    }

    // ───────── 3. 만기 예정 (기간 뒤에 들어올 돈) + 물가
    Tile {
        id: maturity
        objectName: "tileMaturity"
        readonly property var pend: backend.pendingInflow
        // 적금이 있으면 적금을, 없으면 가장 먼저 오는 것을 보인다
        readonly property var g: {
            var gs = pend.groups || []
            for (var i = 0; i < gs.length; i++) if (gs[i].kind === "saving") return gs[i]
            return gs.length ? gs[0] : null
        }
        label: g ? g.label : "기간 뒤에 들어올 돈"

        Text {
            visible: maturity.g !== null
            text: maturity.g ? maturity.g.dateText + " (" + maturity.g.month + "개월 뒤)" : ""
            color: Theme.text
            font.pixelSize: Theme.szTitle
            font.bold: true
        }
        Text {
            visible: maturity.g !== null
            text: maturity.g ? "+" + backend.won(maturity.g.total) : ""
            color: Theme.accent
            font.pixelSize: Theme.szHeadlineMd
            font.bold: true
        }
        Text {
            visible: maturity.g !== null
            Layout.fillWidth: true
            text: maturity.g ? maturity.g.name : ""
            color: Theme.textDim
            font.pixelSize: Theme.szBodySm
            elide: Text.ElideRight
        }
        Text {
            visible: maturity.g === null
            text: "기간이 끝난 뒤 받을 적금·보증금이 없습니다"
            color: Theme.textDim
            font.pixelSize: Theme.szBodySm
        }

        // ── 물가: 그 돈이 지금 돈으로 얼마인지 (예전 '요약' 카드에서 옮겨 옴)
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Theme.padXs
            spacing: 6
            Text { text: "물가"; color: Theme.textDim; font.pixelSize: Theme.szBodySm }
            TextField {
                id: inflationField
                objectName: "inflationField"
                Layout.preferredWidth: 64
                horizontalAlignment: Text.AlignRight
                placeholderText: "0.0"
                text: backend.inflation > 0 ? String(backend.inflation) : ""
                inputMethodHints: Qt.ImhFormattedNumbersOnly
                Timer {
                    id: inflationTimer
                    interval: 300
                    onTriggered: backend.inflation = parseFloat(inflationField.text) || 0
                }
                onTextEdited: inflationTimer.restart()
                onEditingFinished: {
                    inflationTimer.stop()
                    backend.inflation = parseFloat(text) || 0
                }
                ToolTip.visible: hovered; ToolTip.delay: 600
                ToolTip.text: "연 물가 상승률. 넣으면 기간 끝의 돈이 지금 돈으로 얼마인지 보여 줍니다"
            }
            Text { text: "%"; color: Theme.textDim; font.pixelSize: Theme.szBodySm }
            Item { Layout.fillWidth: true }
            Text {
                visible: backend.inflation > 0
                text: "지금 돈으로 " + tiles.man(backend.netReal)
                color: Theme.textDim
                font.pixelSize: Theme.szBodySm
            }
        }
    }
}
