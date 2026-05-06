from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
from typing import Iterable


DECLARATION_TRAILERS = {
    "original-commit",
    "original-path",
    "original-line-range",
    "holaudit-origin",
    "holaudit-compression",
    "holaudit-declared-loss",
    "holaudit-reason",
    "reviewed-range",
}

REVIEW_TRAILERS = {"reviewed-by", "reviewed_by"}


class FindingStatus(str, Enum):
    OK = "ok"
    DECLARED_REDACTION = "declared_redaction"
    POSSIBLE_LAUNDERING = "possible_laundering"


@dataclass(frozen=True)
class LineWitness:
    ref: str
    file_path: str
    line_number: int
    text: str
    origin_commit: str
    author: str | None = None
    committer: str | None = None
    signed: bool | None = None
    trailers: dict[str, list[str]] = field(default_factory=dict)

    @property
    def normalized_text(self) -> str:
        return normalize_line(self.text)

    @property
    def state_hash(self) -> str:
        return line_hash(self.text)

    @property
    def review_values(self) -> tuple[str, ...]:
        values: list[str] = []
        for key in REVIEW_TRAILERS:
            values.extend(self.trailers.get(key, []))
        return tuple(sorted(set(values)))

    @property
    def has_declaration(self) -> bool:
        return any(key in self.trailers for key in DECLARATION_TRAILERS)


@dataclass(frozen=True)
class ProvenanceDefect:
    origin: bool = False
    author: bool = False
    signature: bool = False
    review: bool = False
    path: bool = False

    @property
    def any(self) -> bool:
        return self.origin or self.author or self.signature or self.review or self.path

    def labels(self) -> list[str]:
        return [name for name in ("origin", "author", "signature", "review", "path") if getattr(self, name)]


@dataclass(frozen=True)
class Finding:
    status: FindingStatus
    old: LineWitness
    new: LineWitness
    defect: ProvenanceDefect

    def as_dict(self) -> dict[str, object]:
        return {
            "status": self.status.value,
            "file": self.new.file_path,
            "line": self.new.line_number,
            "state_hash": self.new.state_hash,
            "defects": self.defect.labels(),
            "old": witness_dict(self.old),
            "new": witness_dict(self.new),
        }


def normalize_line(text: str) -> str:
    return " ".join(text.strip().split())


def line_hash(text: str) -> str:
    return sha256(normalize_line(text).encode("utf-8")).hexdigest()


def parse_trailers(message: str) -> dict[str, list[str]]:
    trailers: dict[str, list[str]] = {}
    for raw in message.splitlines():
        if ":" not in raw:
            continue
        key, value = raw.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if not key or not value:
            continue
        trailers.setdefault(key, []).append(value)
    return trailers


def same_state(old: LineWitness, new: LineWitness) -> bool:
    return old.state_hash == new.state_hash


def provenance_defect(old: LineWitness, new: LineWitness) -> ProvenanceDefect:
    old_review = bool(old.review_values)
    new_review = bool(new.review_values)
    return ProvenanceDefect(
        origin=old.origin_commit != new.origin_commit,
        author=bool(old.author and new.author and old.author != new.author),
        signature=old.signed is True and new.signed is not True,
        review=old_review and not new_review,
        path=old.file_path != new.file_path,
    )


def classify(old: LineWitness, new: LineWitness) -> Finding:
    if not same_state(old, new):
        raise ValueError("cannot classify witnesses with different line state")
    defect = provenance_defect(old, new)
    if not defect.any:
        status = FindingStatus.OK
    elif new.has_declaration:
        status = FindingStatus.DECLARED_REDACTION
    else:
        status = FindingStatus.POSSIBLE_LAUNDERING
    return Finding(status=status, old=old, new=new, defect=defect)


def choose_old_witness(candidates: Iterable[LineWitness], new: LineWitness) -> LineWitness | None:
    ordered = sorted(
        candidates,
        key=lambda candidate: (
            candidate.file_path != new.file_path,
            abs(candidate.line_number - new.line_number),
            candidate.origin_commit,
        ),
    )
    return ordered[0] if ordered else None


def witness_dict(witness: LineWitness) -> dict[str, object]:
    return {
        "ref": witness.ref,
        "file": witness.file_path,
        "line": witness.line_number,
        "origin_commit": witness.origin_commit,
        "author": witness.author,
        "committer": witness.committer,
        "signed": witness.signed,
        "reviewed_by": list(witness.review_values),
        "declared": witness.has_declaration,
    }
