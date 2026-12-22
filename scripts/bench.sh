#!/usr/bin/env bash
# Audit running containers with Docker Bench for Security (CIS Docker Benchmark).
# Docker Bench targets CIS v1.6.0 and its Docker Hub image is out of date, so it is
# cloned at a pinned commit and run as a script. Needs root on a Linux Docker host.
set -euo pipefail

REF="${BENCH_REF:-master}"   # pin to a commit SHA you have reviewed
DIR=".cache/docker-bench-security"
OUT="${OUT:-reports}"

if [ ! -d "$DIR" ]; then
  git clone --quiet https://github.com/docker/docker-bench-security.git "$DIR"
fi
git -C "$DIR" checkout --quiet "$REF"

mkdir -p "$OUT"
for project in csl-vulnerable csl-hardened; do
  echo "== $project"
  # Only the container image and runtime sections apply to this lab
  (cd "$DIR" && sudo sh docker-bench-security.sh -b -c container_images,container_runtime \
      -i "$project" -l "/tmp/bench-$project.log") > "$OUT/bench-$project.txt" || true
  grep -E "^\[(WARN|PASS)\]" "$OUT/bench-$project.txt" | cut -c1-6 | sort | uniq -c
done
