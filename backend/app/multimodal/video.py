"""
Video splitting utilities for multimodal embedding.

Two strategies:

  VideoSplitter.split_fixed()   — ffmpeg subprocess, fixed-duration clips.
      Best for: music videos, sports, entertainment, uniform content where
      scene boundaries don't matter. Predictable output count.

  VideoSplitter.split_scenes()  — PySceneDetect (optional dependency, >=0.6).
      Best for: news packages, documentaries, interview footage where each
      shot is semantically distinct. Clips align with visual cut points.

ffmpeg is required for split_fixed() and extract_frame().
PySceneDetect (pip install 'scenedetect[opencv]>=0.6') is required for split_scenes().
Both are checked at call time — not at import time.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Generator

from .download import download_url


class FfmpegNotFoundError(RuntimeError):
    pass


class SceneDetectNotFoundError(RuntimeError):
    pass


@dataclass
class VideoClip:
    path: Path
    start_sec: float
    end_sec: float | None  # None means "to end of video" (whole-clip fallback)
    content_type: str = field(default="video/mp4")


def _require_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise FfmpegNotFoundError(
            "ffmpeg not found. Install it with: brew install ffmpeg  OR  apt-get install ffmpeg"
        )
    return ffmpeg


@contextmanager
def _resolve_source(source: str | Path) -> Generator[Path, None, None]:
    """Context manager: if source is a URL, download to a temp file and clean up on exit."""
    src = str(source)
    if src.startswith("http://") or src.startswith("https://"):
        raw, content_type = download_url(src)
        suffix = ".mp4"
        if "webm" in content_type:
            suffix = ".webm"
        elif "avi" in content_type:
            suffix = ".avi"
        tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        tmp.write(raw)
        tmp.close()
        tmp_path = Path(tmp.name)
        try:
            yield tmp_path
        finally:
            tmp_path.unlink(missing_ok=True)
    else:
        yield Path(source)


class VideoSplitter:
    """Split video files into clips for per-clip embedding."""

    def split_fixed(
        self,
        source: str | Path,
        clip_duration_sec: int = 30,
        output_dir: str | Path | None = None,
    ) -> list[VideoClip]:
        """Split video into fixed-duration clips using ffmpeg.

        Args:
            source: Local path or URL to the video file.
            clip_duration_sec: Length of each clip in seconds (default 30).
                Omni processes up to 32 frames per clip — longer clips lose detail.
            output_dir: Where to write clips. Defaults to a new temp directory.

        Returns:
            List of VideoClip dataclasses in temporal order.
        """
        ffmpeg = _require_ffmpeg()
        with _resolve_source(source) as src_path:
            out_dir = Path(output_dir) if output_dir else Path(tempfile.mkdtemp(prefix="pa_clips_"))
            out_dir.mkdir(parents=True, exist_ok=True)

            pattern = str(out_dir / "clip_%04d.mp4")
            cmd = [
                ffmpeg, "-i", str(src_path),
                "-c", "copy",
                "-map", "0",
                "-segment_time", str(clip_duration_sec),
                "-f", "segment",
                "-reset_timestamps", "1",
                pattern,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise RuntimeError(f"ffmpeg failed:\n{result.stderr[-1000:]}")

            clips: list[VideoClip] = []
            for idx, clip_path in enumerate(sorted(out_dir.glob("clip_*.mp4"))):
                start = idx * clip_duration_sec
                clips.append(VideoClip(
                    path=clip_path,
                    start_sec=float(start),
                    end_sec=float(start + clip_duration_sec),
                    content_type="video/mp4",
                ))
            return clips

    def split_scenes(
        self,
        source: str | Path,
        threshold: float = 27.0,
        min_scene_len_sec: float = 2.0,
        output_dir: str | Path | None = None,
    ) -> list[VideoClip]:
        """Split video at scene cut points using PySceneDetect (>=0.6).

        Args:
            source: Local path or URL to the video file.
            threshold: Content detector threshold (lower = more sensitive, default 27.0).
            min_scene_len_sec: Ignore scenes shorter than this (default 2.0s).
            output_dir: Where to write clips. Defaults to a new temp directory.

        Returns:
            List of VideoClip dataclasses, one per detected scene.
            When no scenes are detected, returns a single clip covering the whole video
            with end_sec=None (meaning "to end of file").

        Raises:
            SceneDetectNotFoundError: If scenedetect >=0.6 is not installed.
        """
        try:
            from scenedetect import ContentDetector, SceneManager
            from scenedetect.video_splitter import split_video_ffmpeg
            # Try v0.6+ API first; fall back to v0.5 VideoManager if unavailable.
            try:
                from scenedetect import open_video as _sd_open_video
                _use_new_api = True
            except ImportError:
                from scenedetect import VideoManager as _sd_VideoManager  # type: ignore[no-redef]
                _use_new_api = False
        except ImportError as exc:
            raise SceneDetectNotFoundError(
                "PySceneDetect not installed. Run: pip install 'scenedetect[opencv]>=0.6'"
            ) from exc

        _require_ffmpeg()
        with _resolve_source(source) as src_path:
            out_dir = Path(output_dir) if output_dir else Path(tempfile.mkdtemp(prefix="pa_scenes_"))
            out_dir.mkdir(parents=True, exist_ok=True)

            scene_manager = SceneManager()

            if _use_new_api:
                video = _sd_open_video(str(src_path))
                fps = video.frame_rate
                min_scene_frames = max(1, int(min_scene_len_sec * fps))
                scene_manager.add_detector(ContentDetector(threshold=threshold, min_scene_len=min_scene_frames))
                scene_manager.detect_scenes(video)
            else:
                video_manager = _sd_VideoManager([str(src_path)])  # type: ignore[name-defined]
                fps = video_manager.get_framerate()
                min_scene_frames = max(1, int(min_scene_len_sec * fps))
                scene_manager.add_detector(ContentDetector(threshold=threshold, min_scene_len=min_scene_frames))
                video_manager.set_downscale_factor()
                video_manager.start()
                scene_manager.detect_scenes(frame_source=video_manager)
                video_manager.release()

            scene_list = scene_manager.get_scene_list()

            if not scene_list:
                # Treat the whole video as one clip; end_sec=None means "to end of file".
                return [VideoClip(path=src_path, start_sec=0.0, end_sec=None)]

            split_video_ffmpeg(str(src_path), scene_list, output_dir=str(out_dir), show_progress=False)

            clips: list[VideoClip] = []
            for idx, (start_tc, end_tc) in enumerate(scene_list):
                candidate = out_dir / f"{src_path.stem}-Scene-{idx + 1:03d}.mp4"
                if not candidate.exists():
                    matches = sorted(out_dir.glob(f"*Scene-{idx + 1:03d}*.mp4"))
                    candidate = matches[0] if matches else src_path
                clips.append(VideoClip(
                    path=candidate,
                    start_sec=start_tc.get_seconds(),
                    end_sec=end_tc.get_seconds(),
                    content_type="video/mp4",
                ))
            return clips

    def extract_frame(self, source: str | Path, timestamp_sec: float = 1.0) -> bytes:
        """Extract a single JPEG frame at the given timestamp using ffmpeg.

        Useful for generating thumbnail images for video docs.

        Returns raw JPEG bytes.
        """
        ffmpeg = _require_ffmpeg()
        with _resolve_source(source) as src_path:
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp_path = tmp.name
            try:
                cmd = [
                    ffmpeg, "-ss", str(timestamp_sec),
                    "-i", str(src_path),
                    "-frames:v", "1",
                    "-q:v", "2",
                    "-y", tmp_path,
                ]
                result = subprocess.run(cmd, capture_output=True)
                if result.returncode != 0:
                    raise RuntimeError(f"ffmpeg frame extraction failed:\n{result.stderr.decode()[-500:]}")
                return Path(tmp_path).read_bytes()
            finally:
                Path(tmp_path).unlink(missing_ok=True)
