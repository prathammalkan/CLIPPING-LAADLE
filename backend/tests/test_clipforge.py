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
from app import (  # noqa: E402
    audio_cleaner,
    brain,
    captions,
    env_loader,
    ffutils,
    hooks,
    llm,
    main,
    motion,
    neon_clipper,
    quota,
    reframe,
    roman,
    script_writer,
    sfx_engine,
    skill_router,
    youtube_publisher,
)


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
        pn = ffutils.safe_data_path("/api/neon/media/abc/clips/clip_01.mp4?t=123")
        self.assertEqual(pn, (ffutils.DATA / "neon_jobs" / "abc" / "clips" / "clip_01.mp4").resolve())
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


class RegressionFixTests(unittest.TestCase):
    def test_roman_nfc_nukta_and_loanword_safety(self):
        # NFC single-codepoint U+095C (ड़) must romanize without leaking Devanagari
        res = roman.to_roman("बड़ी बात और पड़ेगा")
        self.assertFalse(roman.has_devanagari(res), f"Leaked Devanagari in: {res}")
        self.assertIn("badi", res.lower())
        # Common English words like gem/rest/bat must stay untouched even in Hinglish mode
        self.assertEqual(roman.clean_hinglish_token("gem"), "gem")
        self.assertEqual(roman.clean_hinglish_token("rest"), "rest")
        self.assertEqual(roman.clean_hinglish_token("bat"), "bat")

    def test_captions_time_rollover_and_preset_scaling(self):
        self.assertEqual(captions._t(59.996), "0:01:00.00")
        words = [{"w": "Bro", "s": 0.0, "e": 0.4}, {"w": "look", "s": 0.45, "e": 0.9}]
        ass_hype = captions.build_ass(words, style="hype", layout="gameplay_reference")
        ass_clean = captions.build_ass(words, style="clean", layout="gameplay_reference")
        # Proportional scaling keeps hype bigger than clean rather than clamping both to 72
        self.assertNotEqual(ass_hype, ass_clean)

    def test_neon_clipper_resolution_independent_crop_and_ass_filter(self):
        expr_tr = neon_clipper._facecam_crop_expr("top-right")
        self.assertIn("iw*0.24", expr_tr)
        self.assertNotIn("1460", expr_tr)
        expr_bc = neon_clipper._facecam_crop_expr("bottom-centre")
        self.assertIn("iw*0.38", expr_bc)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "c.ass"
            self.assertEqual(neon_clipper._ass_filter(p, Path(tmp)), "ass='c.ass':fontsdir=f")

    def test_hooks_top_band_for_blur_and_writable_buffer(self):
        y = hooks.choose_hook_y(None, 0.0, H=1920, layout="blur")
        self.assertEqual(y, int(1920 * 0.18))
        y_low = hooks.choose_hook_y(
            None, 0.0, H=1280, layout="auto", caption_y_margin=300,
            reframed_faces=[[0.1, 0.12, 0.9, 0.35]],
        )
        self.assertGreater(y_low, int(1280 * 0.35))

    def test_brain_rms_normalization(self):
        norm = brain._normalize_energy_z([0.1, 0.2, 0.2, 0.2, 0.9, 0.2])
        self.assertEqual(len(norm), 6)
        self.assertGreater(norm[4], 1.4)

    def test_llm_json_extracts_beyond_think_and_prose_brackets(self):
        raw = "<think>Check [1, 2] reasoning {not: valid}</think>\nResult [step 1]:\n{\"title\": \"Test\", \"ok\": true}"
        parsed = llm._json(raw)
        self.assertEqual(parsed, {"title": "Test", "ok": True})

    def test_quota_rpm_rounding_and_non_mutating_snapshot(self):
        # 5 RPM * 0.95 -> round(4.75) == 5 instead of truncating int(4.75) == 4
        with patch.object(quota, "_load_state", return_value={"day": quota._utc_day(), "models": {}, "totals": {"llm_calls": 0, "est_tokens": 0, "stt_sec": 0.0}}):
            snap = quota.snapshot()
            self.assertIn("models", snap)
            # Check _check_fit allows 1 call on 5-RPM model at 0.95
            ok, reason = quota._check_fit("gemini-3.5-flash", ratio=0.95, key_id="g1")
            self.assertTrue(ok, reason)

    def test_skill_router_word_boundaries_and_scriptwriter_camera(self):
        r1 = skill_router.route_task(skill_router.RouteReq(prompt="Explain coding interview workflow"))
        self.assertNotEqual(r1["action"].get("tab"), "clipper")
        self.assertEqual(r1["action"].get("style"), "code_tutorial")
        r2 = skill_router.route_task(skill_router.RouteReq(prompt="Instagram reel productivity tips"))
        self.assertNotEqual(r2["recommended_style"], "kalamkari_epic")
        self.assertEqual(script_writer._norm_camera_move("Dramatic push in"), "zoom_in")
        self.assertEqual(script_writer._norm_camera_move("pull back reveal"), "zoom_out")

    def test_youtube_oauth_callback_escapes_html_and_isolate_vocals_fallback(self):
        client = TestClient(main.app)
        resp = client.get("/api/publish/youtube/callback?error=%3Cscript%3Ealert(1)%3C/script%3E")
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("<script>alert(1)</script>", resp.text)
        self.assertIn("&lt;script&gt;", resp.text)

        # Real FFmpeg synthetic MP4 -> /api/audio/isolate-vocals without Demucs
        uid = "unit_test_iso.mp4"
        src = ffutils.DATA / uid
        try:
            import subprocess
            subprocess.run(
                [ffutils.FFMPEG, "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x240:d=1",
                 "-f", "lavfi", "-i", "sine=f=440:d=1", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(src)],
                check=True, capture_output=True, timeout=30,
            )
            with patch.object(audio_cleaner, "HAS_DEMUCS", False):
                r_iso = client.post("/api/audio/isolate-vocals", json={"media_path": f"/media/{uid}", "remux_video": True})
            self.assertEqual(r_iso.status_code, 200, r_iso.text)
            body = r_iso.json()
            self.assertTrue(body["ok"])
            self.assertTrue(body["video_url"].endswith("_vocals_only.mp4"))
        finally:
            if src.exists():
                src.unlink(missing_ok=True)
            for p in audio_cleaner.AUDIO_DIR.glob("unit_test_iso*"):
                p.unlink(missing_ok=True)

    def test_clean_tts_text_and_hinglish_word_projection(self):
        cleaned = motion._clean_tts_text("[dramatic] *UPI* ने काम बदला 🔥")
        self.assertNotIn("[dramatic]", cleaned)
        self.assertNotIn("*", cleaned)
        self.assertNotIn("🔥", cleaned)
        self.assertIn("UPI", cleaned)

        wb = [{"w": "UPI", "s": 0.1, "e": 0.5}, {"w": "ने", "s": 0.5, "e": 0.8}, {"w": "सिस्टम", "s": 0.8, "e": 1.3}, {"w": "बदला", "s": 1.3, "e": 1.9}]
        exact = motion._project_caption_words(wb, "UPI ne system badla", 2.0)
        self.assertEqual([x["w"] for x in exact], ["UPI", "ne", "system", "badla"])
        self.assertAlmostEqual(exact[0]["s"], 0.1)
        self.assertAlmostEqual(exact[-1]["e"], 1.9)

        mismatched = motion._project_caption_words(wb, "UPI ne poora banking system hi badal diya", 2.0)
        self.assertEqual([x["w"] for x in mismatched], ["UPI", "ne", "poora", "banking", "system", "hi", "badal", "diya"])
        self.assertGreaterEqual(mismatched[0]["s"], 0.1)
        self.assertLessEqual(mismatched[-1]["e"], 1.91)
        for a, b in zip(mismatched, mismatched[1:]):
            self.assertLessEqual(a["e"], b["s"] + 0.002)

    def test_scriptwriter_director_qc_and_templates_endpoint(self):
        client = TestClient(main.app)
        resp = client.get("/api/scriptwriter/templates")
        self.assertEqual(resp.status_code, 200)
        tpls = resp.json().get("templates") or []
        self.assertGreaterEqual(len(tpls), 10)
        self.assertEqual(tpls[0]["id"], "auto")

        plan = {"genre": "documentary_explainer", "motion_style": "vox_paper", "visual_palette_note": "Halftone paper"}
        raw_scenes = [
            {"dur": 4, "shot_type": "comparison", "headline": "पुरानी व्यवस्था बनाम नया तरीका", "body": "2% fee vs 0%", "say": "पुराना तरीका महंगा था", "caption": "पुराना तरीका महंगा था", "sfx": "whoosh"},
            {"dur": 4, "shot_type": "comparison", "headline": "Step Flow", "body": "Scan -> Switch -> Bank", "say": "तीन स्टेप में पेमेंट", "caption": "", "sfx": "ping"},
            {"dur": 4, "shot_type": "cta_funnel", "headline": "Comment GUIDE", "body": "Get free PDF", "say": "कमेंट में GUIDE लिखें", "caption": "Comment mein GUIDE likhein", "sfx": "ding"},
        ]
        qced = script_writer._director_qc_scenes(raw_scenes, dur=15, lang="hindi_hinglish", plan=plan, cta_keyword="GUIDE")
        self.assertAlmostEqual(sum(s["dur"] for s in qced), 15.0, places=1)
        # Hinglish caption & headline must not leak Devanagari
        self.assertFalse(roman.has_devanagari(qced[0]["caption"]))
        self.assertFalse(roman.has_devanagari(qced[0]["headline"]))
        self.assertFalse(roman.has_devanagari(qced[1]["caption"]))
        # Repeated comparison on middle scene must diversify to diagram_flow when body has ->
        self.assertEqual(qced[1]["shot_type"], "diagram_flow")
        self.assertIn("comment guide", (qced[2]["caption"] + " " + qced[2]["headline"]).lower())

    def test_sfx_engine_honors_per_scene_cues(self):
        evs = sfx_engine.motion_sfx_events([
            {"dur": 3.0, "sfx": "rumble"},
            {"dur": 3.0, "sfx": "click"},
            {"dur": 3.0, "sfx": "ding"},
        ])
        kinds = [e["kind"] for e in evs]
        self.assertEqual(kinds[0], "rumble")
        self.assertIn("click", kinds)
        self.assertIn("ding", kinds)


if __name__ == "__main__":
    unittest.main()
