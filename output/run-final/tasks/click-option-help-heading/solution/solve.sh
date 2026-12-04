#!/bin/bash
# Reference implementation for this task, applied as a patch to the base commit.
set -euo pipefail
cd /app
git apply --whitespace=nowarn /solution/solution.patch
