"""가계부 내역 가져오기: CSV · 엑셀(.xlsx) · 메모장(텍스트) · 붙여넣은 글.

은행·카드사가 내려주는 파일은 제각각이다. 머리글 이름도 다르고, 위에 제목
줄이 몇 줄 붙어 있기도 하고, 입금/출금이 따로 있기도 하다. 그래서 여기서는
**머리글을 찾아 이름으로 짝지어** 읽고, 그마저 없으면 줄마다 날짜와 금액을
찾아내는 식으로 읽는다 (메모장에 손으로 적어 둔 것도 들어오게).

Qt 를 모르는 순수 파이썬이다. 읽기만 하고 가계부에 넣지는 않는다 —
무엇을 넣을지는 Backend 가 미리보기로 보여 주고 사용자가 정한다.
"""
from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path

from . import bank_formats
from .i18n import tr
from .ledger import (COST, INCOME, LEDGER_CATEGORIES, LEDGER_INCOME_CATEGORIES,
                     LEDGER_PAYS)

# 머리글 이름 짝짓기. 이름에 이 조각이 들어 있으면 그 칸으로 본다 (앞에 있는 것이 먼저).
HEADER_KEYS: list[tuple[str, tuple[str, ...]]] = [
    ("out", ("출금", "지출금액", "사용금액", "결제금액", "withdraw", "출금액")),
    ("inc", ("입금", "수입금액", "deposit", "입금액")),
    ("date", ("거래일", "이용일", "승인일", "사용일", "결제일", "매출일",
              "날짜", "일자", "date")),
    ("amount", ("거래금액", "이용금액", "승인금액", "금액", "amount", "price")),
    ("name", ("가맹점명", "가맹점", "적요", "내용", "거래내용", "사용처", "상호", "내역",
              "name", "description", "merchant")),
    ("category", ("분류", "카테고리", "업종", "category")),
    ("pay", ("결제수단", "결제방법", "수단", "카드명", "카드", "계좌", "은행", "pay", "method")),
    ("kind", ("구분", "입출구분", "입출금", "수입/지출", "입/출", "유형", "type", "kind")),
    ("note", ("메모", "비고", "note", "memo", "remark")),
]

# 숫자로 보이는 것 (1,234 / -1234 / 1 234원 / ₩1,234 / (1,234) = 음수)
_NUM = re.compile(r"^[\s₩\\(]*[-+]?[\d,\s]+(?:\.\d+)?[)\s원]*$")
_DATE_PATTERNS = (
    "%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d", "%Y%m%d",
    "%y-%m-%d", "%y.%m.%d", "%y/%m/%d",
    "%m-%d", "%m.%d", "%m/%d",
)
_INCOME_WORDS = ("수입", "입금", "income", "+")
_COST_WORDS = ("지출", "출금", "cost", "expense", "-")


def _clean(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (datetime, date)):
        return v.date().isoformat() if isinstance(v, datetime) else v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def pay_label(v) -> str:
    """결제수단으로 쓸 만한 값만 돌려준다 (번호면 빈 값).

    은행 파일에는 '계좌번호', '상대 계좌번호' 같은 칸이 흔하고, 머리글에 '계좌'
    가 들어가 결제수단 칸으로 짝지어진다. 그대로 넣으면 결제수단 고르는 칸이
    `11101048482`, `1000980551...` 같은 번호 목록이 된다 — 고를 수도 없고
    분류에도 도움이 안 된다. 그래서 **번호처럼 생긴 값은 버린다**:
    기호(- . 공백 *)를 뺀 나머지가 전부 숫자이고 여덟 자 이상이면 번호로 본다.

    '신한은행', '국민 체크', '카드' 처럼 글자가 섞인 값은 그대로 둔다.
    짧은 숫자(예: '1')는 애초에 결제수단 이름이 될 수 없지만, 번호도 아니므로
    굳이 손대지 않는다 — 사람이 적은 것일 수 있다.
    """
    t = _clean(v)
    bare = t.translate(str.maketrans("", "", "-. *()"))
    if len(bare) >= 8 and bare.isdigit():
        return ""
    return t


