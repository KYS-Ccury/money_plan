"""가져오기: 은행·카드사 파일과 메모장 글을 제대로 읽는지.

파일 모양은 제각각이라 '이런 모양도 들어온다' 를 여기에 모아 둔다.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from capital_calc.import_ledger import (NeedsPassword, parse_amount,  # noqa: E402
                                        parse_date_text, parse_file, parse_text)
from capital_calc.import_ledger import file_kind  # noqa: E402
from capital_calc.ledger import COST, INCOME  # noqa: E402

BANK = """거래내역조회
계좌번호,123-456-789
조회기간,2026-11-01 ~ 2026-11-30

거래일시,적요,출금액,입금액,거래후잔액,메모
2026-11-02 12:30:00,스타벅스,"5,600",,"1,234,000",
2026-11-05,월세이체,"600,000",,"634,000",11월분
2026-11-25,급여,,"2,000,000","2,634,000",
"""

CARD = """이용일,가맹점명,이용금액,분류,결제수단
2026.11.03,GS25,3200,식비,신한카드
2026.11.04,지하철,1450,교통,신한카드
"""

MEMO = """11/13 점심 12,000 카드
11/14 커피 4500
2026-11-15 월급 +2000000
망가진 줄
"""


def test_parse_amount_handles_the_usual_decorations():
    assert parse_amount("1,234") == 1234
    assert parse_amount("₩1,234원") == 1234
    assert parse_amount("-1,234") == -1234
    assert parse_amount("(1,234)") == -1234          # 괄호는 음수 (은행 양식)
    assert parse_amount("1 234") == 1234
    assert parse_amount("") is None
    assert parse_amount("스타벅스") is None
    assert parse_amount("2026-11-02") is None        # 날짜를 금액으로 읽지 않는다


def test_parse_date_handles_the_usual_shapes():
    assert parse_date_text("2026-11-02") == "2026-11-02"
    assert parse_date_text("2026.11.02") == "2026-11-02"
    assert parse_date_text("2026/11/02") == "2026-11-02"
    assert parse_date_text("20261102") == "2026-11-02"
    assert parse_date_text("2026-11-02 12:30:00") == "2026-11-02"
    assert parse_date_text("2026년 11월 2일") == "2026-11-02"
    assert parse_date_text("11/02", default_year=2026) == "2026-11-02"
    assert parse_date_text("스타벅스") == ""


def test_bank_csv_with_title_rows_and_two_money_columns(tmp_path):
    p = tmp_path / "bank.csv"
    p.write_bytes(BANK.encode("cp949"))              # 은행 파일은 cp949 가 많다
    rows, problems, how = parse_file(p)

    assert problems == []
    assert "cp949" in how
    assert [(r["date"], r["amount"], r["kind"], r["name"]) for r in rows] == [
        ("2026-11-02", 5600, "cost", "스타벅스"),
        ("2026-11-05", 600000, "cost", "월세이체"),
        ("2026-11-25", 2000000, "income", "급여"),   # 입금 칸에 있으면 수입
    ]
    assert rows[1]["note"] == "11월분"


def test_card_csv_keeps_category_and_pay(tmp_path):
    p = tmp_path / "card.csv"
    p.write_text(CARD, encoding="utf-8")
    rows, problems, _how = parse_file(p)

    assert problems == []
    assert [(r["date"], r["category"], r["pay"], r["name"]) for r in rows] == [
        ("2026-11-03", "식비", "신한카드", "GS25"),
        ("2026-11-04", "교통", "신한카드", "지하철"),
    ]
    assert all(r["kind"] == "cost" for r in rows)


def test_memo_lines_without_any_header(tmp_path):
    p = tmp_path / "memo.txt"
    p.write_text(MEMO, encoding="utf-8")
    rows, problems, how = parse_file(p, default_year=2026)

    assert "줄마다" in how
    assert [(r["date"], r["amount"], r["kind"], r["name"], r["pay"]) for r in rows] == [
        ("2026-11-13", 12000, "cost", "점심", "카드"),   # 12,000 의 쉼표를 자르지 않는다
        ("2026-11-14", 4500, "cost", "커피", ""),
        ("2026-11-15", 2000000, "income", "월급", ""),   # + 가 붙으면 수입
    ]
    assert len(problems) == 1 and "4번째 줄" in problems[0]


def test_excel_is_read_the_same_way(tmp_path):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["날짜", "내용", "금액", "분류"])
    ws.append(["2026-11-03", "점심", 12000, "식비"])
    ws.append(["2026-11-04", "버스", 1450, "교통"])
    p = tmp_path / "a.xlsx"
    wb.save(p)

    rows, problems, how = parse_file(p)
    assert problems == [] and "엑셀" in how
    assert [(r["date"], r["amount"], r["category"]) for r in rows] == [
        ("2026-11-03", 12000, "식비"), ("2026-11-04", 1450, "교통")]


def test_excel_dates_come_as_real_dates(tmp_path):
    from datetime import datetime

    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["거래일", "적요", "금액"])
    ws.append([datetime(2026, 11, 3, 9, 30), "점심", 12000])
    p = tmp_path / "b.xlsx"
    wb.save(p)

    rows, _p, _h = parse_file(p)
    assert rows[0]["date"] == "2026-11-03"           # 엑셀 날짜 칸도 읽는다


def test_pasted_text_takes_either_shape():
    rows, problems, how = parse_text("날짜,내용,금액\n2026-11-03,점심,12000")
    assert "머리글" in how and rows[0]["amount"] == 12000 and problems == []

    rows, _p, how = parse_text("11/13 점심 12000", default_year=2026)
    assert "줄마다" in how and rows[0]["date"] == "2026-11-13"


# 토스뱅크가 내려주는 그대로의 모양 (위에 제목 줄이 몇 줄 붙어 있다)
TOSS = ("토스뱅크 거래내역,,,,,,,\n"
        "성명,홍길동,,,,,,\n"
        "계좌번호,****-****-8020,,,,,,\n"
        "조회기간,2026.11.01 - 2026.12.01,,,,,,\n"
        ",,,,,,,\n"
        "거래 일시,적요,거래 유형,거래 기관,계좌번호,거래 금액,거래 후 잔액,메모\n"
        "2026-12-01 02:31:51,통장 이자,이자입금,,,8,12989,\n"
        "2026-11-30 08:47:51,문지현,출금,NH농협지역조합,3520258704913,-250000,12981,\n"
        "2026-11-30 08:46:54,월세 및 공과금,입금,토스뱅크,,250000,262981,\n"
        "2026-11-29 21:51:04,대창석유 운암주유소,체크카드결제,,,-40000,12981,\n")


def test_the_toss_format_is_read_by_its_own_map():
    """`bank_formats.json` 의 지도대로 읽는다 (이름 짐작이 아니라).

    - `계좌번호` 는 **버린다** (결제수단이 번호가 되면 안 된다)
    - `거래 유형` 은 수입/지출이면서 결제수단이다 ('체크카드결제' → '카드')
    - `거래 기관` 은 메모로 남는다
    - `거래 후 잔액` 은 금액으로 끌려오면 안 된다
    """
    rows, _problems, how = parse_text(TOSS)
    assert "토스뱅크" in how, how
    assert len(rows) == 4
    by_name = {r["name"]: r for r in rows}

    assert all(not r["pay"].replace("-", "").isdigit() for r in rows)
    assert by_name["대창석유 운암주유소"]["pay"] == "카드"
    assert by_name["대창석유 운암주유소"]["kind"] == COST
    assert by_name["대창석유 운암주유소"]["amount"] == 40000

    assert by_name["월세 및 공과금"]["kind"] == INCOME
    assert by_name["월세 및 공과금"]["amount"] == 250000
    assert by_name["월세 및 공과금"]["pay"] == "계좌이체"      # 표에 없는 말은 '*' 로

    assert by_name["문지현"]["note"] == "NH농협지역조합"
    assert by_name["통장 이자"]["date"] == "2026-12-01"


# 농협이 내려주는 모양: 왼쪽에 빈 칸이 하나 있고, 위에 안내가 몇 줄,
# 맨 아래에는 날짜도 금액도 없는 안내 문장이 붙는다.
NH = (",입출금거래내역,,,,,,,\n"
      ",계좌번호,,###-####,,예금종류,,저축예금\n"
      ",(단위: 원),,,,,,,\n"
      ",순번,거래일시,출금금액,입금금액,거래후잔액,거래내용,거래기록사항,거래점,거래메모\n"
      ",1,2026/11/21  09:18:46,,20,123456,IC캐쉬백,캐시백입금,농협 123456,\n"
      ",2,2026/11/21  09:18:46,4000,,123456,현금IC구매,아성다이소,농협 123456,\n"
      ",3,2026/11/18  11:36:44,9000,,123456,실시간이체,쿠팡,농협 123456,장보기\n"
      ",4,2026/11/05  10:52:44,7000,,123456,NH체크,쿠팡(쿠페이),농협 123456,\n"
      ",고객님이 요청하신 대로 위와 같이 처리하였습니다,,,,,,,\n")


# 신한은 세미콜론으로 나뉜 .txt 와 .xls 를 같은 머리글로 준다.
SHINHAN = ("거래일자;거래시간;적요;출금(원);입금(원);내용;잔액(원);거래점\n"
           "2026-11-30;18:07:01;카드결제;8,000;;한국도로공사;22,469;원신한\n"
           "2026-11-23;07:02:58;통신;27,700;;SKT;67,269;수완\n"
           "2026-11-20;19:33:32;오픈뱅킹 이체;2,300,000;;토뱅 홍길동;94,969;자금부\n"
           "2026-11-20;11:02:23;인터넷뱅킹;;2,386,558;급여;2,394,969;(기업)\n")


def test_the_shinhan_format_puts_the_shop_in_the_name():
    """신한도 농협처럼 칸이 뒤집혀 있다 — '적요' 가 수단, 상호는 '내용'.

    그냥 두면 '적요' 가 먼저 걸려서 가계부가 '카드결제' 로만 채워진다.
    """
    rows, problems, how = parse_text(SHINHAN)
    assert "신한" in how, how
    assert len(rows) == 4 and problems == []

    by_name = {r["name"]: r for r in rows}
    도로공사 = by_name["한국도로공사"]
    assert 도로공사["pay"] == "카드" and 도로공사["kind"] == COST
    assert 도로공사["amount"] == 8000              # 잔액(22,469)이 아니라

    assert by_name["SKT"]["pay"] == "자동이체"      # '통신' 은 자동이체로
    assert by_name["SKT"]["category"] == "통신"     # 분류까지 함께 짚는다
    assert by_name["토뱅 홍길동"]["pay"] == "계좌이체"   # '~이체'
    assert by_name["급여"]["kind"] == INCOME
    assert by_name["급여"]["pay"] == "계좌이체"          # '인터넷뱅킹' → '~뱅킹'
    assert by_name["한국도로공사"]["category"] == ""     # 모르는 말은 비워 둔다


def test_a_zero_in_the_other_money_column_does_not_flip_the_sign():
    """신한 **엑셀판**은 빈 칸 대신 `0` 을 넣는다 (.txt 는 비워 둔다).

    `0` 을 '입금이 있다' 로 보면 지출이 수입으로 뒤집힌다.
    """
    zeros = ("거래일자;거래시간;적요;출금(원);입금(원);내용;잔액(원);거래점\n"
             "2026-11-30;18:07:01;카드결제;8000;0;한국도로공사;22469;원신한\n"
             "2026-11-20;11:02:23;인터넷뱅킹;0;2386558;급여;2394969;(기업)\n")
    rows, _p, _how = parse_text(zeros)
    by_name = {r["name"]: r for r in rows}
    assert by_name["한국도로공사"]["kind"] == COST
    assert by_name["한국도로공사"]["amount"] == 8000
    assert by_name["급여"]["kind"] == INCOME
    assert by_name["급여"]["amount"] == 2386558


def test_the_nh_format_puts_the_shop_in_the_name():
    """농협은 '거래내용' 이 수단이고 상호는 '거래기록사항' 에 있다.

    그대로 두면 가계부에 '현금IC구매' 만 쌓이고 어디서 썼는지가 사라진다.
    """
    rows, problems, how = parse_text(NH)
    assert "농협" in how, how
    assert len(rows) == 4
    assert problems == []                      # 맨 아래 안내 문장을 까닭으로 세지 않는다

    by_name = {r["name"]: r for r in rows}
    assert by_name["아성다이소"]["pay"] == "카드"
    assert by_name["아성다이소"]["kind"] == COST
    assert by_name["아성다이소"]["amount"] == 4000      # 거래후잔액(123456)이 아니라
    assert by_name["쿠팡(쿠페이)"]["pay"] == "카드"      # 'NH체크' → '~체크' 로 걸린다
    assert by_name["쿠팡"]["pay"] == "계좌이체"          # 적어 두지 않은 말은 '*' 로
    assert by_name["쿠팡"]["note"] == "장보기"
    assert by_name["캐시백입금"]["kind"] == INCOME


def test_a_bank_we_never_wrote_down_is_still_read():
    """양식 파일에 없는 은행도 머리글 이름으로 읽힌다 (떨어지는 길)."""
    rows, _p, how = parse_text("날짜,적요,출금액,입금액\n"
                               "2026-11-02,월세,600000,\n")
    assert "양식으로 읽음" not in how
    assert rows[0]["name"] == "월세" and rows[0]["amount"] == 600000


def test_account_numbers_do_not_become_a_payment_method():
    """은행 파일의 '계좌번호' 칸이 결제수단으로 들어오면 안 된다.

    들어오면 결제수단 고르는 칸이 번호 목록이 된다 (토스뱅크 내역이 그랬다).
    """
    rows, _p, _how = parse_text("날짜,내용,출금액,출금계좌번호\n"
                                "2026-11-02,월세,600000,1110-1048-482\n")
    assert rows[0]["pay"] == ""


def test_a_named_payment_account_is_kept():
    """글자가 섞인 값은 쓸모가 있으니 그대로 둔다."""
    rows, _p, _how = parse_text("날짜,내용,출금액,결제계좌\n"
                                "2026-11-02,월세,600000,신한은행\n")
    assert rows[0]["pay"] == "신한은행"


# 은행이 '.xls' 라고 주는 것은 진짜 옛 엑셀이 아닌 일이 많다 (신한은행처럼
# .xls 밖에 안 주는 곳이 있어서, 속을 보고 가려야 한다).

HTML_XLS = """<html><head><meta charset="euc-kr"></head><body>
<table>
<tr><td colspan="4">거래내역조회</td></tr>
<tr><th>거래일자</th><th>적요</th><th>출금</th><th>입금</th></tr>
<tr><td>2026-11-02</td><td>월세</td><td>600,000</td><td></td></tr>
<tr><td>2026-11-03</td><td>급여</td><td></td><td>2,000,000</td></tr>
</table></body></html>"""

XML_XLS = """<?xml version="1.0"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"
          xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
