import json, sys, tempfile, unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(ENGINE))
import media_discovery as md


def fake_probe(kinds, duration="10.0"):
    def _p(path):
        return {"streams": [{"codec_type": k} for k in kinds], "format": {"duration": duration}}
    return _p


class MediaDiscoveryTests(unittest.TestCase):
    def test_score_audio_prefers_enhanced(self):
        self.assertGreater(md._score_audio("hasil-enhanced.wav")[0], md._score_audio("mystery.wav")[0])
        self.assertLess(md._score_audio("bgm-track.wav")[0], 0)

    def test_words_sidecar_pairing(self):
        with tempfile.TemporaryDirectory() as td:
            srt = Path(td) / "my transkrip.srt"
            srt.write_text("", encoding="utf-8")
            words = Path(td) / "my transkrip.words.json"
            words.write_text("[]", encoding="utf-8")
            self.assertEqual(md._words_path_for(srt), words)

    def test_single_video_detected(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "rec.mp4").write_bytes(b"x")
            orig = md._probe
            md._probe = fake_probe(["video", "audio"])
            try:
                found = md.discover(td)
                self.assertEqual(found["video"], "rec.mp4")
                self.assertTrue(found["has_embedded_audio"])
            finally:
                md._probe = orig

    def test_ambiguous_video_stops(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "a.mp4").write_bytes(b"x")
            (td / "b.mp4").write_bytes(b"x")
            orig = md._probe
            md._probe = fake_probe(["video"])
            try:
                with self.assertRaises(SystemExit):
                    md.discover(td)
            finally:
                md._probe = orig

    def test_override_resolves_ambiguity(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "a.mp4").write_bytes(b"x")
            (td / "b.mp4").write_bytes(b"x")
            (td / "hms_project.json").write_text(json.dumps({"video": "b.mp4"}), encoding="utf-8")
            orig = md._probe
            md._probe = fake_probe(["video"])
            try:
                found = md.discover(td)
                self.assertEqual(found["video"], "b.mp4")
                self.assertTrue(found["override_used"])
            finally:
                md._probe = orig

    def test_enhanced_audio_and_transcript_found(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "IMG_9.mp4").write_bytes(b"x")
            (td / "hasil-enhanced.wav").write_bytes(b"x")
            (td / "transkrip-final.srt").write_text("", encoding="utf-8")
            (td / "transkrip-final.words.json").write_text("[]", encoding="utf-8")
            orig = md._probe

            def _p(path):
                kinds = ["video", "audio"] if path.suffix.lower() == ".mp4" else ["audio"]
                return {"streams": [{"codec_type": k} for k in kinds], "format": {"duration": "10.0"}}
            md._probe = _p
            try:
                found = md.discover(td)
                self.assertEqual(found["video"], "IMG_9.mp4")
                self.assertEqual(found["enhanced_audio"], "hasil-enhanced.wav")
                self.assertEqual(found["transcript"], "transkrip-final.srt")
                self.assertEqual(found["words"], "transkrip-final.words.json")
                self.assertTrue(found["sync"]["within_tolerance"])
            finally:
                md._probe = orig


if __name__ == "__main__":
    unittest.main(verbosity=2)
