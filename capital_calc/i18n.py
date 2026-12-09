"""화면 말과 돈 표시를 고르는 곳 (Qt 를 쓰지 않는다).

말(언어)과 돈(통화)은 **따로** 고른다. 일본어로 보면서 원화로 계획을 세울 수도
있어야 하기 때문이다.

- 언어: 창 설정(ini)에 적는다 — 이 PC 에서 이 사람이 보는 말이다.
- 통화: 데이터 파일(`Workspace.currency`)에 적는다 — 그 계획의 숫자가 무슨 돈인지는
  계획의 성질이라, 다른 PC 에서 열어도 같아야 한다.

번역은 `locales/<언어>/*.json` 에 **한국어 원문 → 번역** 으로 적는다. 한 언어의
파일 여러 개를 합쳐 쓴다 (화면별로 나눠 두면 여럿이 동시에 고치기 쉽다).
없는 말은 원문(한국어)을 그대로 보인다.

데이터에 저장되는 이름(분류 '현금', 가계부 분류 '식비', 은행 내려받기 머리말
'거래일' 등)은 **번역하지 않는다** — 저장 파일과 비교하는 열쇠이기 때문이다.
보여 줄 때만 `tr()` 로 옮긴다.
"""
from __future__ import annotations

import json
import re
from contextlib import contextmanager
from pathlib import Path

LOCALE_DIR = Path(__file__).resolve().parent / "locales"

# (코드, 그 말로 쓴 이름) — 메뉴에 이 순서로 나온다
LANGUAGES: list[tuple[str, str]] = [
    ("ko", "한국어"),
    ("en", "English"),
    ("ja", "日本語"),
    ("es", "Español"),
    ("fr", "Français"),
    ("ru", "Русский"),
]
LANGUAGE_CODES = [c for c, _ in LANGUAGES]

# (코드, 기호). 소수점은 쓰지 않는다 — 계획은 큰 단위로 세우므로 센트·코펙까지 보일 일이 없다.
CURRENCIES: list[tuple[str, str]] = [
    ("KRW", "₩"),
    ("USD", "$"),
    ("EUR", "€"),
    ("JPY", "¥"),
    ("GBP", "£"),
    ("RUB", "₽"),
]
CURRENCY_CODES = [c for c, _ in CURRENCIES]
_SYMBOL = dict(CURRENCIES)

DEFAULT_CURRENCY = {"ko": "KRW", "en": "USD", "ja": "JPY", "es": "EUR", "fr": "EUR", "ru": "RUB"}

# 천 단위 구분자. 프랑스어는 좁은 줄바꿈 없는 칸, 러시아어는 줄바꿈 없는 칸을 쓴다.
_GROUP = {"ko": ",", "en": ",", "ja": ",", "es": ".", "fr": " ", "ru": " "}
# 기호를 숫자 뒤에 붙이는 말 (사이에 줄바꿈 없는 칸)
_SUFFIX_LANGS = {"es", "fr", "ru"}

_lang = "ko"
_currency = "KRW"
_catalogs: dict[str, dict[str, str]] = {}


# ---------------------------------------------------------------- 언어
def pick_language(env: str | None, saved: str | None, system: str | None) -> str:
    """쓸 언어를 고른다: 환경변수 CAPITAL_LANG > 저장해 둔 값 > 시스템 언어 > 영어.

    system 은 'ko_KR', 'en-US', 'ja' 같은 꼴이다.
    """
    for v in (env, saved):
        v = (v or "").strip().lower()[:2]
        if v in LANGUAGE_CODES:
            return v
    s = (system or "").strip().lower().replace("-", "_")[:2]
    return s if s in LANGUAGE_CODES else "en"


def language() -> str:
    return _lang


def set_language(code: str) -> bool:
    """언어를 바꾼다. 바뀌었으면 True."""
    global _lang
    code = (code or "").strip().lower()[:2]
    if code not in LANGUAGE_CODES or code == _lang:
        return False
    _lang = code
    return True


def catalog(code: str | None = None) -> dict[str, str]:
    """그 언어의 번역표 (원문 → 번역). 파일은 처음 한 번만 읽는다."""
    code = code or _lang
    cat = _catalogs.get(code)
    if cat is None:
        cat = {}
        folder = LOCALE_DIR / code
        if folder.is_dir():
            for f in sorted(folder.glob("*.json")):
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue          # 깨진 번역 파일 하나 때문에 앱이 안 뜨면 안 된다
                for k, v in data.items():
                    if isinstance(k, str) and isinstance(v, str) and v:
                        cat[k] = v
        _catalogs[code] = cat
    return cat


def lookup(source: str, code: str | None = None) -> str:
    """번역이 있으면 번역, 없으면 빈 문자열 (QTranslator 가 '모름' 으로 읽는 값)."""
    if (code or _lang) == "ko" or not source:
        return ""
    return catalog(code).get(source, "")


def tr(source: str) -> str:
    """파이썬 쪽 말 옮기기. 번역이 없으면 원문 그대로."""
    return lookup(source) or source


_SCENARIO_N = re.compile(r"^시나리오 (\d+)$")


