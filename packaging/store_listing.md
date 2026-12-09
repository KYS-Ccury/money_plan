# 스토어 등록 글 — 자본금 계산기

Partner Center → 앱 → 제출 → **스토어 목록(Store listings)** → 언어마다 그 칸에
그대로 붙여 넣는다. 0.27.0 부터 앱이 한국어·영어·일본어·스페인어·프랑스어·러시아어를
보여 주므로(매니페스트 `<Resources>`) 여섯 언어 목록을 모두 넣을 수 있다.
괄호 속 글자 수 제한은 Partner Center 의 것이다.

- **2026-12-08 Partner Center 에 넣은 값** (제출 1, 초안):
  가격 무료(₩0) · 시장 **한국만**(0.26.0 은 한국어뿐이었다) ·
  범주 금융 → 예산 + 소득공제 · 개인 정보 사용 "예" + 아래 URL ·
  연령 등급 IARC 3+ / 한국 전체 이용가 · Store 목록은 한국어(한국)만.
  "이 버전의 새로운 기능" 은 첫 제출이라 비워 두라고 해서 비웠다 — 아래 글은 다음 판부터 쓴다.
  스크린샷 4장(`image/store/`, 맨 아래 파일 경로 줄을 잘라 냄), 패키지 `CapitalCalc_0.26.0.msix`.
  같은 날 **인증을 위해 제출** (상태: 인증 중).
- **분류(Category):** 재무(Finance) → 개인 재무(Personal finance)
- **연령 등급 설문:** 폭력·성적 내용·도박·사용자끼리의 소통·위치 공유·구매 모두 "없음"
  → 보통 '3세 이상'.
- **개인정보 처리방침 URL:** `https://github.com/KYS-Ccury/money_plan/blob/main/PRIVACY.md`
- **지원 연락처(웹사이트):** `https://github.com/KYS-Ccury/money_plan/issues`

---

## 한국어 (ko-kr)

### 제품 이름
자본금 계산기

### 짧은 설명 (Short description, 1000자)
목표 자본금까지 몇 달이 걸리는지, 그 사이 돈이 모자라는 달은 없는지 미리 계산해 보는 앱입니다.
예금·적금·대출·월세·보증금·급여를 넣으면 달마다 순 자본이 어떻게 바뀌는지 그래프로 보여 주고,
가계부로 실제 쓴 돈과 계획을 나란히 비교합니다. 모든 데이터는 내 PC 에만 저장됩니다.

### 설명 (Description, 10,000자)
"전세금을 언제쯤 모을 수 있을까?", "이 대출을 받으면 중간에 돈이 모자라지 않을까?"
자본금 계산기는 이런 질문에 날짜와 숫자로 답해 주는 데스크톱 앱입니다.

■ 계획 — 앞으로 얼마가 모일지
• 현금·예금·적금·대출·월세·관리비·보증금·급여·일시 수입과 지출을 항목으로 넣습니다.
• 기준일과 종료일을 정하면 달마다 순 자본을 계산해 추이 그래프로 그립니다.
• 목표 자본금과 중간 목표를 정하면 각각 언제 닿는지, 얼마가 모자라는지 알려 줍니다.
• 순 자본이 마이너스로 떨어지는 달이 있으면 미리 빨갛게 경고합니다.
• 대출은 만기 일시·원금 균등·원리금 균등·매달 원금 % 상환을 고를 수 있고, 중도 상환도 넣을 수 있습니다.
• 예금·적금은 단리/복리, 이자소득세 15.4% 공제, 정부·회사 지원금(청년도약계좌 등)을 반영합니다.
• 전세·반전세·월세·매매 보증금은 입주일에 나가고 만기에 돌아오는 것까지 계산합니다.
• 급여 인상·월세 인상처럼 해마다 오르는 금액, 자동차세처럼 해마다 되풀이되는 지출도 넣을 수 있습니다.
• 시나리오를 여러 개 만들어 "이사를 1년 미루면?", "대출을 안 받으면?"을 나란히 비교합니다.

