# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""상세 설정 검사: 정규화·나중 쓴 쪽 승리·런타임 적용·heartbeat 송수신·VRAM 해제(즉시·작업 뒤·자동)·로컬 창 토큰.
실행: uv run --no-project --with "faster-whisper>=1.1,<2" --with "av<17" --with fastapi,psutil,python-multipart python test_settings.py"""

import json
import os
import re
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ["LINK_DEVICE"] = "cpu"
os.environ["LINK_LOG_FILE"] = ""  # 설치된 프로그램의 실제 로그에 쓰지 않는다
import backends
import link
import server
import settings

GPUS = [{"index": 0, "name": "RTX <b>3060</b>", "total_mb": 12288, "free_mb": 10000},
        {"index": 1, "name": "RTX 4090", "total_mb": 24576, "free_mb": 20000}]


def loaded(model="m"):
    server.current.update(id=model, plan={}, workers=[[object(), 0, ThreadPoolExecutor(1), {}]])


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        settings.path, settings.saved, settings.at = self.dir / "settings.json", None, None
        settings._set(dict(settings.DEFAULTS))
        server.current.clear()
        server.unload_pending, server.last_used = False, None
        server.busy_hook = server.ai_hook = lambda: False
        self.addCleanup(server.current.clear)


class NormalizeTests(Base):
    def test_unknown_keys_dropped_and_bad_values_become_defaults(self):
        good = {"gpus": [1, 0, 1], "gpu_mode": "first", "idle_unload_min": 15, "codex": False,
                "concurrency": 4, "profile": "accuracy", "cpu_fallback": True, "future": 1}
        self.assertEqual(settings.normalize(good), {**{k: v for k, v in good.items() if k != "future"}, "gpus": [1, 0]})
        bad = {"gpus": [True], "gpu_mode": "dual", "idle_unload_min": 7, "codex": "no", "concurrency": 33,
               "profile": "fast", "cpu_fallback": 1}
        self.assertEqual(settings.normalize(bad), settings.DEFAULTS)
        for g in ([-1], "0", [], [0.5]):
            self.assertIsNone(settings.normalize({"gpus": g})["gpus"], g)
        self.assertIsNone(settings.normalize({"concurrency": 0})["concurrency"])
        self.assertEqual(settings.normalize(None), settings.DEFAULTS)

    def test_env_is_only_the_initial_value(self):
        env = {"LINK_GPUS": "1, 0", "LINK_CONCURRENCY": "6", "LINK_PROFILE": "throughput", "LINK_CPU_FALLBACK": "1"}
        got = settings.from_env(lambda k, d=None: env.get(k, d))
        self.assertEqual((got["gpus"], got["concurrency"], got["profile"], got["cpu_fallback"]), ([1, 0], 6, "throughput", True))
        self.assertEqual(settings.from_env(lambda k, d=None: {"LINK_PROFILE": "x", "LINK_CONCURRENCY": "a"}.get(k, d)),
                         settings.DEFAULTS)
        settings.path.write_text(json.dumps({"settings": {"profile": "accuracy"}, "settings_at": "2026-12-15T00:00:00Z"}))
        with patch.dict(os.environ, {"LINK_PROFILE": "throughput"}):
            settings.load(settings.path)
        self.assertEqual(settings.values["profile"], "accuracy")
        settings.load(self.dir / "none.json")  # 파일이 없으면 환경변수, heartbeat에는 null
        self.assertEqual((settings.saved, settings.at), (None, None))


class PackagingTests(unittest.TestCase):
    def test_every_local_module_is_shipped(self):
        """settings.py가 패키지 목록에서 빠져 설치본이 시작하지 못했다(12-15)."""
        root = Path(__file__).parent
        listed = set(re.findall(r'"(\w+)"', re.search(r"py-modules = \[(.*?)\]", (root / "pyproject.toml").read_text(encoding="utf-8"), re.DOTALL)[1]))
        used = {m for f in listed for m in re.findall(r"^\s*(?:import|from) (\w+)", (root / f"{f}.py").read_text(encoding="utf-8"), re.MULTILINE)
                if (root / f"{m}.py").exists()}
        self.assertLessEqual(used, listed)
        copied = set(re.findall(r"(\w+)\.py", re.search(r"^COPY server\.py.*$", (root / "Dockerfile").read_text(encoding="utf-8"), re.MULTILINE)[0]))
        self.assertLessEqual(listed - {"tray"}, copied)  # tray는 Windows 전용


class GpuThreadTests(Base):
    def test_unload_keeps_gpu_threads(self):
        """GPU 두 개에서 전용 스레드를 끝내면 CTranslate2가 프로세스를 죽인다 → 내려도 남겨 다시 쓴다."""
        pool = server.pool_for(1, 2)
        server.current.update(id="m", plan={}, workers=[[object(), 0, pool, {}]])
        server.unload()
        self.assertEqual(server.current, {})
        self.assertEqual(pool.submit(lambda: 1).result(), 1)
        self.assertIs(server.pool_for(1, 2), pool)

    def test_models_open_on_their_gpu_thread(self):
        """요청 스레드에서 GPU 두 개의 모델을 열면, 내렸다 다시 올릴 때 "invalid argument"로 실패하고
        그 스레드가 끝나면서 프로세스가 죽는다(12-29) → 여는 것도 GPU마다 남아 있는 전용 스레드에서 한다."""
        opened = []

        def open_(path, index, ct, workers):
            opened.append((index, threading.get_ident()))
            return SimpleNamespace(transcribe=lambda *a, **k: ([], None))

        rt = SimpleNamespace(name="fake", gpu_error="cuda", open=open_)
        plan = {"fits": True, "device": "cuda:1,0", "gpus": [1, 0], "compute_type": "float16", "workers": 1}
        with patch.object(server, "runtime", return_value=rt), patch.object(server, "gpus", return_value=[]), \
                patch.object(server, "plan_for", return_value=plan), patch.object(server, "cts_of", return_value=[None]), \
                patch.object(server, "local_path", return_value="x"), patch.dict(server.weights, {"m": 1}):
            for _ in range(2):  # 요청마다 다른 스레드가 올린다
                t = threading.Thread(target=server.load, args=("m",))
                t.start()
                t.join()
                server.unload()
        gpu_thread = {i: server.pool_for(i, 1).submit(threading.get_ident).result() for i in (1, 0)}
        self.assertEqual(opened, [(i, gpu_thread[i]) for i in (1, 0, 1, 0)])


class LastWriteWinsTests(Base):
    def test_local_save_after_future_at(self):
        """웹에서 받은 시각이 이 PC 시계보다 미래여도 로컬 변경이 그보다 뒤가 된다."""
        self.assertTrue(settings.receive({"profile": "throughput"}, "2999-01-01T00:00:00+00:00"))
        settings.update({"profile": "accuracy"})
        self.assertGreater(settings.parse_at(settings.at), settings.parse_at("2999-01-01T00:00:00+00:00"))

    def test_newer_side_wins(self):
        mine = settings.update({"profile": "accuracy"})
        local_at = settings.at
        on_disk = json.loads(settings.path.read_text(encoding="utf-8"))
        self.assertEqual(on_disk, {"settings": mine, "settings_at": local_at})
        self.assertFalse(settings.receive({"profile": "throughput"}, "2000-01-01T00:00:00Z"))  # 더 옛것
        self.assertFalse(settings.receive({"profile": "throughput"}, local_at))  # 같으면 그대로
        self.assertFalse(settings.receive({"profile": "throughput"}, "not a time"))
        self.assertEqual(settings.values["profile"], "accuracy")
        self.assertTrue(settings.receive({"profile": "throughput", "junk": 1}, "2999-01-01T00:00:00+00:00"))
        self.assertEqual(settings.values["profile"], "throughput")
        self.assertEqual(json.loads(settings.path.read_text(encoding="utf-8"))["settings_at"], "2999-01-01T00:00:00+00:00")
        settings._set(dict(settings.DEFAULTS))
        settings.load(settings.path)  # 다시 켜도 파일 값
        self.assertEqual(settings.values["profile"], "throughput")
        self.assertNotIn("junk", settings.saved)


class ApplyTests(Base):
    def test_runtime_values_follow_settings(self):
        settings.update({"gpus": [1, 0], "concurrency": 5, "profile": "accuracy", "cpu_fallback": True})
        self.assertEqual([g["index"] for g in backends.filtered(GPUS)], [1, 0])
        self.assertEqual((server.CONCURRENCY, server.PROFILE, server.CPU_FALLBACK, backends.PROFILE), (5, "accuracy", True, "accuracy"))
        self.assertTrue(server.plan(1000, [], 10, device="auto")["device"] == "cpu")  # cpu_fallback가 현재 값을 본다
        settings.update({"gpus": [1, 0], "gpu_mode": "first"})
        self.assertEqual([g["index"] for g in backends.filtered(GPUS)], [1])
        settings.update({"gpu_mode": "first"})
        self.assertEqual([g["index"] for g in backends.filtered(GPUS)], [0])
        settings.update({"gpus": [5]})  # 고른 GPU가 하나도 없으면(장치 바뀜) 경고하고 전부
        with self.assertLogs("udally-link", "WARNING"):
            self.assertEqual([g["index"] for g in backends.filtered(GPUS)], [0, 1])
        self.assertEqual(backends.filtered([]), [])
        settings.update({"gpus": [5, 1]})  # 일부만 없으면 있는 것만
        self.assertEqual([g["index"] for g in backends.filtered(GPUS)], [1])
        settings.update({})
        self.assertEqual(len(backends.filtered(GPUS)), 2)
        self.assertGreaterEqual(server.CONCURRENCY, 1)

    def test_model_settings_unload_after_work_but_idle_and_codex_do_not(self):
        loaded()
        settings.update({"idle_unload_min": 5, "codex": False})
        self.assertEqual(server.current.get("id"), "m")
        server.busy_hook = lambda: True
        settings.update({"idle_unload_min": 5, "codex": False, "profile": "throughput"})
        self.assertEqual(server.current.get("id"), "m")  # 작업 중이면 끝난 뒤
        server.busy_hook = lambda: False
        server.tick()
        self.assertEqual(server.current, {})


class UnloadTests(Base):
    def test_settings_change_while_loading_unloads_after_load(self):
        server.load_lock.acquire()  # 모델을 올리는 중
        try:
            started = time.monotonic()
            settings.update({"profile": "throughput"})
            server.request_unload()  # 잠금을 기다리지 않고 바로 돌아온다
            self.assertLess(time.monotonic() - started, 1)
            self.assertTrue(server.unload_pending)
            loaded()  # 올리기 끝
        finally:
            server.load_lock.release()
        server.tick()
        self.assertEqual(server.current, {})
        self.assertFalse(server.unload_pending)

    def test_rocm_restart_waits_for_ai_job(self):
        loaded()
        server.ai_hook = lambda: True
        with patch.object(server.BACKEND, "no_unload", True), patch.object(server, "restart") as restart:
            server.request_unload()
            restart.assert_not_called()
            server.ai_hook = lambda: False
            server.tick()
        restart.assert_called_once()


    def test_waits_for_job_and_in_flight_segments(self):
        loaded()
        busy = {"v": True}
        server.busy_hook = lambda: busy["v"]
        server.request_unload()
        server.tick()
        self.assertEqual(server.current.get("id"), "m")
        busy["v"] = False
        server.current["workers"][0][1] = 1  # 진행 중인 구간
        server.tick()
        self.assertEqual(server.current.get("id"), "m")
        server.current["workers"][0][1] = 0
        server.tick()
        self.assertEqual(server.current, {})
        self.assertFalse(server.unload_pending)

    def test_no_unload_backend_restarts(self):
        loaded()
        with patch.object(server.BACKEND, "no_unload", True), patch.object(server, "restart") as restart:
            server.request_unload()
        restart.assert_called_once()

    def test_idle_unload(self):
        settings.update({"idle_unload_min": 5})
        loaded()
        server.last_used = 1000.0
        server.tick(now=1299)
        self.assertEqual(server.current.get("id"), "m")
        server.ai_hook = lambda: True  # AI 작업 중이면 기다린다
        server.tick(now=1300)
        self.assertEqual(server.current.get("id"), "m")
        server.ai_hook = lambda: False
        server.tick(now=1300)
        self.assertEqual(server.current, {})
        loaded()
        settings.update({"idle_unload_min": 0})  # 끄기
        server.tick(now=99999)
        self.assertEqual(server.current.get("id"), "m")

    def test_idle_seconds(self):
        self.assertIsNone(server.idle_s())
        server.last_used = 100.0
        self.assertEqual(server.idle_s(now=130), 30)
        server.busy_hook = lambda: True
        self.assertEqual(server.idle_s(now=130), 0)


class WriteFailureTests(Base):
    def test_write_error_keeps_loop_alive(self):
        blocker = self.dir / "file"
        blocker.write_text("x")
        settings.path = blocker / "settings.json"  # 부모가 파일이라 쓸 수 없다
        with self.assertLogs("udally-link.settings", "ERROR"):
            settings.update({"profile": "accuracy"})
        self.assertEqual(settings.values["profile"], "accuracy")
        with patch.object(link, "call", return_value=(200, {"settings": {"profile": "throughput"},
                                                             "settings_at": "2999-01-01T00:00:00Z"})), \
                patch.object(server, "models_data", return_value=[]), patch.object(link, "codex_ready", return_value=None), \
                patch.object(link, "codex_device", return_value={}), self.assertLogs("udally-link.settings", "ERROR"):
            self.assertIsNone(link.Agent({"token": "t"}, sleep=lambda s: None).once())
        self.assertEqual(settings.values["profile"], "throughput")


class HeartbeatTests(Base):
    def test_without_file_sends_effective_values_and_null_time(self):
        sent = []
        settings._set({**settings.DEFAULTS, "profile": "throughput", "concurrency": 6})  # 환경변수 반영값
        with patch.object(link, "call", lambda *a, **k: sent.append(a[2]) or (200, {})), \
                patch.object(server, "models_data", return_value=[]), patch.object(link, "codex_ready", return_value=None), \
                patch.object(link, "codex_device", return_value={}):
            link.Agent({"token": "t"}, sleep=lambda s: None).once()
        self.assertEqual((sent[-1]["settings"]["profile"], sent[-1]["settings"]["concurrency"], sent[-1]["settings_at"]),
                         ("throughput", 6, None))

    def test_send_and_receive(self):
        sent, reply = [], {}

        def fake_call(method, p, body=None, token=None, url=None, timeout=30):
            sent.append(body)
            return 200, reply

        settings.update({"codex": False, "gpus": [1]})
        loaded()
        server.last_used = None
        with patch.object(link, "call", fake_call), patch.object(server, "models_data", return_value=[]), \
                patch.object(server, "all_gpus", return_value=GPUS), patch.object(link, "codex_ready", return_value=("c", [])), \
                patch.object(link, "codex_device", return_value={}):
            a = link.Agent({"token": "t", "url": "http://x"}, sleep=lambda s: None)
            self.assertIsNone(a.once())
            b = sent[-1]
            self.assertEqual((b["settings"], b["settings_at"]), (settings.saved, settings.at))
            self.assertEqual(b["codex"], 0)  # 설정에서 껐다
            d = b["device"]
            self.assertEqual([g["index"] for g in d["gpus"]], [0, 1])  # 설정과 무관하게 전부
            self.assertNotIn("free_mb", d["gpus"][0])
            self.assertEqual((d["loaded"], d["idle_s"], d["settings_ui"]), ("m", None, 1))
            reply.update(settings={"codex": True, "idle_unload_min": 30}, settings_at="2999-01-01T00:00:00Z", unload=True)
            a.once()
            self.assertEqual((settings.values["codex"], settings.values["idle_unload_min"]), (True, 30))
            self.assertEqual(settings.at, "2999-01-01T00:00:00Z")
            self.assertEqual(server.current, {})  # unload: true
            reply.clear()
            a.once()
            self.assertEqual((sent[-1]["codex"], sent[-1]["device"]["loaded"]), (1, None))
            a.job = SimpleNamespace(job={"id": 42})  # 작업 중이면 해제를 미룬다
            loaded()
            reply.update(unload=True)
            a.once()
            self.assertEqual(server.current.get("id"), "m")
            a.job = None
            server.tick()
            self.assertEqual(server.current, {})

    def test_codex_jobs_refused_when_off(self):
        settings.update({"codex": False})
        with self.assertRaises(link.AiFail) as e:
            link.AiJob({"id": 1, "backend": "codex"}, "t").ask()
        self.assertEqual(e.exception.code, "codex_missing")


class LocalWindowTests(Base):
    def setUp(self):
        super().setUp()
        self.addCleanup(settings.close_ui)
        p = patch.object(server, "all_gpus", return_value=GPUS)
        p.start()
        self.addCleanup(p.stop)

    def req(self, url, form=None):
        data = urllib.parse.urlencode(form, doseq=True).encode() if form is not None else None
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=5) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    def test_token_required_and_save(self):
        url = settings.open_ui()
        base, token = url.split("/?t=")
        self.assertTrue(base.startswith("http://127.0.0.1:"))
        st, body = self.req(url)
        self.assertEqual(st, 200)
        self.assertIn("&lt;b&gt;3060", body)  # GPU 이름은 이스케이프
        self.assertEqual(self.req(base + "/")[0], 403)
        self.assertEqual(self.req(base + "/?t=wrong")[0], 403)
        form = {"gpu": ["0", "1"], "prio_0": "2", "prio_1": "1", "gpu_mode": "first", "idle_unload_min": "15",
                "profile": "throughput", "concurrency": "", "cpu_fallback": "on"}
        self.assertEqual(self.req(base + "/save", {**form, "t": "wrong"})[0], 403)
        self.assertEqual(self.req(base + "/save", form)[0], 403)
        self.assertIsNone(settings.saved)
        st, body = self.req(base + "/save", {**form, "t": token})
        self.assertEqual(st, 200)  # 303 → 화면
        self.assertIn("저장했습니다", body)
        v = settings.values
        self.assertEqual((v["gpus"], v["gpu_mode"], v["idle_unload_min"], v["profile"], v["concurrency"], v["cpu_fallback"], v["codex"]),
                         ([1, 0], "first", 15, "throughput", None, True, False))
        self.assertIsNotNone(settings.at)
        self.req(base + "/save", {**form, "prio_0": "1", "prio_1": "2", "codex": "on", "t": token})
        self.assertEqual((settings.values["gpus"], settings.values["codex"]), (None, True))  # 전부·번호 순서 = 기본(null)
        settings.open_ui()  # 다시 열면 옛 토큰은 못 쓴다
        self.assertEqual(self.req(base + "/save", {**form, "t": token})[0], 403)

    def test_unload_button(self):
        url = settings.open_ui()
        base, token = url.split("/?t=")
        loaded()
        self.assertEqual(self.req(base + "/unload", {"t": "x"})[0], 403)
        self.assertEqual(server.current.get("id"), "m")
        _, body = self.req(base + "/unload", {"t": token})
        self.assertEqual(server.current, {})
        self.assertIn("VRAM 해제를 요청했습니다", body)


if __name__ == "__main__":
    unittest.main()
