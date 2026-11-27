"""Automated unit & FastAPI integration tests for ClipForge Studio."""
from __future__ import annotations
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from app import captions, env_loader, ffutils, main, neon_clipper, skill_router  # noqa: E402


class EnvLoaderTests(unittest.TestCase):
    def test_env_local_overrides_dotenv_without_blank_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("TEST_A=from_env\nTEST_B=keep_me\n", encoding="utf-8")
            (root / ".env.local").write_text("TEST_A=from_local\nTEST_B=\n", encoding="utf-8")
            old_cands = env_loader.ENV_CANDIDATES
            try:
                env_loader.ENV_CANDIDATES = (root / ".env", root / "env.local", root / ".env.local")
                with patch.dict(os.environ, {}, clear=False):
                    os.environ.pop("TEST_A", None)
                    os.environ.pop("TEST_B", None)
                    loaded = env_loader.load_project_env(override=True)
                    self.assertEqual(loaded, [".env", ".env.local"])
                    self.assertEqual(os.environ.get("TEST_A"), "from_local")
                    self.assertEqual(os.environ.get("TEST_B"), "keep_me")
            finally:
                env_loader.ENV_CANDIDATES = old_cands


class SecurityAndPathTests(unittest.TestCase):
    def test_safe_id_rejects_traversal(self):
        self.assertEqual(ffutils.safe_id("abc_123-xyz"), "abc_123-xyz")
        with self.assertRaises(ValueError):
            ffutils.safe_id("../etc/passwd")
        with self.assertRaises(ValueError):
            ffutils.safe_id("a/b")

    def test_safe_data_path_prevents_escape(self):
        p = ffutils.safe_data_path("/media/motion/abc/final.mp4")
        self.assertTrue(str(p).startswith(str(ffutils.DATA)))
        with self.assertRaises(ValueError):
            ffutils.safe_data_path("/media/../../secret.txt")

    def test_validate_url_blocks_ytdlp_flags(self):
        self.assertEqual(ffutils.validate_url("https://youtu.be/dQw4w9WgXcQ"), "https://youtu.be/dQw4w9WgXcQ")
        with self.assertRaises(ValueError):
            ffutils.validate_url("--exec=calc")
        with self.assertRaises(ValueError):
            ffutils.validate_url("file:///etc/passwd")


class CaptionsAndMomentsTests(unittest.TestCase):
    def test_all_caption_presets_render_valid_ass(self):
        words = [{"w": "Wait", "s": 0.0, "e": 0.3}, {"w": "for", "s": 0.32, "e": 0.5}, {"w": "clutch", "s": 0.55, "e": 1.0}]
        for preset in ("timely", "bounce", "hormozi", "neon", "mrbeast", "hype", "pill", "oneword", "cine", "clean", "fire", "ice"):
            ass = captions.build_ass(words, style=preset, hook="CRAZY CLUTCH", hook_style="yellow")
            self.assertIn("[Events]", ass)
            self.assertIn("Dialogue:", ass)

    def test_detect_moments_uses_heatmap_and_avoids_overlap(self):
        import numpy as np
        rms = np.ones(120, dtype=np.float32) * 0.2
        rms[40:70] = 0.9
        words = [{"w": "word", "s": float(t), "e": float(t) + 0.4} for t in range(120)]
        hm = [{"start_time": 40.0, "end_time": 75.0, "value": 1.0}]
        moments = neon_clipper._detect_moments(rms, words, 120.0, count=2, min_len=20.0, max_len=35.0, heatmap=hm)
        self.assertGreaterEqual(len(moments), 1)
        if len(moments) == 2:
            self.assertLessEqual(moments[0]["end"], moments[1]["start"] + 0.01)


class FastAPIRoutesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(main.app)

    def test_health_and_jobs_and_audio_status(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["ok"])
        self.assertIn("env_files", body)

        rj = self.client.get("/api/jobs")
        self.assertEqual(rj.status_code, 200)
        self.assertIsInstance(rj.json(), list)

        ra = self.client.get("/api/audio/status")
        self.assertEqual(ra.status_code, 200)
        self.assertTrue(ra.json()["studio_denoise_ready"])

    def test_skill_router_returns_valid_frontend_tabs(self):
        for prompt in (
            "Turn a GTA gameplay video into 9:16 clips",
            "Create a whiteboard explainer reel on AI",
            "Build a dark keynote product launch reel",
        ):
            r = self.client.post("/api/skills/route", json={"prompt": prompt})
            self.assertEqual(r.status_code, 200)
            data = r.json()
            self.assertIn(data["action"]["tab"], {"clipper", "motion", "settings", "home"})

    def test_herk_cards_and_safezone_sheet(self):
        rc = self.client.get("/api/skills/herk/cards?limit=5")
        self.assertEqual(rc.status_code, 200)
        self.assertGreater(rc.json()["total"], 0)

        rs = self.client.post("/api/skills/captions/safezone-review", json={"caption_sample": "TEST"})
        self.assertEqual(rs.status_code, 200)
        self.assertTrue(rs.json()["ok"])

    def test_youtube_status_and_neon_validation(self):
        ry = self.client.get("/api/publish/youtube/status")
        self.assertEqual(ry.status_code, 200)
        self.assertIn("connected", ry.json())

        bad = self.client.post("/api/neon/jobs", data={"url": "--bad-flag"})
        self.assertEqual(bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
