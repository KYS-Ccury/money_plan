"""다국어: 번역표·돈 표시·언어/통화 고르기.

QML 의 qsTr("…") 원문이 영어 번역표에 다 있는지도 여기서 본다 — 화면을 고치며
qsTr 을 하나 더하고 번역을 잊으면 영어 화면에 한국어가 섞여 나온다.
"""
import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from capital_calc import i18n  # noqa: E402
from capital_calc.model import Workspace, won  # noqa: E402

QML_DIR = ROOT / "qml"
LOCALES = ROOT / "capital_calc" / "locales"

# qsTr("…") / qsTr('…') 의 첫 인자 (문자열 하나여야 한다)
_QSTR = re.compile(r"""qsTr\(\s*("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')\s*[,)]""")
_QSTR_ANY = re.compile(r"qsTr\(")
_ESC = {"n": "\n", "t": "\t", '"': '"', "'": "'", "\\": "\\"}


def _unescape(lit: str) -> str:
    body = lit[1:-1]
    return re.sub(r"\\(.)", lambda m: _ESC.get(m.group(1), m.group(1)), body)


def _qml_sources() -> dict[str, list[str]]:
    """파일 이름 → 그 파일의 qsTr 원문들."""
    out = {}
    for f in sorted(QML_DIR.glob("*.qml")):
        text = f.read_text(encoding="utf-8")
        out[f.name] = [_unescape(m.group(1)) for m in _QSTR.finditer(text)]
    return out


def _placeholders(s: str) -> set[str]:
    """QML 의 %1·%2 와 파이썬 .format 의 {name}."""
    return set(re.findall(r"%\d+|\{\w+\}", s))


@pytest.fixture(autouse=True)
def _korean_after_each():
    """다른 테스트가 한국어·원화를 기대하므로 끝나면 되돌린다."""
    yield
    i18n.set_language("ko")
    i18n.set_currency("KRW")


# ---------------------------------------------------------------- 번역표
def test_every_qstr_is_a_single_literal():
    """qsTr(변수) 나 qsTr("a" + "b") 는 번역표에서 찾을 수 없다."""
    bad = []
    for f in sorted(QML_DIR.glob("*.qml")):
        text = f.read_text(encoding="utf-8")
        calls = len(_QSTR_ANY.findall(text))
        literals = len(_QSTR.findall(text))
        if calls != literals:
            bad.append(f"{f.name}: qsTr {calls}개 중 문자열 하나짜리 {literals}개")
    assert not bad, bad


def test_english_catalog_covers_every_qstr():
    en = i18n.catalog("en")
    missing = sorted({(name, s) for name, srcs in _qml_sources().items() for s in srcs if s not in en})
    assert not missing, "영어 번역이 없는 qsTr:\n" + "\n".join(f"  {n}: {s!r}" for n, s in missing)


