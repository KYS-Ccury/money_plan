import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 항목 추가 / 수정 팝업
Popup {
    id: dlg
    objectName: "itemDialog"
    property int editRow: -1                 // -1 이면 추가, 아니면 수정
    property var info: backend.categoryInfo(0)
    // 분류 고르기가 1차 → 2차 두 단이라 콤보의 **줄 번호**와 **분류 번호**가 다르다.
    // 밖(백엔드)과는 늘 분류 번호로 말한다.
    function catIndexNow() {
        var v = catBox.valueAt(catBox.currentIndex)
        return v === undefined ? 0 : v
    }
    function setCategory(ci) {
        catBox.currentIndex = Math.max(0, catBox.indexOfValue(ci))
    }
    // 분류 이름으로 고르기 (목록의 줄 번호가 아니라 분류 번호를 찾아 쓴다)
    function setCategoryNamed(name) {
        var i = backend.categories.indexOf(name)
        if (i >= 0) setCategory(i)
        return i >= 0
    }
    // 1년에 한 번 오가는 돈으로 바꾼다 — 자동차 보험·자동차세·재산세처럼.
    // 매달 나가는 분류로는 적을 수 없어서(달마다 나가는 셈이 된다) 일시 지출·수입
    // 으로 옮기고 되풀이를 해마다로 세운다. 금액·날짜는 적던 것을 그대로 둔다.
    function makeYearly() {
        if (!setCategoryNamed(dlg.info.flow === "income" ? "일시 수입" : "일시 지출"))
            return
        dlg.every = 12
        if (dlg.onceDate === "")
            dlg.onceDate = dlg.startDate || backend.basisDate
    }
    property real amount: 0
    property real rate: 0
    property string startDate: ""
    property string onceDate: ""        // 일시 지출·일시 수입의 지출일/수입일
    property int every: 0               // 일시 지출·수입이 몇 개월마다 되풀이되는지 (0 = 한 번만)
    property int payDay: 0              // 매달 며칠에 오가는지 (0 = 정하지 않음)
    property string ledgerCategory: ""  // 가계부에서 볼 분류 ("" = 분류표대로 자동)
    property bool afterTax: false       // 이자에서 이자소득세를 뗄지
    property bool compound: false       // 이자를 복리로 굴릴지
    // 되풀이를 정할 수 있는가 — 일시 지출·일시 수입만 (보증금은 돌려받는 돈이라 뺀다)
    readonly property bool canRepeat: dlg.info.dateMode === "once" && !dlg.info.isHousing
                                      && !dlg.info.returnable
    property string endDate: ""
    property real monthlyRepayRate: 0
    property string repayMethod: "bullet"
    property string housingType: "jeonse"   // 전세 / 반전세 / 월세 / 매매
    property real monthly: 0                // 예전 파일에서 온 값. 보여 주지 않는다
    property real growth: 0                 // 연 상승률 % (급여 인상, 물가·월세 인상)
    property real support: 0                // 적금 월 지원금 (청년도약계좌처럼 보태 주는 돈)
    property bool locked: false             // 만기 전까지 못 쓰는 돈으로 볼지 (적금)
    property string page: ""                // 어느 장(페이지)에 둘지 (계산과는 상관없다)
    // 이 항목의 통화 ("" = 기준 통화). 다른 통화면 시나리오의 환율로 바꿔서 계산한다
    property string currency: ""
    readonly property string unitText: backend.unitOf(dlg.currency, backend.uiRev)
    readonly property real rateValue: parseFloat(rateField.text.replace(",", ".")) || 0
    // 이 대화상자 안의 돈은 그 항목의 통화로 적는다
    function money(v, rev) { return backend.wonIn(v, dlg.currency, backend.uiRev) }
    // 고르는 통화를 바꿨다 — 두 환율을 다 알면 금액·지원금도 그 통화로 환산한다
    function changeCurrency(c) {
        var from = backend.rateOf(dlg.currency), to = backend.rateOf(c || "")
        if (from > 0 && to > 0) {
            var f = from / to
            dlg.amount = Math.round(dlg.amount * f * 100) / 100
            dlg.support = Math.round(dlg.support * f * 100) / 100
        }
        setItemCurrency(c)
    }
    function setItemCurrency(c) {
        dlg.currency = c || ""
        curBox.currentIndex = Math.max(0, curBox.indexOfValue(dlg.currency))
        var r = dlg.currency ? backend.rateOf(dlg.currency) : 0
        rateField.text = r > 0 ? String(r) : ""
    }
    // 주거 형태별 입력 안내 (금액 이름, 월세 사용 여부, 반환 가능 여부)
    readonly property var houseInfo: backend.housingInfo(housingType)
    // 대출 상환 미리보기 (원금·이율·방식·기간이 바뀌면 다시 계산)
    readonly property var loanInfo: backend.loanPreview(amount, rate, repayMethod, startDate, endDate, monthlyRepayRate, currency)

    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    width: 500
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

    // 중도 상환 목록 (팝업 안에서만 쓰는 임시 모델)
    ListModel { id: repModel }

    function repaymentsJson() {
        var arr = []
        for (var i = 0; i < repModel.count; i++) {
            var r = repModel.get(i)
            arr.push({ date: r.date, amount: parseFloat(String(r.amount).replace(/,/g, "")) || 0 })
        }
        return JSON.stringify(arr)
    }
    function loadRepayments(list) {
        repModel.clear()
        if (!list) return
        for (var i = 0; i < list.length; i++)
            repModel.append({ date: String(list[i].date || ""), amount: Number(list[i].amount || 0) })
    }

    function openForAdd() {
        editRow = -1
        nameField.text = ""
        setCategory(0)            // 현금
        amount = 0
        rate = 0
        startDate = backend.basisDate
        endDate = ""
        onceDate = ""
        every = 0
        payDay = 0
        setLedgerCategory("")
        afterTax = dlg.info.hasInterest === true   // 분류를 바꾸면 그때 다시 잡는다
        compound = false
        principalCheck.checked = true
        monthlyRepayRate = 0
        setRepayMethod("bullet")
        setHousingType("jeonse")
        monthly = 0
        growth = 0
        support = 0
        locked = false
        assetCheck.checked = false
        // 새 항목은 지금 펴 둔 장에 ('전체' 를 보고 있으면 첫 장)
        setPage(backend.activePage || backend.pages[0])
        setItemCurrency("")
        repModel.clear()
        open(); nameField.forceActiveFocus()
    }
    function setHousingType(v) {
        dlg.housingType = v || "jeonse"
        houseBox.currentIndex = Math.max(0, houseBox.indexOfValue(dlg.housingType))
    }
    function setRepayMethod(v) {
        dlg.repayMethod = v || "bullet"
        methodBox.currentIndex = Math.max(0, methodBox.indexOfValue(dlg.repayMethod))
    }
    function openForEdit(row, name, catIndex, amount, rate, includePrincipal, startDate, endDate, repayments,
                         monthlyRepayRate, repayMethod, housingType, monthly, growth, support, locked, every,
                         ledgerCategory, afterTax, compound, payDay, asAsset, page) {
        editRow = row
        nameField.text = name
        setCategory(catIndex)
        dlg.amount = amount
        dlg.rate = rate
        dlg.startDate = startDate || backend.basisDate
        dlg.endDate = endDate || ""
        dlg.onceDate = startDate || ""
        principalCheck.checked = includePrincipal
        dlg.monthlyRepayRate = monthlyRepayRate || 0
        setRepayMethod(repayMethod)
        setHousingType(housingType)
        dlg.monthly = monthly || 0
        dlg.growth = growth || 0
        dlg.support = support || 0
        dlg.locked = locked === true
        dlg.every = every || 0
        dlg.payDay = payDay || 0
        setLedgerCategory(ledgerCategory || "")
        dlg.afterTax = afterTax === true
        dlg.compound = compound === true
        assetCheck.checked = asAsset === true
        setPage(page || backend.pages[0])
        setItemCurrency(backend.itemCurrency(row))
        loadRepayments(repayments)
        open(); nameField.forceActiveFocus()
    }
    function setPage(p) {
        // ComboBox 의 indexOfValue 는 valueRole 이 있어야 돈다 (여기 모델은 그냥
        // 문자열 목록이다). 그래서 목록에서 직접 찾는다.
        dlg.page = p || backend.pages[0]
        var list = backend.pages
        var i = -1
        for (var k = 0; k < list.length; k++)
            if (list[k] === dlg.page) { i = k; break }
        pageBox.currentIndex = i >= 0 ? i : 0
    }

    // 가계부 분류는 '자동' 을 포함한 목록에서 고른다
    function setLedgerCategory(c) {
        dlg.ledgerCategory = c || ""
        var i = ledgerCatBox.indexOfValue(dlg.ledgerCategory)
        ledgerCatBox.currentIndex = i >= 0 ? i : 0
    }

    function datesValid() {
        if (dlg.info.dateMode === "range" && !(startField.valid && endField.valid)) return false
        if (dlg.info.dateMode === "once" && !onceField.valid) return false
        if (returnField.visible && !returnField.valid) return false
        if (dlg.info.isLoan && dlg.loanInfo.needsEnd) return false      // 원금·원리금 균등은 만기 필요
        return true
    }
    function submit() {
        if (!datesValid()) return
        var sd = dlg.info.dateMode === "range" ? startDate : (dlg.info.dateMode === "once" ? onceDate : "")
        var returnable = dlg.info.isHousing ? dlg.houseInfo.returnable : dlg.info.returnable
        var repeating = dlg.canRepeat && dlg.every > 0
        var ed = (dlg.info.dateMode === "range" || returnable || repeating) ? endDate : ""
        var ht = dlg.info.isHousing ? dlg.housingType : ""
        var mo = 0            // 주거의 월세 칸은 없앴다 (월세 분류로 따로 넣는다)
        var gr = dlg.info.usesGrowth ? dlg.growth : 0
        var sp = dlg.info.usesSupport ? dlg.support : 0
        var lk = dlg.info.canLock ? dlg.locked : false
        var method = dlg.info.isLoan ? dlg.repayMethod : ""
        var mr = (dlg.info.isLoan && dlg.repayMethod === "rate") ? monthlyRepayRate : 0
        var asset = dlg.info.canBeAsset === true && assetCheck.checked
        if (dlg.currency !== "" && dlg.rateValue > 0 && dlg.rateValue !== backend.rateOf(dlg.currency))
            backend.setRate(dlg.currency, dlg.rateValue)
        // 장은 숫자와 상관이 없어서 따로 옮긴다 (addItem/updateItem 은 건드리지 않는다)
        if (editRow < 0)
            backend.addItem(nameField.text, dlg.catIndexNow(), amount, rate, principalCheck.checked, sd, ed, repaymentsJson(), mr, method, ht, mo, gr, sp, lk, repeating ? dlg.every : 0, dlg.ledgerCategory, dlg.afterTax, dlg.compound,
                           dlg.info.usesPayDay ? dlg.payDay : 0, asset, dlg.currency)
        else
            backend.updateItem(editRow, nameField.text, dlg.catIndexNow(), amount, rate, principalCheck.checked, sd, ed, repaymentsJson(), mr, method, ht, mo, gr, sp, lk, repeating ? dlg.every : 0, dlg.ledgerCategory, dlg.afterTax, dlg.compound,
                               dlg.info.usesPayDay ? dlg.payDay : 0, asset, dlg.currency)
        backend.setItemPage(editRow < 0 ? backend.itemCount - 1 : editRow, dlg.page)
        close()
    }

    contentItem: Flickable {
        implicitWidth: col.implicitWidth
        implicitHeight: Math.min(col.implicitHeight, Overlay.overlay ? Overlay.overlay.height - 120 : 600)
        contentHeight: col.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
            id: col
            width: parent.width
            spacing: 12

            Text {
                text: dlg.editRow < 0 ? qsTr("항목 추가") : qsTr("항목 수정")
                color: Theme.text; font.pixelSize: 18; font.bold: true
            }

            TextField {
                id: nameField
                Layout.fillWidth: true
                placeholderText: qsTr("이름 (비우면 분류명 사용)")
                onAccepted: dlg.submit()
            }

            ComboBox {
                id: catBox
                objectName: "itemCategory"
                Layout.fillWidth: true
                // 1차(주거·생활…) 머리줄을 얹은 두 단 목록. valueRole 이 분류 번호다
                // 보이는 이름(label·group)만 옮긴다 — index(분류 번호)는 그대로
                model: backend.categoryChoices().map(function (c) {
                    return { index: c.index, first: c.first,
                             label: backend.tr(c.label, backend.uiRev),
                             group: backend.tr(c.group, backend.uiRev) }
                })
                textRole: "label"
                valueRole: "index"
                delegate: CategoryItem { box: catBox }
                onCurrentIndexChanged: {
                    dlg.info = backend.categoryInfo(dlg.catIndexNow())
                    // 새로 넣는 예금·적금은 세후가 기본 (대부분 세금을 뗀다).
                    // 고치는 중일 때는 사람이 정해 둔 값을 건드리지 않는다.
                    if (dlg.editRow < 0)
                        dlg.afterTax = dlg.info.hasInterest === true
                }
            }
            Text {
                text: backend.tr(dlg.info.hint, backend.uiRev)
                color: Theme.textDim; font.pixelSize: 12
                wrapMode: Text.Wrap
                Layout.fillWidth: true
            }

            // ── 1년에 한 번 나가는 돈이면 ──
            // 매달 나가는 분류(고정 지출·관리비…)로 적으면 달마다 나가는 셈이 된다.
            // 여기서 한 번에 '일시 지출 + 해마다' 로 옮겨 준다.
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                // 매달 오가는 분류에서만 (적금은 빼고 — 1년에 한 번 붓는 적금은 없다)
                visible: dlg.info.usesPayDay === true && dlg.info.canLock !== true
                Text {
                    Layout.fillWidth: true
                    text: dlg.info.flow === "income"
                          ? qsTr("1년에 한 번 들어오는 돈인가요?")
                          : qsTr("자동차 보험·자동차세처럼 1년에 한 번 내는 돈인가요?")
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
                }
                Button {
                    objectName: "makeYearlyButton"
                    text: qsTr("해마다로 바꾸기")
                    flat: true; leftPadding: 10; rightPadding: 10
                    Material.foreground: Theme.accent
                    onClicked: dlg.makeYearly()
                    ToolTip.visible: hovered; ToolTip.delay: 500
                    ToolTip.text: qsTr("분류를 '일시 지출' 로 옮기고 되풀이를 '해마다' 로 맞춥니다")
                }
            }

            // ── 어느 장에 둘지 ──
            // 장은 항목이 많아졌을 때 나눠 담는 묶음이다. 어느 장에 있든
            // 요약·그래프는 모든 장을 함께 세므로 숫자는 바뀌지 않는다.
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                visible: pageBox.model.length > 1
                Text { text: qsTr("장"); color: Theme.textDim; font.pixelSize: 12 }
                ComboBox {
                    id: pageBox
                    objectName: "itemPage"
                    Layout.preferredWidth: 180
                    model: backend.pages
                    displayText: backend.shown(currentText, backend.uiRev)   // 값은 원래 이름 그대로
                    onActivated: dlg.page = pageBox.currentText
                }
                Text {
                    Layout.fillWidth: true
                    text: qsTr("나눠 담는 묶음일 뿐이라 숫자는 바뀌지 않습니다")
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
                }
            }

            // ── 가계부에서는 어느 분류로 볼지 ──
            // 계획의 분류(11가지)와 가계부의 분류는 체계가 달라서, 그 짝을 여기서 정한다.
            // '계획에서 가져오기' 와 '분류별 계획 대비 실적' 이 이 값을 쓴다.
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                visible: ledgerCatBox.model.length > 1
                Text { text: qsTr("가계부 분류"); color: Theme.textDim; font.pixelSize: 12 }
                ComboBox {
                    id: ledgerCatBox
                    objectName: "itemLedgerCategory"
                    Layout.fillWidth: true
                    model: (backend.itemCount, catBox.currentIndex,
                            backend.ledgerCategoryChoices(dlg.catIndexNow()).map(function (c) {
                                return { value: c.value, label: backend.tr(c.label, backend.uiRev) }
                            }))
                    textRole: "label"
                    valueRole: "value"
                    onActivated: dlg.ledgerCategory = String(currentValue)
                    ToolTip.visible: hovered; ToolTip.delay: 600
                    ToolTip.text: qsTr("가계부에 기록하거나 '분류별 계획 대비' 로 견줄 때 쓰는 분류입니다")
                }
            }

            // ── 이자 (예금 · 적금) ──
            ColumnLayout {
                Layout.fillWidth: true
                visible: dlg.info.hasInterest === true && dlg.rate > 0
                spacing: 2

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    CheckBox {
                        objectName: "itemAfterTax"
                        text: qsTr("이자소득세 %1% 떼기").arg(dlg.info.taxRate || 15.4)
                        checked: dlg.afterTax
                        onToggled: dlg.afterTax = checked
                    }
                    CheckBox {
                        objectName: "itemCompound"
                        text: qsTr("복리로 굴리기")
                        checked: dlg.compound
                        onToggled: dlg.compound = checked
                    }
                    Item { Layout.fillWidth: true }
                }
                Text {
                    Layout.fillWidth: true
                    text: (dlg.afterTax ? qsTr("이자에서 세금을 뗍니다. 청년도약계좌·ISA 같은 비과세 상품이면 끄세요.")
                                        : qsTr("세금을 떼지 않습니다 (비과세 상품)."))
                          + "  " + (dlg.compound ? qsTr("이자가 이자를 낳습니다 (월복리).")
                                                 : qsTr("이자는 원금에만 붙습니다 (단리). 은행 적금은 보통 단리입니다."))
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
                }
            }

            // ── 주거 형태 (전세 / 반전세 / 월세 / 매매) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: dlg.info.isHousing

                Text { text: qsTr("주거 형태"); color: Theme.text; font.pixelSize: 13; font.bold: true }
                ComboBox {
                    id: houseBox
                    objectName: "housingBox"
                    Layout.fillWidth: true
                    model: backend.housingTypes.map(function (h) {
                        return { value: h.value, label: backend.tr(h.label, backend.uiRev) }
                    })
                    textRole: "label"
                    valueRole: "value"
                    onActivated: dlg.housingType = houseBox.currentValue
                }
                Text {
                    text: backend.tr(dlg.houseInfo.hint, backend.uiRev)
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap; Layout.fillWidth: true
                }
            }

            SliderInput {
                objectName: "amountInput"
                label: backend.tr(dlg.info.isHousing ? dlg.houseInfo.amountLabel : dlg.info.amountLabel,
                                  backend.uiRev)
                value: dlg.amount
                from: 0; to: 1000000000; stepSize: 100000
                money: true
                suffix: dlg.unitText
                onEdited: (v) => dlg.amount = v
            }

            // ── 통화 (이 항목만) ──
            // 해외에서 받는 급여처럼 다른 통화로 오가는 돈. 계산은 기준 통화로 바꿔서 한다.
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Text { text: qsTr("통화"); color: Theme.textDim; font.pixelSize: 12 }
                ComboBox {
                    id: curBox
                    objectName: "itemCurrency"
                    Layout.preferredWidth: 170
                    textRole: "t"
                    valueRole: "v"
                    model: {
                        var base = backend.currency
                        var out = [{ v: "", t: qsTr("기준 통화 (%1)").arg(base) }]
                        var l = backend.currencies
                        for (var i = 0; i < l.length; i++)
                            if (l[i].code !== base) out.push({ v: l[i].code, t: l[i].code + "  " + l[i].symbol })
                        return out
                    }
                    onActivated: dlg.changeCurrency(curBox.currentValue)
                }
                Text {
                    visible: dlg.currency !== ""
                    text: "1 " + dlg.currency + " ="
                    color: Theme.textDim; font.pixelSize: 12
                }
                TextField {
                    id: rateField
                    objectName: "itemRate"
                    visible: dlg.currency !== ""
                    Layout.preferredWidth: 110
                    horizontalAlignment: Text.AlignRight
                    placeholderText: qsTr("환율")
                    validator: RegularExpressionValidator { regularExpression: /^[0-9]*([.,][0-9]{0,4})?$/ }
                }
                Text {
                    visible: dlg.currency !== ""
                    text: backend.currencyUnit
                    color: Theme.textDim; font.pixelSize: 12
                }
                Text {
                    Layout.fillWidth: true
                    visible: dlg.currency !== ""
                    text: dlg.rateValue > 0
                          ? qsTr("≈ %1  ·  계산은 기준 통화로 바꿔서 합니다")
                            .arg(backend.won(dlg.amount * dlg.rateValue, backend.uiRev))
                          : qsTr("환율을 넣어야 계산에 들어갑니다")
                    color: dlg.rateValue > 0 ? Theme.textDim : Theme.yellow
                    font.pixelSize: 11; wrapMode: Text.Wrap
                }
            }

            // ── 매달 며칠에 오가는가 ──
            // 자본금 계산은 달 단위라 숫자는 안 바뀐다. 가계부에 적을 때 이 날짜를 쓴다.
            RowLayout {
                Layout.fillWidth: true
                visible: dlg.info.usesPayDay === true
                spacing: 8
                Text {
                    text: dlg.info.flow === "income" ? qsTr("받는 날") : qsTr("나가는 날")
                    color: Theme.textDim; font.pixelSize: 12
                }
                ComboBox {
                    id: payDayBox
                    objectName: "itemPayDay"
                    Layout.preferredWidth: 130
                    model: {
                        var out = [{ v: 0, t: qsTr("정하지 않음") }]
                        for (var d = 1; d <= 31; d++) out.push({ v: d, t: qsTr("%1일").arg(d) })
                        return out
                    }
                    textRole: "t"
                    valueRole: "v"
                    currentIndex: dlg.payDay
                    onActivated: dlg.payDay = payDayBox.currentValue
                }
                Text {
                    Layout.fillWidth: true
                    // 29·30·31일은 없는 달이 있다 — 그럴 때는 말일로 당겨 적는다
                    // (ledger.same_day_in). 고르고 나서야 알면 늦으니 미리 알려 준다.
                    text: dlg.payDay >= 29
                          ? qsTr("그 날이 없는 달(2월 등)에는 말일에 들어갑니다. 계산은 달 단위라 그대로입니다")
                          : qsTr("가계부에 적을 때 이 날짜로 들어갑니다 (계산은 달 단위라 그대로입니다)")
                    color: Theme.textDim; font.pixelSize: 11
                    wrapMode: Text.Wrap
                }
            }

            // ── 월 지원금 (청년도약계좌처럼 남이 보태 주는 돈) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                visible: dlg.info.usesSupport

                SliderInput {
                    objectName: "supportInput"
                    label: qsTr("월 지원금")
                    value: dlg.support
                    from: 0; to: 2000000; stepSize: 10000
                    money: true
                    suffix: dlg.unitText
                    onEdited: (v) => dlg.support = v
                }
                Text {
                    text: dlg.support > 0
                          ? qsTr("내 돈 %1 + 지원 %2 = 매달 %3 이 쌓입니다. 나가는 돈은 내 돈뿐이라 지원금만큼 순 자본이 늘어납니다.")
                            .arg(dlg.money(dlg.amount, backend.uiRev))
                            .arg(dlg.money(dlg.support, backend.uiRev))
                            .arg(dlg.money(dlg.amount + dlg.support, backend.uiRev))
                          : qsTr("청년도약계좌처럼 정부·회사가 보태 주는 돈이 있으면 넣으세요. 통장에는 쌓이지만 내 지갑에서는 안 나갑니다.")
                    color: dlg.support > 0 ? Theme.green : Theme.textDim
                    font.pixelSize: 11; wrapMode: Text.Wrap
                    Layout.fillWidth: true; Layout.preferredWidth: 1
                }
            }

            // ── 만기 전까지 묶인 돈 (적금) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                visible: dlg.info.canLock

                CheckBox {
                    objectName: "lockedCheck"
                    text: qsTr("만기 전까지는 못 쓰는 돈")
                    checked: dlg.locked
                    onToggled: dlg.locked = checked
                }
                Text {
                    text: !dlg.locked
                          ? qsTr("켜면 만기가 될 때까지 보유 자금·순 자본·목표에서 빼고, 만기에 한꺼번에 들어오는 것으로 봅니다.")
                          : (endField.value === "" || !endField.valid)
                            ? qsTr("⚠ 만기(종료일)를 넣어야 묶임이 적용됩니다.")
                            : qsTr("만기까지 목표 바에 '만기에 받을 적금' 으로 따로 표시됩니다.")
                    color: dlg.locked && (endField.value === "" || !endField.valid) ? Theme.yellow : Theme.textDim
                    font.pixelSize: 11; wrapMode: Text.Wrap
                    Layout.fillWidth: true; Layout.preferredWidth: 1
                    Layout.bottomMargin: 4
                }
            }

            // ── 해마다 오르는 금액 (급여 인상, 물가·월세 인상) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                visible: dlg.info.usesGrowth

                SliderInput {
                    objectName: "growthInput"
                    label: qsTr("연 상승률")
                    value: dlg.growth
                    from: 0; to: 20; stepSize: 0.5
                    decimals: 1
                    suffix: "%"
                    onEdited: (v) => dlg.growth = v
                }
                Text {
                    readonly property var gp: backend.growthPreview(dlg.amount, dlg.growth, 3, dlg.currency)
                    text: dlg.growth > 0
                          ? qsTr("1년마다 한 번씩 오릅니다.  %1").arg(gp.text)
                          : qsTr("해마다 오르는 돈이면 상승률을 넣으세요 (급여 인상, 물가·월세 인상)")
                    color: dlg.growth > 0 ? Theme.green : Theme.textDim
                    font.pixelSize: 11; wrapMode: Text.Wrap
                    Layout.fillWidth: true; Layout.preferredWidth: 1
                }
            }

            // ── 지출/수입 시점 (보증금 / 일시 지출 / 일시 수입) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: dlg.info.dateMode === "once"

                Text {
                    // onceWord 는 flow 에서 나온 '수입'/'지출' 이라 문장째 고른다
                    text: dlg.info.isHousing ? qsTr("계약 기간")
                        : dlg.info.flow === "income" ? qsTr("수입 시점") : qsTr("지출 시점")
                    color: Theme.text; font.pixelSize: 13; font.bold: true
                }
                DateField {
                    id: onceField
                    Layout.fillWidth: true
                    label: dlg.info.isHousing ? (dlg.housingType === "buy" ? qsTr("잔금일") : qsTr("입주일"))
                         : dlg.info.flow === "income" ? qsTr("수입일") : qsTr("지출일")
                    placeholder: qsTr("%1 (비우면 기준일)").arg(label)
                    value: dlg.onceDate
                    optional: true
                    onEdited: (v) => dlg.onceDate = v
                }
                DateField {
                    id: returnField
                    Layout.fillWidth: true
                    visible: dlg.info.isHousing ? dlg.houseInfo.returnable : dlg.info.returnable
                    label: dlg.info.isHousing ? qsTr("계약 만기") : qsTr("반환일")
                    placeholder: qsTr("%1 (비우면 계속)").arg(label)
                    value: dlg.endDate
                    optional: true
                    onEdited: (v) => dlg.endDate = v
                }
                Text {
                    visible: returnField.visible
                    // 자산으로 보면 보증금은 애초에 순 자본을 떠난 적이 없다 —
                    // 그 경우 '다시 들어온다' 는 말은 틀린 안내다.
                    text: assetCheck.checked
                          ? qsTr("계약이 끝나 보증금을 돌려받는 달입니다. 자산으로 보고 있으므로 그 달에 보증금이 현금으로 바뀔 뿐, 순 자본은 그대로입니다.")
                          : qsTr("계약이 끝나 보증금을 돌려받는 달입니다. 그 달부터 순 자본에 다시 들어옵니다.")
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap; Layout.fillWidth: true
                }
                Text {
                    visible: !dlg.info.isHousing
                    text: dlg.info.flow === "income"
                          ? qsTr("비우면 기준일 %1 에 들어옵니다. 날짜를 넣으면 그 달에 순 자본이 늘어납니다.").arg(backend.basisDate)
                          : qsTr("비우면 기준일 %1 에 나갑니다. 날짜를 넣으면 그 달에 순 자본이 줄어듭니다.").arg(backend.basisDate)
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap; Layout.fillWidth: true
                }

                // ── 되풀이 (자동차세·보험 연납처럼 한 달 주기가 아닌 돈) ──
                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    visible: dlg.canRepeat
                    spacing: 6

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: qsTr("되풀이"); color: Theme.text; font.pixelSize: 13; font.bold: true }
                        Text {
                            text: qsTr("(자동차 보험처럼 1년에 한 번)")
                            color: Theme.textDim; font.pixelSize: 11
                        }
                        Item { width: 6 }
                        Repeater {
                            model: [{ v: 0, t: qsTr("한 번만") }, { v: 3, t: qsTr("분기") },
                                    { v: 6, t: qsTr("반년") }, { v: 12, t: qsTr("해마다") }]
                            delegate: Rectangle {
                                required property var modelData
                                readonly property bool on: dlg.every === modelData.v
                                width: 60; height: 26; radius: 13
                                color: on ? Theme.accent : "transparent"
                                border.color: on ? Theme.accent : Theme.cardBorder
                                TapHandler { onTapped: dlg.every = modelData.v }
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

                    DateField {
                        id: repeatEndField
                        objectName: "repeatEnd"
                        Layout.fillWidth: true
                        visible: dlg.every > 0
                        label: qsTr("되풀이 끝")
                        placeholder: qsTr("되풀이 끝 (비우면 계속)")
                        value: dlg.endDate
                        optional: true
                        onEdited: (v) => dlg.endDate = v
                    }
                    Text {
                        Layout.fillWidth: true
                        visible: dlg.every > 0
                        text: dlg.every === 12
                              ? qsTr("같은 날짜로 해마다 되풀이됩니다 (자동차세·보험 연납처럼). 기간 안에 들어오는 횟수만큼 더해집니다.")
                              : qsTr("같은 날짜로 %1개월마다 되풀이됩니다 (자동차세·보험 연납처럼). 기간 안에 들어오는 횟수만큼 더해집니다.").arg(dlg.every)
                        color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
                    }
                }
            }

            // ── 적용 기간 (대출 / 월세 / 관리비 / 고정 지출 / 월 수입) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: dlg.info.dateMode === "range"

                Text { text: qsTr("적용 기간"); color: Theme.text; font.pixelSize: 13; font.bold: true }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    DateField {
                        id: startField
                        Layout.fillWidth: true
                        label: qsTr("시작일")
                        value: dlg.startDate
                        onEdited: (v) => dlg.startDate = v
                    }
                    Text { text: "~"; color: Theme.textDim; Layout.alignment: Qt.AlignVCenter }
                    DateField {
                        id: endField
                        Layout.fillWidth: true
                        label: qsTr("종료일")
                        value: dlg.endDate
                        optional: true
                        onEdited: (v) => dlg.endDate = v
                    }
                }
                Text {
                    // 적금은 '비우면 계속' 이 거의 늘 실수다 — 만기가 없으면 납입이
                    // 계획 끝까지 월 지출로 깔려 순 자본이 낮게 나온다.
                    readonly property bool savingNoEnd: dlg.info.isSaving && dlg.endDate.trim() === ""
                    readonly property bool loanNeedsEnd: dlg.info.isLoan && dlg.loanInfo.needsEnd
                    text: loanNeedsEnd
                          ? qsTr("기준일 %1 을 0개월로 계산합니다. 이 상환 방식은 종료일(만기)이 있어야 합니다.").arg(backend.basisDate)
                          : savingNoEnd
                            ? qsTr("⚠ 만기(종료일)를 비우면 납입이 계획 끝까지 계속 나갑니다 — 월 지출에서 빠지지 않아 순 자본이 실제보다 낮게 나옵니다. 적금 만기를 넣어 주세요.")
                            : qsTr("기준일 %1 을 0개월로 계산합니다. 종료일을 비우면 기간 끝까지 계속 적용됩니다.").arg(backend.basisDate)
                    color: (loanNeedsEnd || savingNoEnd) ? Theme.yellow : Theme.textDim
                    font.pixelSize: 11; wrapMode: Text.Wrap; Layout.fillWidth: true
                }
            }

            // ── 이율 (대출 / 예금) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 8
                visible: dlg.info.usesRate

                SliderInput {
                    label: qsTr("연이율")
                    value: dlg.rate
                    from: 0; to: 20; stepSize: 0.1; decimals: 1
                    suffix: "%"
                    fieldWidth: 90
                    onEdited: (v) => dlg.rate = v
                }
                Text {
                    // 적금은 매달 쌓이는 돈에 붙으므로 '잔액 × 이율' 이 아니다
                    text: dlg.info.usesSupport
                          ? qsTr("이자는 넣은 달수만큼 붙습니다 (첫 회차가 가장 오래, 마지막 회차는 한 달)")
                            + (dlg.compound ? qsTr(" · 월복리") : "") + (dlg.afterTax ? qsTr(" · 세후") : "")
                          : qsTr("월 이자: %1").arg(dlg.money(backend.monthlyInterest(dlg.amount, dlg.rate)
                                                     * (dlg.afterTax ? 1 - (dlg.info.taxRate || 15.4) / 100 : 1), backend.uiRev))
                            + (dlg.afterTax ? qsTr(" (세후)") : "")
                            + (dlg.compound ? qsTr("  ·  복리라 이자를 빼지 않고 예금에 쌓습니다") : "")
                    color: Theme.textDim; font.pixelSize: 12
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true; Layout.preferredWidth: 1
                }
                CheckBox {
                    id: principalCheck
                    visible: dlg.info.isLoan
                    text: qsTr("대출 원금을 보유 자금에 포함")
                }
                // 보증금·매매가는 쓴 돈이 아니라 맡겨 둔 돈이다. 켜면 보유 자금에
                // 그대로 남아 순 자본이 그만큼 오른다 (돌려받을 때도 튀지 않는다).
                CheckBox {
                    id: assetCheck
                    objectName: "assetCheck"
                    visible: dlg.info.canBeAsset === true
                    text: dlg.housingType === "buy"
                          ? qsTr("집값을 자산으로 보아 순 자본에 포함")
                          : qsTr("보증금을 자산으로 보아 순 자본에 포함")
                }
                Text {
                    visible: assetCheck.visible
                    Layout.fillWidth: true; Layout.preferredWidth: 1
                    text: assetCheck.checked
                          ? qsTr("맡겨 둔 동안 순 자본에 그대로 남습니다 (현금이 보증금으로 모양만 바뀝니다). 돌려받는 달에도 순 자본은 그대로입니다.")
                          : qsTr("끄면 맡기는 순간 순 자본에서 빠지고, 반환일에 다시 들어옵니다 (예전과 같습니다).")
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap
                }
            }

            // ── 상환 방식 (대출) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: dlg.info.isLoan

                Text { text: qsTr("상환 방식"); color: Theme.text; font.pixelSize: 13; font.bold: true }
                ComboBox {
                    id: methodBox
                    Layout.fillWidth: true
                    model: backend.repayMethods.map(function (m) {
                        return { value: m.value, label: backend.tr(m.label, backend.uiRev) }
                    })
                    textRole: "label"
                    valueRole: "value"
                    onActivated: dlg.repayMethod = methodBox.currentValue
                }
                SliderInput {
                    visible: dlg.repayMethod === "rate"
                    label: qsTr("매달 원금의")
                    value: dlg.monthlyRepayRate
                    from: 0; to: 10; stepSize: 0.1; decimals: 1
                    suffix: "%"
                    fieldWidth: 90
                    onEdited: (v) => dlg.monthlyRepayRate = v
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: previewText.implicitHeight + 16
                    radius: 8
                    color: dlg.loanInfo.needsEnd ? Theme.redSoft : Theme.row
                    border.color: dlg.loanInfo.needsEnd ? Theme.yellow : Theme.cardBorder
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    Text {
                        id: previewText
                        anchors { fill: parent; margins: 8 }
                        wrapMode: Text.Wrap
                        verticalAlignment: Text.AlignVCenter
                        color: dlg.loanInfo.needsEnd ? Theme.yellow : Theme.textDim
                        font.pixelSize: 12
                        text: dlg.loanInfo.text
                    }
                }
                Text {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    color: Theme.textDim; font.pixelSize: 11
                    text: dlg.repayMethod === "bullet" ? qsTr("기간 동안 이자만 내고 만기에 원금을 한 번에 갚습니다.")
                        : dlg.repayMethod === "equal_principal" ? qsTr("매달 같은 원금을 갚아 잔액이 일정하게 줄고, 이자가 줄어 상환액도 매달 줄어듭니다.")
                        : dlg.repayMethod === "equal_payment" ? qsTr("매달 내는 돈이 같습니다. 은행 대출에서 가장 흔한 방식입니다.")
                        : qsTr("원금의 일정 비율을 매달 갚습니다. 만기가 없어도 됩니다.")
                }
            }

            // ── 중도 상환 (대출) ──
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: dlg.info.isLoan

                RowLayout {
                    Layout.fillWidth: true
                    Text { text: qsTr("중도 상환"); color: Theme.text; font.pixelSize: 13; font.bold: true }
                    Text {
                        visible: repModel.count > 0
                        text: qsTr("%1건").arg(repModel.count)
                        color: Theme.textDim; font.pixelSize: 12
                    }
                    Item { Layout.fillWidth: true }
                    Button {
                        text: qsTr("＋ 상환 추가")
                        flat: true
                        leftPadding: 10; rightPadding: 10
                        onClicked: repModel.append({ date: dlg.startDate || backend.basisDate, amount: 0 })
                    }
                }

                Text {
                    visible: repModel.count === 0
                    text: qsTr("상환 일정이 없습니다. 상환하면 그 달부터 잔액이 줄어 이자가 감소합니다.")
                    color: Theme.textDim; font.pixelSize: 11; wrapMode: Text.Wrap; Layout.fillWidth: true
                }

                Repeater {
                    model: repModel
                    delegate: Rectangle {
                        id: repRow
                        required property int index
                        required property var model
                        Layout.fillWidth: true
                        height: 64; radius: 8
                        color: Theme.row; border.color: Theme.cardBorder

                        // 등장 애니메이션
                        opacity: 0; Component.onCompleted: opacity = 1
                        Behavior on opacity { NumberAnimation { duration: Theme.normal } }

                        RowLayout {
                            anchors { fill: parent; leftMargin: 10; rightMargin: 6 }
                            spacing: 8
                            DateField {
                                Layout.fillWidth: false
                                Layout.preferredWidth: 160
                                label: qsTr("상환일")
                                value: repRow.model.date
                                onEdited: (v) => repModel.setProperty(repRow.index, "date", v)
                            }
                            TextField {
                                Layout.fillWidth: true
                                implicitHeight: 40
                                topPadding: 8; bottomPadding: 8
                                font.pixelSize: 14
                                horizontalAlignment: Text.AlignRight
                                placeholderText: qsTr("상환액")
                                validator: RegularExpressionValidator { regularExpression: /[0-9,]*/ }
                                text: Number(repRow.model.amount).toLocaleString(Qt.locale("en_US"), "f", 0)
                                onTextEdited: {
                                    var raw = text.replace(/,/g, "")
                                    var n = parseInt(raw)
                                    if (!isNaN(n)) {
                                        var f = n.toLocaleString(Qt.locale("en_US"), "f", 0)
                                        if (f !== text) { text = f; cursorPosition = text.length }
                                    }
                                }
                                onEditingFinished: repModel.setProperty(repRow.index, "amount", parseFloat(text.replace(/,/g, "")) || 0)
                            }
                            Text { text: dlg.unitText; color: Theme.textDim }
                            ToolButton {
                                text: "✕"; implicitWidth: 32
                                Material.foreground: Theme.red
                                onClicked: repModel.remove(repRow.index)
                            }
                        }
                    }
                }

                Text {
                    visible: repModel.count > 0
                    text: {
                        var total = 0
                        for (var i = 0; i < repModel.count; i++) total += Number(repModel.get(i).amount) || 0
                        return qsTr("상환 합계 %1  →  잔액 %2").arg(dlg.money(total, backend.uiRev))
                                                             .arg(dlg.money(Math.max(0, dlg.amount - total), backend.uiRev))
                    }
                    color: Theme.textDim; font.pixelSize: 12
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignRight
                spacing: 8
                Button { text: qsTr("취소"); flat: true; onClicked: dlg.close() }
                Button {
                    text: dlg.editRow < 0 ? qsTr("추가") : qsTr("저장")
                    highlighted: true
                    enabled: dlg.datesValid()
                    onClicked: dlg.submit()
                }
            }
        }
    }
}
