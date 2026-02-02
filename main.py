"""
SecCode Agent - Main CLI Entry Point
Interactive terminal interface for security assessments.
"""

import asyncio
import argparse
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.config import ConfigManager, run_setup
from orchestrator.loop import AssessmentLoop


app = typer.Typer(
    name="seccode",
    help="SecCode Agent - Autonomous Security Assessment System",
    add_completion=False,
)
console = Console()


BANNER = """
[bold cyan]
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   ███████╗███████╗ ██████╗ ██████╗ ██████╗ ██████╗ ███████╗  ║
║   ██╔════╝██╔════╝██╔════╝██╔════╝██╔═══██╗██╔══██╗██╔════╝  ║
║   ███████╗█████╗  ██║     ██║     ██║   ██║██║  ██║█████╗    ║
║   ╚════██║██╔══╝  ██║     ██║     ██║   ██║██║  ██║██╔══╝    ║
║   ███████║███████╗╚██████╗╚██████╗╚██████╔╝██████╔╝███████╗  ║
║   ╚══════╝╚══════╝ ╚═════╝ ╚═════╝ ╚═════╝ ╚═════╝ ╚══════╝  ║
║                                                               ║
║      Autonomous Security Assessment Agent                     ║
║      Powered by Google A2A Protocol + Gemini                 ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
[/bold cyan]
"""


@app.command()
def setup():
    """Configure API keys and LLM provider"""
    console.print(BANNER)
    run_setup()


@app.command()
def status():
    """Show current configuration status"""
    console.print(BANNER)
    config = ConfigManager()
    config.show_status()


@app.command()
def assess(
    scope: str = typer.Option(
        "config/scope.yaml",
        "--scope", "-s",
        help="Path to scope configuration file",
    ),
    auto: bool = typer.Option(
        False,
        "--auto", "-a",
        help="Run in non-interactive mode",
    ),
):
    """Run a security assessment"""
    console.print(BANNER)
    
    config = ConfigManager()
    
    # Ensure configuration
    if not config.is_configured():
        console.print("[yellow]First-time setup required...[/yellow]\n")
        if not config.interactive_setup():
            console.print("[red]Setup cancelled. Cannot proceed.[/red]")
            raise typer.Exit(1)
    
    # Check scope file
    scope_path = Path(scope)
    if not scope_path.exists():
        console.print(f"[red]Scope file not found: {scope}[/red]")
        console.print("[dim]Create a scope.yaml or use --scope to specify the path[/dim]")
        raise typer.Exit(1)
    
    # Run assessment
    loop = AssessmentLoop(
        scope_path=str(scope_path),
        interactive=not auto,
    )
    
    success = asyncio.run(loop.run())
    raise typer.Exit(0 if success else 1)


@app.command()
def agents():
    """Start all A2A agent servers"""
    console.print(BANNER)
    console.print("[bold]Starting SecCode Agent Servers...[/bold]\n")
    
    console.print("Run each agent in a separate terminal:")
    console.print()
    console.print("  [green]# Planning Agent (port 8001)[/green]")
    console.print("  python -m agents.planning_agent")
    console.print()
    console.print("  [green]# Execution Agent (port 8002)[/green]")
    console.print("  python -m agents.execution_agent")
    console.print()
    console.print("  [green]# Reporting Agent (port 8003)[/green]")
    console.print("  python -m agents.reporting_agent")
    console.print()
    console.print("[dim]Each agent exposes /.well-known/agent.json for A2A discovery[/dim]")


@app.command()
def version():
    """Show version information"""
    console.print(BANNER)
    console.print("[bold]SecCode Agent[/bold] v1.0.0")
    console.print()
    console.print("Components:")
    console.print("  • Planning Agent - AI-powered assessment planning")
    console.print("  • Execution Agent - Sandboxed command execution")
    console.print("  • Reporting Agent - Markdown report generation")
    console.print()
    console.print("Protocols:")
    console.print("  • Google A2A (Agent-to-Agent)")
    console.print("  • JSON-RPC 2.0")
    console.print()
    console.print("LLM Providers:")
    console.print("  • Google Gemini")
    console.print("  • OpenRouter")
    console.print("  • Anthropic Claude")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """SecCode Agent - Autonomous Security Assessment"""
    if ctx.invoked_subcommand is None:
        # Show banner and prompt for action
        console.print(BANNER)
        
        config = ConfigManager()
        
        if not config.is_configured():
            console.print("[yellow]Welcome! Let's set up your SecCode Agent.[/yellow]\n")
            config.interactive_setup()
        else:
            config.show_status()
            console.print()
            console.print("[bold]Commands:[/bold]")
            console.print("  seccode setup   - Configure API keys")
            console.print("  seccode assess  - Run security assessment")
            console.print("  seccode agents  - Start agent servers")
            console.print("  seccode --help  - Show all options")


if __name__ == "__main__":
    app()
