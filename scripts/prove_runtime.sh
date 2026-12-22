#!/usr/bin/env bash
# Show the effect of runtime hardening on the two running containers.
# Start them first with `make up`.
set -uo pipefail

check() {
  local name="$1" port="$2"
  echo "== $name"
  echo -n "  /info -> "; curl -fsS "http://127.0.0.1:$port/info" || echo "unreachable"; echo
  local cid
  cid="$(docker ps -q --filter "label=com.docker.compose.project=$name" | head -1)"
  [ -z "$cid" ] && { echo "  container not running"; return; }
  echo -n "  user: "; docker exec "$cid" id -u 2>/dev/null || echo "(no shell tools)"
  echo -n "  write to /app: "
  docker exec "$cid" python -c "open('/app/pwned','w').write('x')" >/dev/null 2>&1 \
    && echo "ALLOWED" || echo "blocked"
  echo -n "  capabilities (CapEff): "
  docker exec "$cid" python -c "print([l.split()[1] for l in open('/proc/self/status') if l.startswith('CapEff')][0])"
}

check csl-vulnerable 8001
check csl-hardened 8002