■ 가계부 — 실제로 얼마를 썼는지
• 날짜·분류·금액·결제수단으로 수입과 지출을 기록하고, 달력이나 목록으로 봅니다.
• 은행·카드사에서 받은 거래내역(CSV, 엑셀 .xlsx/.xls, 메모장)을 가져옵니다.
  이미 들어 있는 내역은 알아서 건너뜁니다.
• 월세·통신비·급여 같은 고정 항목은 달마다 저절로 적힙니다.
• 분류별 예산을 정하고 얼마나 썼는지 막대로 확인합니다.
• 계획과 실제를 분류별로 나란히 놓고, 계획에 없던 지출이 무엇이었는지 보여 줍니다.

■ 한눈에 보기
계획의 순 자본 추이와 가계부의 최근 12개월 수입·지출을 한 화면에 모아 봅니다.

■ 내보내기와 저장
• 엑셀(.xlsx), 그래프 그림(PNG), A4 한 장짜리 PDF 로 내보냅니다.
• 고친 뒤 몇 초가 지나면 자동으로 저장하고, 직전 저장본을 백업으로 남깁니다.
• 되돌리기(Ctrl+Z)로 최근 30번의 작업을 취소할 수 있습니다.

■ 개인정보
회원가입·로그인·광고·사용 통계가 없고 인터넷에 연결하지 않습니다.
입력한 모든 내용은 내 PC 에만 저장됩니다.

※ 이 앱의 계산은 입력한 값에 따른 예상치이며, 투자·금융 상품에 대한 조언이 아닙니다.

### 이 버전의 새로운 기능 (What's new, 1500자) — 0.29.1
• 영어·일본어·스페인어·프랑스어·러시아어로 볼 수 있습니다 (⚙ 설정 옆 언어 단추). 화면·알림·엑셀·PDF 까지 바뀝니다.
• 항목마다 통화를 고를 수 있습니다 — 해외에서 받는 달러 급여도 원화 계획에 넣고, 환율은 직접 적습니다 (⚙ 설정 → 환율). 목록의 통화 단추로 바꾸면 금액도 환산되고, 시나리오마다 환율을 달리해 견줄 수 있습니다.
• 설정을 맨 위 줄 왼쪽의 '⚙ 설정' 단추로 옮겼습니다.

### 제품 기능 (Product features, 20개까지 · 각 200자)
1. 목표 자본금과 중간 목표에 언제 닿는지 계산
2. 달마다 순 자본 추이 그래프
3. 돈이 모자라는 달을 미리 알려 주는 현금 부족 경고
4. 대출 상환 방식 4가지와 중도 상환
5. 예금·적금 단리/복리, 이자소득세, 정부 지원금 반영
6. 전세·월세·매매 보증금의 입주와 반환
7. 시나리오 여러 개를 나란히 비교
8. 가계부: 달력·목록, 분류별 예산, 고정 지출·수입 자동 기록
9. 은행·카드 거래내역(CSV·엑셀·메모장) 가져오기
10. 계획 대비 실제 지출 비교
11. 엑셀·PNG·PDF 내보내기
12. 자동 저장과 되돌리기
13. 인터넷 연결 없이, 데이터는 내 PC 에만

### 검색어 (Search terms, 7개까지 · 각 30자)
자본금 · 가계부 · 적금 계산 · 대출 이자 · 전세 · 재무 계획 · 목표 저축

### 스크린샷 설명 (각 200자) — 찍은 순서대로
1. 목표까지 얼마나 남았는지, 달마다 순 자본이 어떻게 바뀌는지 한 화면에
2. 예금·적금·대출·보증금을 항목으로 넣고 바로 계산
3. 가계부 — 달력과 분류별 예산
4. 은행 거래내역을 가져와 한 번에 정리
5. 계획과 가계부를 한눈에

### 저작권 표시 (Copyright and trademark info)
© 2026 Ccury

---

## English (en-us)

### Product name
자본금 계산기 (Capital Calculator)