<Worksheet ss:Name="거래내역"><Table>
<Row><Cell><Data ss:Type="String">거래일자</Data></Cell>
     <Cell><Data ss:Type="String">적요</Data></Cell>
     <Cell><Data ss:Type="String">출금</Data></Cell>
     <Cell><Data ss:Type="String">입금</Data></Cell></Row>
<Row><Cell><Data ss:Type="String">2026-11-02</Data></Cell>
     <Cell><Data ss:Type="String">월세</Data></Cell>
     <Cell><Data ss:Type="Number">600000</Data></Cell></Row>
<Row><Cell><Data ss:Type="String">2026-11-03</Data></Cell>
     <Cell><Data ss:Type="String">급여</Data></Cell>
     <Cell ss:Index="4"><Data ss:Type="Number">2000000</Data></Cell></Row>
</Table></Worksheet></Workbook>"""


def test_an_html_table_named_xls_is_read(tmp_path):
    """이름만 .xls 인 HTML 표 (한국 은행에 아주 흔하다).

    `colspan` 이 있는 제목 줄도 칸이 밀리지 않아야 머리글과 값이 맞는다.
    """
    f = tmp_path / "거래내역.xls"
    f.write_bytes(HTML_XLS.encode("cp949"))
    assert file_kind(f) == "html"

    rows, problems, how = parse_file(f)
    assert "웹 표" in how, how
    assert problems == []
    by_name = {r["name"]: r for r in rows}
    assert by_name["월세"]["kind"] == COST and by_name["월세"]["amount"] == 600000
    assert by_name["급여"]["kind"] == INCOME and by_name["급여"]["amount"] == 2000000


def test_a_2003_xml_workbook_named_xls_is_read(tmp_path):
    """엑셀 2003 XML. 빈 칸은 아예 안 적혀 있어서 ss:Index 로 메워야 한다."""
    f = tmp_path / "거래내역.xls"
    f.write_text(XML_XLS, encoding="utf-8")
    assert file_kind(f) == "xml"

    rows, _problems, how = parse_file(f)
    assert "2003" in how, how
    by_name = {r["name"]: r for r in rows}
    assert by_name["월세"]["kind"] == COST and by_name["월세"]["amount"] == 600000
    assert by_name["급여"]["kind"] == INCOME and by_name["급여"]["amount"] == 2000000


def test_a_csv_named_xls_is_still_read(tmp_path):
    """속이 그냥 글이면 글로 읽는다 (확장자를 믿지 않는다)."""
    f = tmp_path / "거래내역.xls"
    f.write_text("날짜,내용,출금액\n2026-11-02,월세,600000\n", encoding="utf-8")
    assert file_kind(f) == "text"
    rows, _p, _how = parse_file(f)
    assert rows[0]["amount"] == 600000


def test_encrypted_excel_says_why(tmp_path):
    """암호 걸린 엑셀은 **비밀번호 때문이라고** 말해야 한다.

    전에는 openpyxl 의 `File is not a zip file` 이 그대로 떠서, 사람이 보기에는
    파일이 깨진 것인지 암호가 걸린 것인지 알 수 없었다. 암호 파일은 zip 이 아니라
    OLE 통이라 첫 여덟 글자로 가려낼 수 있다.

    `NeedsPassword` 는 **따로 세운 예외**다 — 화면이 이걸 보고 비밀번호 칸을
    띄우므로, 그냥 ValueError 로 뭉개면 칸이 안 선다.
    """
    ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

    enc = tmp_path / "거래내역.xlsx"
    enc.write_bytes(ole + b"\x00" * 64 + "EncryptedPackage".encode("utf-16-le") + b"\x00" * 64)
    with pytest.raises(NeedsPassword, match="암호가 걸린"):
        parse_file(enc)
    assert issubclass(NeedsPassword, ValueError)      # 옛 호출자(except ValueError)도 그대로

    # 옛 .xls 도 같은 통이지만 비밀번호 이야기를 하면 안 된다
    old = tmp_path / "거래내역2.xlsx"
    old.write_bytes(ole + b"\x00" * 64 + "Workbook".encode("utf-16-le") + b"\x00" * 64)
    with pytest.raises(ValueError, match="옛 엑셀"):
        parse_file(old)


def test_html_table_without_closing_tags(tmp_path):
    """`</td>`·`</tr>` 를 빼먹은 표도 읽어야 한다.

    생략은 HTML 4 에서 **합법**이고 은행이 '.xls' 라고 주는 파일이 흔히 그렇게
    생겼다. 전에는 칸을 닫는 태그에서만 담아서 한 줄도 안 읽혔다 — 표가 눈에
    보이는 파일인데도 '날짜·금액 머리글을 찾지 못했습니다' 로 끝났다.
    """
    from capital_calc.import_ledger import _rows_from_html

    html = ("<table>"
            "<tr><th>거래일자<th>적요<th>출금<th>입금"
            "<tr><td>2026-11-02<td>월세<td>600,000<td>"
            "<tr><td>2026-11-25<td>급여<td><td>2,400,000"
            "</table>")
    assert _rows_from_html(html) == [
        ["거래일자", "적요", "출금", "입금"],
        ["2026-11-02", "월세", "600,000", ""],
        ["2026-11-25", "급여", "", "2,400,000"],
    ]

    p = tmp_path / "거래내역.xls"            # 이름은 .xls 지만 속은 HTML
    p.write_text("<html><body>" + html + "</body></html>", encoding="utf-8")
    rows, _problems, how = parse_file(p)
    assert [r["amount"] for r in rows] == [600_000, 2_400_000]
    assert [r["kind"] for r in rows] == ["cost", "income"]
    assert "HTML" in how or "웹 표" in how


def test_html_picks_the_table_the_transactions_are_in(tmp_path):
    """표가 여럿이면 **거래가 적힌 표**를 쓴다 — 가장 넓은 쪽이다.

    전에는 페이지의 모든 표를 한 목록에 이어 붙여서, 위에 붙은 조회조건·요약
    표가 길면 진짜 머리글이 `find_header` 가 보는 앞 15줄 밖으로 밀려났다.
    그러면 한 줄도 안 읽히는데 '못 읽은 줄' 도 0건이라 까닭조차 안 나왔다.

    줄 수로 고르면 안 된다 — 아래 조회조건 표가 **스무 줄**이고 거래 표는 세
    줄이다. 그래서 칸이 많은(넓은) 쪽을 고른다.
    """
    from capital_calc.import_ledger import _rows_from_html

    head = "".join(f"<tr><td>조회조건{i}<td>값{i}</tr>" for i in range(20))
    html = (f"<html><table>{head}</table>"
            "<table>"
            "<tr><th>거래일시<th>적요<th>출금액<th>입금액</tr>"
            "<tr><td>2026-11-02<td>월세<td>600,000<td></tr>"
            "<tr><td>2026-11-25<td>급여<td><td>2,400,000</tr>"
            "</table></html>")
    assert _rows_from_html(html)[0] == ["거래일시", "적요", "출금액", "입금액"]

    p = tmp_path / "거래내역.xls"
    p.write_text(html, encoding="utf-8")
    rows, _problems, _how = parse_file(p)
    assert len(rows) == 2 and rows[0]["name"] == "월세"


def test_a_value_table_can_decide_income_or_cost(tmp_path, monkeypatch):
    """'값' 표는 수입/지출을 **가르기 전에** 쓰여야 한다.

    전에는 가른 **뒤에** 적용해서, `수입지출` 자리에 값 표를 둔 양식은 아무
    효과가 없었고 `"*"` 한 줄이 이미 정해진 cost/income 을 덮어썼다.
    """
    fmt = tmp_path / "formats.json"
    fmt.write_text("""{"formats": [{
        "이름": "값 표 시험",
        "필수": ["거래일시", "적요"],
        "칸": {"거래일시": "날짜", "적요": "내용", "금액": "금액", "입출": "수입지출"},
        "값": {"수입지출": {"들어옴": "수입", "*": "지출"}}
    }]}""", encoding="utf-8")
    monkeypatch.setenv("CAPITAL_BANK_FORMATS", str(fmt))

    rows, _problems, how = parse_text(
        "거래일시,적요,금액,입출\n"
        "2026-11-02,월세,600000,나감\n"
        "2026-11-25,급여,2400000,들어옴\n")
    assert "값 표 시험" in how
    assert [r["kind"] for r in rows] == ["cost", "income"]


def test_plan_import_looks_inside_not_at_the_name(tmp_path):
    """계획 가져오기도 **속을 보고** 가른다 (가계부 쪽은 이미 그랬다).

    이름만 `.xlsx` 인 HTML 표를 엑셀로 열려고 해서 openpyxl 의
    'File is not a zip file' 이 그대로 사람에게 떴다.
    """
    from capital_calc.import_plan import parse_file as parse_plan_file

    p = tmp_path / "항목.xlsx"               # 이름만 엑셀, 속은 HTML
    p.write_text("<html><table>"
                 "<tr><th>이름<th>분류<th>금액"
                 "<tr><td>현금<td>현금<td>2,000,000"
                 "</table></html>", encoding="utf-8")
    rows, _problems, how = parse_plan_file(p)
    assert len(rows) == 1 and rows[0]["amount"] == 2_000_000
    assert "머리글" in how


def test_excel_with_a_broken_dimension_is_still_read(tmp_path):
    """엑셀이 **아닌** 프로그램이 만든 파일은 적어 둔 범위가 거짓일 수 있다.

    openpyxl 의 `read_only` 모드는 시트의 `<dimension>` 을 믿고 거기까지만
    훑는다. 그 칸이 비었거나 'A1' 로만 적혀 있으면 줄이 멀쩡히 있는데도 0~1줄로
    읽혀 '머리글을 찾지 못했습니다' 가 뜬다 — 토스뱅크 거래내역이 그랬다.
    """
    import re
    import zipfile

    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "거래내역"
    ws.append(["거래 일시", "적요", "출금액", "입금액"])
    ws.append(["2026-11-02", "월세", 600000, None])
    ws.append(["2026-11-25", "급여", None, 2400000])
    good = tmp_path / "good.xlsx"
    wb.save(good)

    # 같은 파일의 dimension 만 'A1' 로 망가뜨린 사본
    bad = tmp_path / "bad.xlsx"
    zin = zipfile.ZipFile(good)
    with zipfile.ZipFile(bad, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            data = zin.read(it.filename)
            if it.filename.startswith("xl/worksheets/sheet"):
                data = re.sub(rb'<dimension ref="[^"]*"/>', b'<dimension ref="A1"/>', data)
            zout.writestr(it, data)
    zin.close()

    rows, _problems, how = parse_file(bad)
    assert [r["amount"] for r in rows] == [600_000, 2_400_000]
    assert [r["kind"] for r in rows] == ["cost", "income"]
    assert "머리글" in how

    # 멀쩡한 파일도 똑같이 읽힌다 (고치면서 다른 길을 망가뜨리지 않았는지)
    same, _p, _h = parse_file(good)
    assert [r["amount"] for r in same] == [600_000, 2_400_000]


def test_password_is_ignored_for_plain_files(tmp_path):
    """암호가 안 걸린 파일에 비밀번호를 줘도 그냥 읽힌다 (칸을 비워 둘 필요 없음)."""
    from openpyxl import Workbook

    wb = Workbook()
    wb.active.append(["날짜", "내용", "금액"])
    wb.active.append(["2026-11-03", "점심", 12000])
    p = tmp_path / "a.xlsx"
    wb.save(p)

    rows, _problems, how = parse_file(p, password="아무거나")
    assert rows[0]["amount"] == 12000 and "머리글" in how

    csv = tmp_path / "a.csv"
    csv.write_text("날짜,내용,금액\n2026-11-04,버스,1450\n", encoding="utf-8")
    rows, _problems, _how = parse_file(csv, password="아무거나")
    assert rows[0]["amount"] == 1450


def test_nothing_readable_is_not_a_crash(tmp_path):
    p = tmp_path / "junk.txt"
    p.write_text("이건 그냥 글입니다\n아무 숫자도 없어요\n", encoding="utf-8")
    rows, problems, _how = parse_file(p)
    assert rows == []
    assert len(problems) == 2                        # 왜 못 읽었는지는 줄마다 알려 준다
