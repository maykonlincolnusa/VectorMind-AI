from dataclasses import dataclass


@dataclass(slots=True)
class TextChunk:
    index: int
    text: str
    token_count: int


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[TextChunk]:
    words = text.split()
    if not words:
        return []

    safe_size = max(chunk_size, 50)
    safe_overlap = max(min(chunk_overlap, safe_size - 1), 0)
    step = safe_size - safe_overlap

    chunks: list[TextChunk] = []
    start = 0
    index = 0

    while start < len(words):
        window = words[start : start + safe_size]
        chunks.append(
            TextChunk(
                index=index,
                text=" ".join(window).strip(),
                token_count=len(window),
            )
        )
        index += 1
        start += step

    return chunks
