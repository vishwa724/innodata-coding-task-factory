#!/bin/bash
# Restores the original tests, adds the hidden feature tests and writes the reward.
set -uo pipefail
mkdir -p /logs/verifier
cd /app
python /tests/grade.py || echo 0 > /logs/verifier/reward.txt