def test_english_catalog_covers_python_tr_literals():
    """파이썬 쪽 tr("…") 원문도 같은 번역표에서 찾는다."""
    import ast

    en = i18n.catalog("en")
    missing = []
    for f in sorted((ROOT / "capital_calc").glob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr"
                    and node.args and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                s = node.args[0].value
                if s and s not in en:
                    missing.append((f.name, s))
    assert not missing, missing


@pytest.mark.parametrize("lang", [c for c in i18n.LANGUAGE_CODES if c not in ("ko", "en")])
def test_other_languages_have_every_english_key(lang):
    """영어 번역표를 기준으로 다른 말도 빠짐없이. 빠지면 그 말 화면에 한국어가 섞인다."""
    en, other = i18n.catalog("en"), i18n.catalog(lang)
    missing = sorted(k for k in en if k not in other)
    assert not missing, f"{lang}: {len(missing)}개 빠짐, 예: {missing[:10]}"


def test_weekday_header_has_seven_names():
    """가계부 달력 머리말은 번역을 띄어쓰기로 쪼개 7칸에 넣는다."""
    for lang in i18n.LANGUAGE_CODES:
        text = i18n.lookup("일 월 화 수 목 금 토", lang) or "일 월 화 수 목 금 토"
        assert len(text.split(" ")) == 7, (lang, text)


def test_english_catalog_covers_undo_labels():
    """되돌리기 툴팁은 @undoable("…") 이름을 tr() 로 옮겨 보인다."""
    en = i18n.catalog("en")
    text = (ROOT / "capital_calc" / "backend.py").read_text(encoding="utf-8")
    labels = set(re.findall(r'@undoable\("([^"]+)"\)', text))
    assert labels and not sorted(x for x in labels if x not in en)


def test_translations_keep_placeholders():
    """%1·%2 가 빠지거나 늘면 .arg() 가 엉뚱한 자리에 들어간다."""
    bad = []
    for lang in i18n.LANGUAGE_CODES:
        for src, dst in i18n.catalog(lang).items():
            if _placeholders(src) != _placeholders(dst):
                bad.append((lang, src, dst))
    assert not bad, bad


def test_same_source_has_one_translation_per_language():
    """번역표는 말뭉치 하나로 합쳐진다 (문맥 없음). 두 파일이 같은 원문을 다르게
    옮기면 어느 쪽이 보일지는 파일 이름 순서가 정한다 — 그러지 않게 맞춰 둔다."""
    bad = []
    for folder in sorted(p for p in LOCALES.iterdir() if p.is_dir()):
        seen: dict[str, tuple[str, str]] = {}
        for f in sorted(folder.glob("*.json")):
            for k, v in json.loads(f.read_text(encoding="utf-8")).items():
                if k in seen and seen[k][0] != v:
                    bad.append((folder.name, k, seen[k], (v, f.name)))
                seen.setdefault(k, (v, f.name))
    assert not bad, bad


def test_locale_files_are_valid_json_objects_of_strings():
    for f in sorted(LOCALES.glob("*/*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        assert isinstance(data, dict), f
        for k, v in data.items():
            assert isinstance(k, str) and isinstance(v, str) and v, (f.name, k)


def test_lookup_falls_back_to_source():
    i18n.set_language("en")
    assert i18n.tr("현금") == "Cash"
    assert i18n.tr("이런 말은 번역표에 없다") == "이런 말은 번역표에 없다"
    assert i18n.lookup("이런 말은 번역표에 없다") == ""
    i18n.set_language("ko")
    assert i18n.tr("현금") == "현금" and i18n.lookup("현금") == ""


# ---------------------------------------------------------------- 언어 고르기
def test_pick_language_order():
    assert i18n.pick_language("ja", "en", "ko_KR") == "ja"          # 환경변수가 먼저
    assert i18n.pick_language(None, "fr", "ko_KR") == "fr"          # 다음은 저장해 둔 값
    assert i18n.pick_language(None, "", "ko_KR") == "ko"            # 다음은 시스템
    assert i18n.pick_language("", "", "ru-RU") == "ru"
    assert i18n.pick_language(None, "xx", "de_DE") == "en"          # 모르는 말은 영어


# ---------------------------------------------------------------- 돈 표시
def test_money_default_is_unchanged():
    assert won(1234567) == "1,234,567원"
    assert won(-5000) == "-5,000원"
    assert won(0) == "0원"


@pytest.mark.parametrize("lang,cur,expected", [
    ("ko", "KRW", "1,234,567원"),
    ("ko", "USD", "$1,234,567"),
    ("en", "KRW", "₩1,234,567"),
    ("en", "USD", "$1,234,567"),
    ("ja", "JPY", "1,234,567円"),
    ("ja", "USD", "$1,234,567"),
    ("es", "EUR", "1.234.567 €"),
    ("fr", "EUR", "1 234 567 €"),
    ("ru", "RUB", "1 234 567 ₽"),
])
def test_money_patterns(lang, cur, expected):
    assert i18n.money(1234567, cur, lang) == expected


def test_money_negative_sign_goes_first():
    assert i18n.money(-1500, "USD", "en") == "-$1,500"
    assert i18n.money(-1500, "EUR", "fr") == "-1 500 €"


def test_set_currency_rejects_unknown():
    assert i18n.set_currency("USD")
    assert not i18n.set_currency("USD")          # 같은 값이면 바뀐 게 아니다
    assert not i18n.set_currency("XYZ")
    assert i18n.currency() == "USD"


# ---------------------------------------------------------------- 저장 파일의 통화
def test_workspace_currency_round_trip():
    w = Workspace()
    w.currency = "EUR"
    assert Workspace.from_dict(json.loads(json.dumps(w.to_dict()))).currency == "EUR"


def test_old_files_without_currency_are_won():
    """통화 칸이 생기기 전 파일은 모두 원화였다."""
    assert Workspace.from_dict({"scenarios": [{}], "active": 0}).currency == "KRW"
    assert Workspace.from_dict({"items": []}).currency == "KRW"


# ---------------------------------------------------------------- 가져오기
def test_plan_import_reads_translated_category_names():
    """영어 화면의 붙여넣기 예시는 영어 분류 이름을 쓴다 — 그대로 붙여 넣어도 읽혀야 한다.
    읽은 분류는 언제나 한국어 값(저장되는 이름)이다."""
    from capital_calc.import_plan import match_category
    from capital_calc.model import Category

    assert match_category("Monthly income")[0] == Category.INCOME
    assert match_category("fixed expense")[0] == Category.FIXED
    assert match_category("현금")[0] == Category.CASH          # 한국어는 그대로


SAMPLE = "월급  월 수입  3,200,000\n청약  적금  200,000  2.1%\n전세 보증금  주거  150,000,000"


@pytest.mark.parametrize("lang", i18n.LANGUAGE_CODES)
def test_plan_import_paste_example_reads_in_every_language(lang):
    """계획 가져오기 칸의 예시(번역된 것)를 그대로 붙여 넣으면 세 줄이 다 읽혀야 한다."""
    from capital_calc.import_plan import parse_text
    from capital_calc.model import Category

    text = i18n.lookup(SAMPLE, lang) or SAMPLE
    rows, problems, _how = parse_text(text)
    assert not problems, (lang, problems)
    cats = [r["category"] for r in rows]
    assert cats == [Category.INCOME.value, Category.SAVING.value, Category.DEPOSIT.value], (lang, cats)
    assert [r["amount"] for r in rows] == [3_200_000, 200_000, 150_000_000]
    assert rows[1]["rate"] == 2.1


# ---------------------------------------------------------------- Backend
def _backend(tmp_path=None):
    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from capital_calc.backend import Backend
    from capital_calc.model import Plan

    return Backend(Plan(months=12))


def test_backend_new_plan_takes_language_default_currency():
    b = _backend()
    assert b.language == "ko"                  # conftest 가 CAPITAL_LANG=ko 로 둔다
    assert b.currency == "KRW"
    assert b._ws.currency == "KRW"             # 비워 두지 않고 채워야 다시 열어도 같다


def test_backend_set_currency_changes_money_and_is_undoable():
    b = _backend()
    rev = b.uiRev
    b.setCurrency("USD")
    assert b.currency == "USD" and b._ws.currency == "USD"
    assert b.won(1000) == "$1,000"
    assert b.uiRev > rev                        # QML 이 돈 글자를 다시 그리게
    assert b._ws.to_dict()["currency"] == "USD"
    b.undo()
    assert b.currency == "KRW" and b.won(1000) == "1,000원"


def test_backend_set_currency_ignores_unknown_and_same():
    b = _backend()
    depth = len(b._undo)
    b.setCurrency("KRW")
    b.setCurrency("XYZ")
    assert len(b._undo) == depth and b.currency == "KRW"


def test_backend_set_language_is_remembered_in_window_ini():
    from PySide6.QtCore import QSettings

    from capital_calc.backend import _window_file

    b = _backend()
    seen = []
    b.languageChanged.connect(lambda: seen.append(b.language))
    b.setLanguage("en")
    assert seen == ["en"] and b.language == "en"
    assert b.tr("현금") == "Cash" and b.tr("현금", b.uiRev) == "Cash"
    st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
    assert st.value("appearance/language") == "en"
    b.setLanguage("ko")
    st.remove("appearance/language")
    st.sync()


def test_stored_default_names_are_shown_in_the_chosen_language():
    """파일에 한국어로 저장된 기본 이름("시나리오 1", 첫 장 "기본")은 보일 때만 옮긴다.
    사람이 지은 이름과 한국어 화면은 그대로다."""
    try:
        i18n.set_language("en")
        assert i18n.shown("시나리오 3") == "Scenario 3"
        assert i18n.shown("기본") == "Main"
        assert i18n.shown("우리 집 계획") == "우리 집 계획"
        assert i18n.shown("") == ""
        i18n.set_language("ko")
        assert i18n.shown("시나리오 3") == "시나리오 3"
    finally:
        i18n.set_language("ko")


def test_sample_data_is_built_in_the_chosen_language():
    """예시 데이터(스토어 스크린샷에 나온다)의 이름·메모는 고른 언어로,
    분류와 결제수단은 저장값이라 늘 한국어 그대로."""
    from capital_calc.ledger import sample_ledger
    from capital_calc.model import sample_plan
    try:
        for lang in ("en", "ja", "es", "fr", "ru"):
            i18n.set_language(lang)
            p = sample_plan()
            lg = sample_ledger(p.basis)
            hangul = re.compile(r"[가-힣]")
            assert not [it.name for it in p.items if hangul.search(it.name)], lang
            assert not [e.name for e in lg.entries if hangul.search(e.name)], lang
            assert {e.category for e in lg.entries} >= {"급여", "식비"}
        i18n.set_language("ko")
        assert sample_plan().items[0].name == "보유 현금"
    finally:
        i18n.set_language("ko")


def test_sample_amounts_follow_the_currency_size():
    """예시 금액은 지금 통화에서 그럴듯한 크기 — 달러로 월급 $2,000,000 이 나오면 안 된다.
    원화(기본)는 그대로라 원화 예시 데이터는 예전과 같다."""
    from capital_calc.ledger import sample_ledger
    from capital_calc.model import Category, sample_plan
    try:
        assert i18n.currency() == "KRW"
        salary = lambda p: next(it for it in p.items if it.category == Category.INCOME).amount
        assert salary(sample_plan()) == 2_000_000
        i18n.set_currency("USD")
        p = sample_plan()
        assert salary(p) == 4_000 and p.target == 60_000
        assert max(e.amount for e in sample_ledger(p.basis).entries) == 4_000
        i18n.set_currency("JPY")
        assert salary(sample_plan()) == 200_000
    finally:
        i18n.set_currency("KRW")


def test_backend_language_change_leaves_the_currency_alone():
    """언어는 언어만 바꾼다 — 원화로 쓰던 계획은 영어·일본어 화면에서도 원화다.
    통화는 설정(기준 통화)과 항목에서만 바꾼다."""
    from PySide6.QtCore import QSettings

    from capital_calc.backend import _window_file

    b = _backend()
    try:
        assert b.currency == "KRW"
        b.setLanguage("en")
        assert b.currency == "KRW" and b.won(1000) == "₩1,000"
        assert not b.canUndo                    # 데이터는 바뀌지 않았다
        b.setLanguage("ja")
        assert b.currency == "KRW"
        b.setCurrency("EUR")                    # 기준 통화는 설정에서 고른다
        b.setLanguage("en")
        assert b.currency == "EUR"
    finally:
        b.setLanguage("ko")
        st = QSettings(str(_window_file()), QSettings.Format.IniFormat)
        st.remove("appearance/language")
        st.sync()