def shown(name: str) -> str:
    """파일에 저장된 이름을 화면에 보일 때. 저장값은 건드리지 않는다.

    한국어로 만들어 둔 기본 이름 — "시나리오 1", 첫 장 "기본" — 만 화면 말로 옮기고,
    사람이 지은 이름은 카탈로그에 없으니 그대로 나온다."""
    if not name or _lang == "ko":
        return name or ""
    m = _SCENARIO_N.match(name)
    if m:
        return f"{tr('시나리오')} {m.group(1)}"
    return lookup(name) or name


# ---------------------------------------------------------------- 통화
def default_currency(code: str | None = None) -> str:
    return DEFAULT_CURRENCY.get(code or _lang, "USD")


def currency() -> str:
    return _currency


# 예시 데이터의 원화 금액을 그 통화에서 그럴듯한 크기로 바꾸는 배수.
# 환율이 아니라 '생활비 감각' 이다 — 월급 200만 원이 $2,000,000 으로 나오면 안 된다.
SAMPLE_SCALE = {"KRW": 1, "JPY": 0.1, "USD": 0.002, "EUR": 0.002, "GBP": 0.0015, "RUB": 0.06}


def sample_amount(won_amount: float) -> float:
    """예시 데이터용: 원화 금액 → 지금 통화의 비슷한 크기 (위 배수, 깔끔하게 반올림)."""
    v = won_amount * SAMPLE_SCALE.get(_currency, 1)
    step = 10 if v >= 100 else 1
    return float(round(v / step) * step)


def set_currency(code: str) -> bool:
    """통화를 바꾼다. 바뀌었으면 True. 모르는 코드는 무시한다."""
    global _currency
    code = (code or "").strip().upper()
    if code not in CURRENCY_CODES or code == _currency:
        return False
    _currency = code
    return True


@contextmanager
def using_currency(code: str | None):
    """이 안에서만 돈을 code 통화로 적는다 (항목 하나를 그 항목의 통화로 보일 때).

    비었거나 모르는 코드면 아무것도 바꾸지 않는다 — 기준 통화 그대로."""
    global _currency
    code = (code or "").strip().upper()
    if code not in CURRENCY_CODES or code == _currency:
        yield
        return
    old, _currency = _currency, code
    try:
        yield
    finally:
        _currency = old


def symbol(code: str | None = None) -> str:
    return _SYMBOL.get(code or _currency, "")


def unit(cur: str | None = None, lang: str | None = None) -> str:
    """금액 칸 옆에 붙이는 단위 글자: 한국어·원화는 '원', 일본어·엔화는 '円', 그 밖은 기호."""
    cur = cur or _currency
    lang = lang or _lang
    if cur == "KRW" and lang == "ko":
        return "원"
    if cur == "JPY" and lang == "ja":
        return "円"
    return _SYMBOL.get(cur, cur)


def compact(v: float, lang: str | None = None) -> str:
    """좁은 자리에 쓰는 짧은 금액 (단위 기호 없이).

    한국어 6,300만 · 1.2억 / 일본어 6,300万 · 1.2億 / 그 밖 630K · 1.2M · 3B
    """
    lang = lang or _lang
    a = abs(v)
    sign = "-" if v < 0 else ""

    def short(x: float, digits: int) -> str:
        return f"{x:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{x:.0f}"

    if lang in ("ko", "ja"):
        big, small = ("억", "만") if lang == "ko" else ("億", "万")
        if a >= 1e8:
            return f"{sign}{short(a / 1e8, 0 if a >= 1e9 else 1)}{big}"
        return f"{sign}{group_number(round(a / 1e4) * 1.0, lang)}{small}"
    for unit_size, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= unit_size:
            x = a / unit_size
            s = short(x, 0 if x >= 100 else 1)
            if lang in _SUFFIX_LANGS:
                s = s.replace(".", ",")
            return f"{sign}{s}{suffix}"
    return f"{sign}{group_number(a, lang)}"


def group_number(v: float, lang: str | None = None) -> str:
    """부호 없이 반올림한 정수를 그 말의 천 단위 구분자로."""
    s = f"{abs(v):,.0f}"
    sep = _GROUP.get(lang or _lang, ",")
    return s if sep == "," else s.replace(",", sep)


def money(v: float, cur: str | None = None, lang: str | None = None) -> str:
    """돈 표시. 기본(한국어·원화)은 예전과 똑같이 '1,234,567원' 이다.

    - 원화를 한국어로 → 1,234원      · 엔화를 일본어로 → 1,234円
    - 스페인어·프랑스어·러시아어 → 1.234 €, 1 234 €, 1 234 ₽ (기호가 뒤)
    - 그 밖 → ₩1,234, $1,234, ¥1,234 (기호가 앞)
    """
    cur = cur or _currency
    lang = lang or _lang
    sign = "-" if v < 0 else ""          # 예전 won() 과 똑같이 (테스트가 기대는 꼴)
    num = group_number(v, lang)
    if cur == "KRW" and lang == "ko":
        return f"{sign}{num}원"
    if cur == "JPY" and lang == "ja":
        return f"{sign}{num}円"
    sym = _SYMBOL.get(cur, cur)
    if lang in _SUFFIX_LANGS:
        return f"{sign}{num} {sym}"
    return f"{sign}{sym}{num}"
