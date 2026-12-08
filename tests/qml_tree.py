# -*- coding: utf-8 -*-
"""델리게이트를 찾는 길 — `findChild()` 로는 안 잡힌다.

`Repeater` 와 `ListView` 가 만든 것은 **QObject 트리에 안 달린다.** 델리게이트는
`setParentItem()` 으로 *보이는* 트리에만 붙으므로, 창에서 `findChild()`·
`findChildren()` 을 해도 항목 줄(`itemRow`)도, 탭 옆의 ⧉(`popIcon_*`)도,
사이드바의 ⧉(`navPopIcon_*`)도 하나도 걸리지 않는다. 창 밑에 4천 개가 넘는
자식이 잡히는데 그중 델리게이트는 0 개다 — 그래서 '없는 것' 처럼 보였다.

여기서는 `childItems()` 로 보이는 트리를 걷는다. 숨어 있어도(`visible: false`)
만들어져 있으면 걸린다.

**다만 걸린 것이 다 지금 쓰이는 것은 아니다.** `ListView` 는 화면에서 밀려난
델리게이트를 지우지 않고 재활용으로 들고 있다 — 보이는 트리에 그대로 달려
있는데 **기하는 옛날에 멈춰 있다.** 목록을 90px 로 좁혀도 547px 라고 적혀
있는 줄이 남아 있고, 하나만 집으면 그 묵은 숫자를 읽는다. 폭·위치를 볼
것이면 **지금 담고 있는 것의 크기와 견주어** 걸러라
(`tests/test_qml_messages.py` 의 `a_row()` 가 그렇게 한다).
"""
from __future__ import annotations


def _roots(obj):
    """창을 주면 그 안쪽(contentItem)부터, 아이템을 주면 그것부터 걷는다."""
    get = getattr(obj, "contentItem", None)
    if callable(get):
        inner = get()
        if inner is not None:
            return [inner]
    return [obj]


def visual_tree(root) -> list:
    """root 아래 보이는 트리의 아이템 전부 (root 자신은 넣지 않는다)."""
    out: list = []
    stack = []
    for r in _roots(root):
        stack.extend(r.childItems())
    while stack:
        it = stack.pop()
        out.append(it)
        stack.extend(it.childItems())
    return out


def find_item(root, name: str):
    """objectName 으로 하나. 없으면 None (findChild 와 같은 약속)."""
    for it in visual_tree(root):
        if it.objectName() == name:
            return it
    return None


def find_items(root, name: str) -> list:
    return [it for it in visual_tree(root) if it.objectName() == name]
