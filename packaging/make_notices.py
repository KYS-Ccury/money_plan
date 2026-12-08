"""배포본에 넣을 오픈소스 라이선스 고지(THIRD_PARTY_NOTICES.txt)를 만든다.

    py -3.12 -I packaging/make_notices.py dist/CapitalCalc

`build.ps1` 이 PyInstaller 다음에 부른다. **패키지를 import 하지 않는다** —
`importlib.metadata` 로 설치 정보(dist-info)만 읽으므로 Qt 가 올라오지 않는다.

넣는 것:
- Qt / PySide6 (LGPLv3): 쓴다는 표시, 소스 위치, 바꿔 끼울 수 있다는 설명,
  그리고 LGPLv3 · GPLv3 전문 (`packaging/licenses/`).
- 파이썬 자체: 설치본의 LICENSE.txt (파이썬이 담고 있는 OpenSSL·libffi·zlib 등의
  고지까지 들어 있다).
- 그 밖에 앱이 끌어오는 라이브러리: 각 dist-info 의 라이선스 파일 그대로.
"""
from __future__ import annotations

import importlib.metadata as md
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LICENSES = HERE / "licenses"

# 앱이 직접 부르는 것. 여기서 의존성을 따라 내려간다 (PySide6 는 따로 적는다).
ROOTS = ["openpyxl", "msoffcrypto-tool", "xlrd"]
QT_DISTS = ["PySide6", "PySide6_Essentials", "PySide6_Addons", "shiboken6"]
LICENSE_FILE = re.compile(r"(LICEN[CS]E|COPYING|NOTICE)[^/]*$", re.I)
RULE = "=" * 78


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _closure(roots: list[str]) -> list[md.Distribution]:
    seen: dict[str, md.Distribution] = {}
    stack = list(roots)
    while stack:
        name = stack.pop()
        try:
            d = md.distribution(name)
        except md.PackageNotFoundError:
            continue                      # 조건부 의존성(다른 파이썬 판 전용 등)
        key = _norm(d.metadata["Name"])
        if key in seen:
            continue
        seen[key] = d
        for req in d.requires or []:
            if "extra ==" in req:
                continue
            m = re.match(r"[A-Za-z0-9_.\-]+", req)
            if m:
                stack.append(m.group(0))
    return sorted(seen.values(), key=lambda d: _norm(d.metadata["Name"]))


def _license_name(d: md.Distribution) -> str:
    lic = d.metadata.get("License-Expression") or ""
    if not lic:
        raw = (d.metadata.get("License") or "").strip()
        lic = raw if raw and "\n" not in raw and len(raw) < 80 else ""
    if not lic:
        cls = [c.split("::")[-1].strip() for c in d.metadata.get_all("Classifier") or []
               if c.startswith("License ::")]
        lic = ", ".join(cls)
    return lic or "(dist-info 에 적힌 이름 없음 — 아래 전문 참고)"


def _license_texts(d: md.Distribution) -> list[tuple[str, str]]:
    out = []
    for f in d.files or []:
        s = str(f).replace("\\", "/")
        if ".dist-info/" in s and LICENSE_FILE.search(s):
            try:
                text = Path(f.locate()).read_text(encoding="utf-8", errors="replace")
                out.append((s.rsplit("/", 1)[-1], text))
            except OSError:
                pass
    return out


def build() -> str:
    parts: list[str] = []
    add = parts.append

    add("자본금 계산기 — 오픈소스 라이선스 고지 / Third-party notices")
    add(RULE)
    add("이 프로그램은 아래의 오픈소스 소프트웨어를 함께 담아 배포합니다.")
    add("This program bundles the open-source software listed below.")
    add("")

    # ── Qt / PySide6 ──
    qt_ver = ""
    for n in QT_DISTS:
        try:
            qt_ver = md.version(n)
            break
        except md.PackageNotFoundError:
            continue
    add(RULE)
    add(f"Qt for Python (PySide6, Shiboken6) {qt_ver} / Qt 6")
    add("License: GNU Lesser General Public License v3 (LGPL-3.0-only)")
    add("Copyright (C) The Qt Company Ltd. and other contributors.")
    add("")
    add("이 프로그램은 Qt 와 Qt for Python 을 LGPLv3 에 따라 씁니다. Qt 라이브러리는")
    add("프로그램 폴더의 _internal\\PySide6 아래에 **따로 떨어진 DLL** 로 들어 있어,")
    add("같은 판의 다른(고친) Qt 로 바꿔 끼울 수 있습니다.")
    add("This program uses Qt and Qt for Python under the LGPLv3. The Qt libraries")
    add("are shipped as separate dynamic libraries under _internal\\PySide6 and can be")
    add("replaced with a modified, interface-compatible build.")
    add("")
    add("Source code / 소스:")
    add("  https://code.qt.io/")
    add("  https://download.qt.io/official_releases/QtForPython/")
    add("License texts / 전문: LGPL-3.0 와 GPL-3.0 전문은 이 파일 맨 끝에 있습니다.")
    add("")

    # ── 파이썬 ──
    add(RULE)
    add(f"Python {sys.version.split()[0]}")
    add("License: Python Software Foundation License (PSF-2.0) and others")
    add("")
    py_lic = Path(sys.base_prefix) / "LICENSE.txt"
    if py_lic.exists():
        add(py_lic.read_text(encoding="utf-8", errors="replace").rstrip())
    else:
        add("See https://docs.python.org/3/license.html")
    add("")

    # ── 나머지 라이브러리 ──
    for d in _closure(ROOTS):
        name = d.metadata["Name"]
        add(RULE)
        add(f"{name} {d.version}")
        add(f"License: {_license_name(d)}")
        home = d.metadata.get("Home-page") or ""
        if not home:
            # 'Changelog, …' · 'Issues, …' 말고 홈·소스 주소를 고른다
            urls = [u.split(",", 1) for u in d.metadata.get_all("Project-URL") or [] if "," in u]
            for want in ("home", "source", "repo", "code", "doc"):
                hit = [v.strip() for k, v in urls if want in k.lower()]
                if hit:
                    home = hit[0]
                    break
        if home:
            add(f"Home: {home}")
        add("")
        texts = _license_texts(d)
        for fname, text in texts:
            add(f"--- {fname} ---")
            add(text.rstrip())
            add("")
        if not texts:
            add("(dist-info 에 라이선스 파일이 없습니다 — 위 이름의 표준 문구를 따릅니다.)")
            add("")

    # ── PyInstaller ──
    add(RULE)
    add("PyInstaller bootloader")
    add("License: GPL-2.0-or-later with a special exception that allows the bootloader")
    add("to be distributed with programs under any license.")
    add("Home: https://pyinstaller.org/")
    add("")

    # ── 전문 ──
    for f in ("LGPL-3.0.txt", "GPL-3.0.txt"):
        add(RULE)
        add(f)
        add(RULE)
        add((LICENSES / f).read_text(encoding="utf-8").rstrip())
        add("")
    return "\n".join(parts) + "\n"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "THIRD_PARTY_NOTICES.txt"
    # 메모장이 한글을 바로 읽도록 BOM 을 붙인다
    out.write_text(build(), encoding="utf-8-sig", newline="\r\n")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
