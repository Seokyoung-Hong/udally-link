# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""업데이트 검사: 새 버전 판별·작업 중 대기·거듭 실패·스킬 받기·설정 창 버튼.
실행: uv run --no-project --with "faster-whisper>=1.1,<2" --with "av<17" --with fastapi,psutil,python-multipart python test_updater.py"""

import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

os.environ["LINK_DEVICE"] = "cpu"
os.environ["LINK_LOG_FILE"] = ""
import server
import settings
import settings_page
import updater

OLD, NEW = "a" * 40, "b" * 40


def bundle(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    return buf.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        settings.path = self.home / "settings.json"
        updater.url, updater.latest, updater.skills_latest = "https://u.test", None, None
        updater.error, updater.pending = "", ""
        self.files = {"udally/scripts/udally.py": "new", "udally-pr/SKILL.md": "pr", "../evil.py": "x", "other/a": "x"}
        self.script = f"$Version = '0.1.0'\n$Commit = '{NEW}'\n"
        want = Path(tempfile.mkdtemp())
        for n in ("udally/scripts/udally.py", "udally-pr/SKILL.md"):
            (want / n).parent.mkdir(parents=True, exist_ok=True)
            (want / n).write_text(self.files[n])
        self.version = updater.skills_version(want)
        for target, value in (("installed", lambda: OLD), ("supported", lambda: True), ("_get", self.get),
                              ("launch", self.launch)):
            p = patch.object(updater, target, value)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(Path, "home", return_value=self.home)
        p.start()
        self.addCleanup(p.stop)
        self.launched = 0

    def get(self, path):
        return {"/link/install.ps1": self.script.encode(), "/skills/version": json.dumps({"version": self.version}).encode(),
                "/skills/udally-skills.zip": bundle(self.files)}[path]

    def launch(self):
        self.launched += 1

    def install_skill(self, root=".claude/skills"):
        f = self.home / root / "udally/scripts/udally.py"
        f.parent.mkdir(parents=True)
        f.write_text("old")
        return f


class AppTests(Base):
    def test_auto_waits_until_idle(self):
        stopped = []
        updater.auto_step()
        self.assertTrue(updater.pending)
        self.assertFalse(updater.step(lambda: False, lambda: stopped.append(1)))
        self.assertEqual(self.launched, 0)
        self.assertTrue(updater.step(lambda: True, lambda: stopped.append(1)))
        self.assertEqual((self.launched, stopped), (1, [1]))

    def test_same_version_and_auto_off(self):
        updater.remember(auto=False)
        updater.auto_step()
        self.assertTrue(updater.available())  # 확인은 하되
        self.assertFalse(updater.pending)  # 저절로 하지 않는다
        updater.request()
        self.assertTrue(updater.pending)
        updater.pending = ""
        self.script = self.script.replace(NEW, OLD)
        updater.check()
        updater.request()
        self.assertFalse(updater.pending)

    def test_turning_auto_off_cancels_only_automatic(self):
        updater.auto_step()
        updater.set_auto(False)
        self.assertFalse(updater.pending)
        updater.request()
        updater.set_auto(False)
        self.assertTrue(updater.pending)

    def test_gives_up_after_repeated_failures(self):
        for _ in range(updater.MAX_TRIES):
            updater.auto_step()
            self.assertTrue(updater.step(lambda: True, lambda: None))
        updater.auto_step()
        self.assertFalse(updater.pending)
        self.assertIn("마치지 못했습니다", updater.status()["error"])

    def test_bad_script_is_an_error_not_an_update(self):
        self.script = "<html>"
        updater.auto_step()
        self.assertFalse(updater.pending)
        self.assertTrue(updater.error)

    def test_helper_env_keeps_options(self):
        with patch("backends._install_options", return_value={"LINK_DEVICE": "cpu", "LINK_NAME": "pc", "X": "no"}):
            env = updater.helper_env()
        self.assertEqual((env["LINK_NAME"], env["UDALLY_GPU"], env["UDALLY_INSTALL_MODE"]), ("pc", "cpu", "auto"))
        self.assertNotIn("X", env)


class SkillTests(Base):
    def test_only_installed_places_are_updated(self):
        self.script = self.script.replace(NEW, OLD)
        f = self.install_skill()
        updater.auto_step()
        self.assertEqual(f.read_text(), "new")
        self.assertTrue((self.home / ".claude/skills/udally-pr/SKILL.md").is_file())
        self.assertFalse((self.home / ".claude/skills/other").exists())
        self.assertFalse((self.home / ".claude/evil.py").exists())
        self.assertFalse((self.home / ".codex").exists())
        self.assertEqual(updater.stale_skills(), [])
        f.write_text("내가 고침", encoding="utf-8")
        updater.auto_step()
        self.assertEqual(f.read_text(encoding="utf-8"), "내가 고침")  # 다음 버전이 나오기 전에는 덮지 않는다

    def test_no_skills_no_request(self):
        updater.check()
        self.assertIsNone(updater.skills_latest)


class PageTests(Base):
    def test_update_section(self):
        self.addCleanup(server.current.clear)
        html = settings_page.page("", "T")
        self.assertIn('name="auto_update" checked', html)
        self.assertNotIn("지금 업데이트", html)
        updater.check()
        self.assertIn("지금 업데이트", settings_page.page("checked", "T"))
        with patch.object(updater, "supported", lambda: False):
            html = settings_page.page("", "T")
        self.assertNotIn("auto_update", html)
        self.assertIn("설치 명령을 다시 실행하면", html)


if __name__ == "__main__":
    unittest.main()
