import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 한눈에 보기: 계획(자본금)과 가계부를 한 화면에 모아 보여 준다.
// 숫자는 모두 다른 화면이 쓰는 백엔드 값 그대로다 — 여기서 따로 계산하지 않는다.
Flickable {
    id: view
    objectName: "overviewView"

    contentWidth: width
    contentHeight: col.implicitHeight + Theme.pad * 2
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    // ── 이 화면은 '보여 주기만' 한다 ──
    // 백엔드에 바로 바인딩해 두면 슬라이더를 한 픽셀 끌 때마다 카드 열몇 개가
    // 통째로 다시 계산·배치된다. 그래서 값을 스냅샷으로 떠서 쓰고, 그 스냅샷은
    // 마지막 변화에서 잠깐 지난 뒤 한 번만 새로 뜬다.
    //
    // **처음 값도 바인딩이 아니라 그냥 값이다.** 바인딩으로 두면 이 화면을 안 보는
    // 동안에도 계획이 바뀔 때마다 백엔드를 다시 부른다 (이 화면은 만들어 둔 채로
    // 숨어 있으므로 그게 바로 예전에 창을 느리게 만든 그 일이다).
    property var plan: ({ scenario: "", months: 12, basis: "", end: "", capital: 0, tied: 0,
                          net: 0, target: 0, gap: 0, progress: 0, goalMonth: -1,
                          goalDateText: "", itemCount: 0,
                          shortfallMonth: -1, shortfallText: "" })
    property var led: ({ has: false, months: 0, income: 0, cost: 0, net: 0,
                         avgNet: 0, bestLabel: "", worstLabel: "" })
    // vsPlan 은 backend._plan_vs_actual() 의 'empty' 와 **같은 칸을 다 갖춰야** 한다.
    // StatRow.value 는 double 이라, 칸이 없으면 undefined 가 들어가 처음 한 번
    // "Unable to assign [undefined] to double" 이 뜬다 (refresh 전에도 바인딩은 돈다).
    property var now: ({ label: "", ym: "", count: 0, income: 0, cost: 0, net: 0,
                         vsPlan: { has: false, scenario: "", months: 0,
                                   planIn: 0, planOut: 0, planNet: 0,
                                   actIn: 0, actOut: 0, actNet: 0,
                                   inDiff: 0, outDiff: 0, netDiff: 0, outPct: 0 } })
    property var fixed: ({ count: 0, net: 0 })
    property int scenarioCount: 1
    property int scenarioIndex: 0

    // 안 보이는 동안 값이 바뀌었는가. 다시 보일 때 한 번만 새로 뜨면 된다.
    property bool stale: true
    property var trendValues: []
    property var trendSeries: []
    property var goalAmounts: []
    property var bars: []
    property var budgets: []
    property var scenarios: []

    // 창이 좁으면 두 칸짜리 줄을 한 칸으로 접는다
    readonly property bool wide: width > 1000
    readonly property int horizon: Math.max(12, plan.months)

    function refresh() {
        // 안 보이는 동안에는 셈하지 않는다 (이 화면은 숨어도 지워지지 않는다).
        // 다시 보일 때 onVisibleChanged 가 한 번 불러 준다.
        if (!view.visible) {
            view.stale = true
            return
        }
        view.stale = false
        view.fixed = backend.fixedTotals
        view.scenarioCount = backend.scenarioCount
        view.scenarioIndex = backend.activeScenario
        view.plan = backend.overviewPlan
        view.led = backend.overviewLedger
        view.now = backend.overviewThisMonth
        view.bars = backend.overviewMonths
        view.budgets = backend.overviewBudgets
        view.scenarios = backend.compareRows()
        view.goalAmounts = backend.goalAmounts
        var h = Math.max(12, view.plan.months)
        view.trendValues = backend.trendFor(h)
        var ss = backend.compareTrends(h)
        for (var i = 0; i < ss.length; i++)
            ss[i].color = Theme.scenarioColor(ss[i].index)
        view.trendSeries = ss
        pieCard.reload()
        trendCard.reload()
    }

    Timer {
        id: refreshTimer
        interval: 250            // 손을 떼고 나서 한 번만 (끄는 동안은 기다린다)
        onTriggered: view.refresh()
    }

    Connections {
        target: backend
        function onSummaryChanged() { refreshTimer.restart() }
        function onLedgerChanged() { refreshTimer.restart() }
        function onBudgetsChanged() { refreshTimer.restart() }
        function onScenariosChanged() { refreshTimer.restart() }
        function onFixedChanged() { refreshTimer.restart() }
    }

    // 숨어 있다가 다시 보일 때. 그동안 바뀐 것이 있으면 그때 한 번만 새로 뜬다
    onVisibleChanged: if (view.visible && view.stale) view.refresh()

    Component.onCompleted: view.refresh()

    // 한 칸 (제목 · 큰 숫자 · 설명)
    component Tile: Rectangle {
        id: tile
        property string label: ""
        property string value: ""
        property string sub: ""
        property color valueColor: Theme.text
        Layout.fillWidth: true
        implicitHeight: 86
        radius: Theme.radius
        color: Theme.card
        border.color: Theme.cardBorder
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 14
            spacing: 2
            Text { text: tile.label; color: Theme.textDim; font.pixelSize: 12 }
            Text {
                text: tile.value; color: tile.valueColor
                font.pixelSize: 20; font.bold: true
                elide: Text.ElideRight; Layout.fillWidth: true
            }
            Text {
                text: tile.sub; color: Theme.textDim; font.pixelSize: 11
                elide: Text.ElideRight; Layout.fillWidth: true
                visible: text !== ""
            }
        }
    }

    ColumnLayout {
        id: col
        width: view.width - Theme.pad * 2
        x: Theme.pad
        y: Theme.pad
        spacing: 12

        // ───────────── 첫 줄: 가장 중요한 네 숫자
        GridLayout {
            Layout.fillWidth: true
            columns: view.wide ? 4 : 2
            columnSpacing: 12
            rowSpacing: 12

            Tile {
                label: qsTr("지금 보유 자금")
                value: backend.won(view.plan.capital, backend.uiRev)
                // 묶인 돈이 있으면 시나리오 이름 대신 '쓸 수 있는 돈' 을 알려 준다
                sub: view.plan.tied > 0
                     ? qsTr("쓸 수 있는 돈 %1  ·  묶인 돈 %2")
                       .arg(backend.won(view.plan.capital - view.plan.tied, backend.uiRev))
                       .arg(backend.won(view.plan.tied, backend.uiRev))
                     : qsTr("%1  ·  항목 %2개").arg(view.plan.scenario).arg(view.plan.itemCount)
                valueColor: Theme.green
            }
            Tile {
                label: qsTr("%1개월 후 순 자본").arg(view.plan.months)
                value: backend.won(view.plan.net, backend.uiRev)
                sub: view.plan.basis + " ~ " + view.plan.end
                valueColor: view.plan.net >= 0 ? Theme.green : Theme.red
            }
            Tile {
                label: view.plan.target > 0 ? qsTr("목표까지") : qsTr("목표")
                value: view.plan.target <= 0 ? qsTr("정하지 않음")
                       : (view.plan.gap >= 0 ? qsTr("달성 (+%1)").arg(backend.won(view.plan.gap, backend.uiRev))
                                             : qsTr("%1 부족").arg(backend.won(-view.plan.gap, backend.uiRev)))
                sub: view.plan.target <= 0 ? qsTr("계획 화면에서 목표 금액을 정할 수 있습니다")
                     : (view.plan.goalMonth >= 0
                        ? qsTr("%1개월 뒤 (%2) 도달").arg(view.plan.goalMonth).arg(view.plan.goalDateText)
                        : qsTr("지금 계획으로는 기간 안에 닿지 않습니다"))
                valueColor: view.plan.target <= 0 ? Theme.textDim
                            : (view.plan.gap >= 0 ? Theme.green : Theme.yellow)
            }
            Tile {
                label: qsTr("%1 가계부").arg(view.now.label)
                value: view.now.count === 0 ? qsTr("기록 없음")
                       : (view.now.net >= 0 ? "+" : "") + backend.won(view.now.net, backend.uiRev)
                sub: view.now.count === 0 ? qsTr("가계부 화면에서 적을 수 있습니다")
                     : qsTr("수입 %1  ·  지출 %2").arg(backend.won(view.now.income, backend.uiRev))
                                                 .arg(backend.won(view.now.cost, backend.uiRev))
                valueColor: view.now.count === 0 ? Theme.textDim
                            : (view.now.net >= 0 ? Theme.green : Theme.red)
            }
        }

        // 경고 줄 (돈이 비는 달 · 예산 초과)
        Rectangle {
            Layout.fillWidth: true
            visible: view.plan.shortfallMonth >= 0
            implicitHeight: 38
            radius: 8
            color: Theme.redSoft
            border.color: Theme.red
            Text {
                anchors.verticalCenter: parent.verticalCenter
                anchors.left: parent.left; anchors.leftMargin: 12
                text: qsTr("돈이 비는 때가 있습니다 — %1 (%2개월 뒤) 부터 쓸 수 있는 돈이 마이너스입니다.")
                      .arg(view.plan.shortfallText).arg(view.plan.shortfallMonth)
                color: Theme.red; font.pixelSize: 12
            }
        }

        // ───────────── 순 자본 추이
        Card {
            Layout.fillWidth: true
            Layout.preferredHeight: 300
            title: qsTr("순 자본 추이  ·  %1개월").arg(view.horizon)

            ColumnLayout {
                anchors.fill: parent
                spacing: 8

                TrendChart {
                    objectName: "overviewTrend"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    values: view.trendValues
                    lineColor: Theme.scenarioColor(view.scenarioIndex)
                    series: view.trendSeries
                    target: view.plan.target
                    goalMonth: view.plan.goalMonth
                    shortfallMonth: view.plan.shortfallMonth
                    goals: view.goalAmounts
                    markers: [6, 12, 24, 36].filter(function(m) { return m <= view.horizon })
                }
            }
        }

        // ───────────── 가계부: 최근 12개월 막대 + 지출 구성
        GridLayout {
            Layout.fillWidth: true
            columns: view.wide ? 2 : 1
            columnSpacing: 12
            rowSpacing: 12

            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: 280
                Layout.columnSpan: view.wide ? 1 : 1
                title: qsTr("최근 12개월 수입·지출")

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Text {
                            text: view.led.has ? qsTr("기록 %1달  ·  월평균 수지").arg(view.led.months) : qsTr("기록 없음")
                            color: Theme.textDim; font.pixelSize: 12
                        }
                        Text {
                            visible: view.led.has
                            text: (view.led.avgNet >= 0 ? "+" : "") + backend.won(view.led.avgNet, backend.uiRev)
                            color: view.led.avgNet >= 0 ? Theme.green : Theme.red
                            font.pixelSize: 13; font.bold: true
                        }
                        Item { Layout.fillWidth: true }
                        Text {
                            visible: view.led.has
                            text: qsTr("가장 좋았던 달 %1  ·  힘들었던 달 %2").arg(view.led.bestLabel).arg(view.led.worstLabel)
                            color: Theme.textDim; font.pixelSize: 11
                        }
                    }

                    BarChart {
                        objectName: "overviewBars"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        rows: view.bars
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        Rectangle { width: 10; height: 10; radius: 2; color: Theme.green }
                        Text { text: qsTr("수입"); color: Theme.textDim; font.pixelSize: 11 }
                        Rectangle { width: 10; height: 10; radius: 2; color: Theme.red }
                        Text { text: qsTr("지출"); color: Theme.textDim; font.pixelSize: 11 }
                        Item { Layout.fillWidth: true }
                        Text {
                            visible: view.led.has
                            text: qsTr("12개월 합계  수입 %1  ·  지출 %2")
                                  .arg(backend.won(view.led.income, backend.uiRev))
                                  .arg(backend.won(view.led.cost, backend.uiRev))
                            color: Theme.textDim; font.pixelSize: 11
                        }
                    }
                }
            }

            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: 280
                title: pieCard.kind === "cost" ? qsTr("최근 12개월 지출 구성") : qsTr("최근 12개월 수입 구성")

                ColumnLayout {
                    id: pieCard
                    property string kind: "cost"
                    property var slices: []
                    function reload() { pieCard.slices = backend.overviewByCategory(pieCard.kind) }
                    onKindChanged: pieCard.reload()
                    anchors.fill: parent
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: [{ k: "cost", t: qsTr("지출") }, { k: "income", t: qsTr("수입") }]
                            delegate: Rectangle {
                                required property var modelData
                                readonly property bool on: pieCard.kind === modelData.k
                                width: 50; height: 26; radius: 13
                                color: on ? Theme.accent : "transparent"
                                border.color: on ? Theme.accent : Theme.cardBorder
                                TapHandler { onTapped: pieCard.kind = modelData.k }
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData.t
                                    color: parent.on ? "#ffffff" : Theme.textDim
                                    font.pixelSize: 11
                                }
                            }
                        }
                        Item { Layout.fillWidth: true }
                    }

                    PieChart {
                        objectName: "overviewPie"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        slices: pieCard.slices
                        total: pieCard.kind === "cost" ? view.led.cost : view.led.income
                        centerTitle: qsTr("%1개월").arg(12)
                    }
                }
            }
        }

        // ───────────── 분류별 추이
        Card {
            id: trendCard
            property string kind: "cost"
            property string category: ""
            property var cats: []
            property var info: ({ "has": false, "rows": [] })

            function reload() {
                trendCard.cats = backend.trendCategories(trendCard.kind)
                var ok = false
                for (var i = 0; i < trendCard.cats.length; i++)
                    if (trendCard.cats[i].category === trendCard.category) ok = true
                if (!ok)            // 아직 안 골랐거나 없어진 분류면 가장 많이 쓴 것으로
                    trendCard.category = trendCard.cats.length > 0 ? trendCard.cats[0].category : ""
                trendCard.info = backend.categoryTrend(trendCard.category, trendCard.kind)
            }
            onKindChanged: trendCard.reload()
            onCategoryChanged: trendCard.info = backend.categoryTrend(trendCard.category,
                                                                      trendCard.kind)

            Layout.fillWidth: true
            Layout.preferredHeight: 300
            visible: view.led.has
            title: qsTr("분류별 추이  ·  최근 12개월")

            ColumnLayout {
                anchors.fill: parent
                spacing: 8

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    Repeater {
                        model: [{ k: "cost", t: qsTr("지출") }, { k: "income", t: qsTr("수입") }]
                        delegate: Rectangle {
                            required property var modelData
                            readonly property bool on: trendCard.kind === modelData.k
                            width: 50; height: 26; radius: 13
                            color: on ? Theme.accent : "transparent"
                            border.color: on ? Theme.accent : Theme.cardBorder
                            TapHandler { onTapped: trendCard.kind = modelData.k }
                            Text {
                                anchors.centerIn: parent
                                text: modelData.t
                                color: parent.on ? "#ffffff" : Theme.textDim
                                font.pixelSize: 11
                            }
                        }
                    }

                    Item { width: 4 }

                    // 많이 쓴 분류부터 (여덟 개까지)
                    Flow {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater {
                            model: trendCard.cats.slice(0, 8)
                            delegate: Rectangle {
                                required property var modelData
                                readonly property bool on: trendCard.category === modelData.category
                                objectName: "trendCat_" + modelData.category
                                width: catLabel.implicitWidth + 18
                                height: 26; radius: 13
                                color: on ? Theme.accentSoft : "transparent"
                                border.color: on ? Theme.accent : Theme.cardBorder
                                TapHandler { onTapped: trendCard.category = modelData.category }
                                Text {
                                    id: catLabel
                                    anchors.centerIn: parent
                                    // 분류 이름은 데이터라 보일 때만 옮긴다 (고르는 값은 그대로)
                                    text: backend.tr(modelData.category, backend.uiRev)
                                    color: parent.on ? Theme.text : Theme.textDim
                                    font.pixelSize: 11
                                }
                            }
                        }
                    }
                }

                // 늘고 있는지 줄고 있는지
                RowLayout {
                    Layout.fillWidth: true
                    visible: trendCard.info.has
                    spacing: 10
                    Text {
                        text: backend.tr(trendCard.category, backend.uiRev)
                        color: Theme.text; font.pixelSize: 14; font.bold: true
                    }
                    Text {
                        text: trendCard.info.before > 0
                              ? (trendCard.info.up ? qsTr("늘고 있습니다  %1%") : qsTr("줄고 있습니다  %1%"))
                                .arg((trendCard.info.changePct >= 0 ? "+" : "")
                                     + trendCard.info.changePct.toFixed(0))
                              : qsTr("견줄 지난 석 달이 없습니다")
                        color: trendCard.info.before <= 0 ? Theme.textDim
                             : (trendCard.kind === "income"
                                ? (trendCard.info.up ? Theme.green : Theme.red)
                                : (trendCard.info.up ? Theme.red : Theme.green))
                        font.pixelSize: 13
                    }
                    Text {
                        visible: trendCard.info.before > 0
                        text: qsTr("최근 석 달 %1 / 그 앞 석 달 %2")
                              .arg(backend.won(trendCard.info.recent, backend.uiRev))
                              .arg(backend.won(trendCard.info.before, backend.uiRev))
                        color: Theme.textDim; font.pixelSize: 11
                    }
                    Item { Layout.fillWidth: true }
                    Text {
                        text: qsTr("달 평균 %1  ·  12개월 합계 %2")
                              .arg(backend.won(trendCard.info.avg, backend.uiRev))
                              .arg(backend.won(trendCard.info.total, backend.uiRev))
                        color: Theme.textDim; font.pixelSize: 11
                    }
                }

                BarChart {
                    objectName: "trendBars"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    rows: trendCard.info.rows || []
                }

                Text {
                    visible: !trendCard.info.has
                    Layout.fillWidth: true
                    text: qsTr("고른 분류로 적어 둔 내역이 최근 12개월에 없습니다.")
                    color: Theme.textDim; font.pixelSize: 12
                }
            }
        }

        // ───────────── 계획 대비 실적 · 이번 달 예산 · 고정
        GridLayout {
            Layout.fillWidth: true
            columns: view.wide ? 2 : 1
            columnSpacing: 12
            rowSpacing: 12

            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: 250
                title: qsTr("이번 달 계획 대비 실적")

                ColumnLayout {
                    id: vsCol
                    anchors.fill: parent
                    spacing: 6
                    readonly property var vs: view.now.vsPlan

                    Text {
                        visible: !vsCol.vs.has
                        Layout.fillWidth: true
                        text: qsTr("이번 달에 걸친 계획이 없거나 가계부 기록이 없어 비교할 수 없습니다.")
                        color: Theme.textDim; font.pixelSize: 12; wrapMode: Text.Wrap
                    }

                    Text {
                        visible: vsCol.vs.has
                        text: qsTr("%1 시나리오의 이번 달 계획과 견줍니다").arg(vsCol.vs.scenario)
                        color: Theme.textDim; font.pixelSize: 11
                    }
                    StatRow {
                        visible: vsCol.vs.has
                        label: qsTr("계획 지출"); value: vsCol.vs.planOut; prefix: "-"; valueColor: Theme.textDim
                    }
                    StatRow {
                        visible: vsCol.vs.has
                        label: qsTr("실제 지출"); value: vsCol.vs.actOut; prefix: "-"
                        valueColor: vsCol.vs.outDiff <= 0 ? Theme.green : Theme.red
                    }
                    StatRow {
                        visible: vsCol.vs.has
                        label: qsTr("계획 수입"); value: vsCol.vs.planIn; prefix: "+"; valueColor: Theme.textDim
                    }
                    StatRow {
                        visible: vsCol.vs.has
                        label: qsTr("실제 수입"); value: vsCol.vs.actIn; prefix: "+"
                        valueColor: vsCol.vs.inDiff >= 0 ? Theme.green : Theme.red
                    }
                    Rectangle {
                        visible: vsCol.vs.has
                        Layout.fillWidth: true; height: 1; color: Theme.cardBorder
                        Layout.topMargin: 2; Layout.bottomMargin: 2
                    }
                    Text {
                        visible: vsCol.vs.has
                        Layout.fillWidth: true
                        text: vsCol.vs.outDiff <= 0
                              ? qsTr("계획보다 %1 덜 썼습니다").arg(backend.won(-vsCol.vs.outDiff, backend.uiRev))
                              : qsTr("계획보다 %1 더 썼습니다").arg(backend.won(vsCol.vs.outDiff, backend.uiRev))
                        color: vsCol.vs.outDiff <= 0 ? Theme.green : Theme.red
                        font.pixelSize: 13; font.bold: true
                    }
                    Item { Layout.fillHeight: true }
                }
            }

            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: 250
                title: qsTr("이번 달 예산  ·  고정 지출·수입")

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 6

                    Text {
                        visible: view.budgets.length === 0
                        Layout.fillWidth: true
                        text: qsTr("정해 둔 예산이 없습니다. 가계부 화면의 '예산' 에서 분류마다 한 달 한도를 정할 수 있습니다.")
                        color: Theme.textDim; font.pixelSize: 12; wrapMode: Text.Wrap
                    }

                    Repeater {
                        // 많이 쓴 순으로 네 개까지만. 전부는 가계부 화면에서 본다.
                        model: view.budgets.slice(0, 4)
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredHeight: 30
                            spacing: 2
                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    text: backend.tr(modelData.category, backend.uiRev); color: Theme.text; font.pixelSize: 12
                                    Layout.fillWidth: true; elide: Text.ElideRight
                                }
                                Text {
                                    text: backend.won(modelData.spent, backend.uiRev) + " / " + backend.won(modelData.limit, backend.uiRev)
                                    color: modelData.over ? Theme.red
                                           : (modelData.ratio >= 0.85 ? Theme.yellow : Theme.textDim)
                                    font.pixelSize: 11
                                }
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                height: 6; radius: 3; color: Theme.row
                                Rectangle {
                                    width: parent.width * Math.min(1, modelData.ratio)
                                    height: parent.height; radius: 3
                                    color: modelData.over ? Theme.red
                                           : (modelData.ratio >= 0.85 ? Theme.yellow : Theme.green)
                                    Behavior on width { NumberAnimation { duration: Theme.normal } }
                                }
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    Rectangle { Layout.fillWidth: true; height: 1; color: Theme.cardBorder }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Text {
                            text: view.fixed.count > 0
                                  ? qsTr("고정 %1건 · 달마다").arg(view.fixed.count)
                                  : qsTr("고정 항목 없음")
                            color: Theme.textDim; font.pixelSize: 12
                        }
                        Item { Layout.fillWidth: true }
                        Text {
                            visible: view.fixed.count > 0
                            text: (view.fixed.net >= 0 ? "+" : "") + backend.won(view.fixed.net, backend.uiRev)
                            color: view.fixed.net >= 0 ? Theme.green : Theme.red
                            font.pixelSize: 14; font.bold: true
                        }
                    }
                }
            }
        }

        // ───────────── 시나리오 비교
        Card {
            Layout.fillWidth: true
            Layout.preferredHeight: scenCol.implicitHeight + Theme.pad * 2 + 30
            visible: view.scenarioCount > 1
            title: qsTr("시나리오 비교  ·  %1개월 후").arg(view.plan.months)

            ColumnLayout {
                id: scenCol
                anchors.fill: parent
                spacing: 4

                Repeater {
                    model: view.scenarios
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true
                        implicitHeight: 34
                        radius: 8
                        color: modelData.active ? Theme.accentSoft : Theme.row
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10; anchors.rightMargin: 10
                            spacing: 8
                            Rectangle {
                                width: 8; height: 8; radius: 4
                                color: Theme.scenarioColor(modelData.index)
                            }
                            Text {
                                text: modelData.name; color: Theme.text; font.pixelSize: 12
                                font.bold: modelData.active
                                Layout.preferredWidth: 140; elide: Text.ElideRight
                            }
                            Text {
                                text: modelData.goalText; color: Theme.textDim; font.pixelSize: 11
                                Layout.fillWidth: true; elide: Text.ElideRight
                            }
                            Text {
                                text: (modelData.diff === 0 ? qsTr("기준") :
                                       (modelData.diff > 0 ? "+" : "-") + backend.won(Math.abs(modelData.diff), backend.uiRev))
                                color: modelData.diff === 0 ? Theme.textDim
                                       : (modelData.diff > 0 ? Theme.green : Theme.red)
                                font.pixelSize: 11
                            }
                            Text {
                                text: backend.won(modelData.net, backend.uiRev)
                                color: modelData.net >= 0 ? Theme.text : Theme.red
                                font.pixelSize: 13; font.bold: true
                            }
                        }
                    }
                }
            }
        }

        Text {
            Layout.fillWidth: true
            text: qsTr("계획 쪽 숫자는 지금 고른 시나리오(%1) 기준이고, 가계부 쪽은 이번 달까지 최근 12개월입니다.")
                  .arg(view.plan.scenario)
            color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
        }
    }
}