### Short description
Find out how many months it will take to reach your savings goal — and whether you will run
short of cash along the way. Enter deposits, savings, loans, rent, housing deposits and salary
to see your net worth month by month, and compare plans with your actual spending in the
built-in ledger. All data stays on your PC. Available in English, Korean, Japanese, Spanish,
French and Russian, with the currency of your choice.

### Description
Capital Calculator answers questions like "When can I afford a housing deposit?" or
"If I take this loan, will I run out of money before it is repaid?" with dates and numbers.

PLAN — what you will have
• Add cash, deposits, installment savings, loans, rent, maintenance fees, housing deposits,
  salary and one-off income or expenses as items.
• Pick a start and end date to see your net worth month by month on a trend chart.
• Set a goal and milestones to see when you reach each one and how much is missing.
• Get a warning in advance for any month your net worth turns negative.
• Loans: bullet, equal principal, equal installment or monthly-percentage repayment, plus prepayments.
• Savings: simple/compound interest, optional interest-income tax (the Korean 15.4% rate) and matching contributions.
• Housing deposits leave on move-in and come back at the end of the lease.
• Yearly raises, rent increases and expenses that repeat every year.
• Compare several scenarios side by side.

LEDGER — what you actually spent
• Record income and expenses by date, category and payment method; view as a list or calendar.
• Import statements from banks and card companies (CSV, Excel .xlsx/.xls, plain text);
  entries already present are skipped.
• Fixed items such as rent, phone bills and salary are recorded automatically every month.
• Category budgets, and plan-versus-actual comparison by category.

EXPORT AND SAVE
• Export to Excel, PNG chart, or a one-page A4 PDF.
• Automatic saving with a backup of the previous save, and undo for the last 30 actions.

PRIVACY
No account, no sign-in, no ads, no analytics, no internet connection.
Everything you enter stays on your PC.

The figures are projections based on what you enter, not investment or financial advice.

### What's new in this version — 0.29.1
• The app is now available in English, Japanese, Spanish, French and Russian (language button
  next to ⚙ Settings) — screens, messages, Excel and PDF exports.
• Each item can have its own currency (KRW, USD, EUR, JPY, GBP, RUB) — e.g. a salary paid in
  dollars inside a plan kept in euros. You enter the exchange rates yourself (⚙ Settings →
  Exchange rates), and each scenario can use different rates.
• Settings moved to a labelled ⚙ Settings button on the left of the top bar.
• Plan import understands category names written in any of these languages.

### Search terms
savings planner · budget · household ledger · loan calculator · net worth · financial goal · 가계부

---

## 시장 (Markets) — 0.27.0 부터

**가격 및 가용성 → 시장** 에서 '한국만' 을 풀고 아래 나라를 고른다. 언어마다 그 말을 쓰는
나라를 넣었다. Partner Center 목록에 없는 나라(제재 등으로 스토어가 닫힌 곳)는 건너뛴다.
"앞으로 생길 시장" 칸은 지금처럼 끈다.

| 언어 | 나라 |
|---|---|
| 한국어 | 대한민국 |
| 영어 | 미국, 영국, 캐나다, 오스트레일리아, 뉴질랜드, 아일랜드, 싱가포르, 인도, 필리핀, 남아프리카 공화국, 말레이시아, 홍콩 |
| 일본어 | 일본 |
| 스페인어 | 스페인, 멕시코, 아르헨티나, 콜롬비아, 칠레, 페루, 에콰도르, 과테말라, 코스타리카, 파나마, 도미니카 공화국, 우루과이, 파라과이, 볼리비아, 엘살바도르, 온두라스, 니카라과, 푸에르토리코, 베네수엘라 |
| 프랑스어 | 프랑스, 벨기에, 스위스, 룩셈부르크, 모나코, 캐나다(위와 겹침), 세네갈, 코트디부아르, 모로코, 튀니지 |
| 러시아어 | 카자흐스탄, 키르기스스탄, 아르메니아, 조지아, 아제르바이잔, 우즈베키스탄, 몰도바 — 러시아·벨라루스는 Microsoft 가 2022년부터 판매를 멈춰 시장 목록에서 고를 수 없을 수 있다 (있으면 넣는다) |

