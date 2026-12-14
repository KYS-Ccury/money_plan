# Changelog / 바뀐 것

All notable changes are recorded here, newest first. Each release is written
twice: **English** first, **한국어** second.

The version lives in `capital_calc/__init__.py` (`__version__`) and is shown next
to the app title. Bump the **minor** digit when behaviour is added, the **patch**
digit when only bugs are fixed, and add a section here in the same commit —
`tests/test_backend.py::test_version_and_changelog_agree` fails if the two drift
apart.

판 번호는 `capital_calc/__init__.py` 의 `__version__` 이고 앱 제목 옆에 보입니다.
기능이 늘면 가운데 자리, 버그만 고치면 끝자리를 올리고 **같은 커밋에서** 이 문서에
한 칸을 더합니다 — 어긋나면 위 테스트가 깨집니다.

---

## 0.30.0 — 2026-12-09

The Store build starts again, and the app asks — once in a while — for a Store
rating.

스토어로 깐 앱이 다시 켜지고, 가끔 스토어 별점을 부탁합니다.

### Fixed

- The Store (MSIX) install closed half a second after launch with no window and
  exit code 1. `QQmlApplicationEngine` failed to import `QtQuick.Controls` because
  `_internal/PySide6/qml/QtQuick/Controls/Material/qtquickcontrols2materialstyleplugin.dll`
  could not load its dependency `Qt6QuickControls2Material.dll` ("The specified
  module could not be found"). That DLL sits in `_internal/PySide6/`; a normal
  run finds it because PySide6 prepends its folder to `PATH`, but a packaged app's
  DLL search ignores `PATH`. The same files extracted to any other folder started
  fine, which is why the bundled build never showed it. `main.py` now calls
  `_let_packaged_app_find_qt_dlls()` before importing PySide6: when frozen on
  Windows it sets `SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_DEFAULT_DIRS)` and
  adds `_internal` and `_internal/PySide6` with `os.add_dll_directory()` (handles
  kept in `_DLL_DIRS`). Running from source is unchanged.

### Added

- Rating prompt (`qml/ReviewDialog.qml`). Only in the Store build
  (`store_installed()`: frozen and the exe lives under `\WindowsApps\`), and only
  once the app has been opened 5 times over at least 7 days
  (`review_due()`, `REVIEW_MIN_LAUNCHES` / `REVIEW_MIN_DAYS`). `Backend.noteLaunch()`
  counts launches in the window ini (`review/launches`, `review/first`); `main.py`
  opens the dialog 4 s after start via `Main.qml`'s `openReviewPrompt()`.
  "Rate" opens `ms-windows-store://review/?ProductId=9NFQ00QTZSWL`
  (`Backend.reviewUrl`) and never asks again; "Don't ask again" stops it; "Later"
  — or closing the dialog — asks again after 10 more launches
  (`REVIEW_LATER_LAUNCHES`, `review/nextAt`). `CAPITAL_FAKE_STORE=1` forces the
  Store check for testing. Translations in `locales/*/ReviewDialog.json`.
- `packaging/promotion.md`: drafts for community posts, a blog outline, an
  English launch post and directory listings.

### 고친 것

- 스토어(MSIX)로 깐 앱이 켜고 0.5초 만에 창 없이 꺼졌다(종료 코드 1).
  `QQmlApplicationEngine` 이 `QtQuick.Controls` 를 들이지 못했는데, Material 테마 플러그인
  `qtquickcontrols2materialstyleplugin.dll` 이 기대는 `Qt6QuickControls2Material.dll` 을
  윈도가 못 찾았기 때문이다("지정된 모듈을 찾을 수 없습니다"). 그 DLL 은
  `_internal/PySide6/` 에 있는데, 보통 실행은 PySide6 가 제 폴더를 `PATH` 에 붙여서
  찾지만 **패키지 앱은 DLL 을 찾을 때 `PATH` 를 보지 않는다**. 같은 파일을 다른 폴더에
  풀면 멀쩡히 켜져서 빌드 때는 드러나지 않았다. 이제 `main.py` 가 PySide6 를 들이기
  전에 `_let_packaged_app_find_qt_dlls()` 를 불러, 얼린 윈도 실행에서
  `SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_DEFAULT_DIRS)` 를 정하고 `_internal` 과
  `_internal/PySide6` 를 `os.add_dll_directory()` 로 더한다(핸들은 `_DLL_DIRS` 에 둔다).
  소스에서 돌릴 때는 그대로다.

### 더한 것

- 별점 부탁 창(`qml/ReviewDialog.qml`). 스토어판에서만(`store_installed()`: 얼린 실행이고
  exe 가 `\WindowsApps\` 아래), 앱을 5번 이상, 처음 켠 지 7일 이상 지났을 때만 뜬다
  (`review_due()`, `REVIEW_MIN_LAUNCHES` / `REVIEW_MIN_DAYS`). `Backend.noteLaunch()` 가
  창 설정 ini 에 켠 횟수를 센다(`review/launches`, `review/first`). `main.py` 가 켜고
  4초 뒤 `Main.qml` 의 `openReviewPrompt()` 로 연다. '별점 남기기' 는
  `ms-windows-store://review/?ProductId=9NFQ00QTZSWL`(`Backend.reviewUrl`)을 열고 다시
  묻지 않는다. '다시 묻지 않기' 는 그만 묻고, '나중에' 나 그냥 닫기는 10번 더 켠 뒤
  다시 묻는다(`REVIEW_LATER_LAUNCHES`, `review/nextAt`). 시험할 때는
  `CAPITAL_FAKE_STORE=1` 로 스토어판인 척한다. 번역은 `locales/*/ReviewDialog.json`.
- `packaging/promotion.md`: 커뮤니티 글, 블로그 뼈대, 영어 소개 글, 앱 목록 사이트용 초안.

---

## 0.29.2 — 2026-12-09

Store screenshots: sample data in a sensible size for the currency, and the plan
screenshot really shows the plan.

스토어 스크린샷용: 예시 금액이 통화에 맞는 크기로 나오고, 계획 스크린샷에 계획
화면이 찍힙니다.

### Fixed

- `sample_plan()` / `sample_ledger()` used won amounts whatever the currency. A new
  data file starts in the language's default currency, so the English sample had
  a $2,000,000 salary and a $1,313,000 monthly budget. Amounts now go through
  `i18n.sample_amount()`, which scales by `SAMPLE_SCALE` (KRW 1, USD/EUR 0.002,
  GBP 0.0015, JPY 0.1, RUB 0.06 — living-cost size, not exchange rates) and
  rounds. Every amount gets the same factor, so ratios like goal progress don't
  change; the won sample is unchanged.
- `main.py --screenshot` without `--ledger` could capture the ledger:
  `Main.qml` restores `mode` from the saved window state, and the previous
  `--ledger` run had saved "ledger". Screenshot runs now set `mode` to "plan"
  unless a ledger flag is given.

### 고친 것

- `sample_plan()`·`sample_ledger()` 가 통화와 상관없이 원화 금액을 썼다. 새 데이터
  파일은 그 언어의 기본 통화로 시작하므로 영어 예시에서 월급이 $2,000,000, 한 달
  예산이 $1,313,000 이었다. 이제 `i18n.sample_amount()` 를 거쳐 `SAMPLE_SCALE`
  (원 1, 달러·유로 0.002, 파운드 0.0015, 엔 0.1, 루블 0.06 — 환율이 아니라 생활비
  크기)만큼 곱하고 반올림한다. 모든 금액에 같은 배수라 목표 달성률 같은 비율은
  그대로이고, 원화 예시는 예전과 같다.
- `main.py --screenshot` 을 `--ledger` 없이 돌려도 가계부가 찍힐 수 있었다.
  `Main.qml` 이 창 상태에 저장된 `mode` 를 되살리는데, 바로 앞의 `--ledger` 실행이
  "ledger" 를 저장해 두었다. 스크린샷 실행은 가계부 옵션이 없으면 `mode` 를 "plan" 으로 둔다.

## 0.29.1 — 2026-12-09

Fixes the item list header that 0.29.0 made too wide for narrow windows.

0.29.0 에서 너무 넓어진 항목 목록 머리글을 좁은 창에 맞게 고칩니다.

### Fixed

- In `qml/ItemListPane.qml` the header's "이름" (180), "분류" (110) and "월 환산"
  (150) cells had no `Layout.fillWidth`, so Qt pinned them at `preferredWidth`.
  0.29.0 widened the header's button spacer (56 → 96) and currency slot (30 → 36),
  which pushed the header's minimum width to about 620. In a 560-wide item
  window that is wider than the list, so the `ColumnLayout` stretched the list and
  its rows to match and the ✕ button could be clipped. Those three cells now use
  `fillWidth` with the same minimum/maximum widths as the row (70–180, 48–110,
  70–150). Caught by `test_item_row_folds_its_narrow_columns_instead_of_pushing_the_delete_button_out`.

### 고친 것

- `qml/ItemListPane.qml` 머리글의 '이름'(180)·'분류'(110)·'월 환산'(150) 칸에
  `Layout.fillWidth` 가 없어 Qt 가 `preferredWidth` 로 못 박았다. 0.29.0 에서 머리글
  끝 단추 자리(56 → 96)와 통화 자리(30 → 36)를 늘리자 머리글 최소 폭이 약 620 이
  되어, 폭 560 인 항목 창에서 목록보다 넓어졌다. 그러자 `ColumnLayout` 이 목록과
  줄까지 그 폭으로 늘려 ✕ 단추가 잘릴 수 있었다. 세 칸을 줄과 같은 최소·최대 폭
  (70–180, 48–110, 70–150)의 `fillWidth` 로 바꿨다.
  `test_item_row_folds_its_narrow_columns_instead_of_pushing_the_delete_button_out` 이 잡았다.

## 0.29.0 — 2026-12-09

Change one item's currency straight from the list; the amount is converted when
both rates are known.

목록에서 항목 하나의 통화를 바로 바꿉니다. 두 환율을 다 알면 금액도 환산합니다.

### Added

- **Currency button on each item row** (`qml/ItemListPane.qml`, objectName
  `itemCurrencyButton`, next to the amount): shows the item's currency (dim base
  code, bold when foreign) and opens a menu of currencies for **that item only**.
  The base currency (`Workspace.currency`, ⚙ 설정 → 기준 통화) is untouched.
- `Backend.setItemCurrency(row, code)` (`@undoable("항목 통화 바꾸기")`). With
  both rates known it stores `Item.converted(old_rate / new_rate)` — 1,380,000원
  at 1 USD = 1,380 becomes $1,000 and the plan totals don't move. With a missing
  rate it only relabels the item and says so in the status line. Choosing the base
  currency stores `""`.
- Item dialog: picking another currency in the combo (`changeCurrency()`) converts
  the typed amount and support the same way; before 0.29.0 the numbers stayed and
  only the unit changed.

### Fixed

- Item list columns drifted away from their headers on wide windows. Every
  `Layout.fillWidth` cell in the row delegate has a `maximumWidth`, so once all of
  them were full Qt spread the leftover width **between** the cells, while the
  header row gave it all to "금액" — amount, rate and per-month ended up mid-row
  under no header. The row now has a filler `Item { Layout.fillWidth: true }` after
  the category chip. The header's spacer for the row buttons was 104/56 against the
  row's 160/96, so the headers also sat 56 px to the right; both now match, as do
  the rate column (60) and the new currency button slot (36).
- Russian "연이율" was "Годовая ставка", shrunk to ~8 px by `HorizontalFit` in the
  60 px header; now "Ставка".

### 더한 것

- **항목 줄마다 통화 단추** (`qml/ItemListPane.qml`, objectName `itemCurrencyButton`,
  금액 옆) — 그 항목의 통화를 보여 주고(기준 통화는 흐리게, 다른 통화는 굵게),
  누르면 **그 항목만** 바꾸는 메뉴. 기준 통화(`Workspace.currency`, ⚙ 설정 →
  기준 통화)는 그대로.
- `Backend.setItemCurrency(row, code)` (`@undoable("항목 통화 바꾸기")`). 두 환율을
  다 알면 `Item.converted(앞 환율 / 새 환율)` 을 넣는다 — 1 USD = 1,380 일 때
  1,380,000원이 $1,000 이 되고 계획 합계는 그대로. 환율이 없으면 통화만 바꾸고
  상태 줄에 알린다. 기준 통화를 고르면 `""` 로 저장.
- 항목 대화상자에서 통화를 바꾸면(`changeCurrency()`) 적어 둔 금액·지원금도 같은
  식으로 환산한다. 0.28.0 까지는 숫자는 그대로이고 단위만 바뀌었다.

### 고친 것

- 넓은 창에서 항목 줄의 칸이 머리글과 어긋났다. 줄 델리게이트의 `Layout.fillWidth`
  칸마다 `maximumWidth` 가 있어서, 다 차고 나면 Qt 가 남는 폭을 칸 **사이**에 나눠
  넣었다 — 머리글 줄은 '금액' 칸이 다 받으므로 금액·연이율·월 환산이 줄 가운데로
  떠 있었다. 분류 칩 뒤에 남는 폭을 받는 `Item { Layout.fillWidth: true }` 를 넣었다.
  머리글 끝의 단추 자리도 104/56 이라 줄의 160/96 보다 좁아 머리글이 56px 오른쪽에
  있었다 — 같게 맞추고, 연이율 칸(60)과 새 통화 단추 자리(36)도 맞췄다.
- 러시아어 '연이율' 이 "Годовая ставка" 라 60px 머리글에서 `HorizontalFit` 으로
  8px 가까이 줄었다 → "Ставка".

---

## 0.28.0 — 2026-12-09

Per-item currencies with exchange rates you set yourself, settings moved to a
labelled button, and the language packs fixed where screenshots showed Korean or
broken layout. Switching the language no longer touches the currency.

항목마다 통화를 고르고 환율을 직접 적어 계산합니다. 설정은 글자 단추로 옮겼고,
스크린샷에서 한국어가 남거나 배치가 깨졌던 곳을 고쳤습니다. 언어를 바꿔도 통화는
그대로입니다.

### Added

- **Per-item currency.** `Item.currency` (`""` = the plan's base currency,
  `Workspace.currency`). Written to the file only when set, so plans that don't use
  it save byte-for-byte as before. Unknown codes read as `""`.
- **Exchange rates per scenario.** `Plan.rates = {code: base units per 1 code}`,
  saved as `"rates"` only when non-empty; `Workspace.add()` copies the current
  scenario's rates so "what if the dollar hits 1,500?" is a scenario comparison.
  `Plan.live` now converts foreign items with `Item.converted(rate)` (scales
  `amount`, `monthly`, `support` and every `repayments[].amount`) and **drops**
  items whose rate is missing — every plan-level number (summary, charts,
  composition, pending inflows, plan-vs-actual) goes through `live`, so they are
  all in the base currency. `Plan.rate_for()`, `Plan.in_base()`, `Plan.unrated`.
- `Workspace.normalize_currencies()` — an item whose currency equals the base is
  stored as `""` and that rate is dropped; run on load and in `setCurrency()`
  (otherwise a KRW item inside a KRW plan would be "missing a rate").
- `i18n.using_currency(code)` — context manager that formats money in another
  currency for the duration. Used for per-item text: `ItemsModel.data()` (amount,
  sub text, per-month text; the sub text gets `1 USD = 1,380원 · ≈ 1,380,000원`
  or `⚠ no USD rate`), `itemsAt()` (future view), the PDF item rows,
  `loanPreview()` / `growthPreview()` (new optional `currency` argument).
- Backend: `rates`, `unratedCount`, `ratesChanged`, `setRate(code, rate)`
  (`@undoable("환율 바꾸기")`, `0` removes), `rateOf()`, `itemCurrency(row)`,
  `unitOf()`, `wonIn()`; `addItem` / `updateItem` take a trailing `currency`
  (stored `""` when it equals the base); `_warn_unrated()` puts a status message
  when an item is saved without a rate. `groupSummary()` totals and
  `_ledger_plan()` (plan → ledger) convert to the base currency first.
- `qml/RatesDialog.qml` (⚙ 설정 → 환율…): one row per non-base currency with the
  number of items using it. Item dialog: a currency combo under the amount, an
  inline `1 USD = [ ] 원` field (applied with `setRate` before the item is saved),
  units and previews in the item's currency.
- Excel "항목" sheet: a `통화` column (24); amount cells use that currency's
  number format. `import_plan` reads it back (`USD`, `usd` or `$`).
- Settings are a labelled **⚙ 설정 ▾** button in the left group of the top bar
  (was an unlabelled ⋯ at the far right), next to a **한국어 ▾** language chip.
  The currency submenu is now **기준 통화 (KRW)**. ⚠ on the settings button when
  `unratedCount > 0`.
- `i18n.shown()` / `Backend.shown()` — stored default names ("시나리오 1", first
  page "기본") are translated on screen only; user-typed names pass through.
- `packaging/AppxManifest.xml` declares ko-KR, en-US, ja-JP, es-ES, fr-FR,
  ru-RU; `packaging/store_listing.md` has listings and a market list per language.

### Changed

- `setLanguage()` changes **only** the language. 0.27.0's follow-the-language
  currency switch on language change is gone — a Korean user reading the English
  UI still plans in won. (A brand-new data file still starts in the language's
  default currency.)

### Fixed

- `sample_plan()` / `sample_ledger()` wrote Korean item names and memos in every
  language (they showed up in the store screenshots); they now use `tr()` — new
  catalog `locales/<lang>/sample.json`. Ledger categories and payment methods are
  still stored in Korean.
- Category header count badge in `ItemListPane.qml` set `width` inside a
  `RowLayout`, which the layout overrides with `implicitWidth` (0), so the text
  spilled over its neighbours ("Liquidités1 éléments"). It now sets
  `implicitWidth` and shows just the number (no "1 items").
- Rate column header (fixed 64 px) overflowed onto "Amount" in Russian
  ("СумГодовая ставка"); it now shrinks to fit (`fontSizeMode: HorizontalFit`).
- Russian and Spanish used the same word for two chart tabs ("자산 추이" and
  "기간별 추이"); start-date label shortened so it no longer elides.

### 더한 것

- **항목마다 통화** — `Item.currency` (`""` 이면 기준 통화 `Workspace.currency`).
  정했을 때만 파일에 적으므로 통화를 안 쓰는 계획은 예전과 똑같이 저장된다.
- **시나리오마다 환율** — `Plan.rates = {코드: 1 단위가 기준 통화로 얼마}`, 비어 있지
  않을 때만 `"rates"` 로 적는다. 새 시나리오는 지금 환율을 물려받는다.
  `Plan.live` 가 다른 통화 항목을 `Item.converted(rate)`(금액·월세·지원금·중도상환을
  곱한 사본)로 바꿔 넣고, **환율이 없는 항목은 뺀다** — 요약·그래프·비중·기간 뒤
  유입·계획 대비 실적이 모두 `live` 를 지나므로 전부 기준 통화가 된다.
  `rate_for()`·`in_base()`·`unrated`.
- `Workspace.normalize_currencies()` — 기준 통화와 같은 통화를 적은 항목은 `""` 로,
  그 환율은 지운다. 불러올 때와 `setCurrency()` 에서 돈다.
- `i18n.using_currency(code)` — 그 안에서만 다른 통화로 적는다. 항목 줄
  (`ItemsModel.data()` 의 금액·아래 줄·월 환산, 아래 줄에 `1 USD = 1,380원 · ≈ …` 또는
  환율 없음 경고), `itemsAt()`, PDF 항목 줄, `loanPreview()`/`growthPreview()`
  (끝에 `currency` 인자) 가 그 항목의 통화로 나온다.
- backend: `rates`·`unratedCount`·`ratesChanged`·`setRate()`(`@undoable("환율 바꾸기")`,
  0 이면 지움)·`rateOf()`·`itemCurrency()`·`unitOf()`·`wonIn()`. `addItem`/`updateItem`
  끝에 `currency`. 환율 없이 저장하면 상태 줄에 알린다. `groupSummary()` 합계와
  `_ledger_plan()`(계획 → 가계부)은 기준 통화로 바꿔서 센다.
- `qml/RatesDialog.qml` (⚙ 설정 → 환율…). 항목 대화상자에 통화 고르기와
  `1 USD = [ ] 원` 칸(저장 전에 `setRate`), 단위·미리보기도 그 통화로.
- 엑셀 '항목' 시트에 `통화` 칸(24번째), 금액 칸 형식도 그 통화. `import_plan` 이
  되읽는다 (`USD`·`usd`·`$`).
- 설정을 맨 위 줄 왼쪽의 글자 단추 **⚙ 설정 ▾** 로 옮겼다 (오른쪽 끝 ⋯ 였다).
  옆에 **한국어 ▾** 언어 칩. 통화 메뉴 이름은 **기준 통화 (KRW)**. 환율이 없어 빠진
  항목이 있으면 설정 단추에 ⚠.
- `i18n.shown()`/`Backend.shown()` — 저장된 기본 이름("시나리오 1", 첫 장 "기본")은
  화면에서만 옮긴다. 사람이 지은 이름은 그대로.
- 매니페스트에 언어 여섯 개, `store_listing.md` 에 언어별 등록 글과 시장 목록.

### 바꾼 것

- `setLanguage()` 는 **언어만** 바꾼다. 0.27.0 의 '언어를 바꾸면 기본 통화도 따라감'
  을 없앴다 — 영어 화면을 쓰는 한국 사람도 원화로 계획한다. (새 데이터 파일만 그
  언어의 기본 통화로 시작한다.)

### 고친 것

- `sample_plan()`·`sample_ledger()` 가 어느 언어에서나 한국어 이름·메모를 적었다
  (스토어 스크린샷에 그대로 나왔다). 이제 `tr()` 로 — 새 카탈로그
  `locales/<언어>/sample.json`. 가계부 분류·결제수단은 여전히 한국어로 저장한다.
- `ItemListPane.qml` 분류 머리줄의 개수 배지가 `RowLayout` 안에서 `width` 만 줘서
  레이아웃이 `implicitWidth`(0)로 덮어썼다 — 글자가 옆으로 넘쳤다
  ("Liquidités1 éléments"). `implicitWidth` 로 주고 숫자만 보인다.
- 64px 연이율 머리글이 러시아어에서 '금액' 위로 넘쳤다 → 칸에 맞게 줄인다.
- 러시아어·스페인어에서 두 차트 탭("자산 추이"·"기간별 추이")이 같은 말이었다.
  잘리던 기준일 칸 이름을 줄였다.

---

## 0.27.0 — 2026-12-09

Language packs: the whole app — screens, popups, messages, Excel/PDF — can now be
shown in English, Japanese, Spanish, French or Russian, and the currency is chosen
separately from the language.

화면·팝업·알림·엑셀/PDF 까지 영어·일본어·스페인어·프랑스어·러시아어로 볼 수 있고,
통화는 언어와 따로 고릅니다.

### Added

- **`capital_calc/i18n.py`** (no Qt): `LANGUAGES`, `CURRENCIES`, the active
  language/currency, `tr()` for Python strings, `money()` / `unit()` /
  `compact()` for amounts. Translations are flat JSON catalogs
  `capital_calc/locales/<lang>/*.json` keyed by the **Korean source text**; all
  files of a language are merged, a missing key falls back to Korean.
- **`capital_calc/translator.py`** — a `QTranslator` subclass whose
  `translate()` reads the same catalogs, so QML `qsTr("…")` and Python `tr("…")`
  share one set of files (no lupdate/lrelease step). It returns the **source text**
  when there is no translation: returning `""` made PySide hand Qt an empty
  non-null `QString`, which Qt takes as "translated to blank" — every `qsTr` and
  some of Qt's own strings came out empty.
- **Language** (⋯ → 언어 · Language): `Backend.language` / `setLanguage()`,
  stored in the window ini as `appearance/language`. Startup order is
  `CAPITAL_LANG` env → ini → system locale → English. `main.py` connects
  `languageChanged` to `engine.retranslate()`.
- **Currency** (⋯ → 통화): KRW, USD, EUR, JPY, GBP, RUB. Stored in the plan file as
  `Workspace.currency` (a file without the field is read as KRW; a new plan takes
  the language's default), changed through the undoable `setCurrency()`. Only the
  display changes — no exchange-rate conversion. `model.won()` now delegates to
  `i18n.money()`; Korean + KRW output is unchanged (`1,234원`).
- `backend.uiRev`: every QML `backend.won(x)` became `backend.won(x, backend.uiRev)`
  (and `backend.tr(name, backend.uiRev)` for names that come from Python), so a
  currency/language change re-evaluates those bindings; `_refresh_texts()` also
  emits `dataChanged` on the item and ledger models. `backend.currencyUnit`
  replaces the hard-coded "원" next to amount fields; `backend.compact()` replaces
  the Korean-only 만/억 shortening in `SideTiles`.
- Data stays Korean: plan/ledger category names, payment methods, bank header
  patterns and the "항목" sheet of the Excel export (re-read by the plan importer)
  are never translated — only displayed through `tr()`. The plan importer now also
  recognises translated category names (`translated_category()`, used by
  `match_category()` against the text *before* it strips parentheses, so
  "積立/貯蓄（月）" matches; the line reader tries runs of 2–4 words such as
  "Fianza de vivienda" before single-word guesses, otherwise "income" alone would
  win and leave "Salary Monthly" as the name), and every language's paste
  example uses that language's exact category names — a test parses each one.
- `tests/test_i18n.py`: every `qsTr` literal and Python `tr("…")` literal has an
  English entry, every language has every English key, placeholders (`%1`,
  `{name}`) match, a source has one translation per language, all `@undoable`
  labels are covered, money formats per language, currency round-trip and undo,
  language saved to the ini. `conftest.py` pins `CAPITAL_LANG=ko`.
- Catalogs for English, Japanese, Spanish, French and Russian: 35 files and about
  1,030 source strings per language.
- `packaging/CapitalCalc.spec` bundles `capital_calc/locales`.

### 더한 것

- **`capital_calc/i18n.py`** (Qt 없음): 언어·통화 목록과 지금 고른 값, 파이썬 글자용
  `tr()`, 금액용 `money()`/`unit()`/`compact()`. 번역표는 `capital_calc/locales/<언어>/*.json`
  — **한국어 원문 → 번역** 꼴이고 한 언어의 파일을 모두 합쳐 쓴다. 없는 말은 한국어로.
- **`capital_calc/translator.py`** — 같은 번역표를 읽는 `QTranslator`. QML `qsTr` 과
  파이썬 `tr` 이 파일 한 벌을 같이 쓴다. 번역이 없으면 **원문**을 돌려준다 —
  `""` 를 돌려주면 PySide 가 '비었지만 null 아닌' QString 을 넘기고 Qt 가 그것을
  '빈칸으로 번역됨' 으로 읽어, 모든 `qsTr` 과 Qt 자체 글자가 빈칸이 됐다.
- **언어** (⋯ → 언어 · Language): `Backend.language`/`setLanguage()`, 창 ini 의
  `appearance/language` 에 적는다. 켤 때는 환경변수 `CAPITAL_LANG` → ini → 시스템
  언어 → 영어 순. `main.py` 가 `languageChanged` 를 `engine.retranslate()` 에 잇는다.
- **통화** (⋯ → 통화): 원·달러·유로·엔·파운드·루블. 계획 파일의
  `Workspace.currency` 에 적는다 (칸이 없는 예전 파일은 원화, 새 계획은 언어의 기본
  통화). 되돌릴 수 있는 `setCurrency()` 로 바꾼다. 표시만 바뀌고 환율 계산은 없다.
  `model.won()` 이 `i18n.money()` 를 부르며, 한국어·원화 출력(`1,234원`)은 그대로.
- `backend.uiRev`: QML 의 `backend.won(x)` 를 모두 `backend.won(x, backend.uiRev)` 로
  (파이썬이 주는 이름은 `backend.tr(이름, backend.uiRev)`) 바꿔, 통화·언어가 바뀌면
  바인딩이 다시 돈다. `_refresh_texts()` 는 항목·가계부 모델에 `dataChanged` 도 낸다.
  금액 칸 옆 "원" 은 `backend.currencyUnit`, `SideTiles` 의 만/억 줄임은
  `backend.compact()` 가 대신한다.
- 데이터는 한국어 그대로: 계획·가계부 분류 이름, 결제수단, 은행 머리글, 엑셀의
  "항목" 시트(계획 가져오기가 다시 읽는다)는 번역하지 않고 보일 때만 `tr()` 로 옮긴다.
  계획 가져오기는 번역된 분류 이름도 읽는다(`translated_category()`. 괄호를 걷기 전
  글자와 견주어 "積立/貯蓄（月）" 도 맞는다. 줄 읽기는 "Fianza de vivienda" 같은 2~4 낱말
  묶음을 낱말 짐작보다 먼저 본다 — 아니면 "income" 하나가 먼저 잡혀 이름이
  "Salary Monthly" 로 남는다). 언어마다 붙여넣기
  예시가 그 말의 분류 이름을 그대로 쓰고, 테스트가 예시를 하나씩 읽어 본다.
- 번역표: 영어·일본어·스페인어·프랑스어·러시아어, 언어마다 35개 파일·약 1,030개 원문.
- `tests/test_i18n.py`: 모든 `qsTr`·파이썬 `tr("…")` 원문의 영어, 모든 언어의 키
  완비, 자리표(`%1`, `{name}`) 일치, 한 언어 안에서 같은 원문은 한 번역, `@undoable`
  이름, 언어별 금액 꼴, 통화 저장·되돌리기, 언어 ini 저장. `conftest.py` 는
  `CAPITAL_LANG=ko` 로 고정한다.
- `packaging/CapitalCalc.spec` 이 `capital_calc/locales` 를 묶는다.

---

## 0.26.1 — 2026-12-08

0.26.0 을 Microsoft Store 인증에 제출했습니다. 그 과정에서 나온 빌드 스크립트 버그
하나와 스토어 등록 기록입니다.

### Fixed

- **`packaging/build.ps1` could not find `makeappx.exe` when the Windows SDK
  lives on another drive.** Step 4 only globbed
  `${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\makeappx.exe`; winget
  had installed the SDK to `D:\Windows Kits\10\`, so the script reported the
  SDK as missing while `winget install` said it was already there. It now reads
  `KitsRoot10` from `HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows Kits\Installed Roots`
  (and the non-WOW64 key), falls back to the Program Files path, and takes the
  newest `bin\*\x64\makeappx.exe` among them.

### Added

- **`packaging/store_listing.md`** — the Korean/English Store listing text
  (description, short description, 13 features, 7 keywords) and a record of
  what was entered in Partner Center for submission 1: free, Korea only,
  Finance → Budgeting & taxes, IARC 3+, four screenshots, the runFullTrust
  justification.
- `image/` (raw screenshots, which show the user's profile path in the window
  footer) is git-ignored.

### 고친 것

- **Windows SDK 가 다른 드라이브에 깔려 있으면 `packaging/build.ps1` 이
  `makeappx.exe` 를 못 찾았다.** 4단계가
  `${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\makeappx.exe` 만 뒤졌는데
  winget 이 SDK 를 `D:\Windows Kits\10\` 에 깔아서, `winget install` 은 이미 있다고
  하는데 스크립트는 없다고 했다. 이제 레지스트리
  `HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows Kits\Installed Roots` 의
  `KitsRoot10`(64비트 키도)을 먼저 읽고, Program Files 경로를 덧붙여, 그중 가장 새
  `bin\*\x64\makeappx.exe` 를 쓴다.

### 더한 것

- **`packaging/store_listing.md`** — 스토어 등록 글(한·영: 설명, 짧은 설명, 기능
  13줄, 키워드 7개)과 제출 1 에 Partner Center 에 넣은 값 기록: 무료, 한국만,
  금융 → 예산 + 소득공제, IARC 3+, 스크린샷 4장, runFullTrust 사용 이유.
- `image/`(창 아래쪽에 사용자 프로필 경로가 찍힌 원본 스크린샷)는 git 에서 뺐다.

---

## 0.26.0 — 2026-12-08

Microsoft Store 에 올릴 준비 — 실행 파일·MSIX 빌드, 오픈소스 라이선스 고지,
개인정보 처리방침. 맨 위 줄은 저장/되돌리기를 왼쪽에 모으고 파일 일을 '파일 ▾'
메뉴 하나로 묶었습니다.

### Added

- **Store packaging under `packaging/`.** `CapitalCalc.spec` builds a PyInstaller
  onedir app (`console=False`, `qml/` and `capital_calc/bank_formats.json` as
  data). The QML hook collects every Qt QML module, which dragged in WebEngine,
  Quick3D, Charts, Pdf, Multimedia and friends (442 MB on the first build); a
  `DROP` name filter now strips them from `a.binaries` and `a.datas`, and the
  matching PySide6 Python modules are in `excludes`. `build.ps1` builds the
  exe, writes the notices, stages `dist\msix`, fills `AppxManifest.xml`
  (`runFullTrust`, x64, `X.Y.Z.0` from `__version__`, XML-escaped) from the
  git-ignored `packaging/store.json` (`store.example.json` is the template),
  and packs `dist\CapitalCalc_<ver>.msix` with the Windows SDK's
  `makeappx.exe`; `-ExeOnly` stops after the exe. `make_icons.py` draws the
  tile/logo PNGs and `app.ico` with Pillow.

- **Third-party license notices.** `packaging/make_notices.py` writes
  `THIRD_PARTY_NOTICES.txt` next to the exe from `importlib.metadata` alone
  (nothing is imported): the Qt/PySide6 LGPLv3 notice with where to get the
  sources and how to swap the DLLs, Python's `LICENSE.txt`, the dependency
  closure of openpyxl / msoffcrypto-tool / xlrd with each package's own license
  files, and the full LGPL-3.0 / GPL-3.0 texts from `packaging/licenses/`.
  `Backend.noticesUrl` (constant) points at that file — next to
  `sys.executable` when frozen, `dist/CapitalCalc/` otherwise — or is `""`
  when it does not exist; ⋯ → **오픈소스 라이선스** opens it and is disabled
  when the URL is empty.

- **`PRIVACY.md`, a bilingual privacy policy** for the Store listing: the app
  makes no network connections and keeps its three files
  (`capital_data.json`, its `.bak`, `capital_data_window.ini`) on the PC only.

### Changed

- **A built app keeps its data in `%LOCALAPPDATA%\CapitalCalc`.**
  `DATA_FILE` used to be the folder above `capital_calc/`, which inside an
  MSIX install is read-only, so every save would have failed. The new
  `_default_data_file()` returns `LOCALAPPDATA/CapitalCalc/capital_data.json`
  when `sys.frozen` is set and the repo root otherwise;
  `CAPITAL_DATA_FILE` still overrides both. The window ini follows
  `DATA_FILE`, as before.

- **Top bar rearranged.** ↶ / ↷ and the save state now sit together at the
  left; the save state is the clickable `saveButton` chip itself
  ("● 저장 안 됨" tinted yellow when dirty, "자동 저장 HH:MM" / "저장 HH:MM"
  otherwise, the path in its tooltip), replacing the separate `saveState`
  text that lived in `Main.qml`'s `toolbarFlow`. Save, Save as, Open, plan
  import and the Excel/PNG/PDF exports moved into one `fileButton` "파일 ▾"
  menu (menu items show their shortcut text only, so the `Shortcut`s stay
  unambiguous); ⋯ keeps theme, sample data, license notices and delete-all.
  The old `bar.width >= 980` gating is gone — the window's `minimumWidth` is
  1100, so it never hid anything.

- **`headerCard` shows only in plan mode** (`visible: win.mode === "plan"`).

### 더한 것

- **`packaging/` 의 스토어 패키징.** `CapitalCalc.spec` 은 PyInstaller onedir 앱을
  만든다 (`console=False`, `qml/` 와 `capital_calc/bank_formats.json` 을 데이터로).
  QML 훅이 Qt QML 모듈을 몽땅 모아 WebEngine·Quick3D·Charts·Pdf·Multimedia 등이
  딸려 왔다(첫 빌드 442 MB). 이름 필터 `DROP` 으로 `a.binaries`·`a.datas` 에서
  걷어 내고, 짝이 되는 PySide6 파이썬 모듈은 `excludes` 에 넣었다. `build.ps1` 은
  exe 를 빌드하고 고지문을 쓰고 `dist\msix` 를 꾸린 뒤, 저장소에 올라가지 않는
  `packaging/store.json`(틀은 `store.example.json`) 값으로 `AppxManifest.xml` 을
  채우고(`runFullTrust`, x64, `__version__` 에서 `X.Y.Z.0`, XML 이스케이프)
  Windows SDK 의 `makeappx.exe` 로 `dist\CapitalCalc_<판>.msix` 를 만든다.
  `-ExeOnly` 는 exe 까지만. 타일·로고 PNG 와 `app.ico` 는 `make_icons.py` 가
  Pillow 로 그린다.

- **오픈소스 라이선스 고지.** `packaging/make_notices.py` 가 exe 옆에
  `THIRD_PARTY_NOTICES.txt` 를 쓴다 — `importlib.metadata` 만 읽고 아무것도
  import 하지 않는다. Qt/PySide6 LGPLv3 고지(소스 받는 곳, DLL 바꿔 끼우는 법),
  파이썬 `LICENSE.txt`, openpyxl·msoffcrypto-tool·xlrd 의 의존성 전부와 각자의
  라이선스 파일, `packaging/licenses/` 의 LGPL-3.0·GPL-3.0 전문.
  `Backend.noticesUrl`(상수)이 그 파일을 가리킨다 — 빌드한 앱이면
  `sys.executable` 옆, 아니면 `dist/CapitalCalc/`, 파일이 없으면 `""`.
  ⋯ → **오픈소스 라이선스** 가 그것을 열고, 빈 값이면 꺼져 있다.

- **`PRIVACY.md` — 스토어 등록용 개인정보 처리방침(한·영).** 앱은 인터넷에 붙지
  않고 세 파일(`capital_data.json`, 그 `.bak`, `capital_data_window.ini`)을 PC 에만
  둔다는 내용.

### 달라진 것

- **빌드한 앱은 데이터를 `%LOCALAPPDATA%\CapitalCalc` 에 둔다.** `DATA_FILE` 이
  `capital_calc/` 위 폴더였는데, MSIX 설치 폴더는 읽기 전용이라 저장이 늘 실패했을
  것이다. 새 `_default_data_file()` 이 `sys.frozen` 이면
  `LOCALAPPDATA/CapitalCalc/capital_data.json`, 아니면 저장소 맨 위를 돌려준다.
  `CAPITAL_DATA_FILE` 은 여전히 둘 다보다 먼저다. 창 상태 ini 는 전처럼
  `DATA_FILE` 을 따라간다.

- **맨 위 줄 재배치.** ↶ / ↷ 와 저장 상태를 왼쪽에 모았다. 저장 상태는 이제 누를
  수 있는 `saveButton` 칩 자체다 — 고칠 것이 있으면 노랗게 "● 저장 안 됨", 아니면
  "자동 저장 HH:MM" / "저장 HH:MM", 툴팁에 경로. `Main.qml` 의 `toolbarFlow` 에
  따로 있던 `saveState` 글자는 없앴다. 저장·다른 이름으로 저장·불러오기·계획
  가져오기·엑셀/PNG/PDF 내보내기를 `fileButton` "파일 ▾" 메뉴 하나로 묶었다
  (메뉴 항목은 단축키를 글자로만 보여 `Shortcut` 과 겹치지 않는다). ⋯ 에는 테마,
  예시 데이터, 라이선스 고지, 전체 삭제가 남는다. `bar.width >= 980` 조건은
  지웠다 — 창의 `minimumWidth` 가 1100 이라 숨는 일이 없었다.

- **`headerCard` 는 계획 화면에서만 보인다** (`visible: win.mode === "plan"`).

---

## 0.25.0 — 2026-12-08

계획 화면을 스티치 시안 '대시보드형' 으로 바꿨습니다 — 맨 위 한 줄, 그래프를 품은
큰 카드와 타일 셋. 항목 목록에 검색을 넣고, 떼어내기 ⧉ 를 탭 안에 늘 세웁니다.
떼어낸 자리는 비우지 않고 흐리게 둡니다.

### Added

- **A splitter between the hero row and the item list.** `heroSplitter` in
  `Main.qml` sets `win.heroHeight` (default `heroDefault` 360, floor `heroMin`
  240, and never squeezes `planListRow` under 200); double-click restores the
  default. The height is kept in the window-state ini (`plan/heroHeight`, via
  `Backend.heroHeight()` / `saveHeroHeight()`), not in the data file, so
  dragging never marks the plan dirty. `HeroDash` and the `SideTiles` tiles
  clip, and the hero chart/pie minimum heights dropped from 150 to 60, so a
  short hero row does not spill outside its cards.

- **The trend line can be stretched and squeezed vertically.** `TrendChart`'s
  y-range (`loV..hiV`) always includes 0 and the target, so with a distant
  target the line lay flat. It now has `zoomed` / `viewLo` / `viewHi`: the
  mouse wheel zooms around the amount under the cursor (`zoomBy()`), dragging
  up/down pans while zoomed, ↕ fits the line's own range (`fitData()`), and ⟲
  or a double-click returns to the full view (`resetZoom()`). `yOf()` reads
  `yLo` / `yHi`, which fall back to `loV` / `hiV` when not zoomed.

- **The item list has a search box, with a scope picker in front of it.**
  `GroupedItems` was already a `QSortFilterProxyModel` filtering by 장(page),
  so the query is one more condition in the same `filterAcceptsRow`. The
  picker (`Backend.ITEM_SCOPES`) chooses what to look in — 전체 (name +
  category), 이름, 분류 — and `Backend.itemQuery` / `itemScope` / 
  `visibleItemCount` carry the state to both windows, so the main window and
  the detached list always show the same filter. Like 장, it **filters the view
  only**: 순 자본, 요약 and the graph keep counting every item.
- **`Ctrl+F` now goes to the search box of the screen you are on.** It used to
  always jump to the ledger (`win.showLedger(); win.ledgerPane().focusSearch()`),
  which was the only search that existed. It now branches the way `Ctrl+N`
  already did, and raises the detached item window first if the list is out
  there — otherwise the letters landed in a box nobody could see. `ItemWindow`
  got its own `Ctrl+F` because the main window's shortcut does not reach it.
- **A small ⧉ next to the 계획 and 가계부 tabs detaches them.** 계획's ⧉ pops
  the item list (`Ctrl+Shift+1`), 가계부's pops the ledger (`Ctrl+Shift+2`);
  한눈에 has nothing to detach, so its icon is built with the tab but its
  `visible` is false for good (`canPop` is false). It replaces the
  `가계부 따로 띄우기` text button and the `⧉` suffix glued onto the tab label,
  which could only ever say *that* the ledger was out, never put it back. The
  icon hides until you hover or the view is already out, so the 32px tab does
  not end up with two hit areas competing for the same click.

### Changed

- **The right-hand column is gone; its cards are slides of the hero card.**
  Once the hero row took the top of the screen, `rightFlick` was left with the
  list row's height (~400px) and became a small scroll box in which every card
  was cut off at the top or bottom. The 목표, 비중, 월별 추이 and 시나리오 비교
  cards now sit inside `HeroDash` as slides 4–7: `HeroDash` gained
  `extraNames` and a `default property alias extra: extraCol.data`, and each
  card binds its own `visible` to `heroDash.slide` (flat: no border or fill of
  its own). The cards stay declared in `Main.qml`, so their ids (`pieCard`,
  `chartCard`, `goalsDialog`…) still resolve. 시나리오 비교 is only listed with
  two or more scenarios, and `onSlideCountChanged` moves off a slide that
  disappears. The 현금 부족 경고 card moved above the hero row so it shows on
  every slide. The item list now takes the full width, as in the mockup.
  PNG/PDF export captures `chartCard`, which may now be hidden: `grabChart()`
  opens `win.chartSlide`, waits one frame (`chartGrabTimer`, 80 ms), captures
  via `grabChartNow()` and returns to the slide you were on.

- **The plan screen follows the Stitch "대시보드형 (라이트)" design.** The left
  `SideBar` is replaced by a 64px `TopBar.qml` (logo, scenario pill, file icons,
  a 계획/가계부/한눈에 segmented pill whose ⧉ icons are always shown, and a `⋯`
  menu holding export/theme/sample/clear). Under it, the old dark-green
  `HeroSummary` and the right-hand 요약 card are replaced by one 7 : 5 row:
  `HeroDash.qml` (net capital at the end of the period, goal badge, 달성률 and
  달성률-with-maturities from `pendingInflow.progressWith`, and three slides —
  `TrendChart`, the full period summary, and a `PieChart` of `compositionOf("월
  지출")`) and `SideTiles.qml` (보유 자금 with its top three parts, 월 순수입 with
  an income : cost ratio bar, and the first maturing saving with the 물가
  field). Nothing is computed anew — every number is an existing `Backend`
  property. `inflationField` keeps its `objectName`.
- **The narrow-window fallbacks in `Main.qml` are gone.** The title, tab row
  (`popIcon_*`) and scenario `Flow` sat behind `!win.sideBarShown`, which became
  constant `true` once `TopBar` always shows, so they were dead code; they and
  `sideBarShown` are removed. 복제 and 시나리오 삭제, which lived only in that
  `Flow`, moved into `TopBar`'s scenario menu (`removeScenarioRequested` →
  `removeScenarioDialog`). `Theme.qml` gains the `clarity` / `clarityDark` modes
  (default `clarity`) whose surfaces override the derived ones via `surf()`,
  plus radius/spacing/motion/type-scale tokens.

- **되돌리기 · 다시 · 저장 · 다른 이름으로 · 불러오기 · 가져오기 are icons at the
  top left** (`↶ ↷ │ ↓ ▾ ↑ ⊕`), with 다른 이름으로 folded into the save button
  as a `▾` beside it. Seven text buttons took about half the toolbar row. The
  glyphs are deliberately ones every font has — a missing glyph renders as a
  box, and for an icon that is the end of it. `saveState` stays as text beside
  them, because whether autosave is running is not something a tooltip should
  have to say.
- **A detached list leaves its place dimmed instead of replaced.** `Main.qml`
  used to swap `ItemListPane` for a placeholder `Card`, which left a blank
  slab where the list had been. The pane now stays at `opacity: 0.28` with
  `enabled: false` and a `MouseArea` over it that also swallows the wheel, so
  the shape of what you had is still visible and still untouchable.

### Fixed

- **한눈에 was slow to open after any edit.** `OverviewView.refresh()` reads
  `Backend.overviewPlan`, which reads `peakNet`, which was
  `max(s.net_at(m) for m in range(0, 601))`. `Plan.net_at(m)` re-adds months
  0..m-1 every call, so that one property did ~180,000 month-sums × every item:
  **1.09 s** on the 10-item sample plan (measured on the Qt-free model), paid
  again on every visit after the plan changed. It now takes `max()` of the
  cached one-pass `_series()` (`Plan.net_series`) — 12 ms, same value. `trend`
  and `milestones` had the same per-month `net_at` loop and use `_series()` too.
  The 목표 card's "최대 …까지 모입니다" line reads `peakNet` as well, so the plan
  screen got faster in the unreachable-goal case.
- **The splitter could squeeze the hero row until text was cut off.** The floor
  was a fixed `heroMin` (240). `heroRow` now has `minH = max(heroMin,
  HeroDash.minHeight, SideTiles.implicitHeight)` as its `Layout.minimumHeight`
  and drag floor; `HeroDash.minHeight` is its column's implicit height plus
  padding, and each tile has `Layout.minimumHeight: implicitHeight`.

- **Soft tints (`Theme.accentSoft` / `greenSoft` / `redSoft`) were black.**
  They were `soft(cur.accent)` etc., but `cur.*` are plain strings like
  `"#004ac6"`, which have no `.r/.g/.b`; `soft()` computed `NaN` and Qt drew
  black. They now pass the colour-typed properties (`soft(accent)`,
  `soft(green)`, `soft(red)`). Seen as the black 목표 badge, slide chip and
  income : cost bar track.
- **The hero chart drew only month 0–1 when the period was 0 months.** It used
  `trendFor(backend.months)`; it now uses `max(12, months)`, the same rule as
  the 그래프 card.

- **A category header's `합계` counted items that were not on screen.**
  `Backend.groupSummary()` walked `self._plan.items` directly while the list
  came from the proxy, so picking a 장 showed one row under a header totalling
  both 장. Both now ask `GroupedItems.accepts()`, which is the only place the
  rule lives.
- **The dimming of a detached list did nothing.** `opacity` was bound on the
  `ItemListPane` itself, but `Card.qml` writes its own `opacity` on the way in
  (`Component.onCompleted: { opacity = 1 }`) and that **assignment breaks the
  binding set from outside** — the pane stayed at 1.0 while `enabled: false`
  took. The fade now lives on a wrapper `Item` (`itemsDimWrap`).
- **Tests could not see any delegate.** `Repeater` and `ListView` attach their
  delegates to the *visual* tree with `setParentItem()` only, so
  `win.findChild()` / `findChildren()` return none of them: over 4000 children
  under the window and zero `itemRow`, `popIcon_*` or `navPopIcon_*`. That is
  why `test_item_row_folds_...` had been failing. `tests/qml_tree.py` walks
  `childItems()` instead.
- **Two tests called `planImportRows` as a method.** It became a `@Property` in
  d76f7ee, so they raised `TypeError: 'list' object is not callable`.
- **The 한눈에 test looked for its view one frame too early.** That `Loader` is
  `asynchronous: true`, so `overviewView` does not exist after a single
  `processEvents()`.
- **Three more tests asserted things Qt cannot answer where they asked.**
  (a) `visible` is the *effective* value, multiplied down the ancestors, so the
  ⧉ inside the compact tab Row — `visible: !win.sideBarShown`, invisible at the
  default 1280px — reads false whatever its own binding says; the test now
  watches the sidebar's `navPopIcon_*`, which is the pair that is standing.
  (b) `ListView` does not destroy a delegate that scrolls out of view, it
  **keeps it for reuse** — still in the visual tree, but with its geometry
  frozen at whatever it last was. Taking *any* item that has `roomy` therefore
  read a stale width: 646px at three different window widths, while the window
  was in fact resizing perfectly. Growing and shrinking are not symmetric
  either: 1280 → 1500 brings the rows along in one `processEvents()`, while
  1500 → 1280 returns the list to 576 and leaves no row of that width at all.
  The test now **loads a fresh window per width** instead of walking one
  window up and down, keeps only rows as wide as the list is now, and takes
  its numbers from the list rather than the window —
  the two are not proportional (window 1280 → list 576, row 547, folded;
  window 1500 → list 796, row 767, roomy). Narrowing further is meaningless:
  at window 560 the neighbouring columns' minimum widths squeeze the list to
  90px, which is a collapsed layout, not a folded row.
  (c) `test_shortcuts_are_wired` walked every child calling
  `metaObject().className()`; with dozens of engines in one run, an earlier
  engine's collection frees its QML type metaobjects and the leftover wrapper
  raises `RuntimeError: libshiboken: Internal C++ object (QMetaObject) already
  deleted`. A dead object is not this window's shortcut, so it is skipped.
- **The ✕ (delete) button was pushed out of narrow item rows.** In
  `ItemListPane.qml` only the name column had `Layout.fillWidth`; the
  category chip, amount, rate, monthly and the two future-view columns had
  a `Layout.minimumWidth` but no `fillWidth`, and Qt Quick Layouts **pin such
  an item to its `preferredWidth` and ignore its minimum**. So in a 547px row
  only the name shrank (to 70) while 104 + 120 + 150 stayed, and the action
  `RowLayout` landed at x=476 in a 521px layout. Those columns now fill with
  `Layout.maximumWidth` set to their old width: wide rows look the same,
  narrow rows shrink every column toward its minimum (≈408 in all, fits 521).
  This was always there; it only shows in the detached item window (minimum
  560px), since the main window's list never gets that narrow now.
  The test that caught it (`test_item_row_folds_…`) now loads
  `ItemListPane` on its own at a fixed width. Run alone it **deadlocked inside
  `engine.loadData()`**: a Python `qInstallMessageHandler` was installed, the
  QML loader thread tried to hand it a warning and waited for the GIL, while
  the main thread held the GIL waiting for the loader. The handler is now
  installed only after loading (load errors come through `engine.warnings`),
  and the test deletes its engines before their backends, which had flooded
  stderr with `Cannot read property … of null`.
- **▤ (record to ledger) put the wrong amount in, or nothing, and said
  nothing either way.** `Backend._ledger_amount()` always read month **0**
  (the plan's basis month) whatever month the ledger was set to, and fell
  back to `once_cost()` / `once_income()`, which are date-blind totals. So a
  salary starting next June was refused even in June ("no money this month"),
  and a one-off income due in three months went into this month's ledger in
  full. `_ledger_amount()` / `_ledger_date()` are replaced by
  `_ledger_plan(it) -> (amount, date, reason)`: monthly flows are read at
  `month_offset(basis, entry date)` of the target month; one-off flows go in
  only in the month of their `start_date` (or every `every` months after it,
  up to `end_date`) and on that day, and otherwise the reason names the month
  they belong to. `importPlanToLedger()` uses the same.
  Success was only written to `backend.status`, which shows in the main
  window's status line; failures went to `failed`, toasted only by `Main.qml`.
  Clicking ▤ in the detached item window therefore showed nothing at all. A
  new `ledgerRecorded(str)` signal carries "recorded on <year> <month> <day>
  · name amount", and `ItemWindow.qml` / `LedgerWindow.qml` now have their own
  `Toast` listening to `failed` and `ledgerRecorded` while that window is
  active (`Main.qml` toasts `ledgerRecorded` too).
- **Three tests in `tests/test_backend.py` had been red since 0.24.2; all three
  were wrong expectations, not app bugs.**
  `test_source_row_at_maps_visible_to_real` expected the grouped view to start
  `보유 현금, 예금, 청년도약계좌`, the order from before `CATEGORY_TREE` put
  the income group second; `GroupedItems.lessThan()` correctly gives
  `보유 현금, 예금, 급여`. The stale line stopped the test before its real
  check (every visible row maps back to the right source row through
  `sourceRowAt()`), which now runs again.
  `test_pay_goes_in_and_out_of_every_entry_point` made an open-ended
  `addFixed(..., start="2026-11", end="")`, which writes one entry per month
  up to today's month, so it counted one rule entry in November and two in
  December. It now passes `end="2026-11"`.
  `test_import_spanning_two_years_lands_where_most_of_it_is` expected
  `ledgerPeriod == "2026"` for five 2026-12 rows plus one 2027-01 row.
  `applyImport()` picks the year with most rows and then shows a single month
  if that year's rows fall in one month, so it gives `"2026-12"`: the same
  five rows, plus a status line that names the one row in the other year. The
  expectation now matches that.
- **Each search keystroke, page switch or scope change warned
  `DeprecationWarning: QSortFilterProxyModel.invalidateFilter()`** (19 in a
  test run). `GroupedItems.set_page()` / `set_query()` / `set_scope()` set the
  field and then called `invalidateFilter()`, deprecated since Qt 6.10. They
  now go through `GroupedItems._refilter(change)`, which calls
  `beginFilterChange()`, applies the change, then
  `endFilterChange(Direction.Rows)`; on a Qt older than 6.10, which has no
  `beginFilterChange`, it falls back to `invalidateRowsFilter()`.

### 더한 것

- **큰 카드 줄과 항목 목록 사이에 가름대가 생겼다.** `Main.qml` 의 `heroSplitter`
  가 `win.heroHeight` 를 바꾼다 (기본 `heroDefault` 360, 바닥 `heroMin` 240,
  `planListRow` 는 200 아래로 안 누른다). 두 번 누르면 기본으로. 높이는 데이터
  파일이 아니라 창 상태 ini(`plan/heroHeight`, `Backend.heroHeight()` /
  `saveHeroHeight()`)에 둬서, 끌어도 '저장 안 됨' 이 붙지 않는다. `HeroDash` 와
  `SideTiles` 타일은 자르고(`clip`), 큰 카드 그래프·도넛의 최소 높이를 150 에서
  60 으로 내려 낮춰도 카드 밖으로 넘치지 않는다.

- **꺾은선을 세로로 늘였다 줄였다 할 수 있다.** `TrendChart` 의 세로 범위
  (`loV..hiV`)는 0 과 목표를 늘 품어서, 목표가 멀면 선이 납작하게 깔렸다. 이제
  `zoomed` / `viewLo` / `viewHi` 가 있다: 휠은 마우스가 가리키는 금액을 제자리에
  두고 확대·축소하고(`zoomBy()`), 확대 중에 위아래로 끌면 옮겨 가며, ↕ 는 선이
  움직이는 폭에 맞추고(`fitData()`), ⟲ 나 두 번 누르기는 전체로 돌린다
  (`resetZoom()`). `yOf()` 는 `yLo` / `yHi` 를 읽고, 확대 안 했을 때는 그 값이
  `loV` / `hiV` 다.

- **항목 목록에 검색칸이 생겼고, 그 앞에 무엇을 뒤질지 고르는 칸이 붙었습니다.**
  `GroupedItems` 는 이미 장(章)으로 거르는 `QSortFilterProxyModel` 이라,
  검색어는 같은 `filterAcceptsRow` 에 조건 하나를 더한 것입니다. 고르개
  (`Backend.ITEM_SCOPES`) 는 전체(이름+분류) · 이름 · 분류 셋이고,
  `Backend.itemQuery` · `itemScope` · `visibleItemCount` 가 그 상태를 들고 있어
  본 창과 떼어 낸 창이 늘 같은 것을 거릅니다. 장과 마찬가지로 **보기만 거릅니다**
  — 검색 중에도 순 자본·요약·그래프는 모든 항목을 셉니다.
- **`Ctrl+F` 가 지금 보고 있는 화면의 검색칸으로 갑니다.** 전에는 무조건 가계부로
  넘어갔습니다 (`win.showLedger(); win.ledgerPane().focusSearch()`) — 검색칸이
  거기에만 있었으니까요. 이제 `Ctrl+N` 이 이미 하던 것처럼 갈라지고, 목록을
  떼어 놨으면 그 창을 먼저 앞으로 끌어옵니다. 안 그러면 안 보이는 창의 칸에
  글자가 들어갑니다. 본 창의 단축키는 떼어 낸 창까지 닿지 않으므로
  `ItemWindow` 에도 제 `Ctrl+F` 를 달았습니다.
- **계획·가계부 탭 옆에 작은 ⧉ 가 붙어 떼어냅니다.** 계획의 ⧉ 는 항목 목록을
  (`Ctrl+Shift+1`), 가계부의 ⧉ 는 가계부를 뗍니다 (`Ctrl+Shift+2`). '한눈에' 는
  뗄 것이 없어서, 아이콘은 탭과 같이 만들어지되 `canPop` 이 false 라
  `visible` 이 영영 서지 않습니다. `가계부 따로 띄우기` 글자 단추와, 탭 이름 뒤에
  붙던 `⧉` 를 대신합니다 — 그 `⧉` 는 '가계부가 밖에 있다' 고 말만 할 뿐
  되돌릴 수는 없었습니다. 아이콘은 마우스를 올리거나 이미 떼어낸 상태일 때만
  서는데, 32px 탭 안에 누를 자리가 둘이면 탭을 누르려다 빗나가기 때문입니다.

### 달라진 것

- **오른쪽 세로 칸이 없어지고, 그 카드들은 큰 카드의 장이 됐다.** 큰 카드 줄이
  위를 차지한 뒤 `rightFlick` 은 목록 줄 높이(약 400px)만 남아 작은 스크롤 상자가
  됐고, 카드마다 위나 아래가 잘렸다. 목표·비중·월별 추이·시나리오 비교 카드는 이제
  `HeroDash` 안의 4~7번째 장이다: `HeroDash` 에 `extraNames` 와
  `default property alias extra: extraCol.data` 를 달았고, 카드마다 제 `visible` 을
  `heroDash.slide` 에 묶었다 (테두리·바탕은 없앴다). 카드는 여전히 `Main.qml` 에
  적혀 있어 id(`pieCard`, `chartCard`, `goalsDialog` …)가 그대로 통한다. 시나리오
  비교는 시나리오가 둘 이상일 때만 장이 되고, 장이 사라지면 `onSlideCountChanged`
  가 첫 장으로 옮긴다. 현금 부족 경고 카드는 어느 장을 보든 보이게 큰 카드 줄 위로
  올렸다. 항목 목록은 시안처럼 창 폭을 다 쓴다. PNG/PDF 내보내기는 `chartCard` 를
  뜨는데 이제 그 장이 닫혀 있을 수 있다 — `grabChart()` 가 `win.chartSlide` 를 펴고,
  한 번 그려질 때까지(`chartGrabTimer`, 80ms) 기다려 `grabChartNow()` 로 뜬 뒤 보던
  장으로 되돌린다.

- **계획 화면이 스티치 시안 '대시보드형 (라이트)' 를 따른다.** 왼쪽 `SideBar` 자리를
  64px 짜리 `TopBar.qml` 가 맡는다 (로고, 시나리오 알약, 파일 아이콘, ⧉ 가 늘 보이는
  계획/가계부/한눈에 알약, 내보내기·테마·예시·전체 삭제를 담은 `⋯` 메뉴). 그 아래는
  예전 짙은 초록 `HeroSummary` 와 오른쪽 '요약' 카드 대신 7 : 5 한 줄이 선다:
  `HeroDash.qml` (기간 끝 순 자본, 목표 알약, 달성률과 `pendingInflow.progressWith`
  로 센 '만기 적금 포함' 달성률, 그리고 슬라이드 셋 — `TrendChart`, 기간 요약 전부,
  `compositionOf("월 지출")` 의 `PieChart`) 와 `SideTiles.qml` (보유 자금과 큰 갈래
  셋, 수입 : 지출 비율 막대를 단 월 순수입, 가장 먼저 만기되는 적금과 물가 칸).
  새로 세는 것은 없다 — 숫자는 다 원래 있던 `Backend` 속성이다. `inflationField` 는
  `objectName` 을 그대로 가져갔다.
- **`Main.qml` 의 좁은 창용 대체 줄을 걷어 냈다.** 제목, 탭 줄(`popIcon_*`), 시나리오
  `Flow` 는 `!win.sideBarShown` 뒤에 숨어 있었는데, `TopBar` 가 늘 서면서 그 값이
  `true` 로 굳어 영영 안 보이는 코드가 됐다. 그 줄들과 `sideBarShown` 을 지웠다.
  그 `Flow` 에만 있던 복제·시나리오 삭제는 `TopBar` 의 시나리오 메뉴로 옮겼다
  (`removeScenarioRequested` → `removeScenarioDialog`). `Theme.qml` 에는 `surf()`
  로 파생 색을 덮어쓰는 `clarity` / `clarityDark` 모드(기본 `clarity`)와 모서리·
  간격·움직임·글자 크기 토큰이 더해졌다.

- **되돌리기 · 다시 · 저장 · 다른 이름으로 · 불러오기 · 가져오기가 왼쪽 위
  아이콘이 되었습니다** (`↶ ↷ │ ↓ ▾ ↑ ⊕`). '다른 이름으로' 는 저장에 딸린
  것이라 저장 옆 `▾` 로 접어 넣었습니다. 글자 단추 일곱 개가 단추 줄의 절반을
  먹고 있었습니다. 글자는 **어느 글꼴에나 있는 것만** 골랐습니다 — 없는 글자는
  네모(두부)로 나오는데, 아이콘이 두부가 되면 그걸로 끝입니다. `saveState` 는
  글자 그대로 옆에 남겼습니다. 자동 저장이 도는 중인지는 툴팁에 숨길 것이
  아닙니다.
- **떼어 낸 목록 자리를 바꿔치우지 않고 흐리게 둡니다.** 전에는 `Main.qml` 이
  `ItemListPane` 을 안내 `Card` 로 통째로 갈아 끼워서, 목록이 있던 자리가 텅 빈
  판이 되었습니다. 이제 `opacity: 0.28` · `enabled: false` 로 두고 위에
  `MouseArea` 를 덮습니다. 휠까지 먹어서 밑의 목록이 몰래 스크롤되지 않습니다.
  무엇이 어디 있었는지 그대로 보이고, 손은 닿지 않습니다.

### 고친 것

- **무엇이든 고친 뒤 한눈에 보기가 느리게 열렸다.** `OverviewView.refresh()` 가
  `Backend.overviewPlan` 을 읽고, 그것이 `peakNet` 을 읽는데, `peakNet` 은
  `max(s.net_at(m) for m in range(0, 601))` 였다. `Plan.net_at(m)` 은 부를 때마다
  0..m-1 개월을 처음부터 다시 더하므로 이 속성 하나가 약 18만 번 × 항목 수를
  돌았다 — 항목 10개인 예시 계획에서 **1.09초** (Qt 없는 모델로 잰 값). 계획이
  바뀐 뒤 들어갈 때마다 또 냈다. 이제 캐시되는 한 번 훑기 `_series()`
  (`Plan.net_series`) 의 `max()` 를 쓴다 — 12ms, 값은 같다. `trend` 와
  `milestones` 도 달마다 `net_at` 을 부르던 것을 `_series()` 로 바꿨다. 목표
  카드의 '최대 …까지 모입니다' 줄도 `peakNet` 을 읽어서, 목표에 못 닿는 계획에서는
  계획 화면도 빨라졌다.
- **가름대를 올리면 큰 카드 줄이 글씨를 가릴 때까지 줄었다.** 바닥이 고정값
  `heroMin`(240)이었다. 이제 `heroRow` 의 `minH = max(heroMin,
  HeroDash.minHeight, SideTiles.implicitHeight)` 가 `Layout.minimumHeight` 이자
  끄는 바닥이다. `HeroDash.minHeight` 는 안쪽 열의 implicit 높이 + 여백이고,
  타일마다 `Layout.minimumHeight: implicitHeight` 를 달았다.

- **옅은 색(`Theme.accentSoft` / `greenSoft` / `redSoft`)이 검게 나왔다.**
  `soft(cur.accent)` 처럼 불렀는데 `cur.*` 는 `"#004ac6"` 같은 글자라 `.r/.g/.b`
  가 없고, `soft()` 셈이 `NaN` 이 되어 Qt 가 검정으로 칠했다. 이제 색 속성을
  넘긴다(`soft(accent)`, `soft(green)`, `soft(red)`). 검은 목표 알약·슬라이드
  칩·수입 : 지출 막대 바탕이 이것이었다.
- **기간이 0개월이면 큰 카드 그래프가 0~1개월만 그렸다.** `trendFor(backend.months)`
  를 썼는데, 이제 '그래프' 카드와 같이 `max(12, months)` 를 쓴다.

- **분류 머리줄의 `합계` 가 화면에 없는 항목까지 세던 것.**
  `Backend.groupSummary()` 가 `self._plan.items` 를 통째로 훑는데 목록은
  프록시가 거른 것이라, 장을 고르면 한 줄만 보이는 머리줄에 두 장을 다 더한
  합계가 적혀 있었습니다. 이제 둘 다 `GroupedItems.accepts()` 에 물어봅니다 —
  규칙이 있는 자리는 거기 한 군데뿐입니다.
- **떼어 낸 목록 자리가 흐려지지 않던 것.** `opacity` 를 `ItemListPane`
  자신에게 걸었는데, `Card.qml` 은 뜨는 길에 제 `opacity` 를 새로
  적습니다 (`Component.onCompleted: { opacity = 1 }`). 그 **대입이 밖에서
  건 묶음을 끊어 버립니다** — `enabled: false` 는 듣는데 opacity 는
  1.0 에 박혀 있었습니다. 흐리게 하는 일은 감싸고 있는
  `Item`(`itemsDimWrap`) 이 합니다.
- **테스트가 델리게이트를 하나도 못 보던 것.** `Repeater` 와 `ListView` 는
  델리게이트를 `setParentItem()` 으로 **보이는 트리에만** 붙여서,
  `win.findChild()`·`findChildren()` 에는 하나도 안 잡힙니다 — 창 밑에
  자식이 4천 개가 넘는데 `itemRow`·`popIcon_*`·`navPopIcon_*` 는 0 개였습니다.
  `test_item_row_folds_...` 가 깨져 있던 까닭이 이것입니다.
  `tests/qml_tree.py` 가 `childItems()` 를 걷습니다.
- **`planImportRows` 를 함수처럼 부르는 테스트 둘.** d76f7ee 에서 `@Property`
  가 되어 `TypeError: 'list' object is not callable` 이 났습니다.
- **한눈에 테스트가 한 타이밍 일찍 화면을 찾던 것.** 그 `Loader` 는
  `asynchronous: true` 라서 `processEvents()` 한 번 뒤엔 `overviewView` 가
  아직 없습니다.
- **Qt 가 그 자리에서는 답할 수 없는 것을 묻던 테스트 셋.**
  (ㄱ) `visible` 은 조상까지 곱한 **결과값**입니다. 좁은 창의 탭 줄은
  `visible: !win.sideBarShown` 이라 기본 폭 1280 에서는 줄째로 숨어 있고,
  그 안의 ⧉ 는 제 묶음이 무엇이든 false 로 읽힙니다 — 무엇을 걸어도 통과해
  버리는 자리였습니다. 이제 서 있는 쪽, 사이드바의 `navPopIcon_*` 을 봅니다.
  (ㄴ) `ListView` 는 화면에서 밀려난 델리게이트를 지우지 않고 **재활용으로
  들고 있습니다** — 보이는 트리에 그대로 달려 있는데 기하는 옛날에 멈춰
  있습니다. 그래서 `roomy` 를 가진 것 중 아무거나 하나 집으면 묵은 폭을
  읽습니다: 창 폭 셋에서 똑같이 646px 이 나왔고, **창은 멀쩡히 줄고
  있었습니다.** 넓히는 것과 좁히는 것이 **대칭도 아닙니다**: 1280 → 1500 은
  한 번의 `processEvents()` 로 줄까지 따라오는데, 1500 → 1280 은 목록만
  576 으로 돌아오고 그 폭의 줄은 하나도 안 생깁니다. 이제 한 창을 오르내리지
  않고 **폭마다 창을 새로 띄우며**, 지금 목록 폭과 견주어 묵은 것을
  걸러내고, 숫자는 창이 아니라 목록에서 잡습니다 — 둘은 비례하지 않습니다
  (창 1280 → 목록 576 ·
  줄 547 접힘, 창 1500 → 목록 796 · 줄 767 넉넉). 더 좁히는 것은 뜻이
  없습니다: 창 560 에서는 옆 칸들의 최소 폭에 밀려 목록이 90px 로
  찌그러지고, 그건 접힘이 아니라 레이아웃 붕괴입니다.
  (ㄷ) `test_shortcuts_are_wired` 가 자식을 전부 돌며
  `metaObject().className()` 을 불렀는데, 한 판에 엔진이 수십 개 뜨는
  모음에서는 앞선 엔진이 수거될 때 그 QML 타입의 메타오브젝트가 같이 죽고,
  남은 껍데기를 건드리면
  `RuntimeError: libshiboken: Internal C++ object (QMetaObject) already deleted`
  가 납니다. 죽은 객체는 이 창의 단축키가 아니니 건너뜁니다.
- **좁은 항목 줄에서 ✕(삭제) 단추가 줄 밖으로 밀려났습니다.**
  `ItemListPane.qml` 에서 `Layout.fillWidth` 가 이름 칸에만 있었고, 분류
  칩·금액·연이율·월 환산·미래 보기 두 칸은 `Layout.minimumWidth` 만 있고
  `fillWidth` 가 없었습니다. Qt Quick 레이아웃은 그런 칸을 **`preferredWidth`
  로 고정하고 최소 폭을 보지 않습니다.** 그래서 547px 줄에서 이름만 70 으로
  줄고 104 + 120 + 150 은 그대로여서, 단추 `RowLayout` 이 폭 521 인
  레이아웃의 x=476 에 놓였습니다. 이제 그 칸들도 채우게 두고
  `Layout.maximumWidth` 를 예전 폭으로 막습니다: 넓은 줄은 똑같고, 좁은 줄은
  모든 칸이 최소 폭 쪽으로 함께 줄어듭니다 (합쳐 약 408, 521 안에 들어감).
  예전부터 있던 문제이고, 본 창의 목록은 이제 그만큼 좁아지지 않아 따로 띄운
  항목 창(최소 560px)에서만 보였습니다.
  이를 잡은 테스트(`test_item_row_folds_…`)는 이제 `ItemListPane` 만 정한
  폭으로 띄웁니다. 이것만 따로 돌리면 **`engine.loadData()` 안에서 서로
  막혔습니다**: 파이썬 `qInstallMessageHandler` 가 달린 채로, QML 을 읽는
  스레드는 경고를 넘기려고 GIL 을 기다리고, GIL 을 쥔 메인 스레드는 그
  스레드를 기다렸습니다. 이제 처리기는 불러온 뒤에 달고 (불러오는 동안의
  오류는 `engine.warnings` 로 받음), 엔진을 backend 보다 먼저 지워서
  `Cannot read property … of null` 이 쏟아지던 것도 없앴습니다.
- **▤(가계부에 기록)가 엉뚱한 금액을 넣거나 아예 안 넣었고, 어느 쪽이든
  아무 말이 없었습니다.** `Backend._ledger_amount()` 가 가계부에서 어느 달을
  골랐든 늘 **0개월**(계획 기준일 달)로 셌고, 그래도 0 이면 날짜를 안 보는
  총액 `once_cost()` / `once_income()` 으로 넘어갔습니다. 그래서 내년 6월에
  시작하는 월급은 6월 가계부에서도 '이번 달에 오고 가는 돈이 없다' 로
  거절됐고, 석 달 뒤 들어올 일시 수입은 이번 달 가계부에 통째로 들어갔습니다.
  `_ledger_amount()` / `_ledger_date()` 를 `_ledger_plan(it) -> (금액, 날짜,
  까닭)` 으로 바꿨습니다: 매달 오가는 돈은 넣을 달의 그 날짜가 계획의 몇
  개월째인지(`month_offset`)로 세고, 일시 돈은 `start_date` 의 달(되풀이면
  `every` 개월마다, `end_date` 까지)에만 그 날짜로 넣으며, 아니면 어느 달
  돈인지 까닭에 적습니다. `importPlanToLedger()` 도 같은 것을 씁니다.
  들어갔다는 말은 `backend.status`(본 창 아래 상태 줄)에만, 실패는 `failed`
  로 `Main.qml` 토스트에만 떴습니다. 그래서 따로 띄운 항목 창에서 ▤ 를
  누르면 아무것도 안 보였습니다. 새 신호 `ledgerRecorded(str)` 이
  "가계부 ○년 ○월 ○일에 기록했습니다 · 이름 금액" 을 실어 보내고,
  `ItemWindow.qml` · `LedgerWindow.qml` 에 제 `Toast` 를 두어 그 창이 앞에
  있을 때 `failed` 와 `ledgerRecorded` 를 띄웁니다 (`Main.qml` 도
  `ledgerRecorded` 를 띄움).
- **`tests/test_backend.py` 에서 0.24.2 부터 빨갛던 테스트 셋은 모두 기댓값이
  틀린 것이었고, 앱 버그는 아니었습니다.**
  `test_source_row_at_maps_visible_to_real` 는 묶어 보기가
  `보유 현금, 예금, 청년도약계좌` 로 시작하길 바랐는데, 이는 `CATEGORY_TREE`
  가 수입 묶음을 둘째로 올리기 전의 순서입니다. `GroupedItems.lessThan()` 은
  맞게 `보유 현금, 예금, 급여` 를 줍니다. 낡은 줄에서 멈춰 정작 볼 것
  (보이는 줄마다 `sourceRowAt()` 이 맞는 원본을 가리키는지)까지 못 갔는데,
  이제 다시 돕니다.
  `test_pay_goes_in_and_out_of_every_entry_point` 는 끝 없는
  `addFixed(..., start="2026-11", end="")` 를 만들었습니다. 이것은 오늘이 든
  달까지 달마다 한 줄씩 적으므로 11월에는 rule 줄이 하나, 12월에는 둘이
  됐습니다. 이제 `end="2026-11"` 을 줍니다.
  `test_import_spanning_two_years_lands_where_most_of_it_is` 는 2026-12 다섯
  건 + 2027-01 한 건을 가져온 뒤 `ledgerPeriod == "2026"` 을 바랐습니다.
  `applyImport()` 는 많이 들어온 해를 고르고, 그 해 안의 줄이 한 달뿐이면 그
  달을 보여 주므로 `"2026-12"` 를 줍니다. 보이는 것은 같은 다섯 건이고, 상태
  줄이 다른 해의 한 건을 알려 줍니다. 기댓값을 거기에 맞췄습니다.
- **검색 글자를 칠 때마다, 장이나 검색 범위를 바꿀 때마다
  `DeprecationWarning: QSortFilterProxyModel.invalidateFilter()` 가 났습니다**
  (테스트 한 번에 19개). `GroupedItems.set_page()` / `set_query()` /
  `set_scope()` 가 값을 바꾼 뒤 Qt 6.10 에서 낡은 것이 된
  `invalidateFilter()` 를 불렀습니다. 이제 `GroupedItems._refilter(change)` 를
  거쳐 `beginFilterChange()` → 값 바꾸기 → `endFilterChange(Direction.Rows)`
  순서로 부르고, `beginFilterChange` 가 없는 6.10 이전 Qt 에서는
  `invalidateRowsFilter()` 로 갑니다.

---

## 0.24.2 — 2026-12-02

0.22.0 이후 세 판을 코드 리뷰해 나온 일곱 건. 전부 고치는 쪽이고 기능은 안 늘었다.

### Fixed

- **An HTML table with no closing tags read as nothing.** Banks hand out `.xls`
  files that are really HTML, and omitting `</td>` / `</tr>` is legal HTML 4 —
  Korean banks do it often. `_TableReader` only stored a cell in
  `handle_endtag`, so the next `<td>` overwrote `self._cell` and the text
  vanished; `read_table` then fell back to reading the HTML bytes as CSV and
  ended at "날짜·금액 머리글을 찾지 못했습니다" on a file whose table is plainly
  visible. Cells and rows are now flushed when the next cell, row or table
  starts, and at `close()`, so an unclosed file still yields what it had.
- **A page with several tables hid the real header.** `_TableReader` appended
  every table into one list of rows while its docstring claimed it used the
  biggest one; `find_header` only scans `rows[:15]`, so a 20-row 조회조건 table
  above the data pushed the header out of reach — and the result was 0 rows
  with `problems == []`, saying nothing about why. Tables are now collected
  separately (nested ones too) and the reader hands back **the widest** table,
  breaking ties by row count. Width rather than length, because the preamble
  table is two columns and long, while the ledger table is four to eight
  columns wide.
- **An import spanning two years still showed only part of it.**
  `Backend.applyImport()` widened the month to 0 but kept
  `_ledger_year = newest[:4]`, so a December–January download (common at
  year end) landed on the January year and the December rows were invisible
  while the status line said "40건을 가져왔습니다". It now counts the new rows
  per year and goes to the year holding most of them, naming the remainder in
  the status line ("N건은 다른 해에 있습니다"). Blanking `_ledger_year` for an
  all-years view was rejected: `ledgerPeriodText` renders "" as "기록 없음" and
  the year selector has no such entry.
- **`single_instance.claim()` could hand back a dead server.** It ignored the
  result of `server.listen(name)`, so when two launches raced (double-clicked
  icon: both fail to connect, both call `removeServer`, one wins `listen`) the
  loser walked on as "the one instance" holding a server that listens to
  nothing — and with autosave working since 0.24.1, that is the overwrite this
  module exists to prevent. `claim()` now tries `listen()` **before**
  `removeServer()` (that call deletes the live socket file on Linux/macOS),
  knocks once more on `AddressInUseError` and backs off if anyone answers, and
  only clears the path when nobody does.
- **A `값` table could not decide 수입/지출.** `rows_from_table()` applied
  `fmt.translate()` *after* `kind` was already `cost`/`income`, so a format
  mapping the `수입지출` field did nothing — and a `"*"` entry rewrote the
  decided value, turning every income row into 지출. The `kind` cell is now
  translated before `_kind_from()`, and the later loop skips that field.
- **`bring_to_front()` gave up after its first failure.** One `try` wrapped
  `_unminimize`, `visible`, `raise_` and `requestActivate`; if the weakest
  step threw, the three that actually raise the window never ran. Each step
  has its own guard now.
- **The plan importer still trusted the file extension.**
  `import_plan.parse_file()` branched on `.xlsx`/`.xlsm` while the ledger side
  had moved to sniffing content with `file_kind()`. An HTML table named
  `.xlsx` imported fine as a ledger but showed openpyxl's "File is not a zip
  file" as a plan. It now uses `file_kind()` too.

### 고친 것

- **닫는 태그가 없는 HTML 표가 한 줄도 안 읽히던 것.** 은행이 `.xls` 라고 주는
  파일이 사실은 HTML 표인 일이 흔한데, `</td>`·`</tr>` 를 빼먹는 것은 HTML 4
  에서 **합법**이고 한국 은행이 자주 그렇게 내보냅니다. `_TableReader` 가 칸을
  `handle_endtag` 에서만 담아서, 다음 `<td>` 가 시작되면 `self._cell` 을 덮어써
  글자가 사라졌습니다. 그러면 `read_table` 이 HTML 바이트를 CSV 로 다시 읽어 보고
  결국 '날짜·금액 머리글을 찾지 못했습니다' 로 끝났습니다 — 표가 눈에 보이는
  파일인데도요. 이제 **새 칸·새 줄·표 끝에서 쓰던 것을 먼저 닫아** 담고,
  `close()` 에서도 담아 중간에 끊긴 파일도 읽은 데까지 씁니다.
- **표가 여럿이면 진짜 머리글이 가려지던 것.** 설명에는 '줄이 가장 많은 표를
  쓴다' 고 적혀 있었지만 실제로는 페이지의 **모든 표를 한 목록에 이어 붙였습니다.**
  `find_header` 는 `rows[:15]` 만 훑으므로 위에 스무 줄짜리 조회조건 표가 붙어
  있으면 머리글이 영영 안 보였고, 결과는 `0건 · 못 읽은 줄 0건` — 까닭조차 안
  나왔습니다. 이제 표마다 따로 담고(표 안의 표도) **칸이 가장 많은** 표를, 같으면
  줄이 많은 쪽을 씁니다. 줄 수가 아니라 넓이로 고르는 까닭은, 조회조건 표가 두
  칸짜리로 길고 거래 표는 날짜·내용·금액·잔액으로 **넓기** 때문입니다.
- **두 해에 걸친 가져오기가 아직 절반만 보이던 것.** `Backend.applyImport()` 가
  달만 0 으로 넓히고 해는 `newest[:4]` 로 두어서, 12월~1월 내려받기(연말에 아주
  흔합니다)를 넣으면 1월이 있는 해로 가고 **12월 줄은 안 보였습니다** — 상태
  줄은 '40건을 가져왔습니다' 라고 하는데요. 이제 넣은 줄을 해마다 세어 **많이
  들어온 해**로 가고, 남은 건수를 상태 줄에 적어 줍니다('N건은 다른 해에
  있습니다'). `_ledger_year` 를 비워 '해 전체' 로 두는 길은 버렸습니다 —
  `ledgerPeriodText` 가 빈 값을 '기록 없음' 으로 읽고, 해 고르는 칸에도 그 자리가
  없기 때문입니다.
- **`single_instance.claim()` 이 죽은 서버를 돌려줄 수 있던 것.**
  `server.listen(name)` 의 결과를 안 봤습니다. 아이콘을 빠르게 두 번 누르면 둘 다
  연결에 실패하고, 둘 다 `removeServer` 를 부르고, 한쪽만 `listen` 에 성공합니다.
  진 쪽은 **아무도 안 듣는 서버**를 들고 '내가 그 하나다' 로 지나가 같은 파일을
  열었습니다 — 0.24.1 로 자동 저장이 진짜 돌기 시작했으니, 이 모듈이 막으려던
  덮어쓰기가 그대로 일어납니다. 이제 `removeServer()` **전에** `listen()` 을 먼저
  해 보고(그 한 줄이 리눅스·맥에서는 살아 있는 쪽의 소켓까지 지웁니다),
  `AddressInUseError` 면 한 번 더 말을 걸어 보고 누가 받으면 물러나며, 아무도 안
  받을 때만 흔적을 치웁니다.
- **`값` 표가 수입/지출을 가르지 못하던 것.** `rows_from_table()` 이
  `fmt.translate()` 를 `kind` 가 이미 `cost`/`income` 으로 정해진 **뒤에**
  적용했습니다. 그래서 `수입지출` 자리에 값 표를 둔 양식은 아무 효과가 없었고,
  `"*"` 한 줄이 정해진 값을 덮어써 **수입이 전부 지출**이 되었습니다. 이제 `kind`
  칸을 `_kind_from()` 전에 바꾸고, 뒤의 고리는 그 자리를 건너뜁니다.
- **`bring_to_front()` 가 첫 실패에서 포기하던 것.** `_unminimize`·`visible`·
  `raise_`·`requestActivate` 네 단계가 `try` 하나에 묶여 있어, 가장 약한 첫
  단계가 터지면 **창을 앞으로 올리는 세 단계가 아예 안 돌았습니다.** 단계마다
  따로 감쌌습니다.
- **계획 가져오기가 아직 확장자를 믿던 것.** 가계부 쪽은 `file_kind()` 로 속을
  보고 가르는데 `import_plan.parse_file()` 은 `.xlsx`/`.xlsm` 확장자로 갈랐습니다.
  이름만 `.xlsx` 인 HTML 표가 가계부로는 읽히고 계획으로는 openpyxl 의
  'File is not a zip file' 이 그대로 떴습니다. 여기도 `file_kind()` 를 씁니다.

---

## 0.24.1 — 2026-12-01

### Fixed

- **Autosave never ran after a normal start.** `Backend.__init__()` assigned
  `self._autosave_path_ok = False` *after* calling `_load_or_sample()`, which
  had already set it to `True` on opening the data file — so the later line put
  the permission straight back out. `autosaveOn` is `_autosave and
  _autosave_path_ok and _data_path.exists()`, so it stayed false for the whole
  run: everything had to be saved by hand, and work left unsaved vanished when
  the window closed (this is why an import of 99 entries sat there marked
  "저장 안 됨"). The flag is now set at the top of `__init__`, before the data
  file is read.
- **Overdue fixed entries were not written when the app started.**
  `_apply_fixed()` was only called from `_reset_ledger()` (loading a file or the
  sample) and `_fixed_touched()` (editing a rule), never from `__init__`, so the
  ordinary startup path — autoloading the data file — never wrote them, and
  neither did leaving the app open across a month boundary. `applyFixedNow()`
  exists to do it by hand but nothing calls it, and its own docstring claimed
  the app did it on launch. `__init__` now applies them at the end (after
  `_dirty` and the autosave timer exist) and says so in the status line.
- **Fixed entries written while loading a file were marked as already saved.**
  `loadFrom()` ran `_reset_ledger()`, which writes overdue entries and marks the
  workspace dirty, and then `_clear_dirty()` on the next line — "we just loaded
  it, so it matches the file". It did not: those entries existed only in memory.
  `_reset_ledger()` now returns how many it wrote and `loadFrom()` marks dirty
  again when it wrote any.
- **A wrong Excel password looked the same as no password at all.** The backend
  has reported `wrongPassword` since 0.23.0 but no QML read it, so both states
  showed the same grey hint. `ImportDialog`/`PlanImportDialog` now turn the line
  red and say "비밀번호가 맞지 않습니다 — 다시 넣어 주세요".

### Removed

- `Backend.fixedEntryCount()` — dead duplicate. The list model already hands the
  same number to QML as `made`, which is what the delete confirmation reads.

### 고친 것

- **평소 시작 경로에서는 자동 저장이 영영 안 돌았습니다.** `Backend.__init__()`
  이 `self._autosave_path_ok = False` 를 `_load_or_sample()` **뒤에** 적고
  있었습니다. 그 함수는 데이터 파일을 제대로 열면 허락을 `True` 로 켜 두는데,
  뒤늦게 도는 그 줄이 **도로 꺼 버린** 것입니다. `autosaveOn` 은
  `_autosave and _autosave_path_ok and _data_path.exists()` 라서 그 실행 내내
  거짓이었습니다 — 무엇을 하든 손으로 저장해야 했고, 저장 안 한 것은 창을 닫으면
  사라졌습니다 (가져온 99건이 '저장 안 됨' 인 채로 떠 있던 것이 이것 때문입니다).
  이제 `__init__` 맨 위, **파일을 읽기 전에** 세웁니다.
- **앱을 켤 때 밀린 고정 지출·수입이 안 적혔습니다.** `_apply_fixed()` 를 부르는
  곳이 `_reset_ledger()`(파일·예시 불러오기)와 `_fixed_touched()`(고정 항목을
  건드릴 때)뿐이어서, **평소 시작 경로(파일 자동 불러오기)는 어디도 안 지났습니다.**
  앱을 켜 둔 채 달이 바뀌어도 마찬가지였습니다. 손으로 할 `applyFixedNow()` 는
  있는데 **부르는 데가 없고**, 그 설명에는 '보통은 앱을 열 때 저절로 적힌다' 고
  적혀 있었습니다. 이제 `__init__` 끝에서 적고(`_dirty` 와 자동 저장 타이머가 다
  선 뒤여야 합니다) 상태 줄로 알려 줍니다.
- **불러오기 때 적힌 고정 내역이 '저장됨' 으로 덮였습니다.** `loadFrom()` 이
  `_reset_ledger()` 로 밀린 내역을 적어 '저장해야 함' 이 됐는데, 바로 다음 줄
  `_clear_dirty()` 가 '막 불러왔으니 파일과 같다' 고 지웠습니다. 같지 않았습니다 —
  그 내역은 메모리에만 있었습니다. 이제 `_reset_ledger()` 가 적은 건수를 돌려주고,
  `loadFrom()` 이 적힌 것이 있으면 '저장해야 함' 을 되살립니다.
- **엑셀 비밀번호가 틀렸을 때와 아직 안 넣었을 때가 같아 보였습니다.** backend 는
  0.23.0 부터 `wrongPassword` 를 알려 주고 있었는데 **QML 이 그걸 안 읽어서**,
  둘 다 같은 회색 안내가 떴습니다. 이제 `ImportDialog`·`PlanImportDialog` 가 그
  줄을 빨갛게 바꾸고 '비밀번호가 맞지 않습니다 — 다시 넣어 주세요' 라고 적습니다.

### 뺀 것

- `Backend.fixedEntryCount()` — 죽은 중복. 같은 수를 목록 모델이 이미 `made` 로
  QML 에 주고 있고, 삭제 확인 팝업도 그것을 읽습니다.

---

## 0.24.0 — 2026-12-01

### Added

- **The app refuses to start twice, and brings the running window forward
  instead** (`capital_calc/single_instance.py`, wired up in `main.py` before the
  data file is read). Two windows share one `capital_data.json` and both
  autosave, so whichever saved last wiped the other's work outright — and the
  undo stack is per-window, so there was nothing to undo with. Startup now
  claims a named `QLocalServer`; a second launch that can reach that channel
  says "come to the front", prints one line and exits 0. On Windows the channel
  dies with the process, so a crash leaves nothing stale behind; on Linux/macOS
  `removeServer()` clears the leftover socket first. If the channel cannot be
  claimed at all the app starts anyway — the point is to prevent two windows,
  not to keep the app from running. `--screenshot`, `QT_QPA_PLATFORM=offscreen`
  and `CAPITAL_ALLOW_MULTI=1` skip the guard, because the tests drive several
  windows at once. Anything arriving on the channel is read and discarded: it
  can only raise the window, never ask the app to do something. Raising
  touches nothing inside the window — the screen you were on, the period you
  picked, unsaved changes and the undo stack all stay as they were. A minimized
  window is restored by clearing only the `WindowMinimized` flag
  (`_unminimize()`), not with `showNormal()`, which would drop a maximized
  window back to its normal size.

### 더한 것

- **앱이 두 번 뜨지 않습니다 — 대신 떠 있는 창이 앞으로 옵니다**
  (`capital_calc/single_instance.py`, `main.py` 에서 **데이터를 읽기 전에**
  겁니다). 창이 둘이면 한 `capital_data.json` 을 둘이 들고 자동 저장까지 해서,
  **나중에 저장한 쪽이 먼저 쪽의 일을 통째로 덮었습니다.** 되돌리기 더미는 창마다
  따로라 되돌릴 수도 없었습니다. 이제 뜰 때 이름 붙은 `QLocalServer` 로 자리를
  잡고, 두 번째로 뜬 쪽은 그 통로에 말이 닿으면 '앞으로 와 달라' 고만 전하고 한
  줄 적은 뒤 0 으로 끝납니다. 윈도우에서는 이 통로가 프로세스와 함께 사라져서 앱이
  죽어도 찌꺼기가 남지 않고, 리눅스·맥은 `removeServer()` 로 먼저 치웁니다.
  자리를 아예 못 잡으면 **그냥 띄웁니다** — 막는 것이 목적이지 못 뜨게 하는 것이
  목적이 아닙니다. `--screenshot`·`QT_QPA_PLATFORM=offscreen`·`CAPITAL_ALLOW_MULTI=1`
  일 때는 막지 않습니다 (테스트가 창을 여러 개 띄웁니다). 통로로 들어온 글은 읽어서
  버립니다 — 창을 앞으로 올리는 것 말고는 아무것도 시킬 수 없습니다.
  앞으로 올릴 때 **창 안의 것은 하나도 건드리지 않습니다** — 보던 화면도, 고르던
  기간도, 저장 안 된 변경도, 되돌리기 더미도 그대로입니다. 내려놓은(최소화) 창은
  `showNormal()` 대신 `_unminimize()` 가 **'최소화' 딱지만 떼어** 되돌립니다.
  `showNormal()` 을 쓰면 최대화해 둔 창이 보통 크기로 풀려 버립니다.

---

## 0.23.0 — 2026-12-01

### Added

- **A password-protected Excel file can now be opened by typing the password.**
  Bank downloads (Toss Bank's 거래내역 among them) are ECMA-376 encrypted
  `.xlsx`, which is an OLE container, not a zip. `import_ledger.xlsx_source()`
  decrypts it **in memory** through `msoffcrypto` (new dependency,
  `msoffcrypto-tool>=5.4`) and hands openpyxl a `BytesIO`; nothing decrypted is
  ever written to disk, because that file would be bank data without its
  password. Both importers pass through the same door —
  `import_plan._sheets()` too, so the 계획 가져오기 gets it as well.
- The password itself is never kept. `Backend` remembers only the **path**
  (`_import_path` / `_plan_import_path`) so `retryImportWithPassword()` can
  re-read it; the password lives as a slot argument and nowhere else — not in
  `capital_data.json`, not in the status line, and not in any exception text
  (`_decrypt_xlsx` deliberately raises its own messages and drops the library's,
  since `previewImportFile` puts `str(e)` on screen). The QML field is
  `echoMode: TextInput.Password` and is cleared the moment it is used.
- `NeedsPassword` and `WrongPassword` are separate exception types (both
  `ValueError` subclasses, so existing `except ValueError` callers are
  unaffected). The import dialogs show the password field on `needsPassword`,
  which is what tells "the file is locked" apart from "the file is broken".

### Changed

- **Two category labels are shorter: `현금/자산` → `현금`, `보증금/매매가` →
  `보증금`.** The label *is* the serialized value — `Item.to_dict()` writes
  `category.value` — so both old spellings are now in `CATEGORY_ALIASES`;
  without them `Category("현금/자산")` raises `ValueError` and a file saved by
  0.22.0 or earlier does not open at all. `CATEGORY_ALIASES` gained a comment
  saying so, and `test_old_files_still_open_after_the_deposit_rename` now
  round-trips both old names. `match_category()` in `import_plan.py` already
  consults the alias table, so an Excel sheet written with the old names still
  imports.

### Added (.xls)

- **`.xls` files import now** (신한은행 and others hand out nothing else). The
  extension is not trusted: `import_ledger.file_kind()` sniffs the first 8 KiB and
  routes the file, because a bank's `.xls` is one of three different things.
  A real BIFF workbook (OLE container) goes through `xlrd`, which is optional —
  without it the message says exactly what to install instead of failing with
  openpyxl's "File is not a zip file". An **HTML table saved as `.xls`**, very
  common from Korean banks, is read by `_TableReader` on the stdlib
  `html.parser`, filling `colspan` with blanks so the columns stay aligned with
  the header. **Excel 2003 XML (SpreadsheetML)** is read with `xml.etree`,
  honouring `ss:Index` for the cells a sheet simply omits. Neither needs a new
  dependency. A file named `.xlsx` whose contents are CSV now works too, and the
  file dialogs offer `*.xls`.

### Added (bank formats)

- **Per-bank column maps, as data rather than code** (`capital_calc/bank_formats.json`,
  read by `capital_calc/bank_formats.py`). Header-name guessing cannot sort out
  columns whose meaning differs between banks: Toss Bank's `계좌번호` is the
  counterparty's account and must be dropped, while its `거래 유형` is both the
  income/expense marker and the payment method. A format entry lists the headers
  that identify it and maps each column to one of `날짜 내용 금액 출금 입금
  수입지출 분류 결제수단 메모`, to an empty string to drop it, or to a list to
  send one column to two places; a `값` table rewrites values (`체크카드결제` →
  `카드`, with `"*"` as the catch-all), and several columns aimed at `메모` are
  joined with ` · `. `find_header()` prefers a matching format and otherwise
  falls back to the old name guessing, so banks that are not written down still
  import. `rows_from_table()` and `find_header()` now carry `{자리: [열 번호들]}`
  instead of a single column each, and the preview's "어떻게 읽었는지" names the
  format that matched. `CAPITAL_BANK_FORMATS` points at your own file, which wins.
  Three formats ship: **신한은행 거래내역조회**, **농협 입출금거래내역** and
  **토스뱅크 거래내역**. Shinhan hands out a semicolon `.txt` and an `.xls` with
  the same headers, and like NH it has the columns the other way round: `적요`
  is the method (카드결제, 오픈뱅킹 이체) while the shop sits in `내용`
  (한국도로공사), so without a map the ledger filled with "카드결제". Its `적요`
  feeds both 결제수단 and 분류, which is how `통신` lands as 자동이체 + 통신. The
  map lists `출금(원)` and `출금` both, since a header that is absent is simply
  unused — Shinhan's `.xls` and `.txt` carry the same header row, and the two
  now import to byte-identical rows. The Excel one writes `0` into the money
  column that does not apply where the text one leaves it empty, which
  `rows_from_table()` already handled (a falsy 0 falls through to the other
  column) and which a test now pins. NH puts the
  transaction method in `거래내용` (현금IC구매, 실시간이체, NH체크) and the shop in
  `거래기록사항`, so without a map the ledger filled up with "현금IC구매" and lost
  the merchant; the map swaps them and drops `순번`, `거래후잔액` and the branch
  column. A value key written as `~말` matches when the value *contains* that
  word, which is what makes `NH체크`, `체크카드` and `카드결제` all land on `카드`
  without listing every wording a bank invents.
- **A trailing notice line is no longer counted as a row that failed.**
  `rows_from_table()` reported "날짜를 못 읽었습니다" for any row without a
  readable date, including the sentence NH appends under the table
  ("고객님이 요청하신 대로 위와 같이 처리하였습니다"), so a clean import still
  showed "못 읽은 줄 1건". A row with no date **and** no money in any of
  `amount`/`out`/`inc` is now skipped quietly.

### Fixed

- **The detached item-list window could turn 미래 보기 on but could not change
  the month it compares against.** 0.21.0 tied the future columns to the plan
  period (`backend.months`), and the only control for it sat in `Main.qml`'s
  settings grid — so the pane's own hint read "바꾸려면 위쪽 ＋ / − 를
  누르세요" while that window has no such button. The control is now
  `qml/PeriodField.qml`, used by both windows (`compact: true` folds the preset
  button row away for the window header), and the hint points at the 기간 field
  instead of a button that may not be there.
- **The 600개월 cap only guarded one of the two doors.** It lived in the QML
  field (`IntValidator`, the ＋ button's `enabled`), but `endDate` →
  `Backend._set_end_date()` wrote `months` straight from `month_offset()`, so a
  종료일 of 2099-01-01 set 876 — and the field then displayed a number its own
  validator rejects. `MAX_MONTHS` and `capped_months()` now live in
  `backend.py`: `_set_months()`, `_set_end_date()`, `Backend.__init__()` and
  `_replace_plan()` all pass through them, so a hand-edited `capital_data.json`
  or a loaded scenario is clamped too. QML reads the limit from
  `backend.maxMonths` rather than hard-coding 600 again.
  `_set_end_date()` clamps **before** comparing: clamping inside the setter
  alone would leave `months` unchanged, emit no signal, and strand the typed
  date in the 종료일 field.
- **Account numbers turned into payment methods.** `HEADER_KEYS` maps a column
  whose name contains `계좌` to `pay`, which is right for a "결제계좌: 신한은행"
  column but wrong for the `계좌번호` column every bank export carries. The
  numbers went in as payment methods, and since `Ledger.pays_used()` appends
  every value outside `LEDGER_PAYS`, the payment-method dropdown filled up with
  `11101048482`-style entries. `import_ledger.pay_label()` now drops a value
  whose characters are all digits once `-`, `.`, spaces, `*` and brackets are
  removed and that is eight or more digits long; anything with letters in it
  (`신한은행`) is kept.
- **The ledger list stayed on "no records" until the app was restarted.**
  `qml/LedgerView.qml` decided whether to show the list or the empty-state
  placeholder with `backend.ledgerItems.rowCount()`. That is a plain method, and
  `ledgerItems` is a `constant=True` property, so the binding had no change
  notification to follow: it ran once when the view was built and then only when
  `calendarOn` toggled. Resetting the model — importing a file, loading a file,
  undo — refilled the list with rows the ListView never became visible for, which
  is why the heading counted 98 entries while the pane said the month was empty,
  and why saving and relaunching "fixed" it. Both bindings now watch
  `entryList.count`, a notifying ListView property that follows a model reset.
- **After an import the ledger jumped to the newest *month*, which could show
  one row out of a hundred — or none at all.** The Toss Bank file held 98 rows
  in November and 1 in December, so importing 99 entries left the list showing
  December's single row. Worse, `applyImport()` only moved the period
  `if not self._ledger_year`, so when a period was already being viewed the
  entries could land outside it and nothing appeared. It now collects the
  months it actually wrote and goes to that month when they share one, or to
  the whole year when they span several.
- **The ledger list could go empty while its title still counted the entries**
  ("가계부 내역 · 2026년 (99건)" above "2026년 기록이 없습니다"). The title comes
  from `ledgerSummary` (counted over `ledgerPeriod`), the list from
  `LedgerModel._period`, and the two could drift apart: the `ledgerYear` /
  `ledgerMonth` setters cleared `_ledger_day` **outside** their `if`, so picking
  the same year or month again dropped the day selection without calling
  `_apply_period()` — the model stayed on that one day, and if that day had no
  entries the whole list looked empty. Both setters now treat "a day was
  cleared" as a change. `_ledger_touched()` also re-asserts the period on every
  ledger change (a no-op when it already matches), so any such drift heals
  itself the next time anything is added, edited or imported.
- **Excel files written by something other than Excel were read as empty.**
  After the Toss Bank file decrypted, the dialog said "엑셀 '토스뱅크 거래내역'
  시트 — 날짜·금액 머리글을 찾지 못했습니다", and a peek showed **0 rows** on a
  sheet that plainly has them. openpyxl's `read_only` mode trusts the sheet's
  `<dimension>`; writers that are not Excel often leave it empty or as `A1`
  (the giveaway is openpyxl's "Workbook contains no default style" warning), so
  iteration stops at the first cell. The new `import_ledger.open_sheets()`
  calls `reset_dimensions()` to make it scan to the end and, if that still
  yields nothing, re-opens the workbook without `read_only` — the slow path is
  paid only when the fast one found no rows at all. Verified against a copy of
  a healthy workbook with its `<dimension>` rewritten to `A1`: 1 row before,
  3 after, and a healthy file reads the same either way.
- `_rows_from_xlsx()` now takes **the first sheet that has rows** instead of
  sheet 0; bank files sometimes put a notice or summary on the first sheet.
  `import_plan._sheets()` shares `open_sheets()`, so the 계획 가져오기 is fixed
  by the same change.
- **A password-protected Excel file now says so.** Toss Bank's 거래내역
  download is an ECMA-376 encrypted `.xlsx`, which is an OLE container rather
  than a zip, so `openpyxl` raised `File is not a zip file` and the import
  dialog showed exactly that — nothing about a password. `read_table()` now
  checks the first eight bytes for the OLE magic and reads the container's
  stream names (UTF-16LE, readable without the password): `EncryptedPackage`
  means encrypted, `Workbook`/`Book` means an old `.xls`. Each gets its own
  message saying what to do. Opening such a file is still not supported — this
  only explains the failure. Both importers share `read_table()`, so the plan
  importer gets it too.
- **The import error was printed twice** — "읽지 못했습니다. 읽지 못했습니다:
  File is not a zip file". `ImportDialog.qml`/`PlanImportDialog.qml` prefix the
  label themselves, and `previewImportFile()`/`previewPlanImportFile()` were
  putting it in `problems[0]` as well. The backend now passes the bare reason.
- `ItemListPane.futureSwitchVisible` is gone. Nothing ever set it to `false`,
  and the comment above it claimed the detached window has no 미래 보기 switch —
  it has had one since 0.18.0.

### 더한 것

- **암호가 걸린 엑셀을 비밀번호를 넣어 열 수 있습니다.** 은행 내려받기(토스뱅크
  거래내역도)는 ECMA-376 으로 암호화된 `.xlsx` 인데, 이건 zip 이 아니라 OLE
  통입니다. `import_ledger.xlsx_source()` 가 `msoffcrypto`(새 의존성
  `msoffcrypto-tool>=5.4`)로 **메모리에서** 풀어 openpyxl 에 `BytesIO` 를
  넘깁니다. 푼 것을 **디스크에 쓰지 않습니다** — 그 파일은 암호 없는 은행
  자료이기 때문입니다. 두 가져오기가 같은 문을 지납니다
  (`import_plan._sheets()` 도 그래서 계획 가져오기도 함께 됩니다).
- **비밀번호는 들고 있지 않습니다.** `Backend` 는 **파일 경로만** 기억해
  (`_import_path`·`_plan_import_path`) `retryImportWithPassword()` 가 그 파일을
  다시 읽습니다. 비밀번호는 슬롯 인자로만 살고 `capital_data.json` 에도, 상태
  줄에도, 예외 글에도 들어가지 않습니다 — `_decrypt_xlsx` 는 라이브러리 예외를
  버리고 제 말만 올립니다 (`previewImportFile` 이 `str(e)` 를 화면에 그대로
  띄우기 때문입니다). 화면 칸은 `echoMode: TextInput.Password` 이고 쓰는 즉시
  비웁니다.
- `NeedsPassword`·`WrongPassword` 를 **따로 세운 예외**로 두었습니다(둘 다
  `ValueError` 의 아래라 `except ValueError` 로 받던 자리는 그대로입니다).
  가져오기 창은 `needsPassword` 를 보고 비밀번호 칸을 띄웁니다 — '잠긴 파일'과
  '깨진 파일'을 가르는 것이 이 칸입니다.

### 바뀐 것

- **분류 이름 둘이 짧아졌습니다: `현금/자산` → `현금`, `보증금/매매가` →
  `보증금`.** 저장 파일에 들어가는 값이 **바로 이 이름**이어서
  (`Item.to_dict` 가 `category.value` 를 적습니다) 옛 이름 둘을
  `CATEGORY_ALIASES` 에 넣었습니다 — 없으면 `Category("현금/자산")` 이
  `ValueError` 를 내고 0.22.0 까지 저장한 파일이 **아예 안 열립니다.**
  `CATEGORY_ALIASES` 에 그 까닭을 주석으로 적고,
  `test_old_files_still_open_after_the_deposit_rename` 이 옛 이름 둘을 다
  왕복합니다. 엑셀 가져오기(`import_plan.match_category`)는 이미 알리아스를
  보므로 옛 이름으로 적은 표도 그대로 읽힙니다.

### 더한 것 (.xls)

- **`.xls` 도 가져옵니다** (신한은행처럼 그것밖에 안 주는 곳이 있습니다).
  확장자는 믿지 않습니다 — `import_ledger.file_kind()` 가 앞 8 KiB 를 들여다보고
  가릅니다. 은행이 '.xls' 라고 주는 것이 사실 셋 중 하나이기 때문입니다.
  **진짜 옛 엑셀**(BIFF, OLE 통)은 `xlrd` 로 읽습니다. 이것만 따로 받아야 하고,
  없으면 무엇을 받으라고 **말해 줍니다** — 전에는 openpyxl 이 내는
  `File is not a zip file` 만 떴습니다. **이름만 .xls 인 HTML 표**(한국 은행에
  아주 흔합니다)는 파이썬에 딸려 오는 `html.parser` 로 읽습니다 — `_TableReader`
  가 `colspan` 을 빈 칸으로 메워서 머리글과 값이 밀리지 않게 합니다.
  **엑셀 2003 XML**은 `xml.etree` 로 읽고, 시트가 아예 안 적는 빈 칸은
  `ss:Index` 로 메웁니다. 뒤의 둘은 받을 것이 없습니다. 이름이 `.xlsx` 인데 속이
  CSV 인 파일도 읽히고, 파일 고르는 창에 `*.xls` 가 들어갑니다.

### 더한 것 (은행 양식)

- **은행별 칸 지도를 코드가 아니라 데이터로** (`capital_calc/bank_formats.json`,
  읽는 쪽은 `capital_calc/bank_formats.py`). 머리글 이름 짐작만으로는 **추려낼 수가
  없습니다** — 토스뱅크의 `계좌번호` 는 이름만 보면 결제수단 같지만 상대 계좌라
  버려야 하고, `거래 유형` 은 수입/지출이면서 결제수단입니다. 양식 한 칸에
  '이 머리글들이 다 있으면 이 양식' 과 칸 지도를 적습니다: 자리는 `날짜 내용 금액
  출금 입금 수입지출 분류 결제수단 메모`, 빈 문자열이면 그 칸을 **버리고**, 목록으로
  적으면 한 칸을 두 자리로 보냅니다. `값` 표로 말을 바꿔 적을 수 있고
  (`체크카드결제` → `카드`, `"*"` 는 그 밖의 모든 말), `메모` 로 보낸 칸이 여럿이면
  ` · ` 로 이어 붙입니다. `find_header()` 는 짝이 맞는 양식을 먼저 쓰고, 없으면
  예전처럼 이름으로 짐작하므로 **적어 두지 않은 은행도 그대로 읽힙니다.**
  그러느라 `find_header()`·`rows_from_table()` 이 `{자리: 열 번호}` 대신
  `{자리: [열 번호들]}` 를 들고 다닙니다. 미리보기의 '어떻게 읽었는지' 에 어느
  양식이 걸렸는지 보입니다. 내 양식 파일은 `CAPITAL_BANK_FORMATS` 로 가리킵니다.
  양식 셋이 함께 들어갑니다 — **신한은행 거래내역조회**, **농협 입출금거래내역**,
  **토스뱅크 거래내역**. 신한은 세미콜론 `.txt` 와 `.xls` 를 같은 머리글로 주는데,
  농협과 똑같이 칸이 뒤집혀 있습니다 — `적요` 가 수단(카드결제·오픈뱅킹 이체)이고
  상호는 `내용`(한국도로공사)입니다. 지도가 없으면 가계부가 '카드결제' 로만
  채워졌습니다. 신한의 `적요` 는 **결제수단과 분류 둘 다**로 보내서 `통신` 이
  자동이체 + 통신 분류로 들어갑니다. 머리글은 `출금(원)` 과 `출금` 을 둘 다 적어
  뒀습니다 — 없는 쪽은 그냥 안 쓰입니다. 신한의 `.xls` 와 `.txt` 는 머리글이 같고,
  이제 **두 파일이 한 줄도 다르지 않게** 들어옵니다. 엑셀판은 해당 없는 금액 칸에
  빈 칸 대신 `0` 을 적는데, `rows_from_table()` 이 이미 0 을 거짓으로 보고 반대쪽
  칸으로 넘어가도록 돼 있었습니다 (그 덕에 지출이 수입으로 뒤집히지 않습니다).
  테스트로 묶어 뒀습니다.
  농협은 `거래내용` 이 수단(현금IC구매·실시간이체·NH체크)이고 상호는
  `거래기록사항` 에 있어서, 지도가 없으면 가계부에 '현금IC구매' 만 쌓이고 어디서
  썼는지가 사라졌습니다. 지도가 둘을 바꿔 넣고 `순번`·`거래후잔액`·`거래점` 은
  버립니다. 값 표의 `~말` 은 **그 말이 들어 있으면** 걸리는 규칙이라,
  `NH체크`·`체크카드`·`카드결제` 를 하나하나 적지 않아도 다 `카드` 가 됩니다.
- **맨 아래 안내 문장을 '못 읽은 줄' 로 세던 것.** `rows_from_table()` 이 날짜를
  못 읽은 줄을 모두 까닭으로 올려서, 농협 파일 끝에 붙는 '고객님이 요청하신 대로
  위와 같이 처리하였습니다' 한 줄 때문에 멀쩡한 가져오기에도 '못 읽은 줄 1건' 이
  떴습니다. 날짜도 없고 `amount`·`out`·`inc` 어디에도 금액이 없으면 조용히
  건너뜁니다.

### 고친 것

- **떼어 낸 항목 목록 창에서는 미래 보기를 켤 수는 있어도 견줄 시점을 바꿀 수가
  없었습니다.** 0.21.0 에서 미래 칸을 계획 기간(`backend.months`)에 묶었는데,
  그 기간 칸은 `Main.qml` 설정 줄에만 있었습니다. 그래서 목록 안 안내 글은
  "바꾸려면 위쪽 ＋ / − 를 누르세요" 라고 하면서 **그 창에 없는 단추**를
  가리키고 있었습니다. 칸을 `qml/PeriodField.qml` 로 떼어 두 창이 같은 것을
  쓰고(`compact: true` 면 단추 줄을 접어 창 머리에 한 줄로 섭니다), 안내 글은
  단추가 아니라 '기간' 칸을 가리킵니다.
- **600개월 상한이 문 한쪽에만 걸려 있었습니다.** 상한은 QML 쪽
  (`IntValidator`, ＋ 단추의 `enabled`)에만 있었고, 종료일은
  `Backend._set_end_date()` 가 `month_offset()` 값을 그대로 `months` 에
  밀어 넣었습니다 — 종료일에 `2099-01-01` 을 치면 **876** 이 들어갔고, 그러면
  기간 칸은 제 validator 가 안 받는 수를 띄우고 있게 됩니다. 이제
  `MAX_MONTHS` 와 `capped_months()` 가 `backend.py` 에 있고
  `_set_months()`·`_set_end_date()`·`Backend.__init__()`·`_replace_plan()` 이
  모두 그 문을 지납니다 — 손으로 고친 `capital_data.json` 이나 갈아탄
  시나리오도 잘라서 받습니다. QML 은 600 을 또 적어 두지 않고
  `backend.maxMonths` 를 읽습니다.
  `_set_end_date()` 는 **견주기 전에** 자릅니다. 세터 안에서만 자르면 기간이
  안 바뀌어 신호가 나가지 않고, 종료일 칸에는 친 날짜가 그대로 남습니다.
- **계좌번호가 결제수단으로 들어오던 것.** `HEADER_KEYS` 는 이름에 `계좌` 가
  들어간 칸을 `pay` 로 봅니다 — '결제계좌: 신한은행' 같은 칸에는 맞지만, 은행
  파일마다 달려 있는 `계좌번호` 칸에는 틀립니다. 번호가 그대로 결제수단이 되고,
  `Ledger.pays_used()` 가 `LEDGER_PAYS` 에 없는 값을 다 뒤에 붙이기 때문에
  결제수단 고르는 칸이 `11101048482` 같은 번호 목록이 됐습니다. 이제
  `import_ledger.pay_label()` 이 `-` `.` 공백 `*` 괄호를 뺀 나머지가 전부 숫자이고
  여덟 자 이상이면 버립니다. 글자가 섞인 값(`신한은행`)은 그대로 둡니다.
- **앱을 다시 띄우기 전까지 목록이 '기록이 없습니다' 에서 안 돌아오던 것.**
  `qml/LedgerView.qml` 이 목록을 보일지 빈 자리 안내를 보일지
  `backend.ledgerItems.rowCount()` 로 정하고 있었습니다. 이건 그냥 **함수**이고
  `ledgerItems` 도 `constant=True` 속성이라, 바인딩이 따라갈 알림이 없습니다 —
  화면을 만들 때 한 번, 그리고 `calendarOn` 이 바뀔 때만 다시 돌았습니다. 그래서
  모델이 다시 채워져도(파일에서 가져오기·불러오기·되돌리기) ListView 는 숨은
  채였고, 제목은 98건인데 칸에는 '그 달 기록이 없습니다' 가 떴습니다. 저장하고
  다시 띄우면 보였던 것도 이 때문입니다(창을 새로 만들 때 이미 98줄이라서).
  이제 두 바인딩이 `entryList.count` 를 봅니다 — 모델이 reset 되면 따라 바뀌는,
  알림이 있는 ListView 속성입니다.
- **가져온 뒤 '가장 최근 달' 로 가는 바람에, 백 건을 넣고도 한 줄만(또는 한
  줄도) 안 보이던 것.** 토스뱅크 파일은 11월 98건 + 12월 1건이어서, 99건을
  넣으면 12월로 가 **1건**만 섰습니다. 게다가 `applyImport()` 는
  `if not self._ledger_year` 일 때만 기간을 옮겨서, 이미 어떤 기간을 보고 있었다면
  넣은 내역이 그 기간 밖일 때 **한 줄도** 안 보였습니다. 이제 실제로 넣은 줄들이
  어느 달에 떨어졌는지 모아 두었다가, 한 달에 몰려 있으면 그 달로, 여러 달에
  걸쳐 있으면 **그 해 전체**로 갑니다.
- **제목은 건수를 세는데 목록은 비어 보이던 것**
  (`가계부 내역 · 2026년 (99건)` 아래에 `2026년 기록이 없습니다`). 제목은
  `ledgerSummary`(`ledgerPeriod` 로 센 것)에서 오고 목록은 `LedgerModel._period`
  로 추린 줄인데, 이 둘이 어긋날 수 있었습니다 — `ledgerYear`·`ledgerMonth`
  설정자가 `_ledger_day` 를 **if 바깥에서** 비웠기 때문입니다. 같은 해나 같은
  달을 다시 고르면 하루 선택만 풀리고 `_apply_period()` 는 안 불려, 모델은 그
  하루에 머물렀습니다. 그 하루에 내역이 없으면 목록이 통째로 비어 보였습니다.
  이제 두 설정자 모두 '하루 선택이 풀린 것' 도 바뀐 것으로 봅니다. 그리고
  `_ledger_touched()` 가 내역이 바뀔 때마다 기간을 **다시 밀어** 줍니다(같으면
  아무 일도 안 합니다) — 어떤 길로 어긋났든 다음에 무언가를 더하거나 고치거나
  가져오면 제자리로 옵니다.
- **엑셀이 아닌 프로그램이 만든 엑셀을 빈 파일로 읽던 것.** 토스뱅크 파일이
  암호가 풀린 뒤에도 `엑셀 '토스뱅크 거래내역' 시트 — 날짜·금액 머리글을 찾지
  못했습니다` 가 떴고, 들여다보니 줄이 분명히 있는 시트가 **0줄**로 읽히고
  있었습니다. openpyxl 의 `read_only` 모드는 시트가 적어 둔 `<dimension>` 을
  믿는데, 엑셀이 아닌 프로그램이 만든 파일은 그 칸이 비었거나 `A1` 로만 적혀
  있는 일이 있습니다(openpyxl 의 `Workbook contains no default style` 경고가 그
  표시입니다). 그러면 첫 칸에서 훑기가 끝납니다. 새로 둔
  `import_ledger.open_sheets()` 가 `reset_dimensions()` 로 그 값을 잊게 해 끝까지
  훑고, 그래도 한 줄도 없으면 `read_only` 없이 다시 엽니다 — 느린 길은 **한 줄도
  못 읽었을 때만** 지납니다. 멀쩡한 파일의 `<dimension>` 만 `A1` 로 바꿔 둔
  사본으로 확인했습니다: 고치기 전 1줄, 고친 뒤 3줄, 멀쩡한 파일은 양쪽 다 같음.
- `_rows_from_xlsx()` 가 시트 0번 대신 **줄이 있는 첫 시트**를 씁니다. 은행
  파일은 첫 장이 안내·요약이고 거래가 그 다음 장인 일이 있습니다.
  `import_plan._sheets()` 도 `open_sheets()` 를 함께 쓰므로 계획 가져오기도
  같이 고쳐졌습니다.
- **암호 걸린 엑셀이 왜 안 열리는지 말해 줍니다.** 토스뱅크 거래내역
  내려받기가 ECMA-376 으로 암호화된 `.xlsx` 인데, 이건 zip 이 아니라 OLE 통이라
  `openpyxl` 이 `File is not a zip file` 을 냈고 가져오기 창에 그 말이 그대로
  떴습니다 — 비밀번호 이야기는 어디에도 없었습니다. 이제 `read_table()` 이 첫
  여덟 글자로 OLE 통인지 보고, 통 안의 스트림 이름(UTF-16LE 라 비밀번호 없이도
  이름은 읽힙니다)으로 가릅니다 — `EncryptedPackage` 면 암호,
  `Workbook`/`Book` 이면 옛 `.xls`. 각각 무엇을 하면 되는지 적어 줍니다.
  **여는 것은 아직 안 됩니다** — 왜 못 읽는지만 말해 줍니다. 두 가져오기가
  `read_table()` 을 같이 쓰므로 계획 가져오기도 함께 고쳐졌습니다.
- **가져오기 오류가 두 번 찍히던 것** — "읽지 못했습니다. 읽지 못했습니다:
  File is not a zip file". `ImportDialog.qml`·`PlanImportDialog.qml` 이 그 말을
  앞에 붙이는데 `previewImportFile()`·`previewPlanImportFile()` 도 같은 말을
  `problems[0]` 에 넣고 있었습니다. 이제 백엔드는 까닭만 넘깁니다.
- `ItemListPane.futureSwitchVisible` 을 걷었습니다. 아무도 `false` 를 주지
  않았고, 그 위 주석은 떼어 낸 창에 미래 보기 스위치가 없다고 적혀 있었습니다 —
  0.18.0 부터 거기도 섭니다.

---

## 0.22.0 — 2026-11-25

### Added

- **기간 can be typed now.** The control's own comment said it: "직접 치는 칸은
  없고". Reaching 18개월 meant clicking ＋ fourteen times, because the only
  destinations were the five preset buttons (6개월/1년/2년/3년/5년) and a
  one-month step. That was tolerable while 기간 only set the end date; it is
  not now that the same number also drives 미래 보기 and the 비중 donut.
  The read-only `기간 N개월` label is replaced by a `TextField` (objectName
  `monthsField`) in that same spot — the grid row holds four controls side by
  side, so there was no width for it in the button row, and putting it where
  the number was already read keeps the eye still. ↑/↓ step a month inside the
  field and PageUp/PageDown step a year.
- `3개월` joins the preset buttons. Short plans had no button at all.
- Past 12 months the row reads the span back in years — `18` shows
  `· 1년 6개월` next to it, `36` shows `· 3년`.

### Fixed

- The 기간 input is capped at **600개월 (50년)**. `Backend._set_months()` only
  clamps at 0, and every month added makes the plan re-walk its items, so a
  slipped keystroke of `99999` would have frozen the window. The ＋ button
  disables at the cap, and `IntValidator` refuses the keystroke.
- Emptying the field no longer throws. `parseInt("")` is `NaN`, and the old
  path would have reached `Backend._set_months()` → `int(nan)` → `ValueError`;
  `periodBox.commit()` now catches `NaN` and puts the current value back.

### 더한 것

- **기간을 직접 칠 수 있습니다.** 그 칸 주석에 "직접 치는 칸은 없고" 라고 적혀
  있었습니다. 18개월로 가려면 ＋ 를 **열네 번** 눌러야 했습니다 — 갈 수 있는
  곳이 단추 다섯(6개월·1년·2년·3년·5년)과 한 달씩뿐이었으니까요. 기간이
  종료일만 정할 때는 견딜 만했지만, 이제 같은 숫자가 **미래 보기와 비중 도넛**
  까지 움직입니다. 읽기만 하던 `기간 N개월` 글씨 자리에 입력칸
  (objectName `monthsField`)을 앉혔습니다 — 이 칸은 넷이 한 줄에 서는 그리드
  안이라 단추 줄에 끼울 폭이 없었고, 읽던 숫자 자리에 두면 눈이 덜 움직입니다.
  칸 안에서 ↑↓ 는 한 달, PageUp/PageDown 은 한 해씩 갑니다.
- 단추에 `3개월` 을 더했습니다. 짧은 계획은 누를 단추가 아예 없었습니다.
- 12개월이 넘으면 몇 년 몇 달인지 옆에 읽어 줍니다 — `18` 이면 `· 1년 6개월`,
  `36` 이면 `· 3년`.

### 고친 것

- 기간 입력을 **600개월(50년)** 에서 끊습니다. `Backend._set_months()` 는 0 에서만
  막고, 기간이 길어지면 달마다 항목을 다시 훑으므로 손이 미끄러져 `99999` 가
  들어가면 창이 그 자리에서 멈췄을 것입니다. ＋ 단추는 끝에서 꺼지고,
  `IntValidator` 가 그 글쇠를 아예 안 받습니다.
- 칸을 비워도 터지지 않습니다. `parseInt("")` 는 `NaN` 이고, 그대로 가면
  `Backend._set_months()` 의 `int(nan)` 에서 `ValueError` 가 납니다.
  `periodBox.commit()` 이 `NaN` 을 막고 쓰던 값을 되비칩니다.

---

## 0.21.0 — 2026-11-25

### Changed

- **미래 보기 is now tied to the 기간 at the top; its own month chips are gone.**
  The screen had two places that answered "how many months ahead?". The header
  owns one (`기간 n개월` with ＋/− and the 6개월/1년/2년/3년/5년 buttons), and
  the hero number, the 요약 card and the trend chart all read `backend.months`
  from it. `ItemListPane` owned the other — a `언제와 견줄까요` row of chips
  over `futureSteps: [1, 2, 3, 6, 12, 24]` writing `futureMonths` — so the item
  rows could sit at 1년 뒤 while the big number above them said 4개월 후.
  `futureMonths` is now `readonly property int futureMonths: backend.months`,
  the chip `Flow` and the `futureMonthsPicked(int)` signal are deleted, and so
  are the `futureMonths` properties that `Main.qml` and `ItemWindow.qml` held
  to carry the picked value between pane and window. `pieCard.atMonth` reads
  `backend.months` directly.
- A line next to the 미래 보기 switch says where the month lives now —
  `위 n개월 기간과 견줍니다 · 바꾸려면 위쪽 ＋ / − 를 누르세요` — because the
  control that used to be right there is no longer there.
- `ItemListPane.futureLabel()` used to special-case only 12 and 24, since the
  chips could only produce the six values in `futureSteps`. Any number can
  arrive now, so it reads a multiple of 12 as 년 (`3년 뒤`), 0 or less as 오늘,
  and anything else as 개월.
- The detached 항목 목록 window keeps its own **on/off** for 미래 보기 but no
  longer its own month, so the two windows always compare against the same date.

### 바뀐 것

- **미래 보기가 위쪽 `기간` 에 묶였습니다. 따로 있던 시점 칩 줄은 없앴습니다.**
  한 화면에 "몇 개월 뒤를 볼까" 를 정하는 자리가 둘이었습니다. 위에는
  `기간 n개월` 과 ＋/−, 6개월·1년·2년·3년·5년 단추가 있고 맨 위 큰 숫자·요약
  카드·추이 그래프가 모두 그 `backend.months` 를 봅니다. 그런데 항목 목록 안에는
  `언제와 견줄까요` 칩(`futureSteps: [1, 2, 3, 6, 12, 24]`)이 따로 서서
  `futureMonths` 를 저 혼자 썼습니다 — **큰 숫자는 4개월 후라는데 목록은 1년 뒤를
  보여 주는** 일이 생겼습니다. 이제 `readonly property int futureMonths:
  backend.months` 한 줄이고, 칩 `Flow` 와 `futureMonthsPicked(int)` 신호,
  그 값을 창끼리 주고받으려고 `Main.qml`·`ItemWindow.qml` 에 두었던
  `futureMonths` 까지 다 걷어냈습니다. `pieCard.atMonth` 도 `backend.months` 를
  바로 읽습니다.
- 미래 보기 스위치 옆에 시점이 어디 있는지 적습니다 —
  `위 n개월 기간과 견줍니다 · 바꾸려면 위쪽 ＋ / − 를 누르세요`. 바로 그 자리에
  있던 조절 칸이 없어졌으니 어디로 갔는지는 알려 줘야 합니다.
- `ItemListPane.futureLabel()` 은 칩이 내놓는 여섯 값만 들어오던 때라 12·24 만
  따로 봤습니다. 이제 아무 수나 들어오므로 **12 의 배수는 년**(`3년 뒤`),
  0 이하는 `오늘`, 나머지는 개월로 읽습니다.
- 떼어 낸 항목 목록 창은 미래 보기를 **켜고 끄는 것만** 따로 쥡니다. 달은 같으니
  두 창이 늘 같은 날짜와 견줍니다.

---

## 0.20.0 — 2026-11-25

### Added

- **The 비중 donut now follows the 미래 보기 month.** It was pinned to today:
  `export_excel.composition(plan)` only ever read `capital_at(0, basis)`,
  `monthly_cost_at(0, basis)` and `monthly_income_at(0, basis)`, so picking
  "2년 뒤" in the item list changed the rows and the summary band but left the
  donut showing today's mix — a 적금 that had already matured still held a
  slice of 월 지출. `composition()` takes an `m` (default 0, which is what the
  Excel 비중 sheet keeps using), and `Backend.compositionOf()` /
  `compositionTotal()` take it too. They carry a **single** `@Slot(str, int, …)`
  signature rather than a stacked pair: Python callers that pass one argument
  (the Excel 비중 sheet, the existing tests) still get `m = 0` from the default,
  and QML always passes both, so an overload would only add a way for the
  second argument to be dropped.
  `tests/test_backend.py::test_composition_slot_takes_the_month` pins the
  pass-through — an income that starts 5개월 뒤 is absent at `m = 0` and present
  at `m = 12`, and `monthText()` reads 2027년 1월 / 2028년 1월.
- The month chosen in 미래 보기 is now held by the **window**, not the pane.
  `ItemListPane.futureMonths` used to be set in place by the chip's
  `onClicked`, which is invisible outside the pane; it now emits
  `futureMonthsPicked(int)` and the window writes the value back, the same way
  `futureOpen` / `futureToggled` already worked. `Main.qml` gained
  `property int futureMonths: 3`, and `ItemWindow.qml` keeps its own, so the
  detached window still has a future view of its own.
- The 비중 card's header shows which month it is drawing (`2029년 1월 기준`,
  via the new `Backend.monthText(m)` slot), the donut's centre label carries
  `(n개월 뒤)`, and a line appears when nothing falls into that group at that
  month. 목표 구성 is deliberately left alone — it draws the whole horizon
  including money still to come in, so a single month means nothing there; its
  badge reads 기간 전체.
- `tests/test_scenario.py::test_composition_follows_the_month` pins all of it:
  the 대출 이자 appearing at 입주, the 적금 dropping out of 월 지출 at maturity
  while its balance stays in 보유 자금, 꺼 둔 항목 staying out at every month,
  the slices summing to `Plan.monthly_cost_at(m)` / `monthly_income_at(m)`, and
  a negative `m` falling back to today.

### 더한 것

- **비중 도넛이 미래 보기 시점을 따라갑니다.** 전에는 늘 오늘이었습니다 —
  `export_excel.composition(plan)` 이 `capital_at(0, basis)` 처럼 0개월만
  읽었습니다. 그래서 항목 목록에서 "2년 뒤" 를 골라도 줄과 요약 띠만 바뀌고
  도넛은 그대로였고, **이미 만기가 지난 적금이 여전히 월 지출 한 조각**으로
  남아 있었습니다. `composition()` 이 `m` 을 받습니다(기본 0 — 엑셀 비중 시트는
  그대로 오늘을 씁니다). `Backend.compositionOf()`·`compositionTotal()` 도
  `@Slot(str, int, …)` **하나만** 답니다. 겹쳐 달면 두 번째 인자가 버려질 길만
  하나 더 생기고, 파이썬에서 인자 하나로 부르는 자리(엑셀 비중 시트, 기존
  테스트)는 기본값이 받으며 QML 은 늘 둘을 줍니다.
  `tests/test_backend.py::test_composition_slot_takes_the_month` 가 그 길을
  못 박습니다 — 5개월 뒤 시작하는 수입이 `m = 0` 에는 없고 `m = 12` 에는 있고,
  `monthText()` 가 2027년 1월 / 2028년 1월 을 돌려줍니다.
- 미래 보기로 고른 시점을 이제 **창이 쥡니다.** `ItemListPane.futureMonths` 를
  칩의 `onClicked` 가 그 자리에서 바꾸고 있어서 바깥에서는 알 길이 없었습니다.
  이제 `futureMonthsPicked(int)` 를 쏘고 창이 되돌려 씁니다 — `futureOpen` /
  `futureToggled` 과 같은 결입니다. `Main.qml` 에 `property int futureMonths: 3`
  을 두었고, `ItemWindow.qml` 은 제 것을 따로 쥡니다(떼어 낸 창은 제 시점).
- 비중 카드 머리에 **언제 기준인지**(`2029년 1월 기준`, 새 `Backend.monthText(m)`)
  가 서고, 도넛 가운데에 `(n개월 뒤)` 가 붙고, 그 시점에 그 묶음으로 잡히는
  항목이 하나도 없으면 왜 비었는지 적습니다. **목표 구성은 일부러 그대로** 둡니다
  — 앞으로 들어올 돈까지 포함한 기간 전체 그림이라 한 달을 집어 봐야 뜻이
  없습니다. 그 칩에서는 머리에 `기간 전체` 라고 적습니다.
- `tests/test_scenario.py::test_composition_follows_the_month` 가 못 박습니다 —
  입주 달에 대출 이자가 들어오는 것, 만기 달부터 적금이 월 지출에서 빠지면서도
  모은 돈은 보유 자금에 남는 것, 꺼 둔 항목이 어느 시점에도 안 끼는 것, 조각의
  합이 `Plan.monthly_cost_at(m)`·`monthly_income_at(m)` 과 같은 것, 음수 `m` 은
  오늘로 보는 것.

---

## 0.19.1 — 2026-11-25

### Fixed

- **An Excel round trip lost the repeat cycle and the page of every item.**
  A new end-to-end scenario test (`tests/test_scenario.py`) caught it: the 항목
  sheet never had a 되풀이 or 장 column, so `Item.every` (a 자동차세 that repeats
  every 12 months) came back as a one-off and every item landed on the first
  page. `export_excel.export_plan()` now writes `되풀이` and `장(페이지)` as
  columns 22-23 — appended, so the column numbers the existing export tests
  assert on do not move. `import_plan.HEADER_KEYS` gained a `page` entry
  (matched only on long words — `페이지`/`시트`/`page`/`sheet`, never the single
  letter 장, which hides inside other headers), `_row_dict()` carries `page`,
  and `Backend._apply_plan_import()` passes it to the new `Item`.
- `tests/test_model.py::test_planned_flows` has been failing since 월세 칸 was
  removed from 주거 (`baf66cf`): it still built a 반전세 with `monthly=300_000`
  and expected that rent in `planned_out_at()`, which no longer counts the
  field. The test now builds the item through `split_housing_rent()`, the way a
  loaded file does, and asserts the field is zeroed.

### Added

- **`tests/test_scenario.py` — one plan that exercises the features together.**
  Per-feature tests live in `test_model.py`; this file checks that the features
  do not break each other inside one plan: 전세 보증금 as an asset with a return
  date, a 전세자금 대출 with bullet repayment, three savings (with maturity,
  locked, and with no maturity), a yearly 자동차세, a rising salary and a
  switched-off item. 13 tests covering the month grid, the switched-off item
  being absent from every number, 보증금 not jolting 순 자본 on the way in or
  out, `spendable == net - tied`, the shortfall warning firing while 순 자본
  still looks healthy, the bullet repayment staying out of the monthly average,
  and both round trips (JSON and Excel). It is Qt-free, so it also runs as a
  plain script: `py -3.12 tests/test_scenario.py`.

### 고친 것

- **엑셀로 내보내 다시 읽으면 항목의 되풀이 주기와 장이 사라졌다.** 새로 쓴 종합
  시나리오 테스트(`tests/test_scenario.py`)가 잡아냈다. `항목` 시트에 `되풀이`·`장`
  칸이 애초에 없어서, 열두 달마다 되풀이되는 자동차세가 한 번만 나가는 지출로
  돌아오고 모든 항목이 첫 장으로 몰렸다. `export_excel.export_plan()` 이 이제
  `되풀이`·`장(페이지)` 를 22~23열에 적는다 — **뒤에 붙였다.** 앞에 끼우면 열
  번호를 보는 기존 내보내기 테스트가 깨진다. `import_plan.HEADER_KEYS` 에 `page`
  짝을 더했고(`페이지`·`시트`·`page`·`sheet` 처럼 **긴 낱말로만** 본다 — '장' 한
  글자는 다른 머리글 안에 숨어 있어 잘못 잡힌다), `_row_dict()` 가 `page` 를 싣고,
  `Backend._apply_plan_import()` 이 그것을 새 `Item` 에 넘긴다.
- `tests/test_model.py::test_planned_flows` 는 주거에서 월세 칸을 없앤
  `baf66cf` 때부터 깨져 있었다. 반전세를 `monthly=300_000` 으로 세우고 그 월세가
  `planned_out_at()` 에 들기를 기대했는데, 이제 그 칸은 계산에 쓰이지 않는다.
  파일을 불러올 때와 같게 `split_housing_rent()` 를 거쳐 세우고, 칸이 0 으로
  비워지는 것까지 확인하도록 고쳤다.

### 더한 것

- **`tests/test_scenario.py` — 기능들을 한 계획에 모아 돌리는 시나리오.** 낱개
  기능은 `test_model.py` 가 본다. 이 파일은 **기능들이 서로를 망치지 않는지**를
  본다: 반환일 있는 전세 보증금을 자산으로 켜 두고, 만기 일시 상환 전세자금 대출을
  끼고, 적금 셋(만기 있는 것·묶어 둔 것·만기 없는 것)을 돌리고, 해마다 되풀이되는
  자동차세와 오르는 월급, 꺼 둔 항목을 섞는다. 테스트 13개로 눈금, 꺼 둔 항목이
  어느 숫자에도 없는지, 보증금이 들고 나는 달에 순 자본이 튀지 않는지,
  `쓸 수 있는 돈 = 순 자본 − 묶인 돈`, 순 자본은 멀쩡한데도 부족 경고가 뜨는지,
  만기 일시 상환이 월 평균에 안 녹는지, 그리고 왕복 둘(JSON·엑셀)을 본다.
  Qt 를 안 쓰므로 그냥 스크립트로도 돈다: `py -3.12 tests/test_scenario.py`.

---

## 0.19.0 — 2026-11-25

### Added

- **A saving with no maturity date is now flagged.** 적금 payments stop
  correctly once the end date arrives — `Item.monthly_cost_at()` pays only while
  `is_active(m)`, i.e. `m < end_m`, so the maturity month itself costs nothing
  and the balance simply sits there. But leaving 종료일 **empty** makes
  `active_range()` return `(start, None)`, so the payment never stops: it is
  charged as 월 지출 for the whole plan and 순 자본 comes out lower than it
  really is. "Blank means forever" is right for a loan or rent, and almost
  always a mistake for a saving, and nothing said so.
  New `Item.open_ended_saving()` (Qt-free, date-independent — it reads the empty
  field, not the calendar). `ItemListModel` gained `WarnRole` (`warn`,
  UserRole + 34), a general slot for "this setting will skew your numbers";
  the item row draws a yellow **⚠** next to the name with the reason on hover,
  and the small print under the name gains `⚠ 만기(종료일) 없음 — 계속 납입합니다`.
  `ItemDialog` turns the 적용 기간 hint yellow while a 적금 has no end date and
  says what it will cost. `categoryInfo()` gained `isSaving` so the dialog does
  not have to compare category names.

### 더한 것

- **만기(종료일)를 안 넣은 적금에 경고를 붙였다.** 적금 납입이 만기에 멈추는 것
  자체는 맞게 돌아간다 — `Item.monthly_cost_at()` 은 `is_active(m)`, 곧
  `m < end_m` 인 동안만 납입액을 내놓으므로 **만기 달부터 월 지출이 0** 이고 쌓인
  잔액은 그대로 남는다. 문제는 종료일을 **비웠을 때**다. `active_range()` 가
  `(시작, None)` 을 돌려주어 멈출 곳을 모르니 납입이 **계획 기간 내내** 월 지출로
  깔리고, 그만큼 순 자본이 실제보다 낮게 나온다. '비우면 계속' 은 대출·월세에서는
  맞는 뜻이지만 적금에서는 거의 늘 실수인데, 아무 말도 해 주지 않았다.
  `Item.open_ended_saving()` 을 더했다 (Qt 없이 도는 값이고, 달력이 아니라 빈 칸을
  보므로 basis 가 필요 없다). `ItemListModel` 에 `WarnRole`(`warn`,
  UserRole + 34) — '이대로 두면 숫자가 틀어지는 설정' 을 모아 두는 자리 — 을 더해,
  목록 줄이 이름 옆에 노란 **⚠** 를 세우고 올려 두면 까닭을 띄운다. 이름 아래 작은
  글씨에도 `⚠ 만기(종료일) 없음 — 계속 납입합니다` 가 붙는다. `ItemDialog` 은 적금에
  종료일이 비어 있는 동안 `적용 기간` 안내를 노랗게 바꾸고 무슨 일이 벌어지는지
  적는다. 분류 이름을 글자로 비교하지 않도록 `categoryInfo()` 에 `isSaving` 을 더했다.

---

## 0.18.0 — 2026-11-25

### Added

- **미래 보기 now carries its own summary band, inside the item list.**
  Picking a month did change the rows, but there was no way to tell from the
  pop-out window: the only figures that moved were in the main window's 요약
  card, and that card follows the plan's whole horizon, not the chip. Worse,
  the pop-out window has no 요약 card at all, so the month chips looked inert.
  `ItemListPane` now reads `backend.monthSnapshot(0)` as well (`nowSnap`) and
  draws a band under the chips with **보유 자금 · 묶인 돈 · 쓸 수 있는 돈 ·
  순 자본** for that month, each with the difference from today underneath
  (`SnapFigure`, a root-scope inline component). 쓸 수 있는 돈 turns red when
  negative; 묶인 돈 is marked `neutral` so its change is not coloured as good
  or bad. The band lives in the pane, so it shows in both windows.

### Fixed

- Nothing about the month chips was broken — `futureMonths` is per-pane and the
  pop-out window has always applied it — but with no figure of its own in that
  window the UI gave no feedback, which amounts to the same thing.

### 더한 것

- **미래 보기가 제 요약 띠를 목록 안에 들고 있게 되었다.** 시점을 누르면 줄 값은
  분명히 바뀌었는데, 떼어 낸 창에서는 그걸 알 길이 없었다 — 함께 움직이는 숫자가
  본 창 `요약` 카드뿐이었고, 그 카드는 계획 전체 기간을 보는 것이어서 칩을 따라가지
  않는다. 게다가 떼어 낸 창에는 그 카드조차 없으니 칩이 안 먹는 것처럼 보였다.
  이제 `ItemListPane` 이 `backend.monthSnapshot(0)` 도 읽어 두고(`nowSnap`), 칩
  아래에 그 달의 **보유 자금 · 묶인 돈 · 쓸 수 있는 돈 · 순 자본** 을 띠로 세운다.
  각 숫자 아래에 오늘 대비 차이가 붙는다(`SnapFigure` — 뿌리에 둔 inline
  component). 쓸 수 있는 돈이 마이너스면 빨갛고, 묶인 돈은 `neutral` 로 두어
  늘어난 것을 좋다/나쁘다로 물들이지 않는다. 띠가 목록 안에 있으므로 본 창과
  떼어 낸 창 양쪽에 똑같이 선다.

### 고친 것

- 칩 자체는 고장난 적이 없다 — `futureMonths` 는 목록 판마다 따로 있고, 떼어 낸
  창도 늘 그 값을 썼다. 다만 그 창에 함께 움직이는 숫자가 없어 아무 대답이 없었고,
  쓰는 사람에게는 그게 안 먹는 것과 다르지 않았다.

---

## 0.17.0 — 2026-11-24

### Changed

- **미래 보기 is now two extra columns on the same row, not a second list.**
  The point was always to see *how much each item changes*, and two lists side
  by side could not do that: their rows never lined up (each has its own
  category headers, collapsing and scrolling), so the eye had to hunt across
  the gap, and the width split left both halves cramped. Switching 미래 보기 on
  now adds `그때 금액` and `달라지는 만큼` to every row of the one list, with a
  chip row above it to pick the month (1·2·3·6·12·24개월 뒤) and that month's
  보유 자금 / 쓸 수 있는 돈 beside the chips. Rows that have not happened yet
  (a deposit not paid) are dimmed in place. The 연이율 column folds away while
  it is on, since it is also in the small print under each name.
- `ItemListPane` reads `backend.itemsAt(m)` once per month change and each row
  looks itself up by its **source row**, so a row shows the same item on both
  sides even when 분류별로 묶기 reorders the list.
- `qml/FutureList.qml` is deleted — the separate panel it drew no longer
  exists, and the window no longer splits in two to hold it.

### 바뀐 것

- **미래 보기가 '목록 한 벌 더' 에서 '같은 줄의 칸 두 개' 가 되었다.** 애초에
  보고 싶었던 것은 **항목마다 얼마나 달라지는가** 인데, 목록을 둘로 세우면 그걸
  볼 수가 없었다 — 두 목록은 분류 머리글·접힘·스크롤이 각자 놀아서 줄이 서로
  맞지 않으니 눈이 건너편을 더듬어야 했고, 폭까지 반으로 갈라 양쪽 다 좁았다.
  이제 미래 보기를 켜면 **한 목록의 줄마다** `그때 금액` 과 `달라지는 만큼` 이
  붙는다. 위에는 시점 칩(1·2·3·6·12·24개월 뒤)과 그 달의 보유 자금·쓸 수 있는
  돈이 함께 선다. 아직 일어나지 않은 줄(안 낸 보증금)은 그 자리에서 흐려진다.
  켜 둔 동안 `연이율` 칸은 접는다 — 이름 아래 작은 글씨에도 있는 값이다.
- `ItemListPane` 은 시점이 바뀔 때 `backend.itemsAt(m)` 을 한 번 읽고, 줄마다
  **원본 줄 번호**로 제 값을 찾는다. 그래서 분류별로 묶어 순서가 달라져도 한
  줄의 양쪽이 같은 항목이다.
- `qml/FutureList.qml` 은 지웠다 — 그리던 칸이 없어졌고, 창을 둘로 가를 일도
  없어졌다.

---

## 0.16.2 — 2026-11-24

### Changed

- **The three metric cards under the hero are gone.** 보유 자금, 월 지출 and
  월 수입 sat there *and* in the 요약 card on the right, so the same figures
  were read twice and the list lost 100px of height for nothing. The hero card
  keeps the one number the summary does not lead with — N개월 후 순 자본 and
  the goal bar. `HeroSummary.qml` lost its `Metric` inline component with them
  (186 → 111 lines).

### 바뀐 것

- **히어로 아래 숫자 카드 셋을 뺐다.** 보유 자금·월 지출·월 수입이 거기에도,
  오른쪽 `요약` 카드에도 있어서 같은 숫자를 두 번 읽게 했다. 그 값을 두느라
  목록이 100px 쯤 낮아지기까지 했다. 히어로 카드에는 요약이 맨 앞에 두지 않는
  값 하나 — `N개월 후 순 자본` 과 목표 막대 — 만 남겼다. 함께 쓰이지 않게 된
  `Metric` 인라인 부품도 지웠다 (`HeroSummary.qml` 186 → 111줄).

---

## 0.16.1 — 2026-11-24

### Fixed

- **"그때 목록" renamed to "미래 목록".** The panel shows the same items at a
  month in the future, and "그때" (then) named no particular time, so it said
  nothing. The switch now reads `미래 보기` and the panel title
  `미래 목록 · 3개월 뒤`.
- **Turning 미래 보기 on pushed its own switch off the row, so it could not be
  turned off again.** The options row was a `RowLayout`, which does not wrap;
  opening the second list halves the pane's width and the switch at the right
  end simply went past the edge — the same failure the toolbar had. It is a
  `Flow` now, and each label+switch pair is wrapped in a `Row` so a wrap never
  separates them.
- **Dragging the grip did nothing.** `DragHandler.activeTranslation` and its
  `centroid` reset the moment the drag ends, and the check read them in
  `onActiveChanged` — *after* the release — so the distance was always 0 and
  never passed the threshold. The grip now records the furthest distance and
  the hand's screen position **while** the drag is live (`onCentroidChanged`),
  and uses those on release. The threshold dropped 60 → 40px, the grip grew to
  26x28 with a hover/drag highlight so it is visible and easy to catch, and a
  drop position of 0 (which means nothing was recorded) now leaves the window
  at its remembered place instead of parking it in the screen corner.

### 고친 것

- **'그때 목록' 이라는 이름을 '미래 목록' 으로.** 그 칸은 같은 항목을 몇 개월 뒤
  값으로 보여 주는 것인데, '그때' 는 어느 때인지 가리키는 말이 없어 뜻이 안
  섰다. 켜는 스위치는 `미래 보기`, 칸 제목은 `미래 목록 · 3개월 뒤` 다.
- **미래 보기를 켜면 그 스위치가 줄 밖으로 밀려 나가 다시 끌 수 없던 것.**
  보기 옵션 줄이 `RowLayout` 이라 줄바꿈을 모른다. 미래 목록을 켜면 목록 칸이
  반으로 좁아지는데, 그러면 오른쪽 끝에 있던 그 스위치가 밀려 나가 보이지
  않았다 (상단 단추 줄에서 겪은 것과 같은 일이다). 이제 `Flow` 라서 좁아지면
  아래로 접히고, '이름 + 스위치' 짝은 `Row` 로 묶어 두어 접혀도 따로 떨어지지
  않는다.
- **손잡이를 끌어도 아무 일이 없던 것.** `DragHandler` 의 `activeTranslation`
  과 `centroid` 는 **손을 떼는 순간 0 으로 돌아간다.** 그런데 거리를 재는 코드가
  `onActiveChanged`, 곧 손을 뗀 **뒤에** 그 값을 읽고 있었다 — 그래서 늘 '0px
  움직였다' 가 되어 문턱을 넘지 못했다. 이제 **끄는 동안**
  (`onCentroidChanged`) 가장 멀리 간 거리와 그때의 화면 좌표를 적어 두고, 뗄 때
  그것을 쓴다. 문턱은 60 → 40px 로 낮추고, 손잡이는 26x28 로 키워 손이 닿거나
  끄는 동안 바탕색이 들어오게 했다 (보이지 않으면 쥘 수도 없다). 좌표가 0 이면
  (아무것도 못 적은 경우) 창을 화면 구석에 처박지 않고 지난번 자리에 띄운다.

---

## 0.16.0 — 2026-11-24

### Added

- **Drag the list out of the window.** A `⠿` grip sits at the left of the
  list's options row; grab it, pull about 60px, and the list leaves for its own
  window — which opens centred on where the hand let go, clamped to the screen
  so it can never land off-view. A `DragHandler` with `target: null` is doing
  the measuring: it drags nothing, it only reports `activeTranslation` and the
  centroid, which `Item.mapToGlobal()` turns into a screen position for the new
  window. Below the 60px threshold nothing happens, so a mis-click does not
  tear the window apart. The button and **Ctrl+Shift+1** still work, and the
  grip hides in the detached window (it is already out).
- **The first page can be renamed too.** It used to be fixed at `기본` because
  its items identify it by storing an **empty** page, and renaming looked like
  it would mean rewriting every one of them. `Plan.page_title` holds the first
  page's display name on its own instead, so renaming swaps a label and touches
  no item at all — `Plan.first_page()` resolves the name everywhere the
  constant used to be hardcoded. It still cannot be **deleted**: deleting any
  other page moves its items to the first one, so one page must always exist.

### 더한 것

- **목록을 끌어서 떼어 낸다.** 목록의 보기 옵션 줄 왼쪽에 `⠿` 손잡이가 있다.
  쥐고 60px 쯤 끌면 목록이 제 창으로 나가고, 그 창은 **손을 놓은 자리**에 뜬다
  (화면 밖으로는 못 나가게 가둬 둔다). 재는 일은 `target: null` 인
  `DragHandler` 가 한다 — 아무것도 끌지 않고 `activeTranslation` 과 centroid 만
  알려 주며, 그것을 `Item.mapToGlobal()` 이 화면 좌표로 바꿔 새 창 자리로
  쓴다. 60px 이 안 되면 아무 일도 없으니, 잘못 눌렀다고 창이 뜯겨 나가지
  않는다. 단추와 **Ctrl+Shift+1** 도 그대로 쓸 수 있고, 떼어 낸 창에서는
  손잡이를 숨긴다 (이미 나와 있으므로).
- **첫 장도 이름을 바꿀 수 있다.** 지금까지 `기본` 에 못 박혀 있던 까닭은, 첫
  장의 항목이 page 를 **빈 값**으로 들고 그 장을 가리키기 때문이다 — 이름을
  바꾸려면 항목을 전부 고쳐 적어야 하는 것처럼 보였다. 그래서 첫 장의 이름만
  `Plan.page_title` 이 따로 들고 있게 했다. 이제 이름을 바꿔도 **항목은 하나도
  건드리지 않는다** — 이름표만 갈아 끼우는 셈이고, 상수를 박아 두었던 자리는
  `Plan.first_page()` 가 대신한다. 다만 **지울 수는** 없다. 다른 장을 지우면 그
  항목이 첫 장으로 오므로, 장 하나는 늘 있어야 한다.

---

## 0.15.1 — 2026-11-24

### Fixed

- **Both lists in the main window left neither of them usable.** 오늘 목록,
  미래 목록 and the 430px summary column were sharing one row, so each list got
  roughly a third of the width — narrower than the row's own 590px minimum,
  which is what the `roomy` breakpoint then folded away. The pop-out window now
  carries **both** lists side by side (its own `futureOpen`, its own switch),
  and while the list is popped out the main window hides its 미래 목록 instead
  of leaving it beside the placeholder card — alone it has nothing to compare
  against. Turning the second list on in that window widens it to 1280px once,
  only when it is narrower than that and only at the moment it is switched on,
  so a window the user deliberately shrank is not resized behind their back.

### 고친 것

- **본 창에서 두 목록을 함께 띄우면 양쪽 다 못 쓰게 좁아지던 것.** 오늘 목록과
  미래 목록, 그리고 430px 짜리 요약 칸이 한 줄을 나눠 가져서 목록 하나가 폭의
  3분의 1쯤밖에 못 받았다 — 줄 하나가 필요로 하는 590px 보다 좁아서, `roomy`
  눈금이 연이율 칸과 ▲▼ 를 접어 버리던 그 폭이다. 이제 따로 띄운 창이 **두
  목록을 나란히** 들고 있다(그 창만의 `futureOpen` 과 스위치). 목록을 띄워 둔
  동안 본 창은 미래 목록을 숨긴다 — 안내 카드 옆에 혼자 서 있어 봐야 견줄 짝이
  없기 때문이다. 그 창에서 두 번째 목록을 켜면 창이 1280px 로 한 번 넓어지는데,
  **그보다 좁을 때만, 켜는 그 순간에만** 그렇게 한다 (사람이 일부러 줄여 놓은
  창을 제멋대로 키우지 않는다).

---

## 0.15.0 — 2026-11-24

### Added

- **The item list pops out into its own window.** In the main window the list
  shares the height with the hero, the summary and the chart, so a plan with
  twenty-odd items showed a handful of rows at a time. `항목 목록 따로 띄우기`
  in the sidebar (or **Ctrl+Shift+1**, or the toolbar button on a narrow
  window) moves it to a 1100x760 window of its own; the main window keeps a
  card in its place with `그 창으로 가기` / `본 창으로 되돌리기`, so the layout
  never shows an empty hole.
- To make that possible the whole list — options row, header, `ListView`,
  section headers, page tabs, hint line — moved out of `Main.qml` into
  **`qml/ItemListPane.qml`** (423 lines; `Main.qml` lost 184). The pane now
  owns the dialogs it opens (`ItemDialog`, the delete confirmation) instead of
  reaching for ids in `Main.qml`, which is what lets a second copy live in
  another window and behave identically. `win.itemPane()` returns whichever
  copy is on screen, so `＋ 항목 추가`, Ctrl+N and the test helpers all keep
  working without knowing where the list is — the same shape the ledger
  pop-out already had.
- The window remembers its size, position and whether it was open
  (`Backend.itemWindowState()` / `saveItemWindowState()`, in the window-state
  ini beside the data file), and reopens on the next launch.

### 더한 것

- **항목 목록을 제 창으로 떼어 낼 수 있다.** 본 창 안에서는 목록이 히어로·요약·
  그래프와 세로를 나눠 쓰느라, 항목이 스무 개쯤 되면 한 번에 몇 줄밖에 안 보였다.
  사이드바의 `항목 목록 따로 띄우기`(또는 **Ctrl+Shift+1**, 좁은 창에서는 상단
  단추)로 1100x760 짜리 제 창에 띄운다. 본 창의 그 자리에는 `그 창으로 가기` ·
  `본 창으로 되돌리기` 가 있는 카드가 남아서, 화면에 빈 구멍이 생기지 않는다.
- 그러려고 목록 전체(보기 옵션 줄·머리글·`ListView`·분류 머리글·장 탭·안내 줄)를
  `Main.qml` 에서 **`qml/ItemListPane.qml`**(423줄)로 옮겼다 — `Main.qml` 은
  184줄 줄었다. 이 부품은 제가 여는 팝업(`ItemDialog`, 삭제 확인)을 **직접
  들고 있는다.** `Main.qml` 의 id 를 넘겨다보지 않으므로 다른 창에 한 벌 더
  세워도 똑같이 움직인다. `win.itemPane()` 이 '지금 화면에 있는 그 목록' 을
  돌려주어서 `＋ 항목 추가`·Ctrl+N·테스트 도우미는 목록이 어디 있는지 몰라도
  된다 — 가계부 따로 띄우기와 같은 모양이다.
- 그 창의 크기·자리·띄워 둔 상태는 기억한다
  (`Backend.itemWindowState()` / `saveItemWindowState()`, 데이터 파일 옆 창 상태
  ini). 다음에 켜면 그대로 다시 뜬다.

---

## 0.14.0 — 2026-11-24

### Added

- **The item list is now split into pages, and you make the pages yourself —
  like Excel sheets.** Tabs sit under the list (`qml/PageTabs.qml`): `전체`,
  then one per page, then `＋ 장`. Click to open a page, double-click to
  rename, `✕` to delete, and a new item lands on whichever page is open.
- **A page is a *view* grouping, never a separate plan.** `Item.page` says
  where an item is shown and nothing else: 요약, 그래프, 순 자본 and every
  other number always count **all** pages, which is what keeps pages from
  duplicating scenarios (those compare whole plans). Deleting a page therefore
  moves its items to the first page instead of deleting them —
  `Backend.removePage()` says how many it moved. The filtering lives entirely
  in `GroupedItems.filterAcceptsRow()`, one layer above the model.
- `Plan.pages` stores the page names in order so an **empty** page survives a
  save and reload (items alone cannot prove a page exists), and
  `Plan.page_list()` adds any page an item claims but the list has lost, so an
  older file or a half-finished delete can never hide an item.
  `Plan.items_on(page)` treats the empty string and `기본` as the same first
  page, so nothing has to be migrated.
- New in the backend: `PageRole` (UserRole+33), the `pages` / `pageCounts` /
  `activePage` properties, and the `addPage` / `renamePage` / `removePage` /
  `setItemPage` slots (all undoable). The item dialog gained a `장` picker, and
  `updateItem` deliberately keeps the old page — moving is `setItemPage`'s job,
  so editing an amount never slides an item to another page.

### 더한 것

- **항목 목록을 장(페이지)으로 나눈다. 장은 직접 만든다 — 엑셀 시트처럼.**
  목록 아래에 탭이 선다(`qml/PageTabs.qml`) — `전체`, 장들, `＋ 장`. 클릭하면
  그 장만 보고, 더블클릭은 이름 바꾸기, `✕` 는 삭제다. 새 항목은 **지금 펴 둔
  장**에 들어간다.
- **장은 '보기' 묶음이지 따로 된 계획이 아니다.** `Item.page` 는 그 항목을
  어디에 보여 줄지만 정한다 — 요약·그래프·순 자본을 비롯한 모든 숫자는 늘
  **모든 장**을 함께 센다. 그래야 장이 시나리오(계획 전체를 통째로 견주는
  것)와 역할이 겹치지 않는다. 그래서 장을 지우면 그 항목들은 **지워지지 않고
  첫 장으로 옮겨 간다** — `Backend.removePage()` 가 몇 개를 옮겼는지 알려 준다.
  걸러내는 일은 모델 한 겹 위 `GroupedItems.filterAcceptsRow()` 에서만 한다.
- `Plan.pages` 가 장 이름을 순서대로 들고 있어서 **빈 장**도 저장되고 다시
  열린다(항목만으로는 장이 있다는 것을 알 수 없다). `Plan.page_list()` 는
  목록에 없는데 항목이 쓰고 있는 장을 뒤에 붙여 주므로, 예전 파일이나 지우다 만
  상태에서도 항목이 숨지 않는다. `Plan.items_on(page)` 은 빈 값과 `기본` 을
  같은 첫 장으로 보아, 옮겨 적을 것이 없다.
- 백엔드에 더한 것: `PageRole`(UserRole+33), `pages`·`pageCounts`·`activePage`
  프로퍼티, 그리고 `addPage`·`renamePage`·`removePage`·`setItemPage` 슬롯(모두
  되돌리기 됨). 항목 팝업에 `장` 고르는 칸이 생겼고, `updateItem` 은 일부러
  예전 장을 그대로 둔다 — 옮기는 일은 `setItemPage` 가 하므로, 금액만 고쳤는데
  항목이 다른 장으로 미끄러지는 일이 없다.

---

## 0.13.0 — 2026-11-24

### Added

- **The Figma design is in: light "모아" palette, a left sidebar and a hero
  summary.** The tokens come from the design's own `src/styles.css`, not from
  guesswork — ink `#19251f`, muted `#778079`, green `#145f43`, lime `#cbea6d`,
  orange `#d98456`, paper `#fffefa`, line `#deded6`, page `#f5f3ed`, sidebar
  `#fbfaf6`, active nav `#e9eee5`.
- `Theme.qml` now derives surfaces in **both directions**: on a light base the
  card goes lighter than the page (paper over ivory, as the design does) and
  rows sit slightly below it; on a dark base everything still rises out of the
  background. That is why the same file can hold the old dark look and the new
  light one. New tokens: `sidebar`, `orange`, `lime`, `heroBg`/`heroText`/
  `heroDim`/`heroLabel`, `radiusBig` (20). `radius` moved 12 → 16 and the
  scenario colours became the design's earthy set.
- **`SideBar.qml`** (new) holds what used to crowd the top bar: the app name,
  the 계획/가계부/한눈에 switch, and the scenario list — each scenario a round
  colour badge, its initial, click to switch, double-click to rename, `＋` to
  add. Scenarios now grow **downwards** instead of wrapping the toolbar onto a
  third line. Below 900px the sidebar folds away and the old top-bar switch and
  scenario row reappear (`win.sideBarShown`), so a narrow window never loses a
  way to change screens.
- **`HeroSummary.qml`** (new) puts the numbers that matter at the top of the
  plan screen: a dark-green card with N개월 후 순 자본, the goal progress bar in
  lime, 지금 보유 / 목표 underneath, then three metric cards — 보유 자금
  (with 쓸 수 있는 돈 when a deposit is tied up), 월 지출 (with 월 순수입) and
  월 수입 (with the goal date).
- **Eight colour modes, not just a background picker.** A mode in `Theme.modes`
  carries five colours — `bg`, `accent`, `point`, `inc` (money in), `exp`
  (money out) — and everything else is derived, so adding a mode is one line:
  미색 초록 (the design's own), 흰 종이 쪽빛, 연둣빛 올리브, 모래 팥죽, 밤 남색
  (the old look), 먹색 라임, 숲 녹색, 자줏빛 보라. `accentSoft`, `greenSoft`
  and `redSoft` now come from a `soft(c)` helper that dissolves the colour into
  the background instead of being fixed hexes, and the hero card picks dark or
  light text from its own luminance, so a light accent still reads. Scenario
  line colours start from the mode's palette. `Theme.customBg` keeps the
  "background only" override separate from the mode, and both are saved
  (`Backend.saveAppearance(bg, mode)`), so the next launch restores exactly
  what was chosen. The dialog opens from **설정 · 바탕색** at the foot of the
  sidebar; the `모양` toolbar button survives only for the narrow-window case
  where the sidebar is folded away — buried at the end of a wrapping toolbar,
  nobody could find it.

### Fixed

- **Half the controls vanished on the light background.** `Material.theme` was
  pinned to `Material.Dark` in `Main.qml` and `LedgerWindow.qml`, so every
  Controls item (Button, Switch, ComboBox, TextField, ToolButton) drew its text
  **white** — invisible on ivory. That is why the 기간 buttons (6개월·1년·2년…),
  the ± steppers, the 목표 자본금 field and several toolbar buttons looked
  missing. The theme now follows the background: `Theme.light ? Material.Light
  : Material.Dark`, with `Material.foreground: Theme.text`.
- **Surfaces with a hardcoded dark hex stayed dark.** The category section
  header (`#1a1f33`), the goal progress track and prediction box, the chart's
  horizon chips, the loan date box, the pie's ring and the trend chart's
  backdrop and grid all carried literal colours from the dark-only days; they
  now take `Theme.row` / `greenSoft` / `redSoft` / `cardBorder`.
- **The item list was squeezed to two rows.** `HeroSummary` sat in the same
  `ColumnLayout` with no height cap, so the layout handed it a share of the
  leftover vertical space. It is now `Layout.fillHeight: false` with
  `preferredHeight: implicitHeight`, it is itself shorter (hero 176→128 min,
  number 40→32px, metric cards 128→102), and the list row carries
  `Layout.minimumHeight: 260`.

### 더한 것

- **피그마 시안을 입혔다 — 밝은 '모아' 색, 왼쪽 사이드바, 맨 위 큰 숫자 카드.**
  색은 눈대중이 아니라 시안의 `src/styles.css` 에 적힌 값 그대로다 — 글자
  `#19251f`, 흐린 글자 `#778079`, 초록 `#145f43`, 라임 `#cbea6d`, 주황
  `#d98456`, 종이 `#fffefa`, 선 `#deded6`, 바탕 `#f5f3ed`, 사이드바 `#fbfaf6`,
  고른 메뉴 `#e9eee5`.
- `Theme.qml` 이 면 색을 **양쪽으로** 만든다. 밝은 바탕에서는 카드가 바탕보다
  더 희어지고(미색 위의 종이 — 시안이 그렇다) 줄은 살짝 가라앉으며, 어두운
  바탕에서는 예전처럼 카드·줄이 바탕에서 떠오른다. 그래서 파일 하나가 예전의
  어두운 모습과 새 밝은 모습을 함께 담는다. 새 색이름: `sidebar`, `orange`,
  `lime`, `heroBg`·`heroText`·`heroDim`·`heroLabel`, `radiusBig`(20).
  `radius` 는 12 → 16, 시나리오 색도 시안의 흙빛 묶음으로 바꿨다.
- **`SideBar.qml`**(새 파일)이 상단 바에 몰려 있던 것을 가져갔다 — 앱 이름,
  계획·가계부·한눈에 전환, 그리고 시나리오 목록(색 동그라미와 첫 글자, 클릭은
  전환, 더블클릭은 이름 바꾸기, `＋` 는 추가). 시나리오가 늘면 이제 단추 줄이
  세 줄로 번지는 대신 **아래로** 늘어난다. 창이 900px 보다 좁으면 사이드바가
  접히고 예전 상단 전환 단추와 시나리오 줄이 다시 선다(`win.sideBarShown`) —
  좁다고 화면을 못 바꾸게 되면 안 되기 때문이다.
- **`HeroSummary.qml`**(새 파일)이 계획 화면 맨 위에 중요한 숫자를 세운다.
  짙은 초록 카드에 `N개월 후 순 자본`, 라임색 목표 진행 막대, 그 아래 지금
  보유·목표. 이어서 숫자 카드 셋 — 보유 자금(보증금이 묶여 있으면 쓸 수 있는
  돈까지), 월 지출(월 순수입까지), 월 수입(목표 달성 시점까지).
- **바탕색 고르기가 아니라 색 모드 여덟 가지.** `Theme.modes` 의 한 모드는 색
  다섯 개만 들고 있다 — 바탕 `bg`, 강조 `accent`, 포인트 `point`, 들어오는 돈
  `inc`, 나가는 돈 `exp`. 나머지는 전부 거기서 유도하므로 모드를 더하려면 한
  줄만 적으면 된다: 미색 초록(시안 그대로), 흰 종이 쪽빛, 연둣빛 올리브,
  모래 팥죽, 밤 남색(예전 모습), 먹색 라임, 숲 녹색, 자줏빛 보라.
  `accentSoft`·`greenSoft`·`redSoft` 는 박아 둔 색이 아니라 `soft(c)` 가 그 색을
  바탕에 풀어 만들고, 히어로 카드는 제 밝기를 보고 글자를 검정/흰색으로 고른다
  (강조색이 밝아도 글씨가 읽힌다). 시나리오 선 색도 모드의 색에서 시작한다.
  `Theme.customBg` 는 '바탕만 직접 고른 색' 을 모드와 따로 들고 있고 둘 다
  저장되므로(`Backend.saveAppearance(bg, mode)`), 다음에 켜도 고른 그대로다.
  여는 자리는 사이드바 맨 아래 **설정 · 바탕색** 이다. 상단 `모양` 단추는
  사이드바가 접히는 좁은 창에서만 남겨 두었다 — 줄바꿈되는 단추 줄 끝에 묻혀
  있으면 아무도 못 찾는다.

### 고친 것

- **밝은 바탕에서 단추의 절반이 사라져 보이던 것.** `Main.qml` 과
  `LedgerWindow.qml` 에 `Material.theme: Material.Dark` 가 못 박혀 있어서,
  Controls(단추·스위치·콤보·입력칸·툴버튼)가 글자를 **흰색**으로 그렸다.
  미색 바탕에서는 흰 글자라 안 보인다. `기간` 단추(6개월·1년·2년…)와 ±,
  목표 자본금 입력칸, 상단 단추 몇 개가 없어진 것처럼 보이던 까닭이 이것이다.
  이제 테마가 바탕색을 따른다 — `Theme.light ? Material.Light : Material.Dark`,
  `Material.foreground: Theme.text`.
- **색을 박아 둔 면들이 혼자 캄캄하게 남던 것.** 분류 머리글(`#1a1f33`), 목표
  진행 바와 예측 칸, 그래프의 기간 고르기 칸, 대출 날짜 칸, 원그래프 고리,
  추이 그래프의 바탕과 눈금이 어두운 시절의 색을 그대로 들고 있었다. 모두
  `Theme.row` · `greenSoft` · `redSoft` · `cardBorder` 로 바꿨다.
- **항목 목록이 두 줄만 보이던 것.** `HeroSummary` 가 같은 `ColumnLayout` 안에
  높이 제한 없이 들어가 있어서, 레이아웃이 남는 세로 자리를 히어로에게도 나눠
  주었다. 이제 `Layout.fillHeight: false` + `preferredHeight: implicitHeight`
  로 **필요한 만큼만** 쓰고, 히어로 자체도 낮췄다(최소 176→128, 숫자 40→32px,
  숫자 카드 128→102). 목록 줄에는 `Layout.minimumHeight: 260` 을 두었다.

---

## 0.12.0 — 2026-11-24

### Added

- **A second item list beside the first, showing the same items N months out.**
  `qml/FutureList.qml` is a `Card` with a chip row (1·2·3·6·12·24개월 뒤) whose
  rows come from two new read-only backend slots — `Backend.itemsAt(m)` returns
  `{name, sub, category, group, amountText, tail, tone, off}` per item and
  `Backend.monthSnapshot(m)` returns that month's 보유 자금 / 묶인 돈 /
  쓸 수 있는 돈 / 순 자본. **Neither computes anything**: they read
  `saving_balance_at`, `remaining_at`, `once_month`, `monthly_*_at`,
  `count_upto`, `capital_at`, `tied_capital_at`, `spendable_at` and shape the
  result into rows, so the calculation layer is untouched. The panel is a
  `Loader` with `active: win.futureShown`, like the Overview, so nothing is
  built or queried while it is off. A `Switch` above the list toggles it;
  `futureFits` (`width >= 1280`) folds it away on a narrow window without
  turning the switch off. It answers the question the single list could not:
  "두 달 뒤에 이 보증금을 낼 수 있나" — rows that have not happened yet are
  dimmed with `아직`, and the footer turns red with the shortfall when 쓸 수
  있는 돈 goes negative.
- **Background colour is now a setting (모양 button → `ThemeDialog`).**
  `Theme.qml` stopped being a wall of `readonly` constants: `bgBase` is the one
  writable property and `surface(t)` lifts 카드·줄·테두리 off it, lightening a
  dark base and darkening a light one. `light` (luminance > 0.5) flips the text
  and the accent/green/red/yellow set to darker variants, so a light background
  is legible rather than a wash. Seven presets plus a `ColorDialog` for a custom
  colour; each swatch previews a surface and a label on that base. The choice
  saves through `Backend.saveAppearance()` into the window-state ini next to the
  data file — **not** into the plan file, since it is this PC's taste and not
  part of the plan, and it never marks the plan dirty. `Main.qml` applies it in
  `Component.onCompleted` **before** the early return for a missing window
  state, or a first run would start on the default colour.

### 더한 것

- **항목 목록 옆에 같은 목록을 'N개월 뒤' 값으로 한 칸 더.**
  `qml/FutureList.qml` 은 시점 칩(1·2·3·6·12·24개월 뒤)이 달린 `Card` 이고,
  줄은 백엔드의 읽기 전용 슬롯 둘에서 온다 — `Backend.itemsAt(m)` 이 항목마다
  `{name, sub, category, group, amountText, tail, tone, off}` 을,
  `Backend.monthSnapshot(m)` 이 그 달의 보유 자금·묶인 돈·쓸 수 있는 돈·순
  자본을 돌려준다. **둘 다 새로 셈하지 않는다** — `saving_balance_at`,
  `remaining_at`, `once_month`, `monthly_*_at`, `count_upto`, `capital_at`,
  `tied_capital_at`, `spendable_at` 이 이미 내놓는 값을 줄 모양으로 옮길
  뿐이라 계산 쪽은 그대로다. 칸은 '한눈에' 와 같이 `Loader` 로 두어
  (`active: win.futureShown`) 꺼 두면 아예 만들지도, 부르지도 않는다. 목록 위
  `Switch` 로 켜고, 창이 좁으면 (`futureFits`, 1280px) 스위치는 켜진 채 칸만
  접힌다. 목록 하나로는 못 하던 "두 달 뒤에 이 보증금을 낼 수 있나" 가 여기서
  답이 나온다 — 아직 일어나지 않은 줄은 `아직` 으로 흐려지고, 쓸 수 있는 돈이
  마이너스면 바닥이 빨갛게 서며 얼마가 모자란지 적힌다.
- **바탕색을 고를 수 있다 (`모양` 단추 → `ThemeDialog`).** `Theme.qml` 이
  `readonly` 상수 더미이기를 그만두었다 — 쓸 수 있는 속성은 `bgBase` 하나뿐이고
  `surface(t)` 가 카드·줄·테두리를 그 색에서 한 겹씩 띄운다 (어두우면 흰 쪽으로,
  밝으면 검은 쪽으로). `light`(밝기 0.5 초과)가 글자색과 강조·초록·빨강·노랑을
  어두운 변종으로 뒤집어, 밝은 바탕에서도 글씨가 읽힌다. 미리 고른 일곱 가지와
  `ColorDialog` 로 직접 고르기가 있고, 색판마다 그 바탕 위의 면과 글자가 어떻게
  보일지 미리 그려 준다. 고른 값은 `Backend.saveAppearance()` 가 데이터 파일 옆
  창 상태 ini 에 적는다 — **계획 파일에는 안 적는다.** 그 PC 의 취향이지 그
  계획의 내용이 아니고, 계획을 '저장 안 됨' 으로 만들어서도 안 되기 때문이다.
  `Main.qml` 은 이 값을 `Component.onCompleted` 에서 **창 상태가 없을 때 일찍
  빠져나가는 줄보다 먼저** 넣는다 (그러지 않으면 처음 켜는 PC 는 기본색으로 뜬다).

---

## 0.11.0 — 2026-11-24

### Added

- **A deposit (`보증금/매매가`) can now be counted as an asset.** `Item` gained
  `as_asset: bool = False` and `deposit_value_at(m, basis)`, and
  `Item.capital_at()` routes `DEPOSIT` through it. While the money is lodged the
  deposit sits in 보유 자금 **and** is still subtracted as a `once_cost`, so the
  two cancel and 순 자본 does not move — cash merely changes shape. On the
  return month `deposit_value_at()` drops to 0 while `once_income_at()` pays it
  back, so 순 자본 does not jump there either. A deposit paid **before** the
  basis date benefits most: `count_upto()` never charges it (the money left
  before the plan began), so until now it appeared out of nowhere on the return
  date; with the flag on it stands in 순 자본 from month 0.
  The default is `False` on purpose — loading an existing plan must not change
  a single number. `__post_init__` clears the flag off every other category.
- **The summary now splits 보유 자금 into spendable cash and money tied up in a
  deposit.** Turning the flag on makes 보유 자금 larger, and reading all of it as
  cash is how a plan goes wrong. `Plan.tied_capital_at(m)` sums
  `deposit_value_at()` over the live items, `Backend.tiedCapital` exposes it at
  month 0, and both the 요약 card and the Overview's 지금 보유 자금 tile print
  `쓸 수 있는 돈 … · 보증금에 묶인 돈 …` whenever it is above zero. The Overview's
  plain-value snapshot gained `tied: 0` to match (see 0.10.1's `undefined` bug).
- **The 현금 부족 경고 now measures spendable money, not net worth.** With the
  asset flag on, 순 자본 no longer dips when a deposit is paid — so a plan that
  puts 150M into a lease while holding 100M looked perfectly healthy and no
  warning fired. `Plan.spendable_series(n)` / `spendable_at(m)` subtract
  `tied_capital_at(m)` from the net, and `Plan.shortfall()` reads that series;
  `Backend.shortfall`'s `net`/`minNet` are the spendable figure, and the card
  now reads 쓸 수 있는 돈 and suggests moving the move-in date when something is
  tied up. For a plan that does not use the flag the two series are identical,
  so the warning behaves exactly as before.
- Plumbing for the flag: `AsAssetRole` (UserRole+32), `categoryInfo.canBeAsset`,
  the `assetCheck` box in `ItemDialog` (its label follows `housingType`, so
  `매매` reads 집값), a trailing `as_asset` argument on
  `addItem`/`updateItem`/`_make_item` with the matching `@Slot` overload, the
  `자산으로 포함` column in the Excel `항목` sheet, `as_asset` in
  `import_plan.HEADER_KEYS`, and `순 자본에 자산으로 포함` in the row subtext.

### Fixed

- **`Unable to assign [undefined] to double` ×4 on startup**
  (`OverviewView.qml:496,500,505,509`). The Overview is kept alive while hidden
  and seeded with plain-value snapshots rather than bindings, so its bindings
  evaluate once before `refresh()` ever runs. The seed for `now` carried
  `vsPlan: { has: false }` and nothing else, so the four `StatRow` rows for
  계획/실제 지출·수입 bound `vsCol.vs.planOut` … to `undefined` against a `double`
  property. `visible: vsCol.vs.has` does not help — QML evaluates a binding
  whether or not the item is visible. The seed now mirrors every key of
  `Backend._plan_vs_actual()`'s `empty` dict (and `ym`), with a comment tying
  the two together.

### 더한 것

- **보증금·매매가를 '맡겨 둔 자산' 으로 보아 순 자본에 넣을 수 있다.** 보증금은
  쓴 돈이 아니라 맡겨 둔 돈이다. `Item` 에 `as_asset` 과
  `deposit_value_at(m, basis)` 를 더하고 `capital_at()` 이 보증금을 그리로
  보낸다. 묶여 있는 동안에는 보유 자금에 **더해지면서** 일시 지출로도 그대로
  빠지므로 둘이 맞물려 **순 자본이 움직이지 않는다** — 현금이 보증금으로 모양만
  바뀐 것이다. 돌려받는 달에는 `deposit_value_at()` 이 0 이 되고 그 돈이
  `once_income_at()`(보증금 반환)으로 들어와, 거기서도 순 자본이 튀지 않는다.
  **이미 살고 있는 집**이 가장 크게 달라진다 — 기준일 전에 나간 돈은
  `count_upto()` 가 세지 않아서(계획이 시작되기 전에 나간 돈이다) 예전에는
  반환일에 없던 돈이 갑자기 생겨났다. 켜 두면 0개월째부터 제자리에 선다.
  **기본값은 꺼짐**이다 — 예전 계획을 불러오기만 했는데 숫자가 달라지면 안 된다.
  보증금이 아닌 분류에서는 `__post_init__` 이 이 설정을 털어 낸다.
- **요약이 보유 자금을 '쓸 수 있는 돈' 과 '보증금에 묶인 돈' 으로 갈라 보여 준다.**
  자산으로 켜면 보유 자금이 커지는데, 그게 다 현금인 줄 알면 계획을 잘못 세운다.
  `Plan.tied_capital_at(m)` 이 살아 있는 항목의 `deposit_value_at()` 을 더하고,
  `Backend.tiedCapital` 이 0개월 시점 값을 내준다. 요약 카드와 '한눈에' 의
  `지금 보유 자금` 타일이 묶인 돈이 있을 때만
  `쓸 수 있는 돈 … · 보증금에 묶인 돈 …` 을 적는다. '한눈에' 의 처음 값에도
  `tied: 0` 을 넣었다 (0.10.1 의 `undefined` 와 같은 까닭이다).
- **현금 부족 경고가 '가진 돈' 이 아니라 '쓸 수 있는 돈' 을 본다.** 자산으로 켜면
  보증금을 내도 순 자본이 안 깎이므로, 1억을 가지고 1.5억짜리 전세에 들어가는
  계획도 멀쩡해 보이고 경고가 안 떴다. `Plan.spendable_series(n)` /
  `spendable_at(m)` 이 순 자본에서 `tied_capital_at(m)` 을 빼고,
  `Plan.shortfall()` 이 그 값을 본다. `Backend.shortfall` 의 `net`·`minNet` 도
  쓸 수 있는 돈이며, 경고 카드가 '쓸 수 있는 돈' 으로 말하고 묶인 돈이 있으면
  **입주 시점을 미루라**고 일러 준다. 이 설정을 안 쓰는 계획에서는 두 값이 같아
  경고가 예전과 똑같이 움직인다.
- 그 설정이 지나가는 길: `AsAssetRole`(UserRole+32), `categoryInfo.canBeAsset`,
  `ItemDialog` 의 `assetCheck`(주거 형태가 `매매` 면 '집값' 으로 글이 바뀐다),
  `addItem`/`updateItem`/`_make_item` 맨 뒤의 `as_asset` 인자와 그에 맞춘
  `@Slot` 줄, 엑셀 '항목' 시트의 `자산으로 포함` 칸,
  `import_plan.HEADER_KEYS` 의 `as_asset`, 그리고 목록 줄 아래의
  `순 자본에 자산으로 포함`.

### 고친 것

- **켤 때 `Unable to assign [undefined] to double` 이 네 줄 뜨던 것**
  (`OverviewView.qml:496,500,505,509`). '한눈에' 는 숨어도 지워지지 않고, 처음
  값을 바인딩이 아니라 그냥 값으로 심어 둔다 (그래야 안 보는 동안 백엔드를
  다시 부르지 않는다). 그런데 `now` 의 처음 값에 `vsPlan: { has: false }` 만
  들어 있어서, `refresh()` 가 돌기 전에 계획/실제 지출·수입 `StatRow` 네 개가
  `vsCol.vs.planOut` … 을 `undefined` 인 채로 `double` 속성에 넣었다.
  `visible: vsCol.vs.has` 로는 막을 수 없다 — QML 은 안 보이는 것의 바인딩도
  계산한다. 이제 처음 값이 `Backend._plan_vs_actual()` 의 `empty` 와 같은 칸을
  모두 갖추며(`ym` 도), 둘이 짝이라는 주석을 달아 두었다.

---

## 0.10.0 — 2026-11-19

### Added

- **The Excel `항목` sheet is now a round trip, not just a report.** Export →
  edit in Excel → `가져오기` used to drop every per-item setting that the
  importer could not name. `export_excel.py` writes five more columns —
  `받는 날`, `복리`, `세후 이자`, `가계부 분류`, `켜짐` — and writes
  `만기까지 묶임` as `예`/`아니오` for `SAVING` instead of leaving it blank when
  false, since a blank cell is indistinguishable from "no such column".
  `import_plan.HEADER_KEYS` gained the matching keys plus `원금 자본 포함`,
  `상환 방식` and `중도 상환`. Ordering matters and is commented in place:
  `include_principal` must precede `amount` (whose aliases contain `원금`) and
  `locked` must precede `end` (whose aliases contain `만기`), or
  `find_header()` assigns those columns to the wrong field.
- New parsers in `import_plan.py`: `parse_yesno()` returns `None` for a blank or
  unreadable cell so a missing column falls back to the `Item` default rather
  than to `False`; `parse_day()` clamps to 1–31; `parse_repay_method()` maps the
  exported label back to a `REPAY_METHOD_LIST` key and pulls the `%` out of
  `매달 원금의 % (1.5%)`; `parse_repayments()` finds `date + amount` pairs by
  regex because the amounts themselves contain commas.
- `_row_dict()` carries the settings through the preview and strips the ones
  that are meaningless for the category (`locked` off `SAVING`, `pay_day` off
  non-monthly shapes), and `Backend.applyPlanImport()` passes all ten to
  `Item(...)`. `planImportRows` shows `매달 25일`, `만기까지 묶음`,
  `원금 자본 미포함` and `꺼짐` in the preview tail.

### Fixed

- **A disabled item came back as a new item named `"급여 (꺼짐)"`.** The export
  marked inactive items by appending `(꺼짐)` to the name and the importer only
  stripped that suffix — `active` itself was never read, so re-importing
  produced an enabled item under a mangled name. The suffix is still recognised
  for older files, but `active` now comes from the `켜짐` column.
- **`ItemDialog` did not say what happens on the 29th–31st.** The behaviour was
  already right (`ledger.same_day_in()` clamps with
  `calendar.monthrange()`, so 31 lands on 28/29 February), but the hint under
  the `받는 날` combo only said "이 날짜로 들어갑니다". It now switches text at
  `payDay >= 29`.

### 더한 것

- **엑셀 `항목` 시트가 '보고서' 에서 '왕복' 이 되었다.** 내보내기 → 엑셀에서
  고치기 → `가져오기` 를 하면 가져오기가 이름을 모르는 설정이 모두 기본값으로
  돌아갔다. `export_excel.py` 가 `받는 날`·`복리`·`세후 이자`·`가계부 분류`·
  `켜짐` 다섯 칸을 더 적고, `만기까지 묶임` 은 적금이면 꺼져 있어도
  `아니오` 라고 적는다 (빈 칸은 '그런 칸이 없다' 와 구별되지 않는다).
  `import_plan.HEADER_KEYS` 에 그 머리글들과 `원금 자본 포함`·`상환 방식`·
  `중도 상환` 을 더했다. **순서가 중요하다** — `원금 자본 포함` 은 `금액`
  (별명에 `원금` 이 있다) 보다, `만기까지 묶임` 은 `종료일`(별명에 `만기`) 보다
  앞에 와야 `find_header()` 가 엉뚱한 칸으로 짝짓지 않는다. 주석으로 적어 두었다.
- `import_plan.py` 에 읽는 함수들: `parse_yesno()` 는 빈 칸이면 `False` 가 아니라
  `None` 을 돌려주어, 칸이 없는 표(사람이 손으로 적은 것)가 `Item` 의 기본값을
  쓰게 한다. `parse_day()` 는 1~31 로 자르고, `parse_repay_method()` 는 내보낸
  이름을 `REPAY_METHOD_LIST` 키로 되돌리며 `매달 원금의 % (1.5%)` 에서 상환율을
  꺼낸다. `parse_repayments()` 는 금액 안에도 쉼표가 있어서 쉼표로 자르지 않고
  날짜+금액 짝을 정규식으로 찾는다.
- `_row_dict()` 가 그 설정들을 미리보기까지 들고 가면서 분류에 뜻이 없는 것은
  털어 내고(적금 아닌 것의 `locked`, 매달 오가지 않는 것의 `pay_day`),
  `Backend.applyPlanImport()` 가 열 가지를 모두 `Item(...)` 에 넘긴다.
  미리보기 꼬리말에 `매달 25일`·`만기까지 묶음`·`원금 자본 미포함`·`꺼짐` 이 뜬다.

### 고친 것

- **꺼 둔 항목이 `"급여 (꺼짐)"` 이라는 새 항목으로 되돌아오던 것.** 내보낼 때
  꺼진 항목을 이름 뒤 `(꺼짐)` 으로만 나타냈고, 가져올 때는 그 꼬리를 떼기만
  했다 — `active` 자체는 읽은 적이 없어서 켜진 항목이 이상한 이름으로 하나 더
  생겼다. 꼬리는 예전 파일을 위해 그대로 알아보되, 이제 `켜짐` 칸에서 읽는다.
- **29·30·31일을 고르면 어떻게 되는지 알려 주지 않던 것.** 동작은 이미
  맞았다 — `ledger.same_day_in()` 이 `calendar.monthrange()` 로 잘라서 31일은
  2월 28·29일에 들어간다. 다만 `받는 날` 밑 안내가 "이 날짜로 들어갑니다" 뿐이라
  알 길이 없었다. `payDay >= 29` 이면 안내가 바뀐다.

---

## 0.9.0 — 2026-11-19

### Added

- **One-a-year expenses (car insurance, vehicle tax).** `ItemDialog` gained
  `makeYearly()`: it moves the item to `일시 지출` / `일시 수입`
  (`setCategoryNamed()` resolves the name to a `cat_index`, never a combo row
  position) and sets `every = 12`, keeping the amount and date already typed.
  The prompt is shown for monthly-shaped categories only
  (`categoryInfo.usesPayDay`, minus `SAVING`) because `canRepeat` is false
  there and the repeat control is hidden — that was the dead end users hit.

### Fixed

- **Item rows pushed the `✕` (delete) button outside the row.** The delegate's
  columns add up to a 590px minimum (18 + 90 + 48 + 104 + 34 + 80 + 168 +
  margins). `RowLayout` cannot shrink a `Button` below its content, so a
  narrower row overflowed and the row's `clip: true` cut the trailing button.
  `Main.qml` now exposes `readonly property bool roomy: width > 600` on the
  delegate, hides the rate column and `▲▼` below it, lowers the text minimums
  (name 90→70, amount 104→92, monthly 80→70) and **pins** the button group
  (`Layout.minimumWidth === Layout.preferredWidth`, 160 / 96) so it can never be
  squeezed. The header row mirrors the breakpoint at `list.width > 614` (row
  width is `list.width - 14`).
- **Double-clicking a row to edit it silently cleared `pay_day`.** 0.8.0 added a
  21st argument to `ItemDialog.openForEdit()` and updated `win.openEditDialog()`
  but not the delegate's `TapHandler.onDoubleTapped` path, so `payDay` arrived
  as `undefined` and `payDay || 0` stored 0. The delegate now declares
  `required property int payDay` and passes it.
- **Importing the same plan twice piled rows up.** `_mark_plan_import()` flagged
  a row as known only when `(name, category, round(amount))` matched an existing
  item, so any item whose category or amount was corrected after the first
  import no longer matched and was added again. Added `_plan_names()` (trimmed,
  case-folded) and a second flag `sameName`; `applyPlanImport()` skips
  `dupe or sameName` while "skip existing" is on, and `PlanImportDialog` labels
  the two cases `이미 있음` / `이름이 같음` so the difference is visible rather
  than silent.
- **A lump-sum loan repayment was averaged into "월 지출 (평균)".** For a loan
  with `include_principal = False`, `monthly_cost_at()` adds the maturity
  repayment in the month it falls and `Summary.avg_cost` is
  `sum(monthly_cost_at) / months`, so repaying ₩94M once read as ₩2.9M every
  month (₩1.13M → ₩4.08M). Added `Item.once_repay_at()` / `Plan.once_repay_at()`
  (one-off repayments of a loan whose principal is not counted as capital) and
  `Plan.summary()` now subtracts them from the per-month costs and adds them to
  `once_cost`. `net_at()` is untouched and `required` is unchanged — a test
  asserts the split still sums to `once_cost_at(n) + Σ monthly_cost_at(m)`.

### 더한 것

- **1년에 한 번 내는 돈 (자동차 보험·자동차세).** `ItemDialog` 에 `makeYearly()`
  를 더했습니다. 분류를 `일시 지출`·`일시 수입` 으로 옮기고(`setCategoryNamed()`
  가 이름으로 분류 번호를 찾습니다 — 콤보의 줄 번호가 아닙니다) 되풀이를 12개월로
  맞추며, 적던 금액·날짜는 그대로 둡니다. 안내는 매달 오가는 분류에서만 뜹니다
  (`categoryInfo.usesPayDay`, 적금 제외) — 거기서는 `canRepeat` 가 거짓이라
  되풀이 칸이 아예 안 보였고, 길이 거기서 끊겼습니다.

### 고친 것

- **항목 줄의 `✕`(삭제)가 줄 밖으로 밀려 잘리던 것.** 칸들의 최소 폭 합이
  590px(18+90+48+104+34+80+168+여백)인데, `RowLayout` 은 `Button` 을 글자보다
  좁게 만들지 못해 줄이 그보다 좁으면 넘쳐 나가고 줄의 `clip: true` 가 끝을
  잘랐습니다. 이제 델리게이트에 `readonly property bool roomy: width > 600` 을
  두고 그 아래에서는 연이율 칸과 `▲▼` 를 접습니다. 글자 칸 최소 폭도 낮추고
  (이름 90→70, 금액 104→92, 월 환산 80→70), 단추 칸은 `Layout.minimumWidth` 를
  `preferredWidth` 와 같게(160/96) 못 박아 절대 줄지 않게 했습니다. 머리줄은
  `list.width > 614` 로 같은 눈금을 씁니다(줄 폭 = 목록 폭 − 14).
- **줄을 더블클릭해 고치면 `pay_day` 가 조용히 지워지던 것.** 0.8.0 에서
  `ItemDialog.openForEdit()` 에 인자가 하나 늘었는데 `win.openEditDialog()` 만
  고치고 델리게이트의 `TapHandler.onDoubleTapped` 쪽을 빠뜨려, `payDay` 가
  `undefined` 로 와서 `payDay || 0` 이 0 을 저장했습니다. 델리게이트에
  `required property int payDay` 를 선언하고 넘기도록 했습니다.
- **같은 계획을 두 번 가져오면 쌓이던 것.** `_mark_plan_import()` 가
  `(이름, 분류, 반올림한 금액)` 이 모두 맞을 때만 '이미 있음' 으로 보아서, 처음
  가져온 뒤 분류나 금액을 고쳐 두면 다음 번에 어긋나 또 들어왔습니다.
  `_plan_names()`(앞뒤 공백·대소문자 무시)와 `sameName` 표시를 더하고, '이미 있는
  항목 건너뛰기' 가 켜져 있으면 `applyPlanImport()` 가 `dupe or sameName` 을
  건너뜁니다. 미리보기에서 `이미 있음` / `이름이 같음` 으로 갈라 보여 주어 조용히
  넘어가지 않습니다.
- **만기에 한 번 갚는 대출 원금이 '월 지출 (평균)' 에 녹던 것.**
  `include_principal = False` 인 대출은 `monthly_cost_at()` 이 만기 달에 상환액을
  얹고 `Summary.avg_cost` 는 `sum(monthly_cost_at) / 개월` 이라, 9,400만원을 한 번
  갚는 것이 달마다 294만원처럼 읽혔습니다(113만 → 408만). `Item.once_repay_at()`
  / `Plan.once_repay_at()` 을 더하고 `Plan.summary()` 에서 월별 지출에서 빼
  `once_cost` 로 옮겼습니다. `net_at()` 은 건드리지 않았고 `required` 도 그대로입니다
  — 갈라 놓은 합이 `once_cost_at(n) + Σ monthly_cost_at(m)` 과 같은지 테스트합니다.

---

## 0.8.0 — 2026-11-19

### Added

- **Two-level category taxonomy.** `model.CATEGORY_TREE` (자본 / 수입 / 주거 /
  생활 / 금융) and `ledger.LEDGER_TREE` (수입 / 주거 / 생활 / 금융 / 기타) are now
  the single source: `CATEGORY_LIST`, `CATEGORY_ORDER`, `ORDER_OF`, `GROUP_OF`,
  `LEDGER_INCOME_CATEGORIES` and `LEDGER_COST_CATEGORIES` are all derived, and
  `CATEGORY_INFO[...]["group"]` is filled by a loop instead of by hand. A
  category missing from the tree raises at import time. `cat_index` is
  **deliberately left in enum order** — it is the address QML uses in ~100 call
  sites — with `_display_pos()` (list sorting) and `categoryChoices()` (grouped
  picker) as the only two bridges to the tree order.
- **A `shape` column** on every category (`monthly_cost`, `once_income`,
  `loan`…). `MONTHLY_COST_CATEGORIES` and the four other membership tuples are
  derived from it, so adding a category can no longer silently skip the
  calculation.
- **Housing split in the ledger.** The single `주거/관리비` category became
  월세 / 관리비 / 공과금 / 보증금. The old name is kept (entries still carry it)
  but hidden from pickers unless something uses it. `PLAN_TO_LEDGER` maps plan
  월세 → ledger 월세, 관리비 → 관리비, 보증금/매매가 → 보증금.
- **`custom_groups`** — a new save key holding the first level of user-made
  ledger categories. Old files simply lack it and fall back to `기타`, so no
  migration was needed.
- **`pay_day`** (1–31) on monthly categories. It does not change the plan math
  (which is month-bucketed); it sets the date used when writing to the ledger.
- **Plan import** (`capital_calc/import_plan.py`, `qml/PlanImportDialog.qml`) —
  Excel / CSV / pasted text, with header matching and a preview.
- **Detachable ledger window** (`qml/LedgerWindow.qml`, Ctrl+Shift+2).

### Fixed

- **"한눈에" froze the window on every visit.** The `Loader` was
  `active: mode === "overview"`, so the page was destroyed on leaving and
  rebuilt — a dozen cards plus three charts and twelve backend calls — in a
  single frame. It is now kept alive (`active: win.overviewReady`, warmed up
  1.5s after start), built `asynchronous`ly, and `OverviewView.refresh()`
  returns early while `!visible`, setting `stale` so it refreshes once when
  shown again. The snapshot properties no longer start as live bindings, which
  is what made "just hide it" slow in the first place.
- **The toolbar ran off the window.** A `RowLayout` cannot shrink buttons, so
  the right-hand ones were pushed outside and nothing clipped them. The toolbar
  and the scenario row are `Flow`s now. The header card also got a
  `Layout.minimumHeight` (it was squeezed vertically, cutting its last row), and
  기준일 / 종료일 / 기간 / 목표 moved into a `GridLayout` whose `columns` follows
  the window width (4 → 2 → 1).
- **`SliderInput` clipped its suffix.** The number field moved up to the label
  row and the slider now owns its own row, which also removed the duplicated
  value text.
- **Two ways to enter rent.** The housing item's monthly-rent field is gone;
  rent is always its own `월세` item. Old files are split on load by
  `split_housing_rent()` and imports by `split_rent_rows()`. The numbers are
  identical because `housing_active()` and `is_active()` describe the same
  window — asserted by comparing `net_series()` against a hand-built plan.

### 더한 것

- **분류를 1차 / 2차 두 단으로.** `model.CATEGORY_TREE`(자본·수입·주거·생활·금융)와
  `ledger.LEDGER_TREE`(수입·주거·생활·금융·기타)가 유일한 표가 되고,
  `CATEGORY_LIST`·`CATEGORY_ORDER`·`ORDER_OF`·`GROUP_OF`·
  `LEDGER_INCOME_CATEGORIES`·`LEDGER_COST_CATEGORIES` 를 모두 거기서 끌어냅니다.
  `CATEGORY_INFO[...]["group"]` 도 손으로 적지 않고 반복문이 채우며, 트리에 빠진
  분류가 있으면 불러올 때 터집니다. `cat_index` 는 **일부러 enum 순서 그대로**
  두었습니다 — QML 이 분류를 가리키는 주소라 쓰는 자리가 백여 군데입니다. 트리
  순서와 잇는 다리는 `_display_pos()`(목록 정렬)와 `categoryChoices()`(두 단 목록)
  둘뿐입니다.
- **`shape` 칸.** 분류마다 돈이 오가는 성격(`monthly_cost`, `once_income`, `loan` …)
  을 적고, `MONTHLY_COST_CATEGORIES` 등 묶음 다섯을 거기서 끌어냅니다. 분류를
  더하면서 묶음을 잊어 계산에서 조용히 빠지는 일이 없어집니다.
- **가계부 주거 쪼개기.** `주거/관리비` 하나이던 것을 월세·관리비·공과금·보증금으로
  갈랐습니다. 예전 이름은 내역이 들고 있으므로 남기되, 쓰는 데가 없으면 목록에서
  숨깁니다. `PLAN_TO_LEDGER` 도 월세→월세, 관리비→관리비, 보증금/매매가→보증금.
- **`custom_groups`** — 직접 만든 가계부 분류의 1차를 담는 새 저장 칸. 예전 파일에는
  키가 없어 `기타` 로 읽히므로 변환이 필요 없습니다.
- **`pay_day`**(1~31) — 매달 오가는 분류의 '받는 날 / 나가는 날'. 계산은 달 단위라
  숫자를 바꾸지 않고, 가계부에 적을 때 쓰는 날짜를 정합니다.
- **계획 가져오기**(`capital_calc/import_plan.py`, `qml/PlanImportDialog.qml`) —
  엑셀·CSV·붙여넣은 글을 머리글로 알아보고 미리보기를 거쳐 넣습니다.
- **가계부를 따로 띄우는 창**(`qml/LedgerWindow.qml`, Ctrl+Shift+2).

### 고친 것

- **'한눈에' 로 들어갈 때마다 창이 멈추던 것.** `Loader` 가
  `active: mode === "overview"` 라 화면을 떠나면 지우고, 들어갈 때 카드 열몇 개와
  그래프 셋, 백엔드 호출 열두 번을 **한 프레임에** 다시 만들었습니다. 이제 지우지
  않고(`active: win.overviewReady`, 시작 1.5초 뒤 미리 만듦) `asynchronous` 로
  만들며, `OverviewView.refresh()` 는 `!visible` 이면 `stale` 만 켜고 돌아섭니다.
  스냅샷 속성의 첫 값도 바인딩이 아니게 바꿨습니다 — 숨겨만 뒀을 때 느려지던
  까닭이 그 바인딩이었습니다.
- **상단 바가 창 밖으로 나가던 것.** `RowLayout` 은 단추를 글자보다 좁게 만들지
  못해 오른쪽 것들이 밖으로 밀려났고 아무도 잘라 주지 않았습니다. 단추 줄과
  시나리오 줄을 `Flow` 로 바꿨습니다. 상단 카드에는 `Layout.minimumHeight` 를
  주었고(세로로 눌려 맨 아랫줄이 잘렸습니다), 기준일·종료일·기간·목표는 창 너비를
  따라 `columns` 가 4 → 2 → 1 로 바뀌는 `GridLayout` 으로 옮겼습니다.
- **`SliderInput` 의 단위가 잘리던 것.** 숫자 칸을 라벨 줄로 올리고 슬라이더가 제
  줄을 통째로 쓰게 했습니다. 같은 숫자를 두 군데서 보여 주던 것도 없앴습니다.
- **월세를 넣는 길이 둘이던 것.** 주거 항목의 월세 칸을 없애고 `월세` 분류 하나만
  남겼습니다. 예전 파일은 불러올 때 `split_housing_rent()` 가, 가져오기는
  `split_rent_rows()` 가 갈라냅니다. `housing_active()` 와 `is_active()` 가 같은
  구간을 말하므로 숫자는 그대로이고, 손으로 두 항목을 넣은 계획과 `net_series()` 가
  같은지 테스트합니다.
