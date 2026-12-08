# 빌드하고 Microsoft Store 에 올리기

## 1. 실행 파일만 (내 PC 에서 시험)

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1 -ExeOnly
```

`dist\CapitalCalc\CapitalCalc.exe` 가 생긴다. 폴더째 옮기면 파이썬 없이 돈다.

**데이터 자리가 다르다.** 빌드한 앱은 `%LOCALAPPDATA%\CapitalCalc\capital_data.json`
에 저장한다 (`capital_calc/backend.py` 의 `_default_data_file()`). 소스에서 쓰던
`capital_data.json` 은 저절로 옮겨지지 않는다 — 앱의 `파일 ▾ → 불러오기` 로 한 번 열면
그 뒤로는 그 파일에 저장한다. 스토어판에서는 MSIX 가 이 자리를 앱 몫의 폴더로 옮겨
두므로, 탐색기에서 보이는 실제 위치는
`%LOCALAPPDATA%\Packages\<패키지 이름>\LocalCache\Local\CapitalCalc\` 이다.

## 2. 스토어 계정 (한 번만)

1. <https://partner.microsoft.com/dashboard> 에서 개인 개발자로 가입한다.
2. **앱 이름을 예약**한다 (`앱 및 게임 → 새 제품 → MSIX 또는 PWA 앱`).
3. `제품 관리 → 제품 ID` 화면의 세 값을 `packaging\store.json` 에 옮긴다
   (`store.example.json` 을 복사해서). 이 파일은 저장소에 올리지 않는다.
   - `Package/Identity/Name` → `identity_name`
   - `Package/Identity/Publisher` → `publisher`
   - `Package/Properties/PublisherDisplayName` → `publisher_display_name`
   - `display_name` 은 **예약한 앱 이름과 똑같이** 적는다 (다르면 제출 때 걸린다).

## 3. 스토어 패키지

Windows SDK 의 `makeappx.exe` 가 필요하다:

```powershell
winget install Microsoft.WindowsSDK.10.0.26100
```

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

`dist\CapitalCalc_<판>.msix` 가 생긴다. 서명하지 않은 파일이지만 스토어에 올리면
스토어가 서명한다.

## 4. 제출 때 적을 것

- **runFullTrust 를 쓰는 까닭** — "Python/Qt(PySide6) 로 만든 Win32 데스크톱 앱을
  MSIX 로 묶었습니다."
- **개인정보 처리방침 URL** — 앱이 사용자의 재무 정보를 다루므로 요구될 수 있다.
  저장소 맨 위의 `PRIVACY.md` 가 그 페이지다. 푸시한 뒤 이 주소를 넣는다:
  `https://github.com/KYS-Ccury/money_plan/blob/main/PRIVACY.md`
  (앱이 인터넷에 붙거나 저장하는 파일이 바뀌면 이 문서도 같이 고친다.)
- **스토어 목록(설명·기능·검색어·스크린샷 설명)** — `store_listing.md` 에 한·영으로
  써 두었다. 칸마다 그대로 붙여 넣는다.
- **스크린샷** — 최소 1장 (1366×768 이상).
- **연령 등급 설문**, 가격(무료/유료), 판매 지역.

## 아이콘

`packaging\assets\` 의 그림은 `packaging\make_icons.py` 가 그린다 (Pillow).
로고를 바꾸면 그것을 고쳐 다시 돌린다.

## 라이선스 고지

`build.ps1` 이 빌드마다 `packaging\make_notices.py` 를 돌려 exe 옆에
`THIRD_PARTY_NOTICES.txt` 를 만든다. 담기는 것:

- Qt / PySide6 (LGPLv3) — 쓴다는 표시, 소스 위치, DLL 을 바꿔 끼울 수 있다는 설명
- 파이썬 설치본의 `LICENSE.txt` (파이썬이 담은 OpenSSL·libffi 등의 고지 포함)
- openpyxl · xlrd · msoffcrypto-tool 과 그 의존성의 라이선스 파일 (dist-info 에서)
- LGPL-3.0 · GPL-3.0 전문 (`packaging\licenses\`, 공식 본과 체크섬이 같다)

앱에서는 `⋯ → 오픈소스 라이선스` 로 연다. 스토어 설명 끝에도 한 줄 적어 두면 좋다:
"이 앱은 Qt(LGPLv3) 등 오픈소스를 씁니다 — 앱의 ⋯ → 오픈소스 라이선스".

라이브러리를 더하면 `make_notices.py` 의 `ROOTS` 에 이름을 더한다.
