from pathlib import Path
from datetime import datetime

from app import config


def _is_excluded_dir(rel_path: str) -> bool:
    parts = Path(rel_path).parts
    for part in parts:
        if part in config.SYNC_EXCLUDE_DIRS:
            return True
    return False


def _is_included_dir(rel_path: str) -> bool:
    if not config.SYNC_INCLUDE_DIRS:
        return True
    parts = Path(rel_path).parts
    return any(d in parts for d in config.SYNC_INCLUDE_DIRS)


def _has_excluded_ext(filename: str) -> bool:
    return any(filename.lower().endswith(ext) for ext in config.SYNC_EXCLUDE_EXTS)


def scan_markdown_files() -> list[dict]:
    repo_path = Path(config.LOCAL_REPO_PATH)
    if not repo_path.exists():
        return []

    results = []
    for md_file in repo_path.rglob("*.md"):
        rel = md_file.relative_to(repo_path)
        rel_str = str(rel).replace("\\", "/")

        if _is_excluded_dir(rel_str):
            continue
        if not _is_included_dir(rel_str):
            continue
        if _has_excluded_ext(md_file.name):
            continue

        stat = md_file.stat()
        results.append(
            {
                "path": rel_str,
                "absolute_path": str(md_file),
                "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "size": stat.st_size,
            }
        )

    return results
