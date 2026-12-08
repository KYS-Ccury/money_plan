# 자본금 계산기 빌드 — 실행 파일(.exe 폴더)과 스토어용 패키지(.msix)를 만든다.
#
#   powershell -ExecutionPolicy Bypass -File packaging\build.ps1 -ExeOnly   # exe 만
#   powershell -ExecutionPolicy Bypass -File packaging\build.ps1            # exe + msix
#
# 결과:
#   dist\CapitalCalc\CapitalCalc.exe      — 이 폴더째 옮기면 어디서나 돈다
#   dist\CapitalCalc_<판>.msix            — Partner Center 에 올리는 파일
#
# 이 파일은 UTF-8 (BOM 있음) 으로 저장해야 한다. Windows PowerShell 5.1 은 BOM 이
# 없으면 한글을 깨뜨려 읽는다.
param([switch]$ExeOnly)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

# ── 판 번호 ──
$init = Get-Content -Raw -Encoding UTF8 "capital_calc\__init__.py"
if ($init -notmatch '__version__\s*=\s*"(\d+)\.(\d+)\.(\d+)"') { throw "__version__ 을 못 읽었습니다." }
$Version = "$($Matches[1]).$($Matches[2]).$($Matches[3])"
Write-Host "자본금 계산기 $Version 빌드" -ForegroundColor Cyan

# ── 1. PyInstaller ──
py -3.12 -m PyInstaller packaging\CapitalCalc.spec --noconfirm --clean --distpath dist --workpath build
if ($LASTEXITCODE -ne 0) { throw "PyInstaller 가 실패했습니다 (위 메시지를 보세요)." }
$AppDir = Join-Path $Root "dist\CapitalCalc"

# ── 오픈소스 라이선스 고지 (exe 옆에) ──
py -3.12 -I packaging\make_notices.py $AppDir
if ($LASTEXITCODE -ne 0) { throw "라이선스 고지를 만들지 못했습니다." }
Write-Host "실행 파일: $AppDir\CapitalCalc.exe" -ForegroundColor Green
if ($ExeOnly) { return }

# ── 2. 스토어 값 ──
$StoreFile = Join-Path $PSScriptRoot "store.json"
if (-not (Test-Path $StoreFile)) {
    throw "packaging\store.json 이 없습니다. store.example.json 을 복사해 Partner Center 의 '제품 ID' 값을 적어 주세요."
}
$store = Get-Content -Raw -Encoding UTF8 $StoreFile | ConvertFrom-Json

# ── 3. MSIX 에 담을 폴더 ──
$Stage = Join-Path $Root "dist\msix"
if (Test-Path $Stage) { Remove-Item -Recurse -Force $Stage }
Copy-Item -Recurse $AppDir $Stage
Copy-Item -Recurse (Join-Path $PSScriptRoot "assets") (Join-Path $Stage "assets")
Remove-Item (Join-Path $Stage "assets\app.ico")      # exe 안에 이미 들어 있다

function Esc([string]$s) { [Security.SecurityElement]::Escape($s) }
$manifest = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot "AppxManifest.xml")
$manifest = $manifest.Replace("{{IDENTITY_NAME}}", (Esc $store.identity_name)).
    Replace("{{PUBLISHER}}", (Esc $store.publisher)).
    Replace("{{PUBLISHER_DISPLAY_NAME}}", (Esc $store.publisher_display_name)).
    Replace("{{DISPLAY_NAME}}", (Esc $store.display_name)).
    Replace("{{DESCRIPTION}}", (Esc $store.description)).
    Replace("{{VERSION}}", "$Version.0")
[IO.File]::WriteAllText((Join-Path $Stage "AppxManifest.xml"), $manifest, (New-Object Text.UTF8Encoding($false)))

# ── 4. makeappx ──
# SDK 는 C: 가 아닌 곳에 깔 수 있다 — 설치 위치는 레지스트리 KitsRoot10 에 적혀 있다.
$kitRoots = @()
foreach ($key in "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows Kits\Installed Roots",
                 "HKLM:\SOFTWARE\Microsoft\Windows Kits\Installed Roots") {
    $r = (Get-ItemProperty $key -ErrorAction SilentlyContinue).KitsRoot10
    if ($r) { $kitRoots += $r }
}
$kitRoots += "${env:ProgramFiles(x86)}\Windows Kits\10\"
$makeappx = $kitRoots | Select-Object -Unique | ForEach-Object {
        Get-ChildItem (Join-Path $_ "bin\*\x64\makeappx.exe") -ErrorAction SilentlyContinue
    } | Sort-Object FullName | Select-Object -Last 1
if (-not $makeappx) {
    Write-Host ""
    Write-Host "makeappx.exe 가 없습니다 — Windows SDK 에 들어 있습니다. 설치한 뒤 다시 돌려 주세요:" -ForegroundColor Yellow
    Write-Host "    winget install Microsoft.WindowsSDK.10.0.26100"
    Write-Host "(MSIX 에 담을 폴더는 이미 $Stage 에 만들어 두었습니다.)"
    exit 1
}
$Out = Join-Path $Root "dist\CapitalCalc_$Version.msix"
& $makeappx.FullName pack /d $Stage /p $Out /o
if ($LASTEXITCODE -ne 0) { throw "makeappx 가 실패했습니다." }
Write-Host ""
Write-Host "스토어 패키지: $Out" -ForegroundColor Green
Write-Host "서명하지 않은 패키지입니다. Partner Center 에 올리면 스토어가 서명합니다."