알아 둘 것:
- 계산은 한국 기준이 섞여 있다 — 이자소득세 15.4%, 청년도약계좌 같은 지원금, 전세·반전세.
  다른 나라 사용자에게도 계산 자체는 맞게 돌지만(이자소득세는 15.4% 고정이라 켜고 끄기만
  된다 — 나라별 세율을 넣으려면 기능이 더 필요하다. 지원금은 비워 두면 된다),
  설명 글에 '한국 기준 항목이 있다' 고 적어 두었다.
- 연령 등급(IARC)은 나라별로 자동으로 나온다. 다시 할 것 없다.
- 가격은 무료 그대로.

---

## 日本語 (ja-jp)

### 製品名
자본금 계산기 (Capital Calculator)

### 短い説明
目標の資金が何か月で貯まるか、途中でお金が足りなくなる月がないかを前もって計算するアプリです。
預金・積立・ローン・家賃・保証金・給与を入力すると、毎月の純資本の推移をグラフで表示し、
家計簿で実際の支出と計画を並べて比べられます。データはすべてお使いの PC にだけ保存されます。

### 説明
「頭金はいつ貯まる？」「このローンを組んだら途中で資金がショートしない？」
Capital Calculator は、こうした疑問に日付と数字で答えるデスクトップアプリです。

■ 計画 — これからいくら貯まるか
• 現金・預金・積立・ローン・家賃・管理費・保証金・給与・臨時の収入と支出を項目として入力します。
• 基準日と終了日を決めると、毎月の純資本を計算して推移グラフに描きます。
• 目標額と中間目標を決めると、それぞれいつ届くか、いくら足りないかを表示します。
• 純資本がマイナスになる月があれば、前もって赤く警告します。
• ローンは満期一括・元金均等・元利均等・毎月元金の % 返済から選べ、繰上げ返済も入力できます。
• 預金・積立は単利/複利、補助金、利子所得税（韓国の税率 15.4%、オフにもできます）に対応します。
• 昇給や家賃の値上げ、毎年くり返す支出も入力できます。
• シナリオを複数作って並べて比べられます。

■ 家計簿 — 実際にいくら使ったか
• 日付・分類・金額・支払方法で収入と支出を記録し、カレンダーや一覧で見られます。
• 銀行・カード会社の取引明細（CSV、Excel .xlsx/.xls、テキスト）を取り込めます。重複は自動で飛ばします。
• 家賃・通信費・給与などの固定項目は毎月自動で記録されます。
• 分類別の予算と、計画対実績の比較。

■ 書き出しと保存
• Excel、グラフ画像（PNG）、A4 一枚の PDF に書き出せます。
• 自動保存と前回の保存のバックアップ、最近 30 回の操作の取り消し。

■ 言語と通貨
日本語・英語・韓国語・スペイン語・フランス語・ロシア語で表示でき、通貨（円・ドル・ユーロなど）は言語と別に選べます。

■ プライバシー
アカウント・ログイン・広告・利用統計はなく、インターネットにも接続しません。入力した内容はすべてお使いの PC にだけ保存されます。

※ 計算は入力した値にもとづく予測であり、投資や金融商品の助言ではありません。

### この版の新機能
• 日本語・英語・スペイン語・フランス語・ロシア語に対応しました（⚙ 設定の横の言語ボタン）。画面・通知・Excel・PDF まで切り替わります。
• 項目ごとに通貨を選べます（KRW・USD・EUR・JPY・GBP・RUB）。為替レートはご自身で入力し（⚙ 設定 → 為替レート）、シナリオごとに変えて比べられます。

