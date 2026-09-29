"""Split evidence into overlapping chunks without cutting words."""

import re
from typing import Any

from rag.settings import CHUNK_OVERLAP_TOKENS, MAX_EMBEDDING_TOKENS


def chunk_text(
    text: str,
    tokenizer: Any,
    max_tokens: int = MAX_EMBEDDING_TOKENS,
    overlap: int = CHUNK_OVERLAP_TOKENS,
) -> list[str]:
    """Preserve whole words and enforce the limit including special tokens."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Evidence must be a non-empty string.")

    special_tokens = tokenizer.num_special_tokens_to_add(pair=False)
    content_limit = max_tokens - special_tokens

    if content_limit <= 0 or not 0 <= overlap < content_limit:
        raise ValueError("Invalid token limit or overlap.")

    spans = list(re.finditer(r"\S+", text))
    words = [match.group() for match in spans]

    encoded = tokenizer(
        words,
        add_special_tokens=False,
        truncation=False,
        return_attention_mask=False,
        return_token_type_ids=False,
        verbose=False,
    )
    # Per-word counts guide packing; each final chunk is checked separately.
    sizes = [max(1, len(ids)) for ids in encoded["input_ids"]]

    def extract(start: int, end: int) -> str:
        return text[spans[start].start() : spans[end - 1].end()]

    def token_count(value: str) -> int:
        return len(
            tokenizer(
                value,
                add_special_tokens=True,
                truncation=False,
                verbose=False,
            )["input_ids"]
        )

    chunks = []
    start = 0

    while start < len(words):
        end = start
        estimated_tokens = 0

        while end < len(words):
            if estimated_tokens + sizes[end] > content_limit:
                break
            estimated_tokens += sizes[end]
            end += 1

        # Always examine at least one word.
        end = max(start + 1, end)

        while end > start:
            chunk = extract(start, end)
            if token_count(chunk) <= max_tokens:
                break
            end -= 1
        else:
            raise ValueError(
                f"A single word at character {spans[start].start()} "
                "exceeds the token limit; inspect the source text."
            )

        chunks.append(chunk)

        if end == len(words):
            break

        # Retain whole words near the requested overlap.
        # Advancing at least one word prevents an infinite loop.
        next_start = end
        overlap_tokens = 0

        while next_start > start + 1:
            previous_size = sizes[next_start - 1]
            if overlap_tokens + previous_size > overlap:
                break
            overlap_tokens += previous_size
            next_start -= 1

        start = next_start

    return chunks