def parse_amount(text: str) -> float | None:
    """'1,234원' '-1,234' '(1,234)' '₩1 234' → 숫자. 돈이 아니면 None."""
    t = _clean(text)
    if not t or not _NUM.match(t):
        return None
    neg = t.strip().startswith("(") or "-" in t
    digits = re.sub(r"[^\d.]", "", t)
    if not digits or digits == ".":
        return None
    try:
        v = float(digits)
    except ValueError:
        return None
    return -v if neg else v


def parse_date_text(text: str, default_year: int | None = None) -> str:
    """여러 모양의 날짜를 'YYYY-MM-DD' 로. 못 읽으면 빈 문자열.

    '2026-11-13 12:30:00' 처럼 시각이 붙어 있으면 앞의 날짜만 쓴다.
    '11/13' 처럼 해가 없으면 default_year (없으면 올해) 를 붙인다.
    """
    t = _clean(text)
    if not t:
        return ""
    # '2026년 11월 2일' 처럼 사이가 띄어져 있어도 한 덩이로 만든 뒤 시각을 떼어 낸다
    t = re.sub(r"\s*년\s*", "-", t)
    t = re.sub(r"\s*월\s*", "-", t)
    t = re.sub(r"\s*일(?!\d)", "", t)
    t = t.split()[0].strip().rstrip("-")
    year = default_year or date.today().year
    for fmt in _DATE_PATTERNS:
        try:
            d = datetime.strptime(t, fmt).date()
        except ValueError:
            continue
        if "%Y" not in fmt and "%y" not in fmt:
            d = d.replace(year=year)
        return d.isoformat()
    return ""


def _looks_like_date(text: str) -> bool:
    return bool(parse_date_text(text))


# ───────────────────────── 파일 읽기 (표로)

def _rows_from_csv(data: bytes) -> tuple[list[list[str]], str]:
    """구분자를 알아서 찾아 읽는다. 인코딩은 utf-8 → cp949 순서로 시도."""
    text, enc = _decode(data)
    sample = "\n".join(text.splitlines()[:20])
    delim = ","
    try:
        delim = csv.Sniffer().sniff(sample, delimiters=",\t;|").delimiter
    except csv.Error:
        for d in ("\t", ",", ";", "|"):
            if d in sample:
                delim = d
                break
    rows = [[_clean(c) for c in r] for r in csv.reader(io.StringIO(text), delimiter=delim)]
    name = {",": tr("쉼표"), "\t": tr("탭"), ";": tr("세미콜론"), "|": tr("막대")}.get(delim, delim)
    return [r for r in rows if any(c for c in r)], f"{enc} · " + tr("{sep}로 나뉜 글").format(sep=name)


def _decode(data: bytes) -> tuple[str, str]:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return data.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace"), tr("utf-8(깨진 글자 있음)")


class NeedsPassword(ValueError):
    """암호가 걸린 파일인데 비밀번호를 아직 안 받았다 (화면이 칸을 띄우라는 뜻)."""


class WrongPassword(ValueError):
    """비밀번호가 맞지 않는다."""


def _tables(src, read_only: bool) -> list[tuple[str, list[list[str]]]]:
    from openpyxl import load_workbook

    if hasattr(src, "seek"):          # 암호를 푼 것은 메모리다 — 다시 읽으려면 되감는다
        src.seek(0)
    wb = load_workbook(src, read_only=read_only, data_only=True)
    out: list[tuple[str, list[list[str]]]] = []
    for name in wb.sheetnames:
        ws = wb[name]
        # read_only 모드는 시트가 적어 둔 범위를 믿는다 — 잊게 해서 끝까지 훑게 한다
        if read_only and hasattr(ws, "reset_dimensions"):
            ws.reset_dimensions()
        rows = [[_clean(c) for c in row] for row in ws.iter_rows(values_only=True)]
        out.append((name, [r for r in rows if any(c for c in r)]))
    wb.close()
    return out


