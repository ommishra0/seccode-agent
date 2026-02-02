"""
SecCode Agent - Planning Agent Card
A2A AgentCard definition for the Planning Agent.
"""

import os
from shared.a2a_utils import create_agent_card


def get_planning_agent_card(host: str = "localhost", port: int = 8001):
    """Create the AgentCard for the Planning Agent"""
    
    # Allow override via environment variable for deployment
    base_url = os.getenv("PLANNING_AGENT_URL", f"http://{host}:{port}")
    
    skills = [
        {
            "id": "analyze_scope",
            "name": "Analyze Scope",
            "description": "Parse and validate a scope.yaml file to understand assessment targets",
            "tags": ["scope", "configuration", "targets"],
            "examples": [
                "load scope: config/scope.yaml",
                "parse scope: /path/to/scope.yaml",
            ],
        },
        {
            "id": "create_assessment_plan",
            "name": "Create Assessment Plan",
            "description": "Generate a step-by-step security assessment plan based on loaded scope",
            "tags": ["planning", "assessment", "methodology"],
            "examples": [
                "create plan",
                "generate assessment plan",
            ],
        },
        {
            "id": "explain_action",
            "name": "Explain Action",
            "description": "Provide detailed rationale and explanation for a specific assessment action",
            "tags": ["explanation", "rationale", "documentation"],
            "examples": [
                "explain port scan | nmap -sV -p 80,443 target",
                "explain web enumeration | gobuster dir -u http://target",
            ],
        },
    ]
    
    return create_agent_card(
        name="seccode_planning_agent",
        description="Security Assessment Planning Agent - Analyzes scope and creates detailed assessment plans using AI reasoning",
        url=base_url,
        skills=skills,
        version="1.0.0",
        streaming=False,
    )
