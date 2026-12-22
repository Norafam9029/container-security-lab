import json

import compare


def _write(tmp_path, name, data):
    (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")


TRIVY = {
    "Results": [
        {
            "Vulnerabilities": [
                {"VulnerabilityID": "CVE-1", "PkgName": "openssl", "Severity": "CRITICAL", "FixedVersion": "3.0.1"},
                # the same CVE reported twice for one package counts once
                {"VulnerabilityID": "CVE-1", "PkgName": "openssl", "Severity": "CRITICAL", "FixedVersion": "3.0.1"},
                {"VulnerabilityID": "CVE-2", "PkgName": "zlib", "Severity": "HIGH", "FixedVersion": ""},
            ],
            "Secrets": [{"RuleID": "private-key"}],
        }
    ]
}


def test_trivy_counts_unique_findings_and_fixable():
    counts = compare.trivy_vulns(TRIVY)
    assert counts["CRITICAL"] == 1
    assert counts["HIGH"] == 1
    assert counts["fixable"] == 1


def test_trivy_handles_empty_results():
    assert compare.trivy_vulns({"Results": None})["CRITICAL"] == 0
    assert compare.trivy_secrets({}) == 0


def test_misconfigs_count_only_failures():
    report = {"Results": [{"Misconfigurations": [{"Status": "FAIL"}, {"Status": "PASS"}]}]}
    assert compare.trivy_misconfigs(report) == 1


def test_grype_counts_by_severity():
    report = {"matches": [
        {"vulnerability": {"id": "CVE-9", "severity": "High"}, "artifact": {"name": "curl"}},
        {"vulnerability": {"id": "CVE-8", "severity": "Critical"}, "artifact": {"name": "curl"}},
    ]}
    counts = compare.grype_vulns(report)
    assert counts["HIGH"] == 1 and counts["CRITICAL"] == 1


def test_table_lists_variants_in_order(tmp_path):
    _write(tmp_path, "trivy-hardened.json", {"Results": []})
    _write(tmp_path, "trivy-vulnerable.json", TRIVY)
    (tmp_path / "size-vulnerable.txt").write_text("1000000000")
    table = compare.build_table(tmp_path)
    header = table.splitlines()[0]
    assert header.index("vulnerable") < header.index("hardened")
    assert "| Secrets found in image | 1 | 0 |" in table
    assert "1000 MB" in table
