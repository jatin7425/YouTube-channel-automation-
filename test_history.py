from datetime import date
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from history import Ledger, identity, next_episode, git
import mythology
import short


DAY = date(2026,12,29)


class HistoryTests(unittest.TestCase):
    def test_same_day_and_exhaustion(self):
        used = {}
        for _ in range(25):
            data = next_episode("rotate", DAY, "", used)
            self.assertNotIn(identity(data), used)
            used[identity(data)] = {}
        with self.assertRaises(SystemExit):
            next_episode("rotate", DAY, "", used)

    def test_pinned_or_rewritten_episode(self):
        data = mythology.episode("story", DAY, "Ra")
        key = identity(data)
        data["lines"] = ["different wording"]
        self.assertEqual(key, identity(data))
        with self.assertRaises(SystemExit):
            next_episode("story", DAY, "Ra", {key:{}})

    @patch.dict(os.environ, GITHUB_RUN_ID="42")
    def test_durable_reservation_and_race(self):
        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                git("init","-q","-b","shorts-history")
                Path("history.json").write_text('{"initial":{}}')
                git("add","history.json")
                git("-c","user.email=test@example.com","-c","user.name=test","commit","-qm","seed")
                git("clone","-q","--bare",".","local.git")
                git("remote","add","origin",str(Path(folder)/"local.git"))
                first, stale = Ledger(), Ledger()
                data = mythology.episode("rotate",DAY)
                first.reserve(data,"public")
                self.assertEqual(Ledger().entries[identity(data)]["status"],"pending")
                with self.assertRaises(subprocess.CalledProcessError):
                    stale.reserve(data,"public")
                first.complete(data,{"status":{"privacyStatus":"public"},"id":"video"})
                loaded = Ledger()
                self.assertEqual(loaded.entries[identity(data)]["video"],"video")
                with self.assertRaises(SystemExit):
                    loaded.reserve(mythology.episode("story",DAY),"public")
            finally:
                os.chdir(cwd)

    @patch("short.youtube_credentials",return_value={})
    @patch("short.post",return_value={"access_token":"fake"})
    @patch("short.Path.read_bytes",return_value=b"mp4")
    def test_failed_reservation_prevents_upload(self, read, post, creds):
        ledger = object.__new__(Ledger)
        data = mythology.episode("rotate",DAY)
        ledger.entries = {identity(data):{}}
        with self.assertRaises(SystemExit):
            short.upload(data,"public",ledger)
        post.assert_called_once()
