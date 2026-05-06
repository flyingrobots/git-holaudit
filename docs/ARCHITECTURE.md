# Architecture

`git-holaudit` treats Git operations as finite support transports.

## Coordinates

For a line or code fragment:

- state coordinate: normalized text and hash;
- provenance coordinate: origin commit, author, source path, and blame range;
- authority coordinate: signature and review trailers;
- freshness coordinate: compared refs and merge/frontier context;
- witness coordinate: blame records, commit metadata, trailers, and declarations.

## Defect Rule

The primary MVP defect is:

```text
same_state(old_line, new_line)
and provenance_weakened(old_line, new_line)
and not declared_loss(new_line)
```

The tool reports this as `possible_laundering`. The label is intentionally cautious:
rewrites are normal, and blame is evidence rather than truth.

## Hook Model

Local hooks are diagnostic:

- `post-rewrite`: inspect old-to-new commit mappings after rebase, squash, or amend;
- `post-merge`: inspect a completed merge result;
- `pre-push`: warn before publishing local refs.

Server hooks are enforcement points:

- `pre-receive`: reject protected-branch updates that violate project policy.

The MVP is a compare command. Hooks should be thin wrappers over the same comparison
engine.
