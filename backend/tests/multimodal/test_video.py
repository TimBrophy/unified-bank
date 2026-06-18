"""Unit tests for VideoSplitter and related utilities.

Tests that require ffmpeg are skipped when it is not installed.
No external network calls are made in this file.
"""

import shutil
import tempfile
from pathlib import Path

import pytest

from app.multimodal.video import (
    FfmpegNotFoundError,
    SceneDetectNotFoundError,
    VideoClip,
    VideoSplitter,
    _require_ffmpeg,
    _resolve_source,
)


class TestVideoClipDataclass:
    def test_defaults(self, tmp_path):
        clip = VideoClip(path=tmp_path / "clip.mp4", start_sec=0.0, end_sec=30.0)
        assert clip.content_type == "video/mp4"
        assert clip.start_sec == 0.0
        assert clip.end_sec == 30.0

    def test_end_sec_none_for_whole_video(self, tmp_path):
        """end_sec=None signals 'to end of file' for the scene fallback case."""
        clip = VideoClip(path=tmp_path / "clip.mp4", start_sec=0.0, end_sec=None)
        assert clip.end_sec is None

    def test_custom_content_type(self, tmp_path):
        clip = VideoClip(
            path=tmp_path / "clip.webm",
            start_sec=10.0,
            end_sec=20.0,
            content_type="video/webm",
        )
        assert clip.content_type == "video/webm"


class TestResolveSource:
    def test_local_path_returned_as_path(self, tmp_path):
        local = tmp_path / "video.mp4"
        local.touch()
        with _resolve_source(local) as result:
            assert result == local

    def test_local_string_returned_as_path(self, tmp_path):
        local = tmp_path / "video.mp4"
        local.touch()
        with _resolve_source(str(local)) as result:
            assert result == local

    def test_non_url_string_treated_as_local_path(self):
        with _resolve_source("/tmp/some_file.mp4") as result:
            assert result == Path("/tmp/some_file.mp4")

    def test_url_temp_file_cleaned_up_after_context(self, monkeypatch, tmp_path):
        """Temp file written for a URL download must be deleted after the context exits."""
        fake_bytes = b"\x00" * 16

        def fake_download(url, **kwargs):
            return fake_bytes, "video/mp4"

        monkeypatch.setattr("app.multimodal.video.download_url", fake_download)

        captured_path: list[Path] = []
        with _resolve_source("https://example.com/video.mp4") as p:
            captured_path.append(p)
            assert p.exists()

        assert not captured_path[0].exists(), "Temp file should be deleted after context exit"


class TestRequireFfmpeg:
    def test_returns_path_when_ffmpeg_present(self):
        if not shutil.which("ffmpeg"):
            pytest.skip("ffmpeg not installed")
        path = _require_ffmpeg()
        assert "ffmpeg" in path

    def test_raises_when_ffmpeg_absent(self, monkeypatch):
        monkeypatch.setattr(shutil, "which", lambda _: None)
        with pytest.raises(FfmpegNotFoundError, match="ffmpeg not found"):
            _require_ffmpeg()


class TestVideoSplitterErrors:
    def test_split_fixed_raises_when_ffmpeg_absent(self, monkeypatch, tmp_path):
        monkeypatch.setattr(shutil, "which", lambda _: None)
        splitter = VideoSplitter()
        with pytest.raises(FfmpegNotFoundError):
            splitter.split_fixed(tmp_path / "fake.mp4")

    def test_extract_frame_raises_when_ffmpeg_absent(self, monkeypatch, tmp_path):
        monkeypatch.setattr(shutil, "which", lambda _: None)
        splitter = VideoSplitter()
        with pytest.raises(FfmpegNotFoundError):
            splitter.extract_frame(tmp_path / "fake.mp4")

    def test_split_scenes_raises_when_scenedetect_absent(self, monkeypatch, tmp_path):
        import builtins

        original_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "scenedetect":
                raise ImportError("scenedetect not installed")
            return original_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", mock_import)
        splitter = VideoSplitter()
        with pytest.raises(SceneDetectNotFoundError, match="PySceneDetect not installed"):
            splitter.split_scenes(tmp_path / "fake.mp4")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
class TestVideoSplitterWithFfmpeg:
    """Integration tests that run only when ffmpeg is available."""

    def test_split_fixed_on_real_file(self, tmp_path):
        """Create a tiny synthetic mp4 with ffmpeg and split it."""
        ffmpeg = shutil.which("ffmpeg")
        import subprocess

        # Generate a 6-second test video (3 colours, 2s each)
        source = tmp_path / "source.mp4"
        cmd = [
            ffmpeg, "-f", "lavfi",
            "-i", "color=c=red:s=64x64:d=6:r=1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-y", str(source),
        ]
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode != 0:
            pytest.skip("Could not generate test video with ffmpeg")

        splitter = VideoSplitter()
        clips = splitter.split_fixed(source, clip_duration_sec=2, output_dir=tmp_path / "clips")

        assert len(clips) >= 2
        for clip in clips:
            assert clip.path.exists()
            assert clip.path.stat().st_size > 0
            assert clip.content_type == "video/mp4"

    def test_extract_frame_returns_jpeg_bytes(self, tmp_path):
        ffmpeg = shutil.which("ffmpeg")
        import subprocess

        source = tmp_path / "source.mp4"
        cmd = [
            ffmpeg, "-f", "lavfi",
            "-i", "color=c=blue:s=64x64:d=3:r=1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-y", str(source),
        ]
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode != 0:
            pytest.skip("Could not generate test video with ffmpeg")

        splitter = VideoSplitter()
        frame = splitter.extract_frame(source, timestamp_sec=1.0)

        assert isinstance(frame, bytes)
        assert len(frame) > 0
        # JPEG magic bytes
        assert frame[:2] == b"\xff\xd8"