### 製品の機能
1. 目標額と中間目標にいつ届くかを計算
2. 毎月の純資本の推移グラフ
3. 資金が足りなくなる月の事前警告
4. 4 種類のローン返済方式と繰上げ返済
5. 預金・積立の単利/複利と税金
6. 複数シナリオの比較
7. 家計簿：カレンダー・一覧・分類別予算・固定項目の自動記録
8. 銀行・カード明細の取り込み（CSV・Excel・テキスト）
9. 計画と実績の比較
10. Excel・PNG・PDF への書き出し
11. 自動保存と取り消し
12. 6 言語・6 通貨
13. インターネット不要、データは PC の中だけ

### 検索語
家計簿 · 貯金計画 · ローン計算 · 資産推移 · 目標貯金 · 予算 · 純資産

---

## Español (es-es)

### Nombre del producto
자본금 계산기 (Capital Calculator)

### Descripción breve
Calcula cuántos meses tardarás en alcanzar tu objetivo de ahorro y si te faltará dinero algún mes
por el camino. Introduce depósitos, ahorros, préstamos, alquiler, fianzas y sueldo para ver tu
capital neto mes a mes, y compara el plan con tus gastos reales en la libreta integrada.
Todos los datos se quedan en tu PC.

### Descripción
«¿Cuándo podré pagar la entrada de una vivienda?», «Si pido este préstamo, ¿me quedaré sin dinero antes
de devolverlo?». Capital Calculator responde a estas preguntas con fechas y cifras.

PLAN — lo que vas a tener
• Añade efectivo, depósitos, ahorro programado, préstamos, alquiler, gastos de comunidad, fianzas,
  sueldo e ingresos o gastos puntuales.
• Elige fecha de inicio y de fin para ver tu capital neto mes a mes en un gráfico.
• Fija una meta e hitos y verás cuándo los alcanzas y cuánto falta.
• Aviso anticipado de los meses en que tu capital neto pasa a negativo.
• Préstamos: pago al vencimiento, capital constante, cuota constante o porcentaje mensual, y amortizaciones anticipadas.
• Ahorro con interés simple o compuesto, impuesto sobre intereses opcional (tipo coreano del 15,4 %) y aportaciones.
• Subidas anuales de sueldo o alquiler y gastos que se repiten cada año.
• Compara varios escenarios lado a lado.

LIBRETA — lo que gastaste de verdad
• Registra ingresos y gastos por fecha, categoría y medio de pago; vista de lista o calendario.
• Importa extractos de bancos y tarjetas (CSV, Excel .xlsx/.xls, texto); omite los duplicados.
• Los movimientos fijos (alquiler, teléfono, sueldo) se anotan solos cada mes.
• Presupuestos por categoría y comparación plan/real.

EXPORTAR Y GUARDAR
• Exporta a Excel, imagen PNG del gráfico o un PDF A4 de una página.
• Guardado automático con copia de seguridad y deshacer de las últimas 30 acciones.

IDIOMAS Y MONEDAS
Español, inglés, coreano, japonés, francés y ruso; la moneda (euro, dólar, won…) se elige aparte del idioma.

PRIVACIDAD
Sin cuenta, sin inicio de sesión, sin anuncios, sin estadísticas y sin conexión a internet.
Todo lo que introduces se queda en tu PC.

Las cifras son estimaciones basadas en tus datos, no asesoramiento financiero ni de inversión.

### Novedades de esta versión
• La app ya está en español, inglés, japonés, francés y ruso (botón de idioma junto a ⚙ Ajustes): pantallas, mensajes, Excel y PDF.
• Cada elemento puede tener su propia moneda (KRW, USD, EUR, JPY, GBP, RUB). Tú introduces los tipos de cambio (⚙ Ajustes → Tipos de cambio) y cada escenario puede usar los suyos.

### Características
1. Cuándo alcanzas tu meta y tus hitos
2. Gráfico mensual del capital neto
3. Aviso de meses sin liquidez
4. Cuatro formas de amortizar préstamos y pagos anticipados
5. Interés simple o compuesto e impuestos
6. Comparación de escenarios
7. Libreta: calendario, lista, presupuestos y movimientos fijos automáticos
8. Importación de extractos bancarios (CSV, Excel, texto)
9. Plan frente a gasto real
10. Exportación a Excel, PNG y PDF
11. Guardado automático y deshacer
12. 6 idiomas y 6 monedas
13. Sin internet: los datos solo en tu PC

