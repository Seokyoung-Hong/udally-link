# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""자동·수동 업데이트. Windows에서 uv로 설치해 알림 영역(--tray)으로 돌 때만 쓴다(그 밖은 설치 명령을 다시 실행).

- 프로그램: 유달리가 주는 설치 스크립트(/link/install.ps1)의 $Commit이 지금 설치된 커밋과 다르면 새 버전이다.
  작업이 없을 때 이 프로그램을 끝내고, 따로 띄운 PowerShell이 그 설치 스크립트를 그대로 돌린 뒤 다시 켠다.
- 유달리 스킬: 이 PC에 이미 설치된 곳만 /skills/version과 견줘 새로 받는다. 설치하지 않은 곳에는 만들지 않는다.
update.json(settings.json과 같은 폴더) = {"auto": 켬/끔, "tried": 시도한 커밋, "tries": 횟수, "skills": 받은 스킬 버전}"""

import base64
import hashlib
import importlib.metadata
import io
import json
import logging
import os
import re
import subprocess
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

import settings

log = logging.getLogger("udally-link.updater")
FIRST_S, EVERY_S, TICK_S = 60, 6 * 3600, 5
MAX_TRIES = 3  # 같은 버전의 자동 업데이트가 거듭 실패하면 그만둔다(버튼으로는 계속 할 수 있다)
PIN = re.compile(r"^\$Commit = '([0-9a-f]{40})'", re.MULTILINE)
SKILL_FILE = re.compile(r"udally[a-z0-9-]*/[^\\:]+")
SKILL_ROOTS = (".claude/skills", ".agents/skills", ".codex/skills")
url = ""
latest: str | None = None  # 마지막으로 확인한 최신 커밋
skills_latest: str | None = None
error = ""
pending = ""  # 작업이 끝나는 대로 업데이트한다: "auto"(저절로) | "manual"(버튼)
_lock = threading.Lock()  # 확인·스킬 받기는 한 번에 하나
_file_lock = threading.Lock()

HELPER = r"""$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
Wait-Process -Id __PID__ -Timeout 60 -ErrorAction SilentlyContinue
$startup = Join-Path ([Environment]::GetFolderPath('Startup')) 'udally-link.lnk'
$env:UDALLY_AUTOSTART = if (Test-Path $startup) { '1' } else { '0' }
$ProgressPreference = 'SilentlyContinue'
try { Invoke-RestMethod "$env:UDALLY_URL/link/install.ps1" | Invoke-Expression } catch { Write-Host "업데이트 실패: $_" }
# 설치가 실패했으면 되돌린 이전 버전을 다시 켠다. 성공했으면 설치 스크립트가 켠 것이 뜰 때까지 기다린다(두 번 켜지 않게)
for ($i = 0; $i -lt 15 -and -not (Get-Process -Name 'udally-link' -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }
if (-not (Get-Process -Name 'udally-link' -ErrorAction SilentlyContinue)) {
  $exe = Join-Path $HOME '.local\bin\udally-link.exe'
  Start-Process (Join-Path $env:SystemRoot 'System32\conhost.exe') -ArgumentList "--headless `"$exe`" connect --tray" -WindowStyle Hidden
}
"""


# ---------- 저장 값 ----------
def _file() -> Path | None:
    return settings.path.with_name("update.json") if settings.path else None


def state() -> dict:
    try:
        data = json.loads(_file().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def remember(**values) -> None:
    if f := _file():
        with _file_lock:
            try:
                f.parent.mkdir(parents=True, exist_ok=True)
                tmp = f.with_suffix(".tmp")
                tmp.write_text(json.dumps({**state(), **values}), encoding="utf-8")
                os.replace(tmp, f)
            except OSError as e:
                log.error("업데이트 설정을 쓰지 못했습니다: %s", e)


def set_auto(on: bool) -> None:
    global pending
    remember(auto=on)
    if not on and pending == "auto":  # 작업이 끝나기를 기다리던 자동 업데이트도 그만둔다
        pending = ""


def auto() -> bool:
    return state().get("auto") is not False


# ---------- 확인 ----------
def installed() -> str | None:
    """uv가 설치한 커밋. 소스에서 바로 돌리는 중이면 None."""
    try:
        raw = importlib.metadata.distribution("udally-link").read_text("direct_url.json")
        return json.loads(raw or "{}").get("vcs_info", {}).get("commit_id")
    except (importlib.metadata.PackageNotFoundError, ValueError):
        return None


def supported() -> bool:
    return bool(url and os.name == "nt" and installed())


def available() -> bool:
    return bool(latest and installed() and latest != installed())


def _get(path: str) -> bytes:
    with urllib.request.urlopen(f"{url}{path}", timeout=15) as r:
        return r.read()


def skill_roots(home: Path | None = None) -> list[Path]:
    found = [(home or Path.home()) / r for r in SKILL_ROOTS]
    return list({p.resolve(): p for p in found if (p / "udally/scripts/udally.py").is_file()}.values())


def skills_version(root: Path) -> str:
    """유달리 core(web/views/skills.py)와 같은 계산."""
    h = hashlib.sha256()
    for d in sorted(p for p in root.glob("udally*") if p.is_dir()):
        for f in sorted(d.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                h.update(f.relative_to(root).as_posix().encode())
                h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def stale_skills() -> list[Path]:
    """새로 받아야 할 폴더. 받은 뒤에도 해시가 다를 수 있어(사용자가 고쳤거나 없어진 파일) 받은 버전도 함께 본다."""
    if not skills_latest or state().get("skills") == skills_latest:
        return []
    return [r for r in skill_roots() if skills_version(r) != skills_latest]


def check() -> None:
    global latest, skills_latest, error
    with _lock:
        try:
            m = PIN.search(_get("/link/install.ps1").decode("utf-8"))
            if not m:
                raise ValueError("설치 스크립트에 버전이 없습니다")
            latest = m.group(1)
            if skill_roots():
                skills_latest = str(json.loads(_get("/skills/version"))["version"])
            error = ""
        except (OSError, ValueError, KeyError, TypeError) as e:
            error = "업데이트를 확인하지 못했습니다. 잠시 뒤 다시 시도해 주세요."
            log.warning("업데이트 확인 실패: %s", e)


def update_skills() -> None:
    global error
    with _lock:
        roots = stale_skills()
        if not roots:
            return
        try:
            with zipfile.ZipFile(io.BytesIO(_get("/skills/udally-skills.zip"))) as z:
                names = [n for n in z.namelist() if SKILL_FILE.fullmatch(n) and ".." not in n]
                for root in roots:
                    z.extractall(root, names)
            remember(skills=skills_latest)
            log.info("유달리 스킬을 업데이트했습니다: %s", ", ".join(map(str, roots)))
        except (OSError, zipfile.BadZipFile) as e:
            error = "유달리 스킬을 업데이트하지 못했습니다. 잠시 뒤 다시 시도해 주세요."
            log.warning("스킬 업데이트 실패: %s", e)


def status() -> dict:
    """설정 창에 보일 값."""
    import server
    commit, ok = installed(), supported()
    stale, roots, s = stale_skills(), skill_roots(), state()
    if not ok:
        app = "설치 명령을 다시 실행하면 업데이트합니다"
    elif pending:
        app = "작업이 끝나면 업데이트합니다"
    elif available():
        app = "새 버전이 있습니다"
    else:
        app = "최신 버전입니다" if latest else "아직 확인하지 않았습니다"
    skills = ""
    if roots and ok:
        skills = "새 버전이 있습니다" if stale else "최신 버전입니다" if skills_latest else "아직 확인하지 않았습니다"
    err = error
    if not err and not pending and available() and s.get("tried") == latest:
        err = f"지난 업데이트를 마치지 못했습니다. 기록: {log_path()}"
    return {"supported": ok, "auto": auto(), "version": server.VERSION + (f" ({commit[:7]})" if commit else ""),
            "app": app, "skills": skills, "available": not pending and (available() or bool(stale)), "error": err}


# ---------- 실행 ----------
def request() -> None:
    """[지금 업데이트]. 스킬은 바로, 프로그램은 작업이 끝나는 대로."""
    global pending
    update_skills()
    if available():
        pending = "manual"


def log_path() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "udally-link" / "update.log"


def helper_env() -> dict:
    """설치 스크립트가 세부 설정(options.json)을 기본값으로 되돌리지 않게 지금 값을 넘긴다."""
    import backends
    options = {k: str(v) for k, v in backends._install_options().items() if k.startswith("LINK_")}
    out = {**os.environ, **options, "UDALLY_URL": url, "UDALLY_INSTALL_MODE": "auto", "UDALLY_FORCE": "uv", "UDALLY_UPDATE": "1"}
    out.pop("PSMODULEPATH", None)  # PowerShell 7에서 물려받은 값이면 5.1이 기본 명령(Get-FileHash 등)을 못 찾는다
    if options.get("LINK_DEVICE", "auto") != "auto":
        out["UDALLY_GPU"] = options["LINK_DEVICE"]
    return out


def launch() -> None:
    """이 프로그램이 끝나기를 기다렸다 설치 스크립트를 돌리는 PowerShell을 따로 띄운다."""
    out = log_path()
    out.parent.mkdir(parents=True, exist_ok=True)
    # 파일(-File)은 그룹 정책이 스크립트 실행을 막은 PC에서 거부되므로 명령으로 넘긴다. -EncodedCommand는 기록이 XML로 남는다
    script = base64.b64encode(HELPER.replace("__PID__", str(os.getpid())).encode("utf-16-le")).decode()
    decode = "Invoke-Expression ([Text.Encoding]::Unicode.GetString([Convert]::FromBase64String('{}')))"
    with out.open("wb") as f:
        subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", decode.format(script)],
                         env=helper_env(), stdin=subprocess.DEVNULL, stdout=f, stderr=f, cwd=str(out.parent),
                         creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)


def step(idle, stop) -> bool:
    """요청된 업데이트를 할 수 있으면 한다. 프로그램을 끝내기 시작했으면 True."""
    global pending, error
    if not pending or not idle():
        return False
    pending = ""
    s = state()
    remember(tried=latest, tries=s.get("tries", 0) + 1 if s.get("tried") == latest else 1)
    log.info("업데이트를 시작합니다: %s → %s", installed(), latest)
    try:
        launch()
    except OSError as e:
        error = "업데이트를 시작하지 못했습니다."
        log.error("업데이트 시작 실패: %s", e)
        return False
    stop()
    return True


def auto_step() -> None:
    global pending
    check()
    if not auto():
        return
    update_skills()
    s = state()
    if available() and not (s.get("tried") == latest and s.get("tries", 0) >= MAX_TRIES):
        pending = pending or "auto"


def loop(idle, stop) -> None:
    due = time.monotonic() + FIRST_S
    while True:
        time.sleep(TICK_S)
        try:
            if time.monotonic() >= due:
                due = time.monotonic() + EVERY_S
                auto_step()
            if step(idle, stop):
                return
        except Exception:  # 업데이트가 잘못돼도 전사 연결은 계속 돈다
            log.exception("업데이트 처리 실패")


def start(link_url: str, idle, stop) -> None:
    global url
    url = link_url.rstrip("/")
    if supported():
        threading.Thread(target=loop, args=(idle, stop), daemon=True).start()
