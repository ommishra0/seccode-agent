"""
SecCode Agent - Planning Agent Core Logic
Uses Gemini API for intelligent assessment planning.
"""

import os
import json
import yaml
from pathlib import Path
from typing import Optional

import google.generativeai as genai

from shared.models import (
    Scope,
    Target,
    Authorization,
    AssessmentPlan,
    AssessmentStep,
)


class PlanningAgent:
    """
    Planning Agent - Creates assessment plans based on scope.
    Uses Gemini LLM for intelligent planning decisions.
    """
    
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain", "application/json"]
    
    SYSTEM_PROMPT = """You are a professional security assessment planner.
Your role is to create detailed, step-by-step assessment plans for authorized security testing.

IMPORTANT PRINCIPLES:
1. AUTHORIZATION FIRST - Only plan for explicitly authorized targets
2. EXPLAIN BEFORE ACT - Every action must have a clear purpose
3. OBSERVE BEFORE DECIDE - Plan for data collection before exploitation
4. STOP AT PROOF - Find evidence, don't cause damage
5. EVERYTHING LOGGED - All actions must be auditable

When creating assessment plans, organize into phases:
1. RECONNAISSANCE - Passive information gathering
2. ENUMERATION - Active service/port discovery
3. VULNERABILITY SCANNING - Automated vulnerability detection
4. MANUAL VERIFICATION - Validate findings without exploitation

For each step, provide:
- Action: What command/tool to run
- Purpose: Why this step is needed
- Expected Outcome: What information we expect
- Risk Level: low/medium/high

Output your plan as valid JSON matching this structure:
{
    "steps": [
        {
            "step_number": 1,
            "phase": "reconnaissance",
            "action": "Run nmap scan",
            "command": "nmap -sV -sC -p- {target}",
            "purpose": "Discover open ports and services",
            "expected_outcome": "List of open ports with service versions",
            "risk_level": "low"
        }
    ],
    "estimated_duration": "30 minutes"
}

Be thorough but efficient. Prioritize non-intrusive techniques."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize Planning Agent with Gemini API"""
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable required")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=self.SYSTEM_PROMPT,
        )
        self.scope: Optional[Scope] = None
        self.authorization: Optional[Authorization] = None

    def load_scope(self, scope_path: str) -> Scope:
        """Load and parse scope configuration"""
        path = Path(scope_path)
        if not path.exists():
            raise FileNotFoundError(f"Scope file not found: {scope_path}")
        
        with open(path, "r") as f:
            data = yaml.safe_load(f)
        
        scope_data = data.get("scope", {})
        assessment_data = data.get("assessment", {})
        
        targets = []
        for t in scope_data.get("targets", []):
            targets.append(Target(
                ip=t.get("ip"),
                domain=t.get("domain"),
                ports=t.get("ports", []),
                description=t.get("description"),
            ))
        
        self.scope = Scope(
            name=scope_data.get("name", "Unnamed Assessment"),
            description=scope_data.get("description"),
            targets=targets,
            exclusions=scope_data.get("exclusions", []),
            max_steps=assessment_data.get("max_steps", 100),
            command_timeout=assessment_data.get("command_timeout", 300),
        )
        return self.scope

    def load_authorization(self, auth_path: str) -> Authorization:
        """Load and validate authorization file"""
        path = Path(auth_path)
        if not path.exists():
            raise FileNotFoundError(f"Authorization file not found: {auth_path}")
        
        with open(path, "r") as f:
            data = yaml.safe_load(f)
        
        auth_data = data.get("authorization", {})
        authorizer = auth_data.get("authorizer", {})
        assessment = auth_data.get("assessment", {})
        
        self.authorization = Authorization(
            authorizer_name=authorizer.get("name", "Unknown"),
            authorizer_org=authorizer.get("organization", "Unknown"),
            start_date=assessment.get("start_date", ""),
            end_date=assessment.get("end_date", ""),
            authorized_targets=auth_data.get("authorized_targets", []),
            limitations=auth_data.get("limitations", []),
        )
        return self.authorization

    def validate_target(self, target: str) -> bool:
        """Check if target is within authorized scope"""
        if not self.scope:
            return False
        
        # Check exclusions first
        if target in self.scope.exclusions:
            return False
        
        # Check if target matches any allowed target
        for t in self.scope.targets:
            if t.ip and (target == t.ip or target.startswith(t.ip.split('/')[0])):
                return True
            if t.domain and target == t.domain:
                return True
        
        return False

    async def create_plan(self, context_id: str) -> AssessmentPlan:
        """Generate an assessment plan using Gemini"""
        if not self.scope:
            raise ValueError("Scope must be loaded before creating a plan")
        
        # Build target description for LLM
        target_desc = []
        for t in self.scope.targets:
            if t.ip:
                ports_str = ", ".join(map(str, t.ports)) if t.ports else "all"
                target_desc.append(f"- IP: {t.ip}, Ports: {ports_str}")
            if t.domain:
                target_desc.append(f"- Domain: {t.domain}")
        
        prompt = f"""Create a detailed security assessment plan for the following scope:

Assessment Name: {self.scope.name}
Description: {self.scope.description or 'Standard security assessment'}

Targets:
{chr(10).join(target_desc)}

Exclusions: {', '.join(self.scope.exclusions) or 'None'}

Requirements:
- Maximum steps: {self.scope.max_steps}
- Command timeout: {self.scope.command_timeout} seconds
- Focus on non-destructive reconnaissance and enumeration
- Include web application testing if port 80/443 is in scope

Generate a comprehensive but efficient plan."""

        response = await self.model.generate_content_async(prompt)
        
        # Parse the response
        try:
            # Extract JSON from response
            text = response.text
            # Find JSON block
            start = text.find('{')
            end = text.rfind('}') + 1
            if start >= 0 and end > start:
                json_str = text[start:end]
                plan_data = json.loads(json_str)
            else:
                raise ValueError("No valid JSON found in response")
            
            steps = []
            for s in plan_data.get("steps", []):
                steps.append(AssessmentStep(
                    step_number=s.get("step_number", len(steps) + 1),
                    phase=s.get("phase", "unknown"),
                    action=s.get("action", ""),
                    command=s.get("command"),
                    purpose=s.get("purpose", ""),
                    expected_outcome=s.get("expected_outcome", ""),
                    risk_level=s.get("risk_level", "low"),
                ))
            
            return AssessmentPlan(
                scope_name=self.scope.name,
                steps=steps,
                estimated_duration=plan_data.get("estimated_duration"),
            )
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse plan from LLM response: {e}")

    async def explain_action(self, action: str, command: str) -> str:
        """Generate explanation for a specific action"""
        prompt = f"""Explain why this security assessment action is necessary:

Action: {action}
Command: {command}

Provide:
1. Purpose of this action
2. What information it will collect
3. Potential risks and mitigations
4. Expected output format

Keep the explanation concise but thorough."""

        response = await self.model.generate_content_async(prompt)
        return response.text

    def invoke(self, query: str, context_id: str) -> dict:
        """
        Synchronous wrapper for agent invocation.
        Used by AgentExecutor for A2A task handling.
        """
        import asyncio
        
        # Parse the query to determine action
        query_lower = query.lower()
        
        if "load scope" in query_lower or "parse scope" in query_lower:
            # Extract path from query
            parts = query.split(":")
            if len(parts) > 1:
                path = parts[1].strip()
                scope = self.load_scope(path)
                return {
                    "action": "scope_loaded",
                    "scope_name": scope.name,
                    "targets": len(scope.targets),
                    "exclusions": len(scope.exclusions),
                }
        
        elif "create plan" in query_lower or "generate plan" in query_lower:
            plan = asyncio.run(self.create_plan(context_id))
            return {
                "action": "plan_created",
                "scope_name": plan.scope_name,
                "total_steps": len(plan.steps),
                "estimated_duration": plan.estimated_duration,
                "steps": [s.model_dump() for s in plan.steps],
            }
        
        elif "explain" in query_lower:
            # Extract action and command
            parts = query.split("|")
            if len(parts) >= 2:
                action = parts[0].replace("explain", "").strip()
                command = parts[1].strip()
                explanation = asyncio.run(self.explain_action(action, command))
                return {
                    "action": "explanation",
                    "content": explanation,
                }
        
        return {
            "action": "unknown",
            "message": "Could not parse planning request",
            "supported_actions": [
                "load scope: <path>",
                "create plan",
                "explain <action> | <command>",
            ],
        }
