from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

from .model import LineWitness, parse_trailers


class GitError(RuntimeError):
    pass


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if check and result.returncode != 0:
        raise GitError(result.stderr.strip() or result.stdout.strip())
    return result


def repo_root(start: Path | None = None) -> Path:
    cwd = start or Path.cwd()
    result = git(cwd, "rev-parse", "--show-toplevel")
    return Path(result.stdout.strip())


def tracked_paths(repo: Path, ref: str, paths: list[str]) -> list[str]:
    args = ["ls-tree", "-r", "--name-only", ref, "--", *paths]
    output = git(repo, *args).stdout
    return [line for line in output.splitlines() if line]


def file_exists_at(repo: Path, ref: str, path: str) -> bool:
    return git(repo, "cat-file", "-e", f"{ref}:{path}", check=False).returncode == 0


def blame_lines(repo: Path, ref: str, path: str) -> list[LineWitness]:
    result = git(repo, "blame", "--line-porcelain", ref, "--", path)
    commit_cache: dict[str, tuple[dict[str, list[str]], bool]] = {}
    witnesses: list[LineWitness] = []
    current: dict[str, str] = {}
    current_commit = ""
    current_line = 0

    for raw in result.stdout.splitlines():
        if not raw:
            continue
        if raw.startswith("\t"):
            text = raw[1:]
            if current_commit not in commit_cache:
                commit_cache[current_commit] = (commit_trailers(repo, current_commit), commit_signed(repo, current_commit))
            trailers, signed = commit_cache[current_commit]
            witnesses.append(
                LineWitness(
                    ref=ref,
                    file_path=current.get("filename", path),
                    line_number=current_line,
                    text=text,
                    origin_commit=current_commit,
                    author=current.get("author"),
                    committer=current.get("committer"),
                    signed=signed,
                    trailers=trailers,
                )
            )
            current = {}
            continue
        parts = raw.split(" ", 3)
        if len(parts) >= 3 and is_oid(parts[0]):
            current_commit = parts[0]
            current_line = int(parts[2])
            continue
        key, _, value = raw.partition(" ")
        current[key] = value

    return witnesses


def commit_trailers(repo: Path, commit: str) -> dict[str, list[str]]:
    return parse_trailers(commit_message(repo, commit))


@lru_cache(maxsize=4096)
def _commit_message_cached(repo_text: str, commit: str) -> str:
    return git(Path(repo_text), "log", "-1", "--format=%B", commit).stdout


def commit_message(repo: Path, commit: str) -> str:
    return _commit_message_cached(str(repo), commit)


@lru_cache(maxsize=4096)
def _commit_signed_cached(repo_text: str, commit: str) -> bool:
    result = git(Path(repo_text), "verify-commit", "--raw", commit, check=False)
    return result.returncode == 0


def commit_signed(repo: Path, commit: str) -> bool:
    return _commit_signed_cached(str(repo), commit)


def is_oid(value: str) -> bool:
    return len(value) >= 7 and all(ch in "0123456789abcdefABCDEF" for ch in value)
