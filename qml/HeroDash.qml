import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 시안('대시보드형')의 왼쪽 큰 카드 — `<!-- Left (7 cols): Capital Trajectory -->`.
//
// 예전 `HeroSummary` 는 **짙은 색 카드에 숫자 하나**였다. 시안은 흰 카드에
// 숫자와 **그래프를 같이** 놓고, 그 아래 슬라이드 셋을 넘겨 본다:
//   0. 자산 추이 — 큰 숫자 + 달성률 + 꺾은선
//   1. 기간 요약 — 들어올 돈·나갈 돈·남는 돈
//   2. 지출 현황 — 분류별 비중
//
// 그래프는 **새로 그리지 않고 `TrendChart` 를 쓴다.** 목표 점선·이정표 점·
// 시나리오 비교선이 이미 다 들어 있다.
Rectangle {
    id: hero
    objectName: "heroDash"

    property int slide: 0
    // 기본 셋 + 쓰는 쪽(`Main.qml`)이 넣어 주는 장들. 넣어 준 것은 4번째부터
    // 붙는다 — 그 장 안의 것들은 `extra` 로 들어와 아래 `extraCol` 에 선다.
    property var extraNames: []
    default property alias extra: extraCol.data
    readonly property var slideNames: [qsTr("자산 추이"), qsTr("기간 요약"), qsTr("지출 현황")].concat(extraNames)
    readonly property int slideCount: slideNames.length
    // 장이 줄면(시나리오가 하나로 줄어 '비교' 가 빠지는 등) 없는 장에 머물지 않게
    onSlideCountChanged: if (slide >= slideCount) slide = 0

    color: Theme.card
    radius: Theme.radius
    border.width: 1
    border.color: Theme.cardBorder
    clip: true

    // 글씨가 하나도 가려지지 않는 가장 낮은 높이 (그래프·도넛은 최소 60 으로 셈).
    // `Main.qml` 의 가름대가 이 아래로는 못 내린다. 보이는 슬라이드만 센다.
    readonly property real minHeight: heroCol.implicitHeight + Theme.padLg * 2

    ColumnLayout {
        id: heroCol
        anchors.fill: parent
        anchors.margins: Theme.padLg
        spacing: Theme.pad

        // ───────── 슬라이드 0 · 자산 추이 ─────────
        ColumnLayout {
            visible: hero.slide === 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.pad

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.pad

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Theme.padXs

                    RowLayout {
                        spacing: Theme.padSm
                        Text {
                            text: qsTr("%1개월 후 예상 순 자본").arg(backend.months)
                            color: Theme.textDim
                            font.pixelSize: Theme.szLabel
                            font.bold: true
                        }
                        // 목표를 넘겼는지 한 알약으로 (시안: badge-success)
                        Rectangle {
                            visible: backend.target > 0
                            implicitHeight: 20
                            implicitWidth: gapText.implicitWidth + Theme.padSm * 2
                            radius: Theme.radiusPill
                            color: backend.gap >= 0 ? Theme.greenSoft : Theme.redSoft
                            Text {
                                id: gapText
                                anchors.centerIn: parent
                                text: backend.gap >= 0
                                      ? qsTr("목표 +%1 초과").arg(backend.won(backend.gap, backend.uiRev))
                                      : qsTr("목표까지 %1").arg(backend.won(-backend.gap, backend.uiRev))
                                color: backend.gap >= 0 ? Theme.green : Theme.red
                                font.pixelSize: Theme.szLabelSm
                                font.bold: true
                            }
                        }
                    }
                    AnimatedMoney {
                        objectName: "heroNet"
                        value: backend.net
                        horizontalAlignment: Text.AlignLeft
                        font.pixelSize: Theme.szDisplay
                        font.bold: true
                        color: Theme.text
                    }
                    Text {
                        Layout.fillWidth: true
                        text: qsTr("%1개월간 수입 +%2 · 필요 자금 -%3 반영")
                              .arg(backend.months)
                              .arg(backend.won(backend.periodIncome, backend.uiRev))
                              .arg(backend.won(backend.required, backend.uiRev))
                        color: Theme.textDim
                        font.pixelSize: Theme.szBodySm
                        elide: Text.ElideRight
                    }
                }

                // 오른쪽 끝: 달성률
                ColumnLayout {
                    Layout.alignment: Qt.AlignTop | Qt.AlignRight
                    spacing: Theme.padXs
                    Text {
                        text: qsTr("목표 달성률")
                        color: Theme.textDim
                        font.pixelSize: Theme.szLabelSm
                        Layout.alignment: Qt.AlignRight
                    }
                    Text {
                        text: backend.target > 0
                              ? (backend.progress * 100).toFixed(1) + "%" : "—"
                        color: backend.gap >= 0 ? Theme.green : Theme.text
                        font.pixelSize: Theme.szHeadline
                        font.bold: true
                        Layout.alignment: Qt.AlignRight
                    }
                    Text {
                        // 만기에 받을 적금까지 세면 얼마가 되는지 (시안의 둘째 줄)
                        visible: backend.pendingInflow.total > 0 && backend.target > 0
                        text: qsTr("만기 적금 포함 시 %1%")
                              .arg((backend.pendingInflow.progressWith * 100).toFixed(1))
                        color: Theme.accent
                        font.pixelSize: Theme.szBodySm
                        Layout.alignment: Qt.AlignRight
                    }
                }
            }

            TrendChart {
                id: heroTrend
                objectName: "heroTrend"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 60      // 가름대로 낮춰도 카드 안에 남게
                // backend.net 을 참조해 요약이 바뀔 때마다 다시 계산되게 한다
                // 기간이 짧아도(0개월이어도) 1년은 그린다 — 오른쪽 '그래프' 카드와 같은 규칙
                readonly property int horizon: Math.max(12, backend.months)
                values: (backend.net, backend.trendFor(horizon))
                lineColor: Theme.scenarioColor(backend.activeScenario)
                target: backend.target
                goalMonth: backend.goalMonth
                shortfallMonth: backend.shortfall.has ? backend.shortfall.month : -1
                goals: (backend.net, backend.goalAmounts)
                markers: [6, 12, 24, 36].filter(function(m) { return m <= heroTrend.horizon })
            }
        }

        // ───────── 슬라이드 1 · 기간 요약 ─────────
        ColumnLayout {
            visible: hero.slide === 1
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.padSm

            Text {
                text: qsTr("%1개월 동안").arg(backend.months)
                color: Theme.textDim
                font.pixelSize: Theme.szLabel
                font.bold: true
            }
            // 예전 오른쪽 '요약' 카드의 줄들 — 월 수지는 `SideTiles` 로, 물가 칸도 그리로 갔다
            StatRow { label: qsTr("%1개월 수입").arg(backend.months); value: backend.periodIncome; prefix: "+"; valueColor: Theme.green }
            StatRow { label: qsTr("%1개월 필요 자금").arg(backend.months); value: backend.required; prefix: "-"; valueColor: Theme.red }
            StatRow {
                label: qsTr("일시 수입"); value: backend.onceIncome; prefix: "+"; valueColor: Theme.green
                visible: backend.onceIncome > 0
            }
            StatRow {
                label: qsTr("일시 지출"); value: backend.onceCost; prefix: "-"; valueColor: Theme.red
                visible: backend.onceCost > 0
            }
            // 적금은 매달 '월 지출' 로 빠져나가지만 그만큼 통장에 쌓인다 — 그 돈이
            // 어디로 갔는지 안 보이면 숫자가 안 맞아 보인다
            StatRow {
                label: qsTr("%1개월 후 보유 자금").arg(backend.months)
                value: backend.capitalAtEnd; valueColor: Theme.green
                visible: Math.round(backend.capitalGrowth) !== 0
            }
            Text {
                visible: Math.round(backend.capitalGrowth) !== 0
                text: qsTr("적금 적립 · 예금 이자 · 대출 원금이 더해져 %1%2")
                      .arg(backend.capitalGrowth >= 0 ? "+" : "-")
                      .arg(backend.won(Math.abs(backend.capitalGrowth), backend.uiRev))
                color: Theme.textDim; font.pixelSize: Theme.szLabelSm
                wrapMode: Text.Wrap
                Layout.fillWidth: true; Layout.preferredWidth: 1
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.cardBorder }
            StatRow {
                label: qsTr("%1개월 후 순 자본").arg(backend.months)
                value: backend.net
                emphasis: true
                valueColor: backend.net >= 0 ? Theme.green : Theme.red
            }
            StatRow {
                label: qsTr("지금 돈으로 (물가 %1%)").arg(backend.inflation)
                value: backend.netReal
                valueColor: Theme.textDim
                visible: backend.inflation > 0
            }
            Text {
                visible: backend.inflation > 0 && backend.target > 0
                Layout.fillWidth: true
                text: qsTr("목표 %1 는 %2개월 뒤 지금 돈 %3 만큼입니다.")
                      .arg(backend.won(backend.target, backend.uiRev))
                      .arg(backend.months)
                      .arg(backend.won(backend.targetReal, backend.uiRev))
                color: Theme.textDim; font.pixelSize: Theme.szLabelSm; wrapMode: Text.Wrap
            }
            Item { Layout.fillHeight: true }
        }

        // ───────── 슬라이드 2 · 지출 현황 ─────────
        ColumnLayout {
            visible: hero.slide === 2
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.padSm

            Text {
                text: qsTr("분류별 비중")
                color: Theme.textDim
                font.pixelSize: Theme.szLabel
                font.bold: true
            }
            PieChart {
                objectName: "heroPie"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 60      // 가름대로 낮춰도 카드 안에 남게
                // 요약 화면의 도넛과 같은 셈 (`compositionOf`) — 따로 세지 않는다
                slices: (backend.net, backend.compositionOf("월 지출", 0))
                total: (backend.net, backend.compositionTotal("월 지출", 0))
                // 묶음 이름은 파이썬 쪽 이름이라 `backend.tr()` 로 옮긴다 (위 두 줄의 키는 그대로)
                centerTitle: backend.tr("월 지출", backend.uiRev)
            }
        }

        // ───────── 4번째 장부터: 쓰는 쪽이 넣어 준 카드들 ─────────
        // 카드마다 제 `visible` 을 `slide` 에 묶어 둔다. 보이는 것 하나만
        // 레이아웃이 세므로, 그 카드의 높이가 곧 이 장의 높이가 된다.
        ColumnLayout {
            id: extraCol
            objectName: "heroExtra"
            visible: hero.slide >= 3
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
        }

        // ───────── 아래 줄: 슬라이드 이름 + 넘김 ─────────
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.padXs

            Repeater {
                model: hero.slideNames
                delegate: Rectangle {
                    id: chip
                    required property int index
                    required property string modelData
                    readonly property bool on: hero.slide === index
                    implicitHeight: 24
                    implicitWidth: chipText.implicitWidth + Theme.pad
                    radius: Theme.radiusPill
                    color: on ? Theme.accentSoft : (chipHover.hovered ? Theme.row : "transparent")
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    Text {
                        id: chipText
                        anchors.centerIn: parent
                        text: chip.modelData
                        color: chip.on ? Theme.accent : Theme.textDim
                        font.pixelSize: Theme.szLabelSm
                        font.bold: chip.on
                    }
                    HoverHandler { id: chipHover }
                    TapHandler { onTapped: hero.slide = chip.index }
                }
            }

            Item { Layout.fillWidth: true }

            // ‹ 1 / 3 ›
            Rectangle {
                implicitWidth: 24; implicitHeight: 24; radius: Theme.radiusPill
                color: prevHover.hovered ? Theme.row : "transparent"
                Text { anchors.centerIn: parent; text: "‹"; color: Theme.textDim; font.pixelSize: Theme.szTitle }
                HoverHandler { id: prevHover }
                TapHandler { onTapped: hero.slide = (hero.slide + hero.slideCount - 1) % hero.slideCount }
            }
            Text {
                text: (hero.slide + 1) + " / " + hero.slideCount
                color: Theme.textDim
                font.pixelSize: Theme.szLabelSm
            }
            Rectangle {
                implicitWidth: 24; implicitHeight: 24; radius: Theme.radiusPill
                color: nextHover.hovered ? Theme.row : "transparent"
                Text { anchors.centerIn: parent; text: "›"; color: Theme.textDim; font.pixelSize: Theme.szTitle }
                HoverHandler { id: nextHover }
                TapHandler { onTapped: hero.slide = (hero.slide + 1) % hero.slideCount }
            }
        }
    }
}
