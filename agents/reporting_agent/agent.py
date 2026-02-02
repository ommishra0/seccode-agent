"""
SecCode Agent - Reporting Agent Core Logic
Generates professional Markdown security assessment reports.
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from shared.models import (
    Severity,
    Finding,
    AssessmentPlan,
    ExecutionResult,
    Scope,
)
from shared.config import ConfigManager, get_llm_client
from .templates import generate_full_report


class ReportingAgent:
    """
    Reporting Agent - Generates security assessment reports.
    Uses templates and AI for findings analysis.
    """
    
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain", "application/json"]
    
    SYSTEM_PROMPT = """You are a security report writer.
Your role is to create clear, professional security findings.

When writing findings:
1. Use clear, non-technical language where possible
2. Include specific evidence and reproduction steps
3. Provide actionable remediation guidance
4. Rate severity based on impact and exploitability

Severity guidelines:
- CRITICAL: Remote code execution, authentication bypass, data breach
- HIGH: Privilege escalation, sensitive data exposure
- MEDIUM: Information disclosure, missing security controls
- LOW: Best practice violations, minor issues
- INFO: Informational findings, no direct risk"""

    def __init__(self):
        """Initialize Reporting Agent"""
        self.config = ConfigManager()
        self.llm_client = None
        self.findings: list[Finding] = []
        self.execution_log: list[ExecutionResult] = []
        self.scope: Optional[Scope] = None
        self.plan: Optional[AssessmentPlan] = None
        
        if self.config.is_configured():
            try:
                self.llm_client = get_llm_client(self.config)
            except Exception as e:
                print(f"[Reporting Agent] LLM not available: {e}")
    
    def add_finding(
        self,
        title: str,
        severity: str,
        description: str,
        evidence: str,
        target: str,
        remediation: str,
        cvss: Optional[float] = None,
        cve: Optional[str] = None,
    ) -> Finding:
        """Add a new finding to the report"""
        
        finding = Finding(
            id=f"FIND-{uuid.uuid4().hex[:8].upper()}",
            title=title,
            severity=Severity(severity.lower()),
            description=description,
            evidence=evidence,
            affected_target=target,
            remediation=remediation,
            cvss_score=cvss,
            cve_id=cve,
        )
        self.findings.append(finding)
        return finding
    
    def add_execution_result(self, result: ExecutionResult) -> None:
        """Add command execution to the log"""
        self.execution_log.append(result)
    
    def set_scope(self, scope: Scope) -> None:
        """Set the assessment scope"""
        self.scope = scope
    
    def set_plan(self, plan: AssessmentPlan) -> None:
        """Set the assessment plan"""
        self.plan = plan
    
    async def rate_severity(self, finding_description: str) -> str:
        """Use AI to suggest severity rating"""
        if not self.llm_client:
            return "medium"
        
        prompt = f"""Rate the severity of this security finding:

{finding_description}

Respond with ONLY one word: critical, high, medium, low, or info"""

        response = await self.llm_client.generate(prompt, self.SYSTEM_PROMPT)
        
        # Extract severity from response
        response_lower = response.lower().strip()
        for sev in ["critical", "high", "medium", "low", "info"]:
            if sev in response_lower:
                return sev
        
        return "medium"
    
    async def generate_remediation(self, finding: dict) -> str:
        """Use AI to generate remediation guidance"""
        if not self.llm_client:
            return "Review and address this security finding according to industry best practices."
        
        prompt = f"""Generate remediation guidance for this security finding:

Title: {finding.get('title', 'Unknown')}
Description: {finding.get('description', 'No description')}
Severity: {finding.get('severity', 'unknown')}

Provide specific, actionable steps to fix this issue. Keep it concise (2-3 sentences)."""

        return await self.llm_client.generate(prompt, self.SYSTEM_PROMPT)
    
    def generate_report(self, output_path: Optional[str] = None) -> str:
        """Generate the full assessment report"""
        
        scope_name = self.scope.name if self.scope else "Security Assessment"
        targets = []
        exclusions = []
        limitations = []
        
        if self.scope:
            for t in self.scope.targets:
                if t.ip:
                    targets.append(t.ip)
                if t.domain:
                    targets.append(t.domain)
            exclusions = self.scope.exclusions
        
        report = generate_full_report(
            scope_name=scope_name,
            targets=targets,
            exclusions=exclusions,
            limitations=limitations,
            findings=self.findings,
            plan=self.plan,
            results=self.execution_log,
        )
        
        if output_path:
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"[Reporting Agent] Report saved to: {path}")
        
        return report
    
    def get_summary(self) -> dict:
        """Get report summary statistics"""
        counts = {s.value: 0 for s in Severity}
        for f in self.findings:
            counts[f.severity.value] += 1
        
        return {
            "total_findings": len(self.findings),
            "by_severity": counts,
            "commands_executed": len(self.execution_log),
            "scope": self.scope.name if self.scope else None,
        }
    
    def invoke(self, query: str, context_id: str) -> dict:
        """
        Synchronous wrapper for agent invocation.
        Used by AgentExecutor for A2A task handling.
        """
        import asyncio
        
        query_lower = query.lower()
        
        # Add finding
        if query_lower.startswith("add finding:") or query_lower.startswith("finding:"):
            try:
                # Parse JSON finding data
                json_str = query.split(":", 1)[1].strip()
                data = json.loads(json_str)
                
                finding = self.add_finding(
                    title=data.get("title", "Unknown Finding"),
                    severity=data.get("severity", "medium"),
                    description=data.get("description", ""),
                    evidence=data.get("evidence", ""),
                    target=data.get("target", "unknown"),
                    remediation=data.get("remediation", ""),
                    cvss=data.get("cvss"),
                    cve=data.get("cve"),
                )
                return {
                    "action": "finding_added",
                    "finding_id": finding.id,
                    "title": finding.title,
                    "severity": finding.severity.value,
                }
            except json.JSONDecodeError as e:
                return {"action": "error", "message": f"Invalid JSON: {e}"}
        
        # Generate report
        elif "generate report" in query_lower or "create report" in query_lower:
            # Check for output path
            parts = query.split(":")
            output_path = None
            if len(parts) > 1:
                output_path = parts[-1].strip()
            
            report = self.generate_report(output_path)
            summary = self.get_summary()
            
            return {
                "action": "report_generated",
                "summary": summary,
                "report_length": len(report),
                "output_path": output_path,
                "report": report if not output_path else "(saved to file)",
            }
        
        # Get summary
        elif "summary" in query_lower or "status" in query_lower:
            return {
                "action": "summary",
                **self.get_summary(),
            }
        
        # Rate severity
        elif "rate:" in query_lower:
            description = query.split(":", 1)[1].strip()
            severity = asyncio.run(self.rate_severity(description))
            return {
                "action": "severity_rated",
                "suggested_severity": severity,
            }
        
        return {
            "action": "unknown",
            "message": "Could not parse reporting request",
            "supported_actions": [
                "add finding: {json}",
                "generate report",
                "generate report: /path/to/output.md",
                "summary",
                "rate: <finding description>",
            ],
        }
