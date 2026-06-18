"""
URL download with retry.

Uses stdlib only — no third-party dependencies.
"""

from __future__ import annotations

import mimetypes
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request


class MediaDownloadError(Exception):
    pass


_DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (pa-media/multimodal-lib)",
}

_RETRIES = 3
_BACKOFF_SEC = 2.0


def download_url(
    url: str,
    timeout: int = 60,
    headers: dict[str, str] | None = None,
    retries: int = _RETRIES,
) -> tuple[bytes, str]:
    """Download a URL and return (raw_bytes, content_type).

    Retries up to `retries` times with 2s backoff on transient failures.
    Raises MediaDownloadError on permanent failure.
    """
    merged_headers = {**_DEFAULT_HEADERS, **(headers or {})}
    req = urllib.request.Request(url, headers=merged_headers)
    ctx = ssl.create_default_context()

    last_exc: Exception | None = None
    attempts = retries + 1  # retries=0 → 1 attempt, retries=3 → 4 total
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
                content_type = resp.headers.get_content_type() or content_type_from_url(url)
                raw = resp.read()
                return raw, content_type
        except urllib.error.HTTPError as exc:
            # 4xx errors are not retryable.
            if 400 <= exc.code < 500:
                raise MediaDownloadError(f"download_url failed HTTP {exc.code}: {url}") from exc
            last_exc = exc
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            last_exc = exc

        if attempt < attempts - 1:
            time.sleep(_BACKOFF_SEC)

    raise MediaDownloadError(f"download_url failed after {attempts} attempts: {url}") from last_exc


def content_type_from_url(url: str) -> str:
    """Guess MIME type from the URL path extension. Falls back to application/octet-stream."""
    path = urllib.parse.urlparse(url).path
    guessed, _ = mimetypes.guess_type(path)
    return guessed or "application/octet-stream"
