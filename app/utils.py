import hashlib
import uuid


def chunk_id(source_path: str, chunk_index: int, text: str) -> str:
    raw = f"{source_path}{chunk_index}{text}"
    hex_digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return str(uuid.UUID(hex=hex_digest[:32]))
