# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""상세 설정(12-15): 웹(유달리 '내 PC')과 PC(트레이 → 로컬 설정 창) 양쪽에서 바꾼다. 나중에 바꾼 쪽이 이긴다.

settings.json(link.json과 같은 폴더) = {"settings": {...}, "settings_at": "ISO8601 UTC"}.
환경변수(LINK_GPUS·LINK_CONCURRENCY·LINK_PROFILE·LINK_CPU_FALLBACK)는 파일이 없을 때의 초기값일 뿐이다.
바뀌면 listeners(old, new)를 부른다(server.apply_settings). 로컬 설정 창도 여기 있다(표준 라이브러리 http.server).
"""

import contextlib
import json
import logging
import os
import secrets
import threading
import urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from backends import env

log = logging.getLogger("udally-link.settings")
DEFAULTS = {"gpus": None, "gpu_mode": "all", "idle_unload_min": 0, "codex": True,
            "concurrency": None, "profile": "balanced", "cpu_fallback": False}
GPU_MODES = ("all", "first")
IDLE_MINUTES = (0, 5, 15, 30, 60)
PROFILES = ("accuracy", "balanced", "throughput")
LOAD_KEYS = ("gpus", "gpu_mode", "profile", "concurrency", "cpu_fallback")  # 바뀌면 올라간 모델을 내린다


def _int(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def normalize(raw) -> dict:
    """모르는 키는 버리고, 범위를 벗어난 값은 기본값으로 바꾼다(거절하지 않는다 — 옛/새 버전 섞임 대비)."""
    raw = raw if isinstance(raw, dict) else {}
    out = dict(DEFAULTS)
    g = raw.get("gpus")
    if isinstance(g, list) and g and all(_int(i) is not None and i >= 0 for i in g):
        out["gpus"] = list(dict.fromkeys(g))
    if raw.get("gpu_mode") in GPU_MODES:
        out["gpu_mode"] = raw["gpu_mode"]
    if _int(raw.get("idle_unload_min")) in IDLE_MINUTES:
        out["idle_unload_min"] = raw["idle_unload_min"]
    if isinstance(raw.get("codex"), bool):
        out["codex"] = raw["codex"]
    c = _int(raw.get("concurrency"))
    if c is not None and 1 <= c <= 32:
        out["concurrency"] = c
    if raw.get("profile") in PROFILES:
        out["profile"] = raw["profile"]
    if isinstance(raw.get("cpu_fallback"), bool):
        out["cpu_fallback"] = raw["cpu_fallback"]
    return out


def from_env(get=env) -> dict:
    gpus = [int(i) for i in str(get("LINK_GPUS", "") or "").split(",") if i.strip().isdigit()]
    conc = str(get("LINK_CONCURRENCY", "") or "").strip()
    return normalize({"gpus": gpus or None, "concurrency": int(conc) if conc.isdigit() else None,
                      "profile": get("LINK_PROFILE", "balanced") or "balanced",
                      "cpu_fallback": str(get("LINK_CPU_FALLBACK", "0")) == "1"})


# ---------- 현재 값(프로세스에 하나) ----------
values: dict = from_env()  # 지금 적용 중인 값
saved: dict | None = None  # 파일에 있는 값(heartbeat로 보낸다). 파일이 없으면 None
at: str | None = None  # saved의 settings_at
path: Path | None = None
listeners: list = []  # fn(old, new)
_lock = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_at(s) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _set(new: dict) -> None:
    global values
    old, values = values, new
    for fn in listeners:
        try:
            fn(old, new)
        except Exception:
            log.exception("설정 적용 실패")


def load(p) -> None:
    """settings.json을 읽어 적용한다. 없거나 깨졌으면 환경변수 초기값."""
    global saved, at, path
    path = Path(p)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        saved, at = normalize(data["settings"]), data["settings_at"] if parse_at(data["settings_at"]) else None
        if at is None:
            saved = None
    except (OSError, ValueError, KeyError, TypeError):
        saved, at = None, None
    _set(dict(saved) if saved else from_env())


def _write(new: dict, when: str) -> None:
    """파일에 쓰지 못해도(권한·디스크) 로그만 남기고 메모리 값은 바꾼다 — heartbeat 루프를 죽이지 않는다."""
    global saved, at
    if path:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"settings": new, "settings_at": when}, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, path)  # 원자적 쓰기
        except OSError as e:
            log.error("설정 파일을 쓰지 못했습니다(이번 실행 동안만 적용합니다): %s", e)
    saved, at = new, when


def update(raw: dict) -> dict:
    """로컬 설정 창에서 바꿈: settings_at = 지금."""
    with _lock:
        new = normalize(raw)
        when = datetime.now(timezone.utc)
        if (prev := parse_at(at)) and prev >= when:  # 시계가 뒤처진 PC에서도 로컬 변경이 이기게
            when = prev + timedelta(microseconds=1)
        _write(new, when.isoformat())
        _set(new)
        return new


def receive(raw, when) -> bool:
    """heartbeat 응답의 설정. 내 값보다 새것일 때만 쓰고 적용한다(보낸 뒤 로컬에서 또 바꿨으면 로컬이 이긴다)."""
    t = parse_at(when)
    if not isinstance(raw, dict) or t is None:
        return False
    with _lock:
        if at is not None and parse_at(at) >= t:
            return False
        new = normalize(raw)
        _write(new, when)
        _set(new)
        return True


# ---------- 로컬 설정 창(127.0.0.1 임의 포트, 열 때마다 새 토큰) ----------
_ui: dict = {}  # {"http", "token"}. 화면은 settings_page.py


def parse_form(form: dict, all_g: list) -> dict:
    """폼 → 설정 값. 모든 GPU를 번호 순서대로 고르면 null(전부, 새로 꽂은 GPU도 포함)로 둔다."""
    raw = dict(values)
    if all_g:
        idx = [g["index"] for g in all_g]
        picked = [int(i) for i in form.get("gpu", []) if i.isdigit() and int(i) in idx]

        def prio(i):
            p = (form.get(f"prio_{i}") or [""])[0]
            return (int(p) if p.isdigit() else 99, i)

        picked = sorted(set(picked), key=prio)
        raw["gpus"] = None if not picked or picked == sorted(idx) else picked
    one = {k: (form.get(k) or [""])[0] for k in ("gpu_mode", "idle_unload_min", "profile", "concurrency")}
    raw.update(gpu_mode=one["gpu_mode"], profile=one["profile"],
               idle_unload_min=int(one["idle_unload_min"]) if one["idle_unload_min"].isdigit() else 0,
               concurrency=int(one["concurrency"]) if one["concurrency"].isdigit() else None,
               cpu_fallback="cpu_fallback" in form, codex="codex" in form)
    return raw


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code: int, body: str = "", location: str = "") -> None:
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")  # 주소의 토큰이 새지 않게
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; "
                         "img-src data:; font-src data:; form-action 'self'")
        if location:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write(data)

    def _ok(self, token) -> bool:
        import settings_page
        if token and secrets.compare_digest(str(token), _ui.get("token", "")):
            return True
        self._send(403, settings_page.expired())
        return False

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path != "/" or not self._ok((q.get("t") or [""])[0]):
            return None if u.path == "/" else self._send(404)
        import settings_page
        self._send(200, settings_page.page((q.get("msg") or [""])[0], _ui["token"]))

    def do_POST(self):
        import server
        import updater
        n = int(self.headers.get("Content-Length") or 0)
        if n > 65536:
            return self._send(413)
        form = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
        if not self._ok((form.get("t") or [""])[0]):
            return None
        if self.path == "/save":
            update(parse_form(form, server.all_gpus()))
            if "update_form" in form:
                updater.set_auto("auto_update" in form)
            msg = "saved"
        elif self.path == "/unload":
            server.request_unload()
            msg = "unload"
        elif self.path == "/check" and updater.supported():
            updater.check()
            msg = "" if updater.error else "checked"
        elif self.path == "/update" and updater.supported():
            updater.request()
            msg = "update" if updater.pending else "checked"
        else:
            return self._send(404)
        self._send(303, location=f"/?t={_ui['token']}&msg={msg}")


def open_ui() -> str:
    """설정 창 주소(열 때마다 새 토큰 — 옛 주소는 더 못 쓴다). 서버는 처음 한 번 띄운다."""
    if "http" not in _ui:
        _ui["http"] = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=_ui["http"].serve_forever, daemon=True).start()
    _ui["token"] = secrets.token_urlsafe(24)
    return f"http://127.0.0.1:{_ui['http'].server_port}/?t={_ui['token']}"


def close_ui() -> None:
    with contextlib.suppress(KeyError):
        http = _ui.pop("http")
        http.shutdown()
        http.server_close()
