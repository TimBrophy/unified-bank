"""Multimodal embedding library for PA Media.

Provides a unified interface for embedding text, images, video, and audio
via Jina V5 Omni on Elastic Inference Service (EIS).
"""

from .backfill import BackfillResult, BackfillRunner
from .cache import MediaBytesCache, VectorCache
from .embed import OmniEmbedder
from .video import FfmpegNotFoundError, SceneDetectNotFoundError, VideoClip, VideoSplitter

__all__ = [
    "OmniEmbedder",
    "VideoSplitter",
    "VideoClip",
    "BackfillRunner",
    "BackfillResult",
    "MediaBytesCache",
    "VectorCache",
    "FfmpegNotFoundError",
    "SceneDetectNotFoundError",
]
