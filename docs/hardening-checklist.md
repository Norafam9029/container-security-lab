# Hardening checklist

Each row: what the baseline does wrong, what the hardened version does instead, and the
tool output that proves it.

## Image (Dockerfile)

| Baseline problem | Hardened practice | Evidence |
| --- | --- | --- |
| Old full-size base (`python:3.9`), mutable tag | Slim base, pinned by digest (`make pin`), updated by Dependabot | Trivy and Grype CVE counts; image size |
| Compilers and debug tools in the runtime image | Multi-stage build; only the virtualenv and app reach the final stage | Package count in the SBOM; image size |
| Runs as root | Dedicated user, UID 10001, `USER` before `CMD` | Trivy misconfiguration (DS-0002); `make prove` |
| Credential in `ENV` | Secrets injected at runtime, `--mount=type=secret` at build time | Hadolint DL3064; `docker inspect` |
| Private key written into a layer | Nothing secret in the build context or layers; `.dockerignore` | Trivy secret scanner |
| `ADD .` copies the whole context | `COPY` of the exact files needed | Hadolint DL3020 |
| `pip install` without versions | Versions and hashes pinned, `--require-hashes` | Hadolint DL3013; SBOM |
| No healthcheck | `HEALTHCHECK` on `/health` | Trivy misconfiguration (DS-0026) |
| Shell-form `CMD` | JSON-form `CMD` (signals reach the app) | Hadolint DL3025 |

## Runtime (Compose)

| Setting | Hardened value | Risk reduced |
| --- | --- | --- |
| Root filesystem | `read_only: true`, `tmpfs` for `/tmp` (`noexec`) | Attacker cannot drop or change files |
| Linux capabilities | `cap_drop: [ALL]` | Less power after a container compromise |
| Privilege escalation | `no-new-privileges:true` | setuid binaries cannot raise privileges |
| Resources | `mem_limit`, `cpus`, `pids_limit` | Denial of service, fork bombs |
| Network exposure | Published on `127.0.0.1` only | Smaller attack surface |
| Privileged mode, Docker socket | Neither (the baseline uses both) | Both give root on the host |
| Seccomp | Docker default profile kept | Blocks dangerous syscalls |
