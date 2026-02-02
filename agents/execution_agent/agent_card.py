"""
SecCode Agent - Execution Agent Card
A2A AgentCard definition for the Execution Agent.
"""

import os
from shared.a2a_utils import create_agent_card


def get_execution_agent_card(host: str = "localhost", port: int = 8002):
    """Create the AgentCard for the Execution Agent"""
    
    base_url = os.getenv("EXECUTION_AGENT_URL", f"http://{host}:{port}")
    
    skills = [
        {
            "id": "execute_command",
            "name": "Execute Command",
            "description": "Execute an approved security assessment command and capture output",
            "tags": ["execution", "command", "shell"],
            "examples": [
                "execute: nmap -sV -p 80,443 192.168.1.1",
                "run: gobuster dir -u http://target -w /usr/share/wordlists/common.txt",
            ],
        },
        {
            "id": "check_command",
            "name": "Check Command",
            "description": "Verify if a command is allowed before execution",
            "tags": ["validation", "allowlist", "safety"],
            "examples": [
                "check: nmap -sV target",
                "check: rm -rf /",
            ],
        },
        {
            "id": "check_tool",
            "name": "Check Tool Availability",
            "description": "Check if a security tool is installed on the system",
            "tags": ["tools", "installation", "availability"],
            "examples": [
                "tool: nmap",
                "tool: nikto",
            ],
        },
        {
            "id": "analyze_output",
            "name": "Analyze Output",
            "description": "Use AI to analyze security tool output and extract findings",
            "tags": ["analysis", "interpretation", "findings"],
            "examples": [
                "analyze: nmap scan | <scan output>",
            ],
        },
    ]
    
    return create_agent_card(
        name="seccode_execution_agent",
        description="Security Command Execution Agent - Safely executes approved security tools with output capture",
        url=base_url,
        skills=skills,
        version="1.0.0",
        streaming=False,
    )
