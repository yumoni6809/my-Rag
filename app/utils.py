import hashlib


def chunk_id(source_path: str, chunk_index: int, text: str) -> str:
    raw = f"{source_path}{chunk_index}{text}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
