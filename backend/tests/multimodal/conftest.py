"""Shared fixtures for multimodal tests."""

from pathlib import Path

import pytest


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: requires ELASTICSEARCH_URL and ELASTIC_API_KEY env vars",
    )


@pytest.fixture
def tmp_cache_dir(tmp_path):
    """Isolated cache directory for each test."""
    return tmp_path / "cache"


@pytest.fixture
def sample_bytes():
    """Minimal valid JPEG bytes (1x1 pixel)."""
    return (
        b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
        b"\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t"
        b"\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a"
        b"\x1f\x1e\x1d\x1a\x1c\x1c $.' \",#\x1c\x1c(7),01444\x1f'9=8"
        b"\x837\x02\x1b\x008\xc0\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
        b"\xff\xd9"
    )
