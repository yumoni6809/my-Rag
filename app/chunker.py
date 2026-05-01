import re

from app import config
from app.utils import chunk_id


_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)", re.MULTILINE)


def chunk_text(parsed: dict) -> list[dict]:
    text = parsed["text"]
    title = parsed["title"]
    source_path = parsed["source_path"]
    tags = parsed.get("tags", [])
    fm = parsed.get("frontmatter", {})
    doc_type = fm.get("type", "")

    sections = _split_by_headings(text)
    if not sections:
        sections = [{"heading": title, "content": text}]

    chunks: list[dict] = []
    chunk_index = 0

    for section in sections:
        content = section["content"].strip()
        if not content:
            continue

        pieces = _split_by_size(content, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        for piece in pieces:
            cid = chunk_id(source_path, chunk_index, piece)
            chunks.append(
                {
                    "id": cid,
                    "text": piece,
                    "metadata": {
                        "source_path": source_path,
                        "title": title,
                        "heading": section["heading"],
                        "tags": tags,
                        "type": doc_type,
                        "chunk_index": chunk_index,
                    },
                }
            )
            chunk_index += 1

    return chunks


def _split_by_headings(text: str) -> list[dict]:
    parts: list[dict] = []
    current_heading = ""
    current_lines: list[str] = []

    for line in text.split("\n"):
        m = re.match(r"^(#{1,6})\s+(.+)", line)
        if m:
            if current_lines:
                parts.append(
                    {
                        "heading": current_heading,
                        "content": "\n".join(current_lines),
                    }
                )
            current_heading = m.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        parts.append(
            {
                "heading": current_heading,
                "content": "\n".join(current_lines),
            }
        )

    return parts


def _split_by_size(text: str, size: int, overlap: int) -> list[str]:
    if len(text) <= size:
        return [text]

    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = start + size
        if end >= len(text):
            pieces.append(text[start:])
            break

        chunk = text[start:end]
        newline_pos = chunk.rfind("\n")
        if newline_pos > size // 2:
            end = start + newline_pos + 1

        pieces.append(text[start:end])
        start = end - overlap

    return [p.strip() for p in pieces if p.strip()]
