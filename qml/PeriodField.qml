import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 기간(개월)을 치고 미는 칸.
//
// **이 앱에서 기간은 한 군데서만 온다** — 큰 숫자·요약·그래프·비중·미래 목록이
// 모두 `backend.months` 를 본다. 치는 칸과 ± 와 단추가 다 같은 값을 밀고,
// 그러면 종료일이 따라 움직인다.
//
// 떼어 쓴 까닭: 이 칸이 본 창 설정 줄에만 있어서, 항목 목록을 제 창으로 떼어
// 내면 미래 보기를 **켤 수는 있어도 시점을 바꿀 자리가 없었다** — 목록 안
// 안내 글은 '위쪽 ＋ / −' 를 가리키는데 그 창에는 없는 단추였다. 같은 칸을
// 두 창에 세운다.
//
// compact 면 아래 단추 줄(3개월·1년·…)을 접는다 — 창 머리에 끼울 때 쓴다.
ColumnLayout {
    id: box
    property bool compact: false

    // 상한은 **backend 가** 정한다. 여기서만 막으면 종료일 칸으로 들어오는
    // 길(`endDate` → `_set_end_date`)이 그냥 통과한다.
    readonly property int maxMonths: backend.maxMonths

    spacing: 2

    // 18 → "1년 6개월". 12 로 안 떨어지면 개월로만 읽는다
    function periodText(m) {
        if (m < 12) return qsTr("%1개월").arg(m)
        var y = Math.floor(m / 12), r = m % 12
        return r === 0 ? qsTr("%1년").arg(y) : qsTr("%1년 %2개월").arg(y).arg(r)
    }
    function commit(v) {
        // 칸을 비우면 parseInt 가 NaN 을 준다. 그대로 넘기면 파이썬 쪽
        // int(NaN) 에서 터지므로, 여기서 막고 쓰던 값을 되비친다.
        if (isNaN(v)) { field.sync(); return }
        v = Math.max(0, Math.min(box.maxMonths, Math.round(v)))
        if (v !== backend.months) backend.months = v
        field.sync()        // 걸러진 값(상한 넘김 등)을 칸에 되비친다
    }

    RowLayout {
        spacing: 4
        Text {
            text: qsTr("기간")
            color: Theme.textDim; font.pixelSize: 12
        }
        ToolButton {
            text: "−"
            font.pixelSize: 16
            implicitWidth: 30; implicitHeight: 32
            enabled: backend.months > 0
            // 꾹 누르면 계속 줄어들어 기간이 저도 모르게 멀리 가 버린다 → 한 번에 한 달
            onClicked: box.commit(backend.months - 1)
            ToolTip.visible: hovered; ToolTip.delay: 700
            ToolTip.text: qsTr("종료일을 한 달 당기기")
        }
        TextField {
            id: field
            objectName: "monthsField"
            Layout.preferredWidth: 54
            implicitHeight: 32
            topPadding: 4; bottomPadding: 4
            font.pixelSize: 14
            horizontalAlignment: TextInput.AlignHCenter
            inputMethodHints: Qt.ImhDigitsOnly
            validator: IntValidator { bottom: 0; top: box.maxMonths }
            text: backend.months
            // 치는 중간값("1" → "18")으로 기간이 출렁이지 않게 잠깐 기다린다.
            // DateField 도 같은 수를 쓴다.
            Timer {
                id: typing
                interval: 250
                onTriggered: box.commit(parseInt(field.text, 10))
            }
            function sync() { if (!activeFocus) text = String(backend.months) }
            onTextEdited: typing.restart()
            onEditingFinished: {
                typing.stop()
                box.commit(parseInt(text, 10))
            }
            // 칸 안에서 ↑↓ 는 한 달, PageUp/PageDown 은 한 해씩
            Keys.onUpPressed: box.commit(backend.months + 1)
            Keys.onDownPressed: box.commit(backend.months - 1)
            Keys.onPressed: function (e) {
                if (e.key === Qt.Key_PageUp) { box.commit(backend.months + 12); e.accepted = true }
                else if (e.key === Qt.Key_PageDown) { box.commit(backend.months - 12); e.accepted = true }
            }
            Connections {
                target: backend
                function onMonthsChanged() { field.sync() }
            }
            ToolTip.visible: hovered && !activeFocus; ToolTip.delay: 700
            ToolTip.text: qsTr("개월 수를 바로 칩니다  ·  ↑↓ 한 달, PageUp/PageDown 한 해")
        }
        ToolButton {
            text: "＋"
            font.pixelSize: 14
            implicitWidth: 30; implicitHeight: 32
            enabled: backend.months < box.maxMonths
            onClicked: box.commit(backend.months + 1)
            ToolTip.visible: hovered; ToolTip.delay: 700
            ToolTip.text: qsTr("종료일을 한 달 미루기")
        }
        Text {
            text: qsTr("개월")
            color: Theme.textDim; font.pixelSize: 12
        }
        // 12 가 넘으면 몇 년 몇 달인지 같이 읽어 준다 (18 → 1년 6개월)
        Text {
            visible: backend.months >= 12
            text: "· " + box.periodText(backend.months)
            color: Theme.accent; font.pixelSize: 12
        }
    }
    RowLayout {
        visible: !box.compact
        spacing: 4
        Repeater {
            model: [{t: qsTr("%1개월").arg(3), m: 3}, {t: qsTr("%1개월").arg(6), m: 6},
                    {t: qsTr("%1년").arg(1), m: 12}, {t: qsTr("%1년").arg(2), m: 24},
                    {t: qsTr("%1년").arg(3), m: 36}, {t: qsTr("%1년").arg(5), m: 60}]
            ToolButton {
                required property var modelData
                text: modelData.t
                font.pixelSize: 12
                implicitHeight: 40
                // checkable 을 쓰면 누르는 순간 바인딩이 끊겨 기간이 바뀌어도
                // 계속 켜진 채로 남는다. 바인딩만으로 지금 기간을 표시한다.
                highlighted: backend.months === modelData.m
                onClicked: box.commit(modelData.m)
                ToolTip.visible: hovered; ToolTip.delay: 700
                ToolTip.text: qsTr("종료일을 기준일 + %1 로").arg(modelData.t)
            }
        }
    }
}
