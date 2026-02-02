"""
SecCode Agent - Assessment Loop
Core Plan→Act→Observe→Decide loop for autonomous assessments.
"""

import asyncio
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm

from shared.models import (
    Scope,
    AssessmentPlan,
    AssessmentStep,
    ExecutionResult,
    Finding,
    AssessmentSession,
    TaskState,
)
from shared.config import ConfigManager
from .client import OrchestatorClient


class AssessmentLoop:
    """
    Main assessment orchestration loop.
    Implements: Plan → Act → Observe → Decide → Report
    """
    
    def __init__(
        self,
        scope_path: str = "config/scope.yaml",
        interactive: bool = True,
    ):
        self.scope_path = scope_path
        self.interactive = interactive
        self.console = Console()
        self.config = ConfigManager()
        self.client = OrchestatorClient()
        
        self.session: Optional[AssessmentSession] = None
        self.scope: Optional[Scope] = None
        self.plan: Optional[AssessmentPlan] = None
        self.current_step: int = 0
        self.findings: list[Finding] = []
        self.execution_log: list[ExecutionResult] = []
    
    async def initialize(self) -> bool:
        """Initialize assessment session"""
        
        self.console.print()
        self.console.print(Panel.fit(
            "[bold cyan]🔒 SecCode Agent[/bold cyan]\n"
            "Autonomous Security Assessment System",
            border_style="cyan",
        ))
        
        # Check configuration
        if not self.config.is_configured():
            self.console.print("\n[yellow]⚠️  Not configured. Running setup...[/yellow]\n")
            if not self.config.interactive_setup():
                return False
        
        # Create session
        self.session = AssessmentSession(
            session_id=f"sess_{uuid.uuid4().hex[:12]}",
            scope_path=self.scope_path,
            state=TaskState.IN_PROGRESS,
        )
        
        self.console.print(f"\n[dim]Session ID: {self.session.session_id}[/dim]")
        
        # Check agent availability
        self.console.print("\n[bold]Checking agent availability...[/bold]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
        ) as progress:
            task = progress.add_task("Discovering agents...", total=None)
            health = await self.client.check_agents_health()
        
        all_healthy = all(health.values())
        
        for agent, is_up in health.items():
            status = "[green]✓ Online[/green]" if is_up else "[red]✗ Offline[/red]"
            self.console.print(f"  {agent.capitalize()} Agent: {status}")
        
        if not all_healthy:
            self.console.print("\n[yellow]⚠️  Some agents are offline. Start them with:[/yellow]")
            self.console.print("   python -m agents.planning_agent")
            self.console.print("   python -m agents.execution_agent")
            self.console.print("   python -m agents.reporting_agent")
            
            if self.interactive:
                if not Confirm.ask("\nContinue anyway?", default=False):
                    return False
        
        return True
    
    async def plan_phase(self) -> bool:
        """Phase 1: Planning - Load scope and create assessment plan"""
        
        self.console.print("\n[bold cyan]📋 Phase 1: Planning[/bold cyan]")
        
        # Load scope via planning agent
        self.console.print(f"\n[dim]Loading scope: {self.scope_path}[/dim]")
        
        response = await self.client.send_message(
            "planning",
            f"load scope: {self.scope_path}",
            self.session.session_id,
        )
        
        if "error" in response:
            self.console.print(f"[red]Failed to load scope: {response['error']}[/red]")
            return False
        
        self.console.print(f"[green]✓ Scope loaded: {response.get('scope_name', 'Unknown')}[/green]")
        self.console.print(f"  Targets: {response.get('targets', 0)}")
        self.console.print(f"  Exclusions: {response.get('exclusions', 0)}")
        
        # Create assessment plan
        self.console.print("\n[dim]Generating assessment plan...[/dim]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
        ) as progress:
            task = progress.add_task("AI is planning...", total=None)
            response = await self.client.send_message(
                "planning",
                "create plan",
                self.session.session_id,
            )
        
        if "error" in response:
            self.console.print(f"[red]Failed to create plan: {response['error']}[/red]")
            return False
        
        steps = response.get("steps", [])
        self.console.print(f"\n[green]✓ Plan created: {len(steps)} steps[/green]")
        self.console.print(f"  Duration: {response.get('estimated_duration', 'Unknown')}")
        
        # Show plan summary
        self.console.print("\n[bold]Assessment Steps:[/bold]")
        for i, step in enumerate(steps[:5], 1):  # Show first 5
            phase = step.get("phase", "unknown")
            action = step.get("action", "Unknown action")
            self.console.print(f"  {i}. [{phase}] {action}")
        
        if len(steps) > 5:
            self.console.print(f"  ... and {len(steps) - 5} more steps")
        
        # Store plan
        self.plan = AssessmentPlan(
            scope_name=response.get("scope_name", "Unknown"),
            steps=[
                AssessmentStep(
                    step_number=s.get("step_number", i),
                    phase=s.get("phase", "unknown"),
                    action=s.get("action", ""),
                    command=s.get("command"),
                    purpose=s.get("purpose", ""),
                    expected_outcome=s.get("expected_outcome", ""),
                    risk_level=s.get("risk_level", "low"),
                )
                for i, s in enumerate(steps, 1)
            ],
            estimated_duration=response.get("estimated_duration"),
        )
        
        # Confirm before execution
        if self.interactive:
            self.console.print()
            if not Confirm.ask("[yellow]Proceed with execution?[/yellow]", default=True):
                return False
        
        return True
    
    async def execute_phase(self) -> bool:
        """Phase 2: Execute - Run assessment commands"""
        
        self.console.print("\n[bold cyan]⚡ Phase 2: Execution[/bold cyan]")
        
        if not self.plan or not self.plan.steps:
            self.console.print("[red]No plan available[/red]")
            return False
        
        total_steps = len(self.plan.steps)
        
        for i, step in enumerate(self.plan.steps, 1):
            self.current_step = i
            
            self.console.print(f"\n[bold]Step {i}/{total_steps}: {step.action}[/bold]")
            
            if not step.command:
                self.console.print("[dim]No command to execute[/dim]")
                continue
            
            self.console.print(f"[dim]Command: {step.command}[/dim]")
            
            # Check command first
            check_response = await self.client.send_message(
                "execution",
                f"check: {step.command}",
                self.session.session_id,
            )
            
            if not check_response.get("allowed", False):
                self.console.print(f"[yellow]⚠️  Blocked: {check_response.get('reason')}[/yellow]")
                continue
            
            # Execute command
            if self.interactive:
                if not Confirm.ask("Execute this command?", default=True):
                    self.console.print("[dim]Skipped[/dim]")
                    continue
            
            self.console.print("[dim]Executing...[/dim]")
            
            response = await self.client.send_message(
                "execution",
                f"execute: {step.command}",
                self.session.session_id,
            )
            
            if response.get("action") == "executed":
                exit_code = response.get("exit_code", -1)
                duration = response.get("duration", 0)
                
                if exit_code == 0:
                    self.console.print(f"[green]✓ Completed ({duration}s)[/green]")
                else:
                    self.console.print(f"[yellow]⚠️  Exit code: {exit_code}[/yellow]")
                
                # Store result
                result = ExecutionResult(
                    command=step.command,
                    exit_code=exit_code,
                    stdout=response.get("stdout", ""),
                    stderr=response.get("stderr", ""),
                    duration_seconds=duration,
                )
                self.execution_log.append(result)
                
                # Show truncated output
                stdout = response.get("stdout", "")[:500]
                if stdout:
                    self.console.print(f"[dim]{stdout}[/dim]")
            else:
                self.console.print(f"[red]Failed: {response.get('reason', 'Unknown')}[/red]")
        
        self.console.print(f"\n[green]✓ Execution complete: {len(self.execution_log)} commands[/green]")
        return True
    
    async def report_phase(self) -> bool:
        """Phase 3: Report - Generate assessment report"""
        
        self.console.print("\n[bold cyan]📝 Phase 3: Reporting[/bold cyan]")
        
        # Add any findings
        for result in self.execution_log:
            if result.exit_code == 0 and result.stdout:
                # Basic finding detection (simplified)
                if "open" in result.stdout.lower() or "vulnerable" in result.stdout.lower():
                    await self.client.send_message(
                        "reporting",
                        f'add finding: {{"title": "Detected issue", "severity": "info", '
                        f'"description": "Automated detection", "evidence": "{result.stdout[:200]}", '
                        f'"target": "target", "remediation": "Review manually"}}',
                        self.session.session_id,
                    )
        
        # Generate report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = f"reports/assessment_{timestamp}.md"
        
        self.console.print(f"\n[dim]Generating report: {report_path}[/dim]")
        
        response = await self.client.send_message(
            "reporting",
            f"generate report: {report_path}",
            self.session.session_id,
        )
        
        if "error" in response:
            self.console.print(f"[red]Failed to generate report: {response['error']}[/red]")
            return False
        
        summary = response.get("summary", {})
        self.console.print(f"\n[green]✓ Report generated[/green]")
        self.console.print(f"  Total findings: {summary.get('total_findings', 0)}")
        self.console.print(f"  Output: {report_path}")
        
        return True
    
    async def run(self) -> bool:
        """Run the full assessment loop"""
        
        try:
            # Initialize
            if not await self.initialize():
                return False
            
            # Plan
            if not await self.plan_phase():
                return False
            
            # Execute
            if not await self.execute_phase():
                return False
            
            # Report
            if not await self.report_phase():
                return False
            
            # Complete
            self.console.print("\n" + "=" * 50)
            self.console.print(Panel.fit(
                "[bold green]✅ Assessment Complete![/bold green]",
                border_style="green",
            ))
            
            if self.session:
                self.session.state = TaskState.COMPLETED
            
            return True
            
        except KeyboardInterrupt:
            self.console.print("\n[yellow]Assessment cancelled by user[/yellow]")
            return False
            
        except Exception as e:
            self.console.print(f"\n[red]Assessment failed: {e}[/red]")
            return False
            
        finally:
            await self.client.close()
