import os
import shutil
from pathlib import Path

import git

from app import config


def _build_clone_url() -> str:
    url = config.GITHUB_REPO_URL
    if config.GITHUB_TOKEN and url.startswith("https://"):
        url = url.replace("https://", f"https://{config.GITHUB_TOKEN}@")
    return url


def clone_or_pull_repo() -> dict:
    repo_path = Path(config.LOCAL_REPO_PATH)

    if not repo_path.exists() or not (repo_path / ".git").exists():
        if repo_path.exists():
            shutil.rmtree(repo_path)
        repo_path.mkdir(parents=True, exist_ok=True)
        repo = git.Repo.clone_from(
            _build_clone_url(),
            str(repo_path),
            branch=config.GITHUB_BRANCH,
        )
        commit = repo.head.commit.hexsha[:12]
        return {"status": "cloned", "commit": commit}

    repo = git.Repo(str(repo_path))
    old_commit = repo.head.commit.hexsha

    repo.remotes.origin.pull(config.GITHUB_BRANCH)

    new_commit = repo.head.commit.hexsha

    if old_commit == new_commit:
        return {"status": "unchanged", "commit": old_commit[:12]}

    return {"status": "pulled", "commit": new_commit[:12]}
