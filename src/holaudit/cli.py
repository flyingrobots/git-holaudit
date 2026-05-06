from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import compare_refs
from .model import Finding


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="git-holaudit",
        description="Audit state-preserving provenance defects in Git history.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    compare = subparsers.add_parser("compare", help="compare line witnesses between two refs")
    compare.add_argument("old_ref")
    compare.add_argument("new_ref")
    compare.add_argument("paths", nargs="*", help="optional path restrictions after --")
    compare.add_argument("--repo", type=Path, default=None, help="repository root; defaults to current repo")
    compare.add_argument("--json", action="store_true", help="emit JSON findings")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "compare":
        findings = compare_refs(args.old_ref, args.new_ref, repo=args.repo, paths=args.paths)
        if args.json:
            print(json.dumps([finding.as_dict() for finding in findings], indent=2, sort_keys=True))
        else:
            print_findings(findings)
        return 1 if findings else 0
    parser.error(f"unknown command: {args.command}")
    return 2


def print_findings(findings: list[Finding]) -> None:
    if not findings:
        print("HolAudit: no undeclared state-preserving provenance defects detected")
        return
    for finding in findings:
        print(f"{finding.status.value}: {finding.new.file_path}:{finding.new.line_number}")
        print(f"  state: unchanged sha256:{finding.new.state_hash[:16]}")
        print(f"  defects: {', '.join(finding.defect.labels())}")
        print(
            "  old support: "
            f"{short(finding.old.origin_commit)} / {finding.old.author or 'unknown'} / "
            f"signed={yesno(finding.old.signed)} / reviewed={yesno(bool(finding.old.review_values))}"
        )
        print(
            "  new support: "
            f"{short(finding.new.origin_commit)} / {finding.new.author or 'unknown'} / "
            f"signed={yesno(finding.new.signed)} / reviewed={yesno(bool(finding.new.review_values))} / "
            f"declared={yesno(finding.new.has_declaration)}"
        )


def short(commit: str) -> str:
    return commit[:12]


def yesno(value: bool | None) -> str:
    if value is None:
        return "unknown"
    return "yes" if value else "no"


if __name__ == "__main__":
    sys.exit(main())
