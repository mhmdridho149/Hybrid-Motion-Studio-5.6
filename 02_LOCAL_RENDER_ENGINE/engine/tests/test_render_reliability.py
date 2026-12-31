"""Regression tests for render failure handling and local FFmpeg capability."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))


class RenderReliabilityTests(unittest.TestCase):
    def test_audio_discovery_ambiguity_is_not_silently_ignored(self):
        import audio_engine
        with patch("media_discovery.discover", side_effect=SystemExit("ambiguous audio")):
            with self.assertRaisesRegex(SystemExit, "ambiguous audio"):
                audio_engine.cari_vo(Path("."), "demo", {"audio": {"vo_clean_file": "auto"}})

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe not installed")
    def test_ffmpeg_encode_and_ffprobe_validation_smoke(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "smoke.mp4"
            command = [
                shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=c=black:s=320x568:r=30:d=1",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-shortest", str(output),
            ]
            subprocess.run(command, check=True, capture_output=True, timeout=60)
            probe = subprocess.run(
                [shutil.which("ffprobe"), "-v", "error", "-show_entries", "format=duration,size",
                 "-of", "json", str(output)],
                check=True, capture_output=True, text=True, timeout=30,
            )
            self.assertGreater(output.stat().st_size, 1024)
            self.assertGreater(float(__import__("json").loads(probe.stdout)["format"]["duration"]), 0.9)

    def test_renderer_cleanup_is_guarded(self):
        source = (SCRIPTS / "web_renderer.py").read_text(encoding="utf-8")
        self.assertIn("finally:", source)
        self.assertIn("dec.wait(timeout=10)", source)
        self.assertIn("self.b = None", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
