#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
IMAGE_NAME=${HOLAUDIT_TEST_IMAGE:-git-holaudit-test:local}
TMPDIR_ROOT=${TMPDIR:-/tmp}
CONTEXT=$(mktemp -d "$TMPDIR_ROOT/git-holaudit-docker.XXXXXX")

cleanup() {
  rm -rf "$CONTEXT"
}
trap cleanup EXIT INT TERM

mkdir -p "$CONTEXT/repo"

copy_repo() {
  if command -v rsync >/dev/null 2>&1; then
    rsync -a \
      --exclude .git \
      --exclude .venv \
      --exclude __pycache__ \
      --exclude .pytest_cache \
      --exclude .mypy_cache \
      --exclude .ruff_cache \
      --exclude build \
      --exclude dist \
      "$ROOT"/ "$CONTEXT/repo"/
  else
    (cd "$ROOT" && tar \
      --exclude .git \
      --exclude .venv \
      --exclude __pycache__ \
      --exclude .pytest_cache \
      --exclude .mypy_cache \
      --exclude .ruff_cache \
      --exclude build \
      --exclude dist \
      -cf - .) | (cd "$CONTEXT/repo" && tar -xf -)
  fi
}

copy_repo

cat > "$CONTEXT/Dockerfile" <<'DOCKERFILE'
FROM python:3.12-slim

RUN apt-get update \
  && apt-get install -y --no-install-recommends git ca-certificates \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /work/git-holaudit
COPY repo/ /work/git-holaudit/

RUN find /work/git-holaudit -name .git -type d -prune -exec rm -rf {} + \
  && if git rev-parse --git-dir >/dev/null 2>&1; then \
       for remote in $(git remote); do git remote remove "$remote"; done; \
     fi

ENV HOLAUDIT_CONTAINER_TESTS=1
CMD ["sh", "scripts/run-tests-in-container.sh"]
DOCKERFILE

docker build --quiet --tag "$IMAGE_NAME" "$CONTEXT" >/dev/null
docker run --rm --network=none "$IMAGE_NAME"
