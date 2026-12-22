# Container Security Lab

[![CI](https://github.com/Norafam9029/container-security-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Norafam9029/container-security-lab/actions/workflows/ci.yml)
[![Release](https://github.com/Norafam9029/container-security-lab/actions/workflows/release.yml/badge.svg)](https://github.com/Norafam9029/container-security-lab/actions/workflows/release.yml)

One small Python API, packaged two ways, and a pipeline that measures the difference
and refuses to ship a weak image.

- **Before:** `docker/Dockerfile.vulnerable` breaks the usual rules on purpose: old full base
  image, runs as root, a credential in `ENV`, a private key in a layer, build tools in the
  runtime image, unpinned dependencies.
- **After:** `docker/Dockerfile.hardened` is the same app: multi-stage build, slim base,
  non-root user, hash-pinned dependencies, healthcheck. `deploy/compose.hardened.yml` adds
  a read-only filesystem, no Linux capabilities, `no-new-privileges` and resource limits.
- **Guardrail:** GitHub Actions lints, tests, builds and scans both images with two
  scanners, blocks any change that makes the hardened image weaker, then publishes it to
  GHCR with an SBOM and a Cosign signature anyone can verify.

## Pipeline

```mermaid
flowchart LR
  PR[Pull request] --> PRE[Hadolint + gitleaks + tests]
  PRE --> SCAN[Build + Trivy + Grype]
  SCAN --> GATE{Gate passes?}
  GATE -- no --> BLOCK[PR blocked, findings in Security tab]
  GATE -- yes --> MERGE[Merge to main]
  MERGE --> SBOM[Syft SBOM] --> PUSH[Push to GHCR by digest] --> SIGN[Cosign sign + attest]
  PUSH -.-> NIGHTLY[Nightly re-scan, opens an issue]
```

| Workflow | When | What it enforces |
| --- | --- | --- |
| [`ci.yml`](.github/workflows/ci.yml) | Every PR and push | No secret in Git history; Dockerfile lint; tests; no fixable HIGH/CRITICAL CVE, no secret and no HIGH/CRITICAL misconfiguration in the hardened image |
| [`release.yml`](.github/workflows/release.yml) | Merge to `main` | Gate again, push by digest, CycloneDX SBOM attestation, keyless Cosign signature |
| [`nightly.yml`](.github/workflows/nightly.yml) | Every night | Re-scans the published image and opens an issue when a new fixable CVE appears |

## Results

Each CI run writes the comparison table to its run summary (Actions, latest **CI** run,
"Before/after comparison"). Numbers change as CVE databases update, so every table is dated.

Measured by CI run [#1](https://github.com/Norafam9029/container-security-lab/actions/runs/51018191273) on 2026-12-22:

| Metric | vulnerable | hardened |
| --- | --- | --- |
| CVEs critical (Trivy) | 239 | 0 |
| CVEs high (Trivy) | 3094 | 53 |
| CVEs medium (Trivy) | 10124 | 76 |
| CVEs low (Trivy) | 3838 | 69 |
| CVEs with a fix available (Trivy) | 14550 | 6 |
| CVEs critical (Grype) | 335 | 2 |
| CVEs high (Grype) | 2374 | 61 |
| Secrets found in image | 1 | 0 |
| Dockerfile misconfigurations | 5 | 0 |
| Image size | 452 MB | 53 MB |

Counts are unique (CVE, package) pairs. The hardened image passes the gate because none of
its remaining HIGH findings has a fix yet; they are reported, not hidden. Trivy and Grype
disagree on critical findings (0 vs 2), which is why this lab runs both.

## Run it yourself

Needs Docker and `make`.

```bash
make demo     # build both images, scan them, run them, show what hardening blocks
make bench    # CIS Docker Benchmark audit of both running containers (Linux host, sudo)
make down
```

`make prove` calls each container's `/info` endpoint and tries to write to `/app`: the
vulnerable one runs as root and accepts the write; the hardened one runs as UID 10001
with a read-only filesystem and no capabilities.

## Verify the published image

```bash
cosign verify ghcr.io/norafam9029/container-security-lab:latest \
  --certificate-identity-regexp '^https://github.com/Norafam9029/container-security-lab/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com

cosign verify-attestation --type cyclonedx ghcr.io/norafam9029/container-security-lab:latest \
  --certificate-identity-regexp '^https://github.com/Norafam9029/container-security-lab/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

## Securing the pipeline itself

In March 2026 attackers force-pushed malicious code to 76 of 77 version tags of
`aquasecurity/trivy-action` ([GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)).
Any workflow that used `@v0.x` ran a credential stealer. This repo therefore:

- pins every action to a full commit SHA, with the version in a comment, and lets
  Dependabot propose updates;
- pins the Trivy binary version;
- gives `GITHUB_TOKEN` read-only access by default and grants write scopes per job;
- never uses `pull_request_target` and never persists checkout credentials.

## Repository layout

```
app/        FastAPI app, hash-pinned requirements, tests
docker/     Dockerfile.vulnerable, Dockerfile.hardened, Dockerfile.dhi (Docker Hardened Images)
deploy/     Compose files with insecure vs hardened runtime settings
policy/     Hadolint config, .trivyignore (every exception has a reason and an expiry)
scripts/    scan_all.sh, compare.py (+ tests), prove_runtime.sh, bench.sh
docs/       hardening checklist, threat model, lessons learned
```

## Limits

- Docker Bench for Security targets CIS Docker Benchmark v1.6.0, not the latest v1.8.0.
- `Dockerfile.dhi` needs a free Docker Hub login and image references from the DHI catalog;
  it is not built in CI.
- Runtime detection (Falco) and Kubernetes admission control (Kyverno) are out of scope.
