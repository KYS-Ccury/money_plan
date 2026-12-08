"""앱 아이콘과 스토어 로고를 그린다 (Pillow 만 쓴다 — Qt 를 올리지 않는다).

    py -3.12 packaging/make_icons.py

맨 위 한 줄(`TopBar.qml`)의 로고와 같은 모양이다: 파란 둥근 네모 위에 흰 '₩'.
그림이 바뀌면 이것을 다시 돌려 `packaging/assets/` 를 새로 만든다.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "assets"
BLUE = (37, 99, 235, 255)          # Theme 의 point (#2563eb)
FONT = Path("C:/Windows/Fonts/malgunbd.ttf")


def tile(size: int, *, pad: float = 0.0, round_: float = 0.22, scale: float = 0.62) -> Image.Image:
    """size×size 투명 바탕에 둥근 네모 + ₩. pad 는 가장자리 여백 비율."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    p = round(size * pad)
    box = (p, p, size - 1 - p, size - 1 - p)
    side = box[2] - box[0]
    d.rounded_rectangle(box, radius=max(1, round(side * round_)), fill=BLUE)
    font = ImageFont.truetype(str(FONT), max(6, round(side * scale)))
    d.text((size / 2, size / 2), "₩", font=font, fill="white", anchor="mm")
    return img


def wide(w: int, h: int) -> Image.Image:
    """넓은 타일: 가운데에 아이콘."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    icon = tile(round(h * 0.6))
    img.alpha_composite(icon, ((w - icon.width) // 2, (h - icon.height) // 2))
    return img


def main() -> int:
    if not FONT.exists():
        print(f"글꼴이 없습니다: {FONT}", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)

    # 실행 파일 아이콘 (여러 크기를 한 .ico 에)
    big = tile(256)
    big.save(OUT / "app.ico", sizes=[(s, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)])

    # MSIX 매니페스트가 가리키는 그림들 (AppxManifest.xml 의 이름과 같아야 한다)
    tile(44, pad=0.04).save(OUT / "Square44x44Logo.png")
    tile(150, pad=0.18).save(OUT / "Square150x150Logo.png")
    tile(50, pad=0.04).save(OUT / "StoreLogo.png")
    wide(310, 150).save(OUT / "Wide310x150Logo.png")
    # 작업 표시줄이 바탕을 깔지 않고 쓰는 크기 (없으면 44 를 늘려 흐려진다)
    for s in (16, 24, 32, 48, 256):
        tile(s, pad=0.0).save(OUT / f"Square44x44Logo.targetsize-{s}_altform-unplated.png")

    for f in sorted(OUT.iterdir()):
        print(f.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
