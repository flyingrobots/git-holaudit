#!/usr/bin/env sh
set -eu

cd /work/git-holaudit

if [ -d .git ]; then
  for remote in $(git remote); do
    git remote remove "$remote"
  done
fi

PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python -m compileall -q src tests
PYTHONPATH=src python -m holaudit.cli --help >/dev/null
