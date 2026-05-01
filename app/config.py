import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GITHUB_REPO_URL: str = os.getenv("GITHUB_REPO_URL", "")
GITHUB_BRANCH: str = os.getenv("GITHUB_BRANCH", "main")
GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")

LOCAL_REPO_PATH: str = os.getenv("LOCAL_REPO_PATH", "/data/repo")

QDRANT_URL: str = os.getenv("QDRANT_URL", "http://qdrant:6333")
QDRANT_COLLECTION: str = os.getenv("QDRANT_COLLECTION", "obsidian_notes")

EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")

API_KEY: str = os.getenv("API_KEY", "change-me")

CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "120"))

SYNC_INCLUDE_DIRS: list[str] = [
    d.strip() for d in os.getenv("SYNC_INCLUDE_DIRS", "").split(",") if d.strip()
]
SYNC_EXCLUDE_DIRS: list[str] = [
    d.strip() for d in os.getenv("SYNC_EXCLUDE_DIRS", ".git,.obsidian,.trash").split(",") if d.strip()
]
SYNC_EXCLUDE_EXTS: list[str] = [
    e.strip() for d in os.getenv("SYNC_EXCLUDE_EXTS", ".png,.jpg,.jpeg,.gif,.webp,.mp4,.zip,.pdf").split(",") if (e := d.strip())
]

APP_ROOT: Path = Path(__file__).resolve().parent.parent
