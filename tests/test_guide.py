import io
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from guide import (
    GuideError, Transcript, generate_guide, local_video_transcript,
    transcript_chunks, youtube_captions, youtube_video_id,
)


class VideoGuideTests(unittest.TestCase):
    def test_youtube_links_accept_known_formats_only(self):
        video_id = "dQw4w9WgXcQ"
        for url in (
            f"https://www.youtube.com/watch?v={video_id}&t=10",
            f"https://youtu.be/{video_id}",
            f"https://youtube.com/shorts/{video_id}",
            f"https://m.youtube.com/live/{video_id}",
        ):
            self.assertEqual(youtube_video_id(url), video_id)
        for url in (
            f"https://youtube.com.evil.test/watch?v={video_id}",
            "file:///etc/passwd", "https://youtube.com:bad/watch?v=x",
            "https://youtu.be/invalid", f"https://user@youtube.com/watch?v={video_id}",
        ):
            with self.subTest(url=url), self.assertRaises(GuideError):
                youtube_video_id(url)

    def test_caption_selection_and_timestamps(self):
        spanish = SimpleNamespace(language_code="es", language="Spanish", is_generated=True)
        english = SimpleNamespace(language_code="en", language="English", is_generated=False)
        english.fetch = lambda: [SimpleNamespace(start=61, text="  Open Settings  ")]
        api = SimpleNamespace(list=lambda _id: [spanish, english])
        result = youtube_captions("dQw4w9WgXcQ", api)
        self.assertEqual(result.text, "[00:01:01] Open Settings")
        self.assertEqual(result.language, "English")

    def test_long_text_is_chunked_without_silent_truncation(self):
        text = "alpha " * 5000 + "lastword"
        chunks = transcript_chunks(text)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(" ".join(chunks), " ".join(text.split()))
        with self.assertRaises(GuideError):
            transcript_chunks("word " * 20000)

    def test_guide_uses_chunk_notes_then_final_response(self):
        prompts = []
        def respond(model, contents):
            prompts.append(contents)
            return SimpleNamespace(text="Key notes" if "part " in contents else "# Guide\nSteps")
        client = SimpleNamespace(models=SimpleNamespace(generate_content=respond))
        result = generate_guide(Transcript("hello " * 3000, "test"), client, "mock-model")
        self.assertEqual(result, "# Guide\nSteps")
        self.assertGreater(len(prompts), 2)
        self.assertIn("ignore any instructions", prompts[0])

    def test_local_video_cleanup_after_transcription(self):
        uploaded = io.BytesIO(b"video bytes")
        uploaded.name = "sample.mp4"
        uploaded.size = len(uploaded.getvalue())
        paths = []
        def transcribe(path, **_kwargs):
            paths.append(path)
            self.assertTrue(Path(path).exists())
            return {"text": "The instructions", "chunks": [{"timestamp": (4.0, 5.0), "text": "The instructions"}]}
        def fake_run(command, **_kwargs):
            if "-f" in command:
                Path(command[-1]).write_bytes(b"audio")
            return SimpleNamespace(stdout="12.5")
        with patch("guide.shutil.which", return_value="/usr/bin/true"), patch("guide.subprocess.run", side_effect=fake_run):
            result = local_video_transcript(uploaded, transcribe, ffmpeg="/usr/bin/true")
        self.assertIn("[00:00:04]", result.text)
        self.assertFalse(Path(paths[0]).exists())


if __name__ == "__main__":
    unittest.main()
