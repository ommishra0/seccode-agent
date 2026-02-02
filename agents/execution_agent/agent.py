"""
SecCode Agent - Execution Agent Core Logic
Executes security assessment commands with safety enforcement.
"""

import json
from typing import Optional

from shared.models import ExecutionResult
from shared.config import ConfigManager, get_llm_client
from .sandbox import CommandSandbox


class ExecutionAgent:
    """
    Execution Agent - Runs security assessment commands safely.
    Enforces allowlists and captures output for analysis.
    """
    
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain", "application/json"]
    
    SYSTEM_PROMPT = """You are a security assessment command executor.
Your role is to help execute and interpret security tool outputs.

When analyzing tool output:
1. Extract key findings (open ports, services, vulnerabilities)
2. Identify potential security issues
3. Note any errors or incomplete scans
4. Suggest follow-up actions

Be precise and technical in your analysis."""

    def __init__(self, allowlist_path: str = "config/allowlist.yaml"):
        """Initialize Execution Agent"""
        self.sandbox = CommandSandbox(allowlist_path)
        self.config = ConfigManager()
        self.llm_client = None
        
        # Only initialize LLM if configured (for output analysis)
        if self.config.is_configured():
            try:
                self.llm_client = get_llm_client(self.config)
            except Exception as e:
                print(f"[Execution Agent] LLM not available: {e}")
    
    async def execute_command(
        self,
        command: str,
        timeout: Optional[int] = None,
    ) -> ExecutionResult:
        """Execute a single command through the sandbox"""
        return await self.sandbox.execute(command, timeout)
    
    def check_command(self, command: str) -> dict:
        """Check if a command is allowed without executing"""
        allowed, reason = self.sandbox.is_command_allowed(command)
        return {
            "command": command,
            "allowed": allowed,
            "reason": reason,
        }
    
    def check_tool(self, tool_name: str) -> dict:
        """Check if a security tool is installed"""
        available = self.sandbox.is_tool_available(tool_name)
        return {
            "tool": tool_name,
            "available": available,
            "message": f"Tool '{tool_name}' is {'available' if available else 'NOT installed'}",
        }
    
    def get_missing_tools(self, commands: list[str]) -> list[str]:
        """Get list of missing tools for a set of commands"""
        return self.sandbox.get_missing_tools(commands)
    
    async def analyze_output(self, command: str, output: str) -> str:
        """Use LLM to analyze command output"""
        if not self.llm_client:
            return "LLM not configured - output analysis unavailable"
        
        prompt = f"""Analyze the following security tool output:

Command: {command}

Output:
```
{output[:10000]}
```

Provide:
1. Key findings
2. Potential security issues
3. Recommended follow-up actions"""

        return await self.llm_client.generate(prompt, self.SYSTEM_PROMPT)
    
    def invoke(self, query: str, context_id: str) -> dict:
        """
        Synchronous wrapper for agent invocation.
        Used by AgentExecutor for A2A task handling.
        """
        import asyncio
        
        query_lower = query.lower()
        
        # Execute command
        if query_lower.startswith("execute:") or query_lower.startswith("run:"):
            parts = query.split(":", 1)
            if len(parts) > 1:
                command = parts[1].strip()
                
                # Check first
                check = self.check_command(command)
                if not check["allowed"]:
                    return {
                        "action": "blocked",
                        "command": command,
                        "reason": check["reason"],
                    }
                
                # Execute
                result = asyncio.run(self.execute_command(command))
                return {
                    "action": "executed",
                    "command": result.command,
                    "exit_code": result.exit_code,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "duration": result.duration_seconds,
                    "truncated": result.truncated,
                }
        
        # Check command allowance
        elif query_lower.startswith("check:"):
            command = query.split(":", 1)[1].strip()
            return self.check_command(command)
        
        # Check tool availability
        elif query_lower.startswith("tool:"):
            tool = query.split(":", 1)[1].strip()
            return self.check_tool(tool)
        
        # Analyze output
        elif query_lower.startswith("analyze:"):
            parts = query.split("|", 1)
            if len(parts) > 1:
                command = parts[0].replace("analyze:", "").strip()
                output = parts[1].strip()
                analysis = asyncio.run(self.analyze_output(command, output))
                return {
                    "action": "analysis",
                    "content": analysis,
                }
        
        return {
            "action": "unknown",
            "message": "Could not parse execution request",
            "supported_actions": [
                "execute: <command>",
                "run: <command>",
                "check: <command>",
                "tool: <tool_name>",
                "analyze: <command> | <output>",
            ],
        }
