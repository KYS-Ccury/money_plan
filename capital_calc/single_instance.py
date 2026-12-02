"""앱이 두 번 뜨지 않게 막는다 (그리고 이미 떠 있는 창을 앞으로 올린다).

왜 막는가. 이 앱은 한 파일(`capital_data.json`)을 들고 자동 저장까지 한다.
창이 둘이면 **나중에 저장한 쪽이 먼저 쪽의 일을 통째로 덮는다** — 한쪽에서
가계부 99건을 넣고 저장했는데 다른 창이 옛 상태로 저장해 버리면 그걸로 끝이다.
되돌리기 더미는 창마다 따로라 되돌릴 수도 없다.

어떻게. Qt 의 `QLocalServer` 로 이름 붙은 통로를 하나 잡아 둔다. 두 번째가
뜰 때 그 통로에 **말을 걸 수 있으면** 이미 떠 있다는 뜻이므로, '앞으로 와
달라' 고만 전하고 조용히 끝난다. 윈도우에서는 이 통로가 프로세스와 함께
사라져서, 앱이 죽어도 찌꺼기가 남지 않는다 (리눅스·맥은 파일이 남을 수 있어
`removeServer()` 로 먼저 치운다).

**막는 것이 목적이지, 못 뜨게 하는 것이 목적이 아니다.** 통로를 못 잡으면
(권한, 이상한 환경) 막기를 포기하고 그냥 띄운다 — 잠금장치가 고장 났다고
사람이 앱을 못 쓰면 안 된다.
"""
from __future__ import annotations

import getpass
import re

from PySide6.QtCore import QMetaObject, QObject, Qt
from PySide6.QtNetwork import QAbstractSocket, QLocalServer, QLocalSocket

#: 창을 앞으로 올려 달라는 말. 통로로 흘러 들어오는 것은 **믿을 거리가 아니므로**
#: 이 한마디 말고는 아무것도 하지 않는다 (파일 열기 같은 것을 시킬 수 없다).
_RAISE = b"raise\n"

_MINIMIZED = 3          # QWindow.Visibility.Minimized


def channel_name() -> str:
    """통로 이름. 윈도우의 이름 붙은 파이프는 PC 전체에서 하나라 사용자 이름을 붙인다
    (한 PC 에 여러 사람이 로그인해 있어도 서로를 막지 않게)."""
    try:
        who = getpass.getuser()
    except Exception:
        who = "unknown"
    return "capital-calc-" + (re.sub(r"[^A-Za-z0-9_-]", "-", who) or "unknown")


def _invoke(win: QObject, attr: str, slot: str = "") -> None:
    """파이썬 이름으로 먼저 불러 보고, 없으면 Qt 쪽 이름으로 부른다.

    QML 이 만든 창은 파이썬에 `QObject` 로 건너오는 일이 있어서 `raise_()` 같은
    메서드가 안 보일 수 있다. 그때는 메타오브젝트로 부른다 (Qt 쪽 이름은
    `raise_` 가 아니라 `raise` 다).
    """
    fn = getattr(win, attr, None)
    if callable(fn):
        fn()
        return
    QMetaObject.invokeMethod(win, slot or attr)


def _unminimize(win: QObject) -> None:
    """내려놓은(최소화) 창만 되돌린다. **다른 상태는 그대로 둔다.**

    `showNormal()` 을 쓰면 안 된다 — 최대화해 둔 창을 내려놨다가 올리면 최대화가
    **풀려서** 보통 크기로 돌아온다. 사람이 해 둔 것을 앱이 말없이 바꾸는 셈이다.
    그래서 '최소화' 딱지만 떼어 낸다 (최대화·전체화면 딱지는 붙은 채로 둔다).
    """
    states = getattr(win, "windowStates", None)
    setter = getattr(win, "setWindowStates", None)
    if callable(states) and callable(setter):
        now = states()
        if now & Qt.WindowState.WindowMinimized:
            setter(now & ~Qt.WindowState.WindowMinimized)
        return
    if win.property("visibility") == _MINIMIZED:      # 그마저 안 되면 차선책
        _invoke(win, "showNormal")


