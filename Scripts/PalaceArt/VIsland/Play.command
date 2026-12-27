#!/bin/zsh
# Launch only the separate VI17 worktree, with its own local settings and log.
set -eu
cd "${0:A:h}"
common_dir="$(git rev-parse --path-format=absolute --git-common-dir)"
export VI17_REFERENCE="${common_dir:h}"
exec python3 -B run.py play
