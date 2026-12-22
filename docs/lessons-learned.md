# Lessons learned

Notes written while building the lab. Fill each one with what you actually observed.

## The security tool can be the attack vector

The Trivy GitHub Action was compromised in March 2026 through moved version tags. Pinning
actions to commit SHAs and keeping `GITHUB_TOKEN` read-only by default would have limited
the damage. Scanners run with broad access, so they deserve the same scrutiny as any other
dependency.

## Two scanners do not agree

On the first run (2026-12-22) Trivy reported 0 critical CVEs in the hardened image while
Grype reported 2. Scanners use different vulnerability databases and severity sources
(distribution advisories vs NVD), so the same package can be rated differently.

<!-- Open reports-hardened from the CI run, find the 2 Grype criticals, and note
     why Trivy rated them lower. Which source did you trust, and why? -->

## Not every CVE can be fixed today

The gate blocks only HIGH/CRITICAL CVEs that already have a fix. Unfixed ones are reported
but do not block, because the developer cannot act on them; they go to `.trivyignore` only
with a reason and an expiry date.

## What made the biggest difference

<!-- From the comparison table: which single change removed the most findings
     (base image, multi-stage, non-root)? -->
