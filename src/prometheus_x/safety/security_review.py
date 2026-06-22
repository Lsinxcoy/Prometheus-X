"""Prometheus X — Security Review

Automated security review for code changes.
Source: affaan-m/ECC security-review skill.

Core principle: Check for vulnerabilities before claiming code is safe.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class SecurityFinding:
    category: str
    severity: Severity
    description: str
    line: int = 0
    recommendation: str = ""


@dataclass
class SecurityReviewReport:
    findings: list[SecurityFinding]
    passed: bool
    risk_score: float  # 0-1, higher = more risky
    summary: str


class SecurityReviewer:
    """Automated security review for code.

    Source: affaan-m/ECC security-review skill.
    """

    # Vulnerability patterns
    PATTERNS = {
        "injection": {
            "patterns": [
                (r"eval\(", Severity.CRITICAL, "Code injection via eval()"),
                (r"exec\(", Severity.CRITICAL, "Code injection via exec()"),
                (r"os\.system\(", Severity.HIGH, "Command injection via os.system()"),
                (r"subprocess\.call\(.*shell\s*=\s*True", Severity.HIGH, "Shell injection"),
                (r"__import__\(", Severity.HIGH, "Dynamic import injection"),
            ],
        },
        "secrets": {
            "patterns": [
                (r"api_key\s*=\s*['\"]", Severity.HIGH, "Hardcoded API key"),
                (r"password\s*=\s*['\"]", Severity.CRITICAL, "Hardcoded password"),
                (r"secret\s*=\s*['\"]", Severity.CRITICAL, "Hardcoded secret"),
                (r"token\s*=\s*['\"]", Severity.HIGH, "Hardcoded token"),
            ],
        },
        "data_loss": {
            "patterns": [
                (r"shutil\.rmtree\(", Severity.CRITICAL, "Recursive directory deletion"),
                (r"os\.remove\(", Severity.MEDIUM, "File deletion"),
                (r"\.drop\(\)", Severity.MEDIUM, "DataFrame row deletion"),
            ],
        },
        "serialization": {
            "patterns": [
                (r"pickle\.loads?\(", Severity.HIGH, "Unsafe deserialization"),
                (r"yaml\.load\((?!_safe)", Severity.HIGH, "Unsafe YAML loading"),
                (r"marshal\.loads?\(", Severity.HIGH, "Unsafe marshal deserialization"),
            ],
        },
        "crypto": {
            "patterns": [
                (r"md5\(", Severity.MEDIUM, "Weak hash algorithm (MD5)"),
                (r"sha1\(", Severity.MEDIUM, "Weak hash algorithm (SHA1)"),
            ],
        },
    }

    def review(self, code: str) -> SecurityReviewReport:
        """Run security review on code."""
        findings = []
        for category, config in self.PATTERNS.items():
            for pattern, severity, description in config["patterns"]:
                matches = list(re.finditer(pattern, code))
                for match in matches:
                    line = code[:match.start()].count("\n") + 1
                    findings.append(SecurityFinding(
                        category=category,
                        severity=severity,
                        description=description,
                        line=line,
                        recommendation=f"Replace {pattern} with a safer alternative",
                    ))

        # Calculate risk score
        if not findings:
            risk_score = 0.0
        else:
            severity_scores = {
                Severity.LOW: 0.25,
                Severity.MEDIUM: 0.5,
                Severity.HIGH: 0.75,
                Severity.CRITICAL: 1.0,
            }
            total = sum(severity_scores[f.severity] for f in findings)
            risk_score = min(1.0, total / max(len(findings), 1))

        passed = risk_score < 0.5 and not any(f.severity == Severity.CRITICAL for f in findings)

        summary = f"{len(findings)} findings ({sum(1 for f in findings if f.severity == Severity.CRITICAL)} critical)"

        return SecurityReviewReport(
            findings=findings,
            passed=passed,
            risk_score=risk_score,
            summary=summary,
        )
