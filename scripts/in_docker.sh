#!/usr/bin/env bash
# Run any factory command inside the runner image. The host needs only Docker.
#
#   scripts/in_docker.sh scripts/verify_tasks.sh output/run-submission/tasks
#   scripts/in_docker.sh python -m factory reproduce output/run-submission
#
# The repository is mounted at its own absolute path and the host's Docker socket is shared,
# so Harbor and the factory start their task containers on the host daemon. Scratch clones
# and venvs go to work-docker/ (ignored by git), apart from any built on the host.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO="$PWD"
SOCK="${DOCKER_SOCK:-/var/run/docker.sock}"
docker build -q -t coding-task-factory . >/dev/null
tty=""; [ -t 1 ] && tty="-t"   # a plain string: bash 3.2 rejects empty arrays under set -u
exec docker run --rm ${tty} \
  -v "$SOCK:/var/run/docker.sock" \
  -v "$REPO:$REPO" -w "$REPO" \
  -e FACTORY_WORK="$REPO/work-docker" \
  ${ANTHROPIC_API_KEY:+-e ANTHROPIC_API_KEY} ${OPENAI_API_KEY:+-e OPENAI_API_KEY} \
  ${OPENAI_BASE_URL:+-e OPENAI_BASE_URL} \
  coding-task-factory "$@"
