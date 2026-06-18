"""Tests for the download utility.

Error-path tests use real network calls to known-bad URLs to verify retry
behaviour and error propagation without mocking.
"""

import urllib.error
import urllib.request

import pytest

from app.multimodal.download import MediaDownloadError, download_url


class TestDownloadUrl:
    def test_raises_media_download_error_on_bad_host(self):
        """Connecting to a non-existent host should raise MediaDownloadError after retries."""
        with pytest.raises(MediaDownloadError, match="download_url failed"):
            download_url("https://this-host-does-not-exist-pa-media-test.invalid/file.jpg", retries=1)

    def test_raises_media_download_error_on_404(self):
        """A 404 response should raise MediaDownloadError."""
        with pytest.raises(MediaDownloadError):
            # httpstat.us returns the status code as its response — reliable test endpoint
            download_url("https://httpstat.us/404", retries=0)

    def test_raises_media_download_error_on_500(self):
        with pytest.raises(MediaDownloadError):
            download_url("https://httpstat.us/500", retries=0)

    def test_error_message_includes_url(self):
        url = "https://this-host-does-not-exist-pa-media-test.invalid/img.jpg"
        with pytest.raises(MediaDownloadError) as exc_info:
            download_url(url, retries=0)
        assert url in str(exc_info.value)

    def test_returns_tuple_of_bytes_and_content_type(self):
        """Happy path: a real publicly accessible image."""
        raw, ct = download_url("https://images.unsplash.com/photo-1542838132-92c53300491e?w=100")
        assert isinstance(raw, bytes)
        assert len(raw) > 0
        assert isinstance(ct, str)
        assert "image" in ct or ct == "application/octet-stream"

    def test_retries_zero_means_one_attempt(self, monkeypatch):
        """retries=0 should make exactly one HTTP attempt then raise."""
        call_count = 0

        def fake_urlopen(req, context=None, timeout=None):
            nonlocal call_count
            call_count += 1
            raise urllib.error.URLError("simulated failure")

        monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
        with pytest.raises(MediaDownloadError):
            download_url("https://example.com/test.jpg", retries=0)
        assert call_count == 1

    def test_retries_two_means_three_attempts(self, monkeypatch):
        """retries=2 should make 3 total HTTP attempts before giving up."""
        call_count = 0

        def fake_urlopen(req, context=None, timeout=None):
            nonlocal call_count
            call_count += 1
            raise urllib.error.URLError("simulated failure")

        monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
        with pytest.raises(MediaDownloadError, match="3 attempts"):
            download_url("https://example.com/test.jpg", retries=2)
        assert call_count == 3
