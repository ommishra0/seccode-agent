"""
SecCode Agent - Report Templates
Markdown templates for security assessment reports.
"""

from datetime import datetime
from typing import Optional

from shared.models import Severity, Finding, AssessmentPlan, ExecutionResult


SEVERITY_COLORS = {
    Severity.CRITICAL: "🔴",
    Severity.HIGH: "🟠",
    Severity.MEDIUM: "🟡",
    Severity.LOW: "🔵",
    Severity.INFO: "⚪",
}

SEVERITY_BADGES = {
    Severity.CRITICAL: "![Critical](https://img.shields.io/badge/severity-critical-red)",
    Severity.HIGH: "![High](https://img.shields.io/badge/severity-high-orange)",
    Severity.MEDIUM: "![Medium](https://img.shields.io/badge/severity-medium-yellow)",
    Severity.LOW: "![Low](https://img.shields.io/badge/severity-low-blue)",
    Severity.INFO: "![Info](https://img.shields.io/badge/severity-info-lightgrey)",
}


def generate_header(
    scope_name: str,
    assessment_date: Optional[datetime] = None,
    assessor: str = "SecCode Agent",
) -> str:
    """Generate report header"""
    date = assessment_date or datetime.now()
    
    return f"""# 🔒 Security Assessment Report

| **Assessment** | **Details** |
|----------------|-------------|
| **Target** | {scope_name} |
| **Date** | {date.strftime("%Y-%m-%d %H:%M")} |
| **Assessor** | {assessor} |
| **Tool** | SecCode Agent v1.0.0 |

---

"""


def generate_executive_summary(
    findings: list[Finding],
    scope_name: str,
) -> str:
    """Generate executive summary section"""
    
    # Count by severity
    counts = {s: 0 for s in Severity}
    for f in findings:
        counts[f.severity] += 1
    
    total = len(findings)
    critical_high = counts[Severity.CRITICAL] + counts[Severity.HIGH]
    
    risk_level = "LOW"
    if counts[Severity.CRITICAL] > 0:
        risk_level = "CRITICAL"
    elif counts[Severity.HIGH] > 0:
        risk_level = "HIGH"
    elif counts[Severity.MEDIUM] > 0:
        risk_level = "MEDIUM"
    
    return f"""## 📋 Executive Summary

A security assessment was performed on **{scope_name}**. This automated assessment identified **{total} findings** across the target environment.

### Risk Overview

| Severity | Count |
|----------|-------|
| {SEVERITY_COLORS[Severity.CRITICAL]} Critical | {counts[Severity.CRITICAL]} |
| {SEVERITY_COLORS[Severity.HIGH]} High | {counts[Severity.HIGH]} |
| {SEVERITY_COLORS[Severity.MEDIUM]} Medium | {counts[Severity.MEDIUM]} |
| {SEVERITY_COLORS[Severity.LOW]} Low | {counts[Severity.LOW]} |
| {SEVERITY_COLORS[Severity.INFO]} Info | {counts[Severity.INFO]} |

**Overall Risk Level: {risk_level}**

{"> ⚠️ **Immediate Action Required**: Critical or high severity findings require urgent attention." if critical_high > 0 else "> ✅ No critical or high severity findings detected."}

---

"""


def generate_scope_section(
    targets: list[str],
    exclusions: list[str],
    limitations: list[str],
) -> str:
    """Generate scope definition section"""
    
    targets_md = "\n".join(f"- `{t}`" for t in targets) if targets else "- None specified"
    exclusions_md = "\n".join(f"- `{e}`" for e in exclusions) if exclusions else "- None"
    limitations_md = "\n".join(f"- {l}" for l in limitations) if limitations else "- Standard assessment rules apply"
    
    return f"""## 🎯 Scope Definition

### In-Scope Targets
{targets_md}

### Exclusions
{exclusions_md}

### Limitations
{limitations_md}

---

"""


def generate_methodology_section(plan: Optional[AssessmentPlan] = None) -> str:
    """Generate methodology section"""
    
    phases = """
### Assessment Phases

1. **Reconnaissance** - Passive information gathering
2. **Enumeration** - Active service and port discovery
3. **Vulnerability Scanning** - Automated vulnerability detection
4. **Manual Verification** - Validate findings without exploitation

### Tools Used

| Tool | Purpose |
|------|---------|
| nmap | Port scanning and service detection |
| nikto | Web server vulnerability scanning |
| gobuster | Directory and file enumeration |
| whatweb | Web technology fingerprinting |
"""
    
    if plan:
        steps_md = "\n".join(
            f"| {s.step_number} | {s.phase} | {s.action} |"
            for s in plan.steps[:10]
        )
        phases += f"""
### Executed Steps

| # | Phase | Action |
|---|-------|--------|
{steps_md}
"""
    
    return f"""## 📐 Methodology

{phases}

---

"""


