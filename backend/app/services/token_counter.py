"""Token counting for context pack sizing (approximate without tiktoken)."""


def count_tokens(text: str) -> int:
    """Rough cl100k-style estimate: ~4 chars per token."""
    if not text:
        return 0
    return max(1, len(text) // 4)