def bring_to_front(win: QObject) -> None:
    """떠 있는 창을 보이게·앞으로·눌린 상태로.

    윈도우는 뒤에 있는 프로그램이 초점을 뺏는 것을 막기 때문에, 앞으로 못 오고
    작업 표시줄만 깜빡일 수 있다. 그래도 사람이 어디를 봐야 하는지는 알게 된다.

    **창 안의 것은 하나도 건드리지 않는다** — 보던 화면도, 고르던 기간도, 저장
    안 된 변경도, 되돌리기 더미도 그대로다. 창을 앞으로 올릴 뿐이다.
    """
    # 한 단계가 터져도 **나머지는 해 본다.** 전에는 네 단계가 `try` 하나에
    # 묶여 있어서, 가장 약한 첫 단계(`_unminimize`)가 터지면 창을 앞으로 올리는
    # 세 단계가 아예 안 돌았다 — 앞으로 올리려고 만든 함수인데도.
    for step in (lambda: _unminimize(win),
                 lambda: win.setProperty("visible", True),
                 lambda: _invoke(win, "raise_", "raise"),
                 lambda: _invoke(win, "requestActivate")):
        try:
            step()
        except Exception:
            pass                              # 앞으로 못 올렸다고 앱이 죽을 일은 아니다


def claim(parent: QObject | None = None, name: str = "") -> QLocalServer | None:
    """이 프로세스가 '그 하나' 임을 잡는다.

    `name` 은 통로 이름을 따로 줄 때만 쓴다 (테스트). 비워 두면
    `channel_name()` — 사람마다 하나.

    - 잡았으면 `QLocalServer` 를 돌려준다. **들고 있어야 한다** (버리면 풀린다).
      창이 생긴 뒤 `listen_for_raise()` 에 넘겨 준다.
    - 이미 다른 창이 떠 있으면 그쪽에 '앞으로 와 달라' 고 전하고 `None` 을 돌려준다.
      부른 쪽은 조용히 끝내면 된다.
    - 통로를 못 잡으면 막기를 포기하고 `QLocalServer` 를 돌려준다 (그냥 뜬다).
    """
    name = name or channel_name()

    if _knock(name):                          # 이미 떠 있다 → 그 창을 앞으로
        return None

    # **치우기 전에 먼저 잡아 본다.** 전에는 `removeServer()` 를 무조건 불렀는데,
    # 리눅스·맥에서 그 한 줄이 **살아 있는 쪽의 소켓까지** 지운다. 아이콘을 빠르게
    # 두 번 누르면 둘 다 연결에 실패한 채 여기서 만나므로, 치우기는 정말 죽은
    # 흔적일 때만 한다.
    server = QLocalServer(parent)
    if server.listen(name):
        return server

    if server.serverError() == QAbstractSocket.SocketError.AddressInUseError:
        # 그 찰나에 다른 쪽이 잡았을 수 있다 → 한 번 더 말을 걸어 보고 물러난다.
        # 전에는 `listen()` 의 결과를 안 봐서, 못 잡은 쪽이 **죽은 서버를 들고**
        # '내가 그 하나다' 로 지나가 같은 파일을 함께 열었다 (자동 저장이 도는
        # 지금은 그대로 덮어쓰기가 된다).
        if _knock(name):
            return None
        QLocalServer.removeServer(name)       # 아무도 안 받는다 = 죽은 흔적
        server.listen(name)

    return server                             # 그래도 못 잡으면 막기를 포기하고 띄운다


def _knock(name: str) -> bool:
    """떠 있는 쪽에 '앞으로 와 달라' 고 전해 본다. 전했으면 True."""
    sock = QLocalSocket()
    sock.connectToServer(name)
    if not sock.waitForConnected(300):
        return False
    sock.write(_RAISE)
    sock.flush()
    sock.waitForBytesWritten(300)
    sock.disconnectFromServer()
    return True


def listen_for_raise(server: QLocalServer, win: QObject) -> None:
    """두 번째 실행이 말을 걸어 오면 이 창을 앞으로 올린다."""
    def on_connection() -> None:
        conn = server.nextPendingConnection()
        if conn is None:
            return
        # 말을 걸어 왔다는 것 자체가 '누가 또 띄우려 했다' 는 뜻이다. 들어온 글은
        # 읽어서 버린다 — 통로로 들어온 말대로 무언가 하지는 않는다.
        conn.readyRead.connect(conn.readAll)
        conn.disconnected.connect(conn.deleteLater)
        bring_to_front(win)

    server.newConnection.connect(on_connection)