def open_sheets(src) -> list[tuple[str, list[list[str]]]]:
    """엑셀을 (시트 이름, 표) 목록으로. 경로든 메모리(BytesIO)든 받는다.

    **왜 두 번 여는가**: `read_only` 모드는 시트가 적어 둔 `<dimension>` 을 믿고
    거기까지만 훑는다. 엑셀이 아닌 프로그램이 만든 파일은 그 칸이 비었거나 'A1'
    로만 적혀 있는 일이 있어서, 줄이 멀쩡히 있는데도 **0줄로 읽힌다** (토스뱅크
    거래내역이 그랬다 — 'Workbook contains no default style' 경고가 함께 떴다).
    `reset_dimensions()` 로 그 값을 잊게 하고, 그래도 한 줄도 안 나오면 통째로
    열어 다시 읽는다. 큰 파일을 두 번 읽는 값은 치르지만, **한 줄도 못 읽은
    때만** 치른다.
    """
    got = _tables(src, True)
    if any(rows for _name, rows in got):
        return got
    return _tables(src, False)


def _rows_from_xlsx(src) -> tuple[list[list[str]], str]:
    """경로든 메모리(BytesIO)든 받는다 — 암호를 푼 것은 파일이 아니라 메모리다.

    **줄이 있는 첫 시트**를 쓴다. 은행 파일은 첫 장이 안내·요약이고 거래는 그
    다음 장인 일이 있다.
    """
    sheets = open_sheets(src)
    name, rows = next(((n, r) for n, r in sheets if r), sheets[0] if sheets else ("", []))
    return rows, tr("엑셀 '{sheet}' 시트").format(sheet=name)


# 엑셀 암호 파일·옛 .xls 는 zip 이 아니라 **OLE 통**이다. 이 여덟 글자로 시작한다.
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


# ───────────────────────── '.xls' 라고 주는 것들

_ZIP_MAGIC = b"PK\x03\x04"
_SPREADSHEETML = b"urn:schemas-microsoft-com:office:spreadsheet"


