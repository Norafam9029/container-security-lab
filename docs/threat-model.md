# Threat model (short)

**Asset:** the API container image and the host it runs on.
**Trust boundaries:** developer laptop → GitHub (code, Actions) → GHCR → runtime host.

| Threat | Where | Control in this repo |
| --- | --- | --- |
| Known CVE in base image or dependency | Image | Slim base, Trivy + Grype gate, nightly re-scan, Dependabot |
| Secret leaked in Git or in an image layer | Repo, image | gitleaks on every push, Trivy secret scanner, no secrets in Dockerfiles |
| Container escape after app compromise | Runtime | Non-root user, no capabilities, `no-new-privileges`, read-only FS, no Docker socket |
| Tampered image pulled by a consumer | Registry | Push by digest, Cosign keyless signature, SBOM attestation |
| Compromised third-party action in CI | Pipeline | Actions pinned by commit SHA, least-privilege `GITHUB_TOKEN`, no `pull_request_target` |
| Resource exhaustion | Runtime | Memory, CPU and PID limits |

**Out of scope for this lab:** runtime anomaly detection, network policies, host OS hardening.