def generate_finding_card(finding: Finding, index: int) -> str:
    """Generate a single finding card"""
    
    severity_color = SEVERITY_COLORS[finding.severity]
    severity_badge = SEVERITY_BADGES[finding.severity]
    
    cvss = f" (CVSS: {finding.cvss_score})" if finding.cvss_score else ""
    cve = f"\n- **CVE**: {finding.cve_id}" if finding.cve_id else ""
    
    return f"""### {severity_color} Finding #{index}: {finding.title}

{severity_badge}{cvss}

**Affected Target**: `{finding.affected_target}`{cve}

#### Description
{finding.description}

#### Evidence
```
{finding.evidence[:2000]}
```

#### Remediation
{finding.remediation}

---

"""


def generate_findings_section(findings: list[Finding]) -> str:
    """Generate all findings section"""
    
    if not findings:
        return """## 🔍 Findings

No security findings were identified during this assessment.

---

"""
    
    # Sort by severity
    severity_order = {
        Severity.CRITICAL: 0,
        Severity.HIGH: 1,
        Severity.MEDIUM: 2,
        Severity.LOW: 3,
        Severity.INFO: 4,
    }
    sorted_findings = sorted(findings, key=lambda f: severity_order[f.severity])
    
    cards = "\n".join(
        generate_finding_card(f, i + 1)
        for i, f in enumerate(sorted_findings)
    )
    
    return f"""## 🔍 Findings

{cards}
"""


def generate_timeline_section(results: list[ExecutionResult]) -> str:
    """Generate timeline of executed commands"""
    
    if not results:
        return ""
    
    rows = []
    for r in results[:20]:  # Limit to 20 entries
        status = "✅" if r.exit_code == 0 else "❌"
        cmd = r.command[:50] + "..." if len(r.command) > 50 else r.command
        rows.append(f"| {r.timestamp.strftime('%H:%M:%S')} | `{cmd}` | {r.duration_seconds}s | {status} |")
    
    rows_md = "\n".join(rows)
    
    return f"""## ⏱️ Assessment Timeline

| Time | Command | Duration | Status |
|------|---------|----------|--------|
{rows_md}

---

"""


def generate_recommendations_section(findings: list[Finding]) -> str:
    """Generate prioritized recommendations"""
    
    critical_high = [f for f in findings if f.severity in [Severity.CRITICAL, Severity.HIGH]]
    medium = [f for f in findings if f.severity == Severity.MEDIUM]
    
    sections = ["## 💡 Recommendations\n"]
    
    if critical_high:
        sections.append("### 🚨 Immediate Actions (Critical/High)\n")
        for i, f in enumerate(critical_high, 1):
            sections.append(f"{i}. **{f.title}**: {f.remediation.split('.')[0]}.\n")
    
    if medium:
        sections.append("\n### ⚠️ Short-term Actions (Medium)\n")
        for i, f in enumerate(medium, 1):
            sections.append(f"{i}. **{f.title}**: {f.remediation.split('.')[0]}.\n")
    
    sections.append("""
### 📋 General Recommendations

1. **Patch Management**: Keep all systems and applications updated
2. **Access Control**: Implement least privilege principles
3. **Monitoring**: Enable comprehensive logging and alerting
4. **Security Training**: Regular security awareness training

---

""")
    
    return "".join(sections)


def generate_footer() -> str:
    """Generate report footer"""
    return f"""## 📝 Disclaimer

This report was generated by **SecCode Agent**, an automated security assessment tool.

- Findings are based on automated scanning and may require manual verification
- False positives may exist and should be validated
- This assessment does not guarantee complete security
- Recommendations should be reviewed by qualified security professionals

---

*Report generated on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}*

*SecCode Agent v1.0.0 - Autonomous Security Assessment*
"""


def generate_full_report(
    scope_name: str,
    targets: list[str],
    exclusions: list[str],
    limitations: list[str],
    findings: list[Finding],
    plan: Optional[AssessmentPlan] = None,
    results: Optional[list[ExecutionResult]] = None,
) -> str:
    """Generate complete assessment report"""
    
    sections = [
        generate_header(scope_name),
        generate_executive_summary(findings, scope_name),
        generate_scope_section(targets, exclusions, limitations),
        generate_methodology_section(plan),
        generate_findings_section(findings),
    ]
    
    if results:
        sections.append(generate_timeline_section(results))
    
    sections.append(generate_recommendations_section(findings))
    sections.append(generate_footer())
    
    return "".join(sections)