class _TableReader(HTMLParser):
    """HTML 의 표에서 줄과 칸을 긁어낸다. 표가 여럿이면 **줄이 가장 많은 표**를 쓴다.

    은행이 '.xls' 라고 주는 파일이 사실은 HTML 표인 일이 흔하다. 엑셀이 열어 주니
    은행도 그렇게 내보낸다. 받아 올 것 없이 파이썬에 딸려 오는 파서로 읽는다.

    **닫는 태그가 없어도 읽는다.** `</td>`·`</tr>` 를 빼먹는 것은 HTML 4 에서
    합법이고 은행 파일이 흔히 그렇게 나온다. 그래서 칸을 닫는 태그에서만 담지
    않고, **새 칸·새 줄·표 끝에서 쓰던 것을 먼저 닫아** 담는다.

    **표마다 따로 담는다.** 조회조건·요약 표가 위에 붙어 있는 파일이 많은데,
    모두 한 목록에 이어 붙이면 진짜 머리글이 `find_header` 가 보는 앞 15줄 밖으로
    밀려난다. 표 안에 표가 있는 모양(은행이 자리를 잡으려고 흔히 쓴다)도 센다.

    `colspan` 은 빈 칸으로 채운다 — 칸을 **번호로** 짝지으므로 한 칸이라도 밀리면
    머리글과 값이 어긋나기 때문이다.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self._open: list[list[list[str]]] = []      # 아직 안 닫힌 표 (안쪽이 마지막)
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._span = 1

    @property
    def rows(self) -> list[list[str]]:
        """쓸 표 하나. **칸이 가장 많은** 표, 같으면 줄이 많은 쪽.

        줄 수만으로 고르면 안 된다 — 위에 붙는 조회조건·요약 표가 '이름/값'
        **두 칸**짜리로 스무 줄을 넘는 일이 흔하다. 거래가 적힌 표는 날짜·내용·
        금액·잔액으로 **넓다.** 그래서 넓이를 먼저 본다.
        """
        if not self.tables:
            return []

        def score(t: list[list[str]]) -> tuple[int, int]:
            return max((len(r) for r in t), default=0), len(t)

        return max(self.tables, key=score)

    # ---- 쓰던 것을 닫는다 (닫는 태그가 없어도 여기서 담긴다) ----
    def _close_cell(self) -> None:
        if self._cell is None:
            return
        text = re.sub(r"\s+", " ", "".join(self._cell)).strip()
        if self._row is None:
            self._row = []
        self._row.append(text)
        self._row.extend([""] * (self._span - 1))
        self._cell = None
        self._span = 1

    def _close_row(self) -> None:
        self._close_cell()
        if self._row is None:
            return
        if not self._open:                  # <table> 없이 <tr> 만 있는 토막도 받는다
            self._open.append([])
        self._open[-1].append(self._row)
        self._row = None

    def _close_table(self) -> None:
        self._close_row()
        if self._open:
            self.tables.append(self._open.pop())

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "table":
            self._close_row()
            self._open.append([])
        elif tag == "tr":
            self._close_row()
            self._row = []
        elif tag in ("td", "th"):
            self._close_cell()              # 앞 칸이 안 닫혔으면 여기서 닫는다
            self._cell = []
            self._span = 1
            for k, v in attrs:
                if k.lower() == "colspan":
                    try:
                        self._span = max(1, min(50, int(v)))
                    except (TypeError, ValueError):
                        self._span = 1
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th"):
            self._close_cell()
        elif tag == "tr":
            self._close_row()
        elif tag == "table":
            self._close_table()

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def close(self) -> None:
        super().close()
        self._close_row()                   # 파일이 중간에 끊겨도 쓰던 것을 담는다
        while self._open:                   # 안 닫힌 `<table>` 도 그대로 담는다
            self.tables.append(self._open.pop())


def _rows_from_html(text: str) -> list[list[str]]:
    """HTML 표 → 줄들. 표가 여럿이면 **가장 넓은** 표를 쓴다 (`_TableReader.rows`).

    넓이로 고르는 까닭은 거기 적어 두었다 — 위에 붙는 조회조건·요약 표는 '이름/값'
    두 칸짜리로 길고, 거래 표는 날짜·내용·금액·잔액으로 넓다.
    """
    r = _TableReader()
    try:
        r.feed(text)
        r.close()
    except Exception:
        pass                                # 끊긴 파일이라도 읽은 데까지는 쓴다
    return r.rows


def _rows_from_spreadsheetml(text: str) -> list[list[str]]:
    """엑셀 2003 XML → 줄들. 줄이 있는 첫 시트만 쓴다."""
    ns = "{urn:schemas-microsoft-com:office:spreadsheet}"
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []
    for table in root.iter(ns + "Table"):
        rows: list[list[str]] = []
        for row in table.iter(ns + "Row"):
            cells: list[str] = []
            for cell in row.findall(ns + "Cell"):
                idx = cell.get(ns + "Index")
                if idx:                      # 빈 칸은 아예 안 적혀 있다 — 번호로 메운다
                    try:
                        while len(cells) < int(idx) - 1:
                            cells.append("")
                    except ValueError:
                        pass
                data = cell.find(ns + "Data")
                cells.append("" if data is None else "".join(data.itertext()).strip())
            rows.append(cells)
        if any(any(c for c in r) for r in rows):
            return rows
    return []


def _xls_cell(cell, datemode: int) -> str:
    """xlrd 의 칸 하나를 글자로. 날짜는 날짜로, 정수는 소수점 없이."""
    import xlrd

    if cell.ctype == xlrd.XL_CELL_DATE:
        try:
            d = xlrd.xldate_as_datetime(cell.value, datemode)
        except (ValueError, OverflowError):
            return str(cell.value)
        if d.hour or d.minute or d.second:
            return d.isoformat(sep=" ")      # 날짜 읽는 쪽이 시각을 떼어 낸다
        return d.date().isoformat()
    if cell.ctype == xlrd.XL_CELL_NUMBER:
        v = cell.value
        return str(int(v)) if float(v).is_integer() else str(v)
    if cell.ctype == xlrd.XL_CELL_EMPTY:
        return ""
    return str(cell.value).strip()


def _rows_from_xls(path: Path) -> list[list[str]]:
    """진짜 옛 엑셀(.xls, BIFF) → 줄들. 줄이 있는 첫 시트."""
    try:
        import xlrd
    except ImportError:
        raise ValueError(tr(
            "옛 엑셀(.xls)을 읽으려면 xlrd 가 있어야 합니다. 터미널에서 "
            "'py -3.12 -m pip install xlrd' 를 한 번 돌려 주시거나, "
            "엑셀에서 '.xlsx' 로 저장한 뒤 다시 골라 주세요.")) from None
    try:
        book = xlrd.open_workbook(str(path))
    except Exception as e:
        raise ValueError(tr("옛 엑셀(.xls)을 열지 못했습니다: {error}").format(error=e)) from None
    for sheet in book.sheets():
        rows = [[_xls_cell(sheet.cell(r, c), book.datemode) for c in range(sheet.ncols)]
                for r in range(sheet.nrows)]
        if any(any(c for c in row) for row in rows):
            return rows
    return []


def file_kind(path: str | Path) -> str:
    """속을 보고 무슨 파일인지 가린다 (확장자는 믿지 않는다).

    'xlsx' | 'encrypted' | 'xls' | 'html' | 'xml' | 'text'
    """
    p = Path(path)
    with p.open("rb") as f:
        head = f.read(8192)
    if head[:4] == _ZIP_MAGIC:
        return "xlsx"
    if head[:8] == _OLE_MAGIC:
        return "encrypted" if _ole_kind(p.read_bytes()) == "encrypted" else "xls"
    if _SPREADSHEETML in head:
        return "xml"
    sniff = head.lstrip()[:600].lower()
    if (sniff.startswith(b"<html") or sniff.startswith(b"<!doctype html")
            or b"<table" in sniff):
        return "html"
    return "text"


def _ole_kind(data: bytes) -> str:
    """OLE 통 안을 들여다본다: 'encrypted'(암호 걸린 xlsx) | 'xls'(옛 엑셀) | 'ole'.

    통 안의 스트림 이름은 UTF-16LE 로 적혀 있어서 비밀번호 없이도 이름만은 읽힌다
    (내용은 못 읽는다). 암호 걸린 OOXML 에는 `EncryptedPackage` 가, 옛 엑셀에는
    `Workbook`/`Book` 이 있다.
    """
    if "EncryptedPackage".encode("utf-16-le") in data:
        return "encrypted"
    if ("Workbook".encode("utf-16-le") in data
            or "Book".encode("utf-16-le") in data):
        return "xls"
    return "ole"


def _decrypt_xlsx(data: bytes, password: str) -> io.BytesIO:
    """암호 걸린 xlsx 를 **메모리에서** 푼다.

    풀린 것을 파일로 쓰지 않는다 — 그러면 암호 없는 은행 자료가 폴더에 남는다.
    비밀번호는 이 함수 밖으로 나가지 않는다. **예외 글에도 담지 않는다** —
    예외는 상태 줄·토스트로 그대로 올라가기 때문이다.
    """
    try:
        import msoffcrypto
    except ImportError:
        raise ValueError(tr(
            "암호를 풀려면 msoffcrypto-tool 이 있어야 합니다. 터미널에서 "
            "'py -3.12 -m pip install msoffcrypto-tool' 을 한 번 돌려 주세요.")) from None

    buf = io.BytesIO()
    try:
        f = msoffcrypto.OfficeFile(io.BytesIO(data))
        f.load_key(password=password)
        f.decrypt(buf)
    except Exception as e:
        # 비번이 틀리면 msoffcrypto 는 InvalidKeyError 를 낸다. 판마다 이름이
        # 달라질 수 있어 **종류 이름과 말을 함께** 보고, 그마저 아니면 깨진
        # 파일로 본다 (비번 탓으로 돌리면 사람이 엉뚱한 데서 헤맨다).
        tag = f"{type(e).__name__} {e}".lower()
        if "invalidkey" in tag or "password" in tag or "verify" in tag:
            raise WrongPassword(tr("비밀번호가 맞지 않습니다. 다시 넣어 보세요.")) from None
        raise ValueError(tr("암호를 푸는 데 실패했습니다 ({error}).").format(
            error=type(e).__name__)) from None
    buf.seek(0)
    return buf


def xlsx_source(path: str | Path, password: str = ""):
    """엑셀을 읽을 거리를 돌려준다 — 경로 그대로, 또는 암호를 푼 메모리.

    암호가 걸렸는데 비밀번호가 없으면 `NeedsPassword`, 틀리면 `WrongPassword`,
    옛 `.xls` 면 그렇다고 말하는 예외를 낸다. 전에는 openpyxl 이 내는
    `File is not a zip file` 이 그대로 화면에 떠서 비밀번호 때문인지 알 수가
    없었다 (토스뱅크 거래내역이 그랬다).

    가계부 가져오기(`read_table`)와 계획 가져오기(`import_plan._sheets`) 가
    **같이 이 문을 지난다.**
    """
    p = Path(path)
    with p.open("rb") as f:          # 큰 파일을 두 번 읽지 않도록 머리만 본다
        head = f.read(8)
    if head != _OLE_MAGIC:
        return p
    data = p.read_bytes()
    if _ole_kind(data) != "encrypted":
        raise ValueError(tr(
            "옛 엑셀(.xls) 형식입니다. 엑셀에서 '.xlsx' 나 CSV 로 저장한 뒤 다시 골라 주세요."))
    if not password:
        raise NeedsPassword(tr("암호가 걸린 엑셀 파일입니다. 비밀번호를 넣어 주세요."))
    return _decrypt_xlsx(data, password)


def read_table(path: str | Path, password: str = "") -> tuple[list[list[str]], str]:
    """파일을 표(문자열 2차원)로 읽는다. (표, 어떻게 읽었는지)

    **확장자가 아니라 속을 보고** 가른다. 은행이 '.xls' 라고 주는 것은 진짜 옛
    엑셀일 수도, HTML 표일 수도, 엑셀 2003 XML 일 수도 있다 (신한은행처럼 .xls
    밖에 안 주는 곳이 있다). 반대로 이름이 .xlsx 인데 속은 CSV 인 일도 있다.
    """
    p = Path(path)
    kind = file_kind(p)

    if kind == "xls":
        return _rows_from_xls(p), tr("옛 엑셀(.xls)")
    if kind in ("html", "xml"):
        text, enc = _decode(p.read_bytes())
        rows = (_rows_from_html(text) if kind == "html"
                else _rows_from_spreadsheetml(text))
        if any(any(c for c in row) for row in rows):
            how = tr("웹 표(.xls 로 받은 HTML)") if kind == "html" else tr("엑셀 2003 XML")
            return rows, f"{how}, {enc}"
        return _rows_from_csv(p.read_bytes())      # 표가 없으면 글로 떨어진다

    src = xlsx_source(p, password)        # 암호 통이면 풀어 온다 (아니면 경로 그대로)
    if not isinstance(src, Path) or kind == "xlsx":
        return _rows_from_xlsx(src)
    return _rows_from_csv(p.read_bytes())


# ───────────────────────── 표 → 내역

def _guess_columns(row: list[str]) -> dict[str, list[int]]:
    """머리글 **이름**으로 짐작한다 (양식 파일에 짝이 없을 때 쓰는 길)."""
    found: dict[str, list[int]] = {}
    for col, cell in enumerate(row):
        label = bank_formats.normalize(cell)
        if not label:
            continue
        for key, words in HEADER_KEYS:
            if key in found:
                continue
            if any(w in label for w in words):
                found[key] = [col]
                break
    return found


def find_header(rows: list[list[str]],
                info: dict | None = None) -> tuple[int, dict[str, list[int]]]:
    """머리글 줄을 찾아 (줄 번호, {자리: [열 번호들]}). 못 찾으면 (-1, {}).

    은행 파일은 제목·계좌번호 같은 줄이 위에 붙어 있으므로 앞 15줄을 훑는다.

    `bank_formats.json` 에 **짝이 맞는 양식**이 있으면 그 칸 지도를 쓴다. 이름
    짐작으로는 추려낼 수가 없기 때문이다 — 토스뱅크의 `계좌번호` 는 이름만 보면
    결제수단 같지만 버려야 하고, `거래 유형` 은 수입/지출이면서 결제수단이다.
    짝이 없으면 지금까지처럼 이름으로 짐작하므로, 적어 두지 않은 은행도 읽힌다.

    `info` 를 주면 `{"format": 양식 이름, "bank": 양식}` 을 담아 돌려준다.
    """
    best: tuple[int, dict[str, list[int]]] = (-1, {})
    best_score = 0
    used: bank_formats.BankFormat | None = None
    for i, row in enumerate(rows[:15]):
        labels = [bank_formats.normalize(c) for c in row]
        fmt = bank_formats.match(labels)
        if fmt is not None:
            found = fmt.columns_for(labels)
            score = 1000 + len(found)        # 적어 둔 양식은 언제나 짐작을 이긴다
        else:
            found = _guess_columns(row)
            score = len(found)
        has_money = {"amount", "out", "inc"} & set(found)
        if "date" in found and has_money and score > best_score:
            best, best_score, used = (i, found), score, fmt
    if info is not None:
        info["format"] = used.name if used is not None else ""
        info["bank"] = used
    return best


def _kind_from(text: str, category: str) -> str:
    """'구분' 칸의 말과 분류로 수입/지출을 가린다."""
    t = _clean(text).lower()
    if any(w in t for w in _INCOME_WORDS):
        return INCOME
    if any(w in t for w in _COST_WORDS):
        return COST
    if category in LEDGER_INCOME_CATEGORIES:
        return INCOME
    return COST                      # 모르겠으면 지출 (카드 내역이 대부분 그렇다)


def rows_from_table(rows: list[list[str]], default_year: int | None = None,
                    info: dict | None = None) -> tuple[list[dict], list[str]]:
    """머리글을 찾아 표를 내역으로. (내역, 건너뛴 까닭들)

    `info` 를 주면 어떤 은행 양식으로 읽었는지 담아 준다 (미리보기에 보여 준다).
    """
    info = {} if info is None else info
    head, cols = find_header(rows, info)
    if head < 0:
        return [], []
    fmt = info.get("bank")
    out: list[dict] = []
    problems: list[str] = []

    def cell(row: list[str], key: str) -> str:
        """그 자리로 보낸 칸들을 이어 붙인다 (대개 하나, 메모는 여럿일 수 있다)."""
        parts = [_clean(row[i]) for i in cols.get(key, ()) if 0 <= i < len(row)]
        return " · ".join(p for p in parts if p)

    for n, row in enumerate(rows[head + 1:], start=head + 2):
        if not any(c for c in row):
            continue
        d = parse_date_text(cell(row, "date"), default_year)
        if not d:
            # 날짜도 금액도 없으면 내역이 아니라 **맨 아래 붙는 안내·합계 줄**이다
            # (농협 파일은 '고객님이 요청하신 대로 위와 같이…' 로 끝난다). 이것을
            # 까닭으로 세면 멀쩡한 파일마다 '못 읽은 줄 1건' 이 떠서 사람을 놀래킨다.
            if any(cell(row, k) for k in ("amount", "out", "inc")):
                problems.append(tr("{n}번째 줄: 날짜를 못 읽었습니다 ('{text}')").format(
                    n=n, text=cell(row, 'date')[:20]))
            continue

        kind = ""
        amount = None
        out_v = parse_amount(cell(row, "out"))
        inc_v = parse_amount(cell(row, "inc"))
        if out_v or inc_v:                       # 입금/출금 칸이 따로 있는 파일
            if inc_v:
                amount, kind = abs(inc_v), INCOME
            else:
                amount, kind = abs(out_v), COST
        else:
            v = parse_amount(cell(row, "amount"))
            if v is not None:
                amount = abs(v)
                if v < 0:
                    kind = COST
        if not amount:
            problems.append(tr("{n}번째 줄: 금액을 못 읽었습니다 ('{text}')").format(
                n=n, text=cell(row, 'amount')[:20]))
            continue

        category = _clean(cell(row, "category"))
        if not kind:
            # '값' 표를 **가르기 전에** 쓴다. 아래 고리는 이미 cost/income 이 된
            # 값을 다시 바꾸므로, 거기서 하면 `"*"` 한 줄에 수입이 전부 지출이
            # 된다 (`수입지출` 자리를 쓰는 양식을 다음에 적을 때 걸린다).
            kind_text = cell(row, "kind")
            if fmt is not None:
                kind_text = fmt.translate("kind", kind_text)
            kind = _kind_from(kind_text, category)
        got = {
            "date": d,
            "amount": float(amount),
            "kind": kind,
            "name": _clean(cell(row, "name")),
            "category": category,
            "pay": pay_label(cell(row, "pay")),
            "note": _clean(cell(row, "note")),
        }
        if fmt is not None:              # '체크카드결제' → '카드' 처럼 말을 바꿔 적는다
            for place in fmt.values:
                if place == "kind":          # 위에서 이미 썼다 (지금은 cost/income 이다)
                    continue
                if place in got and isinstance(got[place], str):
                    got[place] = fmt.translate(place, got[place])
        out.append(got)
    return out, problems


# ───────────────────────── 머리글이 없는 글 (메모장)

def rows_from_lines(text: str, default_year: int | None = None) -> tuple[list[dict], list[str]]:
    """'11/13 점심 12,000 카드' 처럼 손으로 적어 둔 줄을 읽는다.

    줄마다 **날짜로 보이는 토막**과 **금액으로 보이는 토막**을 하나씩 찾고,
    남은 말을 내용으로 삼는다. 금액 앞에 - 가 붙어 있으면 지출, + 면 수입이다.
    """
    out: list[dict] = []
    problems: list[str] = []
    for n, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # 쉼표는 '12,000' 의 자릿점일 수 있으므로 숫자 사이의 것은 자르지 않는다
        parts = [p for p in re.split(r"(?<!\d),(?!\d)|\s+", line) if p]
        if len(parts) < 2:
            continue
        d = ""
        amount = None
        signed = None
        rest: list[str] = []
        for p in parts:
            if not d and _looks_like_date(p):
                d = parse_date_text(p, default_year)
                continue
            v = parse_amount(p) if amount is None else None
            if v is not None and abs(v) >= 1:
                amount, signed = abs(v), v
                continue
            rest.append(p)
        if not d or not amount:
            problems.append(tr("{n}번째 줄: 날짜나 금액을 못 찾았습니다 ('{text}')").format(
                n=n, text=line[:28]))
            continue
        kind = INCOME if (signed is not None and signed > 0 and "+" in line) else COST
        pay = ""
        for w in rest:                           # 아는 결제수단 이름이 섞여 있으면 결제수단으로
            if w in LEDGER_PAYS:
                pay = w
                break
        if pay:
            rest = [w for w in rest if w != pay]
        name = " ".join(w for w in rest if w not in ("원", "-", "+"))
        category = ""
        for w in rest:                           # 아는 분류 이름이 섞여 있으면 분류로 본다
            if w in LEDGER_CATEGORIES:
                category = w
                name = " ".join(x for x in rest if x != w)
                break
        if category in LEDGER_INCOME_CATEGORIES:
            kind = INCOME
        out.append({"date": d, "amount": float(amount), "kind": kind, "name": name.strip(),
                    "category": category, "pay": pay, "note": ""})
    return out, problems


# ───────────────────────── 한 번에

def _how_label(info: dict, how: str) -> str:
    """'토스뱅크 거래내역 양식으로 읽음 (엑셀)' — 어느 양식이 걸렸는지 보여 준다."""
    name = info.get("format") or ""
    head = tr("{format} 양식으로 읽음").format(format=name) if name else tr("머리글을 찾아 읽음")
    return f"{head} ({how})"


def parse_text(text: str, default_year: int | None = None) -> tuple[list[dict], list[str], str]:
    """붙여넣은 글 → (내역, 까닭들, 어떻게 읽었는지)"""
    rows, how = _rows_from_csv(text.encode("utf-8"))
    info: dict = {}
    got, problems = rows_from_table(rows, default_year, info)
    if got:
        return got, problems, _how_label(info, how)
    got, problems = rows_from_lines(text, default_year)
    return got, problems, tr("줄마다 날짜와 금액을 찾아 읽음")


def parse_file(path: str | Path, default_year: int | None = None,
               password: str = "") -> tuple[list[dict], list[str], str]:
    """파일 → (내역, 까닭들, 어떻게 읽었는지). 읽을 수 없으면 예외를 낸다.

    password 는 암호가 걸린 엑셀일 때만 쓰인다 (평범한 파일에서는 무시된다).
    """
    p = Path(path)
    rows, how = read_table(p, password)
    info: dict = {}
    got, problems = rows_from_table(rows, default_year, info)
    if got:
        return got, problems, _how_label(info, how)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        return [], problems, f"{how} — " + tr("날짜·금액 머리글을 찾지 못했습니다")
    text, _enc = _decode(p.read_bytes())
    got, problems = rows_from_lines(text, default_year)
    return got, problems, tr("줄마다 날짜와 금액을 찾아 읽음")
