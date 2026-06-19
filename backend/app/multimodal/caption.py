"""VLM keyframe captioning via Elastic Inference Service chat_completion (streaming).

EIS chat_completion endpoints only support the _stream variant (Server-Sent Events).
We consume the SSE stream, accumulate the content delta, and parse the JSON reply.
"""
from __future__ import annotations

import base64
import json
import os
import ssl
import urllib.request
from dataclasses import dataclass

_DEFAULT_INFERENCE_ID = ".anthropic-claude-4.5-haiku-chat_completion"
_DEFAULT_TIMEOUT = int(os.getenv("VLM_CAPTION_TIMEOUT_SECONDS", "30"))

_PROMPT = (
    "You are analysing a single keyframe extracted from a video clip. "
    "Reply with a JSON object (and nothing else) with exactly these two keys:\n"
    '  "title": a concise clip title of at most 8 words\n'
    '  "description": one sentence describing the visual content\n\n'
    "Reply with raw JSON only — no markdown, no code fences."
)


@dataclass
class ClipCaption:
    title: str
    description: str


def caption_keyframe(
    es_url: str,
    api_key: str,
    jpeg_bytes: bytes,
    inference_id: str = _DEFAULT_INFERENCE_ID,
    timeout: int = _DEFAULT_TIMEOUT,
) -> ClipCaption:
    """Send a JPEG keyframe to a VLM and return a title + description.

    Uses the EIS _stream endpoint and accumulates SSE content deltas.
    """
    b64 = base64.b64encode(jpeg_bytes).decode()
    data_uri = f"data:image/jpeg;base64,{b64}"

    payload = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _PROMPT},
                    {"type": "image_url", "image_url": {"url": data_uri}},
                ],
            }
        ]
    }

    url = f"{es_url.rstrip('/')}/_inference/chat_completion/{inference_id}/_stream"
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"ApiKey {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()

    accumulated = []
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8").rstrip("\n\r")
            if not line.startswith("data:"):
                continue
            data_str = line[len("data:"):].strip()
            if data_str in ("", "[DONE]"):
                continue
            try:
                chunk = json.loads(data_str)
            except json.JSONDecodeError:
                continue
            # OpenAI-compatible delta format
            for choice in chunk.get("choices", []):
                delta = choice.get("delta", {})
                content = delta.get("content", "")
                if isinstance(content, str):
                    accumulated.append(content)
                elif isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict):
                            accumulated.append(block.get("text", ""))

    full = "".join(accumulated).strip()
    full = full.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    parsed = json.loads(full)
    return ClipCaption(
        title=str(parsed.get("title", "")).strip(),
        description=str(parsed.get("description", "")).strip(),
    )
