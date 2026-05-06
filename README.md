# git-holaudit

`git-holaudit` is a small command-line auditor for state-preserving provenance defects in Git history.

The core question is:

> Did this code stay the same while the support for where it came from changed?

Git rewrites are not treated as misconduct. Rebases, squashes, cherry-picks, and manual merges are normal engineering tools. `git-holaudit` focuses on a narrower accounting problem: when final text is preserved, but line-level support for origin, authorship, review, signature, path, or frontier is weakened without a declaration.

This is an implementation bridge for the Observer Geometry III idea:

```text
same endpoint state + changed witness support = version-control holonomy
undeclared support loss + overstrong provenance report = witness debt
```

## Status

Early prototype. The first implementation is deliberately conservative and finite:

- compares two Git refs;
- derives line witnesses from `git blame --line-porcelain`;
- matches identical normalized lines;
- compares origin commit, author, signature, review trailers, and source declarations;
- emits text or JSON findings.

It does not claim to discover true authorship. Git blame is treated as a witness surface, not ground truth.

## Install

From a checkout:

```sh
python3 -m pip install -e .
```

Or run without installing:

```sh
PYTHONPATH=src python3 -m holaudit.cli --help
```

## Usage

Compare two refs:

```sh
git-holaudit compare main feature-branch
```

By default, `compare` scans files tracked at the new ref, not only paths with
textual diffs. This is intentional: the core defect can occur when endpoint file
content is identical but history-carried support changed.

Emit JSON:

```sh
git-holaudit compare main feature-branch --json
```

Restrict paths:

```sh
git-holaudit compare main HEAD -- src/security/auth.rs
```

The initial output classes are:

- `ok`: state and support are effectively preserved.
- `declared_redaction`: support weakened, but the new commit declares compression or loss.
- `possible_laundering`: line state is preserved while provenance support weakened without declaration.

## Accepted Declarations

The MVP recognizes these commit trailers on the new line-origin commit:

```text
Original-Commit: <oid>
Original-Path: <path>
Original-Line-Range: <range>
HolAudit-Origin: <oid>:<path>:<range>
HolAudit-Compression: squash|rebase|cherry-pick|copy|manual-merge
HolAudit-Declared-Loss: review|signature|author|path|frontier
HolAudit-Reason: <free text>
Reviewed-By: <name-or-handle>
Reviewed-Range: <old-oid>..<new-oid>
```

Existing `Reviewed-by` spelling is also accepted.

## Development

Run the test suite:

```sh
make test
```

Tests execute inside Docker from a copied source tree. The harness does not bind
mount the working copy. It strips `.git`, removes any remotes defensively, and
runs the container with `--network=none`; Git integration tests run only in that
container context.

Run a CLI smoke check:

```sh
make smoke
```

## Roadmap

- post-rewrite diagnostic hook for rebase/amend/squash maps;
- post-merge diagnostic hook for merge-result inspection;
- pre-push and pre-receive policy modes;
- Git notes support passports;
- path-sensitive rename and copy detection;
- security-critical path policy files;
- changed-path-only performance mode;
- AST fingerprints for languages where line hashes are too brittle.

## License

MIT. See [LICENSE](LICENSE).