### Términos de búsqueda
presupuesto · ahorro · finanzas personales · calculadora de préstamos · patrimonio neto · meta de ahorro · gastos

---

## Français (fr-fr)

### Nom du produit
자본금 계산기 (Capital Calculator)

### Description courte
Calculez en combien de mois vous atteindrez votre objectif d'épargne, et si vous manquerez d'argent
un mois en chemin. Saisissez dépôts, épargne, prêts, loyer, caution et salaire pour voir votre capital
net mois par mois, et comparez le plan à vos dépenses réelles dans le livre de comptes intégré.
Toutes les données restent sur votre PC.

### Description
« Quand pourrai-je réunir l'apport ? », « Si je prends ce prêt, vais-je manquer d'argent avant de l'avoir
remboursé ? » Capital Calculator répond à ces questions avec des dates et des chiffres.

PLAN — ce que vous aurez
• Ajoutez espèces, dépôts, épargne programmée, prêts, loyer, charges, caution, salaire et revenus ou
  dépenses ponctuels.
• Choisissez une date de début et de fin pour voir votre capital net mois par mois sur un graphique.
• Fixez un objectif et des étapes : vous voyez quand vous les atteignez et ce qu'il manque.
• Alerte à l'avance pour tout mois où le capital net devient négatif.
• Prêts : remboursement in fine, capital constant, mensualités constantes ou pourcentage mensuel, et remboursements anticipés.
• Épargne à intérêts simples ou composés, impôt sur les intérêts facultatif (taux coréen de 15,4 %) et abondements.
• Hausses annuelles de salaire ou de loyer, dépenses qui reviennent chaque année.
• Comparez plusieurs scénarios côte à côte.

COMPTES — ce que vous avez vraiment dépensé
• Enregistrez recettes et dépenses par date, catégorie et moyen de paiement ; liste ou calendrier.
• Importez les relevés de banque et de carte (CSV, Excel .xlsx/.xls, texte) ; les doublons sont ignorés.
• Les écritures fixes (loyer, téléphone, salaire) s'ajoutent seules chaque mois.
• Budgets par catégorie et comparaison prévu/réel.

EXPORT ET SAUVEGARDE
• Export vers Excel, image PNG du graphique ou PDF A4 d'une page.
• Sauvegarde automatique avec copie de secours et annulation des 30 dernières actions.

LANGUES ET DEVISES
Français, anglais, coréen, japonais, espagnol et russe ; la devise (euro, dollar, won…) se choisit à part.

CONFIDENTIALITÉ
Pas de compte, pas de connexion, pas de publicité, pas de statistiques, pas d'accès à internet.
Tout ce que vous saisissez reste sur votre PC.

Les chiffres sont des projections fondées sur vos saisies, pas un conseil financier ou d'investissement.

### Nouveautés de cette version
• L'application est disponible en français, anglais, japonais, espagnol et russe (bouton de langue à côté de ⚙ Réglages) : écrans, messages, Excel et PDF.
• Chaque élément peut avoir sa propre devise (KRW, USD, EUR, JPY, GBP, RUB). Vous saisissez les taux de change (⚙ Réglages → Taux de change) et chaque scénario peut avoir les siens.

### Fonctionnalités
1. Date d'atteinte de l'objectif et des étapes
2. Graphique mensuel du capital net
3. Alerte des mois en manque de trésorerie
4. Quatre modes de remboursement et remboursements anticipés
5. Intérêts simples ou composés et impôts
6. Comparaison de scénarios
7. Comptes : calendrier, liste, budgets, écritures fixes automatiques
8. Import de relevés bancaires (CSV, Excel, texte)
9. Prévu contre réel
10. Export Excel, PNG et PDF
11. Sauvegarde automatique et annulation
12. 6 langues et 6 devises
13. Sans internet : les données restent sur votre PC

