from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .git import GitError, blame_lines, file_exists_at, repo_root, tracked_paths
from .model import Finding, FindingStatus, LineWitness, choose_old_witness, classify


def compare_refs(
    old_ref: str,
    new_ref: str,
    *,
    repo: Path | None = None,
    paths: list[str] | None = None,
) -> list[Finding]:
    root = repo or repo_root()
    requested_paths = paths or []
    candidate_paths = tracked_paths(root, new_ref, requested_paths)
    findings: list[Finding] = []

    for path in candidate_paths:
        if not file_exists_at(root, old_ref, path) or not file_exists_at(root, new_ref, path):
            continue
        try:
            old_lines = blame_lines(root, old_ref, path)
            new_lines = blame_lines(root, new_ref, path)
        except GitError:
            continue
        old_by_state: dict[str, list[LineWitness]] = defaultdict(list)
        for old in old_lines:
            old_by_state[old.state_hash].append(old)
        for new in new_lines:
            old = choose_old_witness(old_by_state.get(new.state_hash, []), new)
            if old is None:
                continue
            classified = classify(old, new)
            if classified.status != FindingStatus.OK:
                findings.append(classified)

    return findings
