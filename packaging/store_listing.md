# 스토어 등록 글 — 자본금 계산기

Partner Center → 앱 → 제출 → **스토어 목록(Store listings)** → 한국어(ko-kr) 칸에
그대로 붙여 넣는다. 영어(en-us) 목록도 더하려면 아래쪽 English 를 쓴다.
괄호 속 글자 수 제한은 Partner Center 의 것이다.

- **2026-12-08 Partner Center 에 넣은 값** (제출 1, 초안):
  가격 무료(₩0) · 시장 **한국만**(앱이 한국어뿐이고 계산도 한국 기준) ·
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

### 이 버전의 새로운 기능 (What's new, 1500자)
첫 스토어 출시입니다.
• 맨 위 줄을 정리했습니다 — 되돌리기·다시 실행·저장 상태를 왼쪽에, 파일 일은 '파일' 메뉴 하나로.
• 오픈소스 라이선스 고지를 ⋯ 메뉴에서 볼 수 있습니다.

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
built-in ledger. All data stays on your PC. (The app's interface is in Korean.)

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
• Savings: simple/compound interest, 15.4% interest-income tax and matching contributions.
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

### What's new in this version
First Store release.

### Search terms
savings planner · budget · household ledger · loan calculator · net worth · financial goal · 가계부
