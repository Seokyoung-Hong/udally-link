# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Windows 알림 영역 아이콘: udally-link connect --tray.
연결 루프(link.Agent)는 뒤 스레드에서 돌고, 아이콘은 상태(연결됨·전사 중·닿지 않음)를 보여 준다.
메뉴: 유달리에서 이 PC 보기 · 설정 · VRAM 해제 · 업데이트 · 로그 보기 · 끝내기. 이미 켜져 있으면 새로 띄우지 않고 유달리 화면만 연다."""

import base64
import ctypes
import io
import os
import threading
import time
import webbrowser

import server
import settings
import updater

COLORS = {"online": (46, 160, 67), "busy": (31, 111, 235), "offline": (140, 140, 140)}
TITLES = {"online": "연결됨", "busy": "작업 중", "offline": "유달리에 닿지 않음"}
EXIT_MSG = {3: "유달리에서 이 PC 연결이 끊겼습니다. 설치 명령을 다시 실행해 연결해 주세요.",
            4: "새 버전이 필요합니다. 설치 명령을 다시 실행해 업데이트해 주세요."}
ERROR_ALREADY_EXISTS = 183


def state(agent) -> str:
    if not agent.online:
        return "offline"
    return "busy" if agent.job or agent.ai else "online"


# 유달리 아이콘(유달리 core static/brand/udally-icon.svg를 64px PNG로 굳힌 것)
ICON_PNG = (
    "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"
)


def image(color=None):
    """유달리 아이콘. color가 있으면 오른쪽 아래에 상태 점을 얹는다(None = 바로가기·앱 목록용)."""
    from PIL import Image, ImageDraw

    img = Image.open(io.BytesIO(base64.b64decode(ICON_PNG))).convert("RGBA")
    if color:
        ImageDraw.Draw(img).ellipse((38, 38, 63, 63), fill=color, outline="white", width=3)
    return img


def already_running() -> bool:
    # 핸들은 프로세스가 끝날 때까지 쥔다(닫으면 다음 실행이 혼자라고 착각한다)
    already_running.handle = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\udally-link-tray")
    return ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS


def open_page(link: dict) -> int:
    webbrowser.open(f"{link['url']}/settings/stt")
    return 0


def run(link: dict, agent) -> int:
    import pystray

    log_file = os.environ.get("LINK_LOG_FILE", "")
    result = {"code": 0}

    def open_log(icon, item):
        if log_file and os.path.exists(log_file):
            os.startfile(log_file)

    def update(icon, item):
        def go():
            updater.check()
            updater.request()
            icon.notify(updater.error or ("새 버전으로 업데이트합니다. 진행 중인 작업이 끝나면 잠시 껐다가 다시 켭니다."
                                          if updater.pending else "최신 버전입니다."), "유달리 링크")
        threading.Thread(target=go, daemon=True).start()

    def idle() -> bool:
        login = agent.codex_login
        return not (agent.job or agent.pre or agent.ai or server.downloading or (login and not login.done.is_set()))

    def quit_for_update():
        # 설치가 이 프로세스를 강제로 끄기 전에 스스로 끝난다(종료가 막혀도 15초 뒤에는 끝낸다)
        timer = threading.Timer(15, os._exit, (0,))
        timer.daemon = True
        timer.start()
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("유달리에서 이 PC 보기", lambda i, it: open_page(link), default=True),
        pystray.MenuItem("설정", lambda i, it: webbrowser.open(settings.open_ui())),
        pystray.MenuItem("VRAM 해제", lambda i, it: server.request_unload()),
        pystray.MenuItem("업데이트", update, visible=lambda it: updater.supported()),
        pystray.MenuItem("로그 보기", open_log, enabled=lambda it: bool(log_file)),
        pystray.MenuItem("끝내기", lambda i, it: i.stop()),
    )
    icon = pystray.Icon("udally-link", image(COLORS["offline"]), "유달리 링크", menu)

    def work():
        result["code"] = agent.loop()
        if msg := EXIT_MSG.get(result["code"]):
            icon.notify(msg, "유달리 링크")
            time.sleep(10)
        icon.stop()

    def watch():
        last = None
        while icon.visible or last is None:
            now = state(agent)
            if now != last:
                icon.icon, icon.title, last = image(COLORS[now]), f"유달리 링크 — {TITLES[now]}", now
            time.sleep(2)

    def setup(icon):
        icon.visible = True
        threading.Thread(target=work, daemon=True).start()
        threading.Thread(target=watch, daemon=True).start()
        updater.start(link["url"], idle, quit_for_update)

    icon.run(setup)
    server.log.info("유달리 링크를 끝냅니다(코드 %s).", result["code"])
    return result["code"]