### Termes de recherche
budget · épargne · finances personnelles · calcul de prêt · patrimoine net · objectif d'épargne · dépenses

---

## Русский (ru-ru)

### Название продукта
자본금 계산기 (Capital Calculator)

### Краткое описание
Узнайте, за сколько месяцев вы накопите нужную сумму и не возникнет ли по пути месяцев с нехваткой
денег. Введите вклады, накопления, кредиты, аренду, залог и зарплату — и увидите чистый капитал по
месяцам, а во встроенном учёте расходов сравните план с реальными тратами.
Все данные хранятся только на вашем ПК.

### Описание
«Когда я соберу на первый взнос?», «Если взять этот кредит, хватит ли денег до его погашения?»
Capital Calculator отвечает на такие вопросы датами и цифрами.

ПЛАН — сколько у вас будет
• Добавьте наличные, вклады, накопления, кредиты, аренду, коммунальные платежи, залог за жильё,
  зарплату и разовые доходы или расходы.
• Задайте даты начала и конца — и увидите чистый капитал по месяцам на графике.
• Поставьте цель и промежуточные цели: когда вы их достигнете и сколько не хватает.
• Заранее предупреждает о месяцах, когда чистый капитал уходит в минус.
• Кредиты: погашение в конце срока, равными долями основного долга, аннуитет или процент в месяц, досрочные платежи.
• Простые и сложные проценты, налог на проценты по желанию (корейская ставка 15,4 %) и доплаты.
• Ежегодный рост зарплаты или аренды, ежегодно повторяющиеся расходы.
• Сравнение нескольких сценариев рядом.

УЧЁТ — сколько вы потратили на самом деле
• Записывайте доходы и расходы по дате, категории и способу оплаты; список или календарь.
• Импорт выписок банков и карт (CSV, Excel .xlsx/.xls, текст); повторы пропускаются.
• Регулярные статьи (аренда, связь, зарплата) записываются сами каждый месяц.
• Бюджеты по категориям и сравнение плана с фактом.

ЭКСПОРТ И СОХРАНЕНИЕ
• Экспорт в Excel, картинку графика (PNG) или одностраничный PDF формата A4.
• Автосохранение с резервной копией и отмена последних 30 действий.

ЯЗЫКИ И ВАЛЮТЫ
Русский, английский, корейский, японский, испанский и французский; валюта (рубль, доллар, евро…) выбирается отдельно.

КОНФИДЕНЦИАЛЬНОСТЬ
Без учётной записи, входа, рекламы, статистики и подключения к интернету.
Всё, что вы вводите, остаётся на вашем ПК.

Расчёты — это прогноз по введённым данным, а не инвестиционная или финансовая консультация.

### Что нового в этой версии
• Приложение доступно на русском, английском, японском, испанском и французском (кнопка языка рядом с ⚙ Настройки): экраны, сообщения, Excel и PDF.
• У каждой статьи может быть своя валюта (KRW, USD, EUR, JPY, GBP, RUB). Курсы вы вводите сами (⚙ Настройки → Курсы валют), и у каждого сценария они могут быть свои.

### Функции
1. Когда будут достигнуты цель и промежуточные цели
2. График чистого капитала по месяцам
3. Предупреждение о месяцах с нехваткой денег
4. Четыре способа погашения кредита и досрочные платежи
5. Простые и сложные проценты, налоги
6. Сравнение сценариев
7. Учёт: календарь, список, бюджеты, автоматические регулярные статьи
8. Импорт банковских выписок (CSV, Excel, текст)
9. План и факт
10. Экспорт в Excel, PNG и PDF
11. Автосохранение и отмена
12. 6 языков и 6 валют
13. Без интернета: данные только на вашем ПК

### Ключевые слова
бюджет · учёт расходов · накопления · кредитный калькулятор · чистый капитал · финансовая цель · сбережения
