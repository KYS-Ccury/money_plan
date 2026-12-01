"""은행·카드사 파일의 '칸 지도' 를 JSON 으로 읽는다 (코드 말고 데이터).

왜 데이터인가. 머리글 이름으로 짐작하는 것만으로는 **추려낼 수가 없다**.
토스뱅크 파일의 `계좌번호` 는 이름만 보면 결제수단 같지만 사실은 상대 계좌라
버려야 하고, `거래 유형`(체크카드결제·간편결제·지로출금)은 수입/지출을 가리는
데도 쓰이고 결제수단이기도 하다. 은행마다 이런 버릇이 달라서, 은행 수만큼
파이썬을 고치는 대신 `bank_formats.json` 에 한 칸씩 적어 둔다.

**짝이 없으면 아무 일도 하지 않는다.** 그때는 `import_ledger` 가 지금까지처럼
머리글 이름으로 짐작한다. 그래서 여기에 없는 은행도 읽히고, 이 파일은 '읽기
위한 것' 이 아니라 '더 잘 읽기 위한 것' 이다.

Qt 를 모르는 순수 파이썬이다.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

# JSON 에 적는 자리 이름 → 안에서 쓰는 이름
FIELDS: dict[str, str] = {
    "날짜": "date",
    "내용": "name",
    "금액": "amount",
    "출금": "out",
    "입금": "inc",
    "수입지출": "kind",
    "분류": "category",
    "결제수단": "pay",
    "메모": "note",
}
# 영어로 적어도 받아 준다
FIELDS.update({v: v for v in list(FIELDS.values())})

HERE = Path(__file__).resolve().parent
SHIPPED = HERE / "bank_formats.json"
#: 시험하거나 내 양식을 따로 둘 때 (`CAPITAL_BANK_FORMATS=...`). 여기 것이 먼저다.
ENV_VAR = "CAPITAL_BANK_FORMATS"


def normalize(label: object) -> str:
    """'거래 일시' 와 '거래일시' 와 'Date ' 를 같은 것으로 본다."""
    return re.sub(r"[\s_]", "", str(label or "")).lower()


@dataclass
class BankFormat:
    """한 은행(또는 한 가지 내려받기 양식)의 칸 지도."""

    name: str
    required: list[str] = field(default_factory=list)      # 정규화된 머리글 이름
    columns: dict[str, list[str]] = field(default_factory=dict)  # 머리글 → 자리들
    values: dict[str, dict[str, str]] = field(default_factory=dict)  # 자리 → 값 바꾸기

    def fits(self, labels: list[str]) -> bool:
        """이 줄이 이 양식의 머리글인가 (필요한 이름이 **전부** 있어야 한다)."""
        if not self.required:
            return False
        have = set(labels)
        return all(r in have for r in self.required)

    def columns_for(self, labels: list[str]) -> dict[str, list[int]]:
        """{자리: [열 번호들]}. 빈 자리로 보낸 칸은 아예 안 담는다 (= 버린다)."""
        found: dict[str, list[int]] = {}
        for col, label in enumerate(labels):
            for place in self.columns.get(label, ()):
                found.setdefault(place, []).append(col)
        return found

    def translate(self, place: str, value: str) -> str:
        """'체크카드결제' → '카드'. 표가 없으면 그대로 돌려준다.

        찾는 차례: 그대로 있는 이름 → 공백·대소문자만 다른 이름 → `~말` (그 말이
        **들어 있으면**, 적은 차례대로) → `*` (그 밖의 모든 말).

        `~` 가 있어야 하는 까닭: 은행이 쓰는 말은 끝이 없다. 농협만 해도
        `NH체크`·`체크카드`·`카드결제` 가 다 카드다. 하나하나 적는 대신
        `"~체크": "카드"` 한 줄로 덮는다. 빈 칸은 `*` 가 있어도 빈 칸으로 둔다
        (안 적힌 것을 지어내지 않는다).
        """
        table = self.values.get(place)
        if not table:
            return value
        v = (value or "").strip()
        if not v:
            return ""
        if v in table:
            return table[v]
        key = normalize(v)
        for k, out in table.items():
            if not k.startswith("~") and k != "*" and normalize(k) == key:
                return out
        for k, out in table.items():
            if k.startswith("~") and normalize(k[1:]) and normalize(k[1:]) in key:
                return out
        return table.get("*", v)


def _one(raw: dict) -> BankFormat | None:
    name = str(raw.get("이름") or raw.get("name") or "").strip()
    cols_raw = raw.get("칸") or raw.get("columns") or {}
    if not name or not isinstance(cols_raw, dict):
        return None

    columns: dict[str, list[str]] = {}
    for label, places in cols_raw.items():
        if isinstance(places, str):
            places = [places]
        keep = [FIELDS[p] for p in places if p in FIELDS]   # ""(버림)·오타는 떨어진다
        if keep:
            columns[normalize(label)] = keep

    values: dict[str, dict[str, str]] = {}
    for place, table in (raw.get("값") or raw.get("values") or {}).items():
        if place in FIELDS and isinstance(table, dict):
            values[FIELDS[place]] = {str(k): str(v) for k, v in table.items()}

    required = [normalize(r) for r in (raw.get("머리글") or raw.get("match") or [])]
    if not required:                      # 안 적었으면 지도에 적힌 이름을 다 요구한다
        required = sorted(columns)
    return BankFormat(name=name, required=required, columns=columns, values=values)


def _read(path: Path) -> list[BankFormat]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []                          # 양식 파일이 깨졌다고 가져오기까지 막지는 않는다
    out = []
    for raw in (data.get("형식") or data.get("formats") or []):
        if isinstance(raw, dict):
            fmt = _one(raw)
            if fmt is not None:
                out.append(fmt)
    return out


_cache: tuple[tuple, list[BankFormat]] | None = None


def _stamp() -> tuple:
    """파일이 바뀌었는지 보는 표 (경로·크기·고친 때)."""
    out = []
    for p in _paths():
        try:
            st = p.stat()
            out.append((str(p), st.st_size, st.st_mtime))
        except OSError:
            out.append((str(p), -1, -1.0))
    return tuple(out)


def _paths() -> list[Path]:
    paths = []
    extra = os.environ.get(ENV_VAR, "").strip()
    if extra:
        paths.append(Path(extra))
    paths.append(SHIPPED)
    return paths


def formats() -> list[BankFormat]:
    """쓸 수 있는 양식들 (`CAPITAL_BANK_FORMATS` 것이 먼저)."""
    global _cache
    stamp = _stamp()
    if _cache is None or _cache[0] != stamp:
        out: list[BankFormat] = []
        for p in _paths():
            out.extend(_read(p))
        _cache = (stamp, out)
    return _cache[1]


def match(labels: list[str]) -> BankFormat | None:
    """이 머리글 줄에 맞는 양식 (없으면 None). 아는 이름이 많은 쪽이 이긴다."""
    best: BankFormat | None = None
    best_n = 0
    for fmt in formats():
        if fmt.fits(labels) and len(fmt.required) > best_n:
            best, best_n = fmt, len(fmt.required)
    return best
