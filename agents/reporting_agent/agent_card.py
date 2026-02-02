"""
SecCode Agent - Reporting Agent Card
A2A AgentCard definition for the Reporting Agent.
"""

import os
from shared.a2a_utils import create_agent_card


def get_reporting_agent_card(host: str = "localhost", port: int = 8003):
    """Create the AgentCard for the Reporting Agent"""
    
    base_url = os.getenv("REPORTING_AGENT_URL", f"http://{host}:{port}")
    
    skills = [
        {
            "id": "add_finding",
            "name": "Add Finding",
            "description": "Add a security finding to the assessment report",
            "tags": ["finding", "vulnerability", "documentation"],
            "examples": [
                'add finding: {"title": "Open SSH", "severity": "info", "target": "192.168.1.1"}',
            ],
        },
        {
            "id": "generate_report",
            "name": "Generate Report",
            "description": "Generate a complete Markdown security assessment report",
            "tags": ["report", "documentation", "export"],
            "examples": [
                "generate report",
                "generate report: reports/assessment.md",
            ],
        },
        {
            "id": "rate_severity",
            "name": "Rate Severity",
            "description": "Use AI to suggest severity rating for a finding",
            "tags": ["severity", "rating", "classification"],
            "examples": [
                "rate: Open SSH port with weak password authentication",
            ],
        },
        {
            "id": "get_summary",
            "name": "Get Summary",
            "description": "Get summary statistics of current findings",
            "tags": ["summary", "statistics", "status"],
            "examples": [
                "summary",
                "status",
            ],
        },
    ]
    
    return create_agent_card(
        name="seccode_reporting_agent",
        description="Security Report Generation Agent - Creates professional Markdown assessment reports with findings and recommendations",
        url=base_url,
        skills=skills,
        version="1.0.0",
        streaming=False,
    )
