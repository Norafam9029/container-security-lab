#!/usr/bin/env bash
# Scan every locally built image variant and write JSON reports to reports/.
# Runs Trivy and Grype from their container images, so nothing is installed on the host.
# Note: the scanners read local images through the Docker socket. Only mount the socket
# into tools you trust and pin, as done here.
set -euo pipefail

TRIVY_IMAGE="${TRIVY_IMAGE:-aquasec/trivy:0.76.2}"
GRYPE_IMAGE="${GRYPE_IMAGE:-anchore/grype:v0.117.0}"
VARIANTS="${VARIANTS:-vulnerable hardened}"
OUT="${OUT:-reports}"

mkdir -p "$OUT"
cache="$(pwd)/.cache/trivy"
mkdir -p "$cache"

for v in $VARIANTS; do
  image="csl:$v"
  echo ">> scanning $image"
  docker image inspect "$image" --format '{{.Size}}' > "$OUT/size-$v.txt"

  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock:ro -v "$cache:/root/.cache/trivy" \
    "$TRIVY_IMAGE" image --quiet --scanners vuln,secret --format json "$image" > "$OUT/trivy-$v.json"

  docker run --rm -v "$(pwd):/work:ro" -v "$cache:/root/.cache/trivy" -w /work \
    "$TRIVY_IMAGE" config --quiet --format json "docker/Dockerfile.$v" > "$OUT/trivy-config-$v.json"

  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock:ro \
    "$GRYPE_IMAGE" "docker:$image" -o json -q > "$OUT/grype-$v.json"
done

python3 scripts/compare.py "$OUT" | tee "$OUT/comparison.md"
