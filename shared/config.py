"""
SecCode Agent - Configuration Manager
Interactive terminal setup for API keys and provider selection.
Supports: Gemini, OpenRouter, Anthropic (Claude)
"""

import os
import json
from pathlib import Path
from typing import Optional
from enum import Enum

from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.text import Text


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    GEMINI = "gemini"
    OPENROUTER = "openrouter"
    ANTHROPIC = "anthropic"


class ConfigManager:
    """
    Configuration manager for SecCode Agent.
    Handles API key storage and provider selection.
    """
    
    CONFIG_DIR = Path.home() / ".seccode"
    CONFIG_FILE = CONFIG_DIR / "config.json"
    
    PROVIDER_INFO = {
        LLMProvider.GEMINI: {
            "name": "Google Gemini",
            "env_var": "GEMINI_API_KEY",
            "url": "https://aistudio.google.com/app/apikey",
            "model": "gemini-2.0-flash",
        },
        LLMProvider.OPENROUTER: {
            "name": "OpenRouter",
            "env_var": "OPENROUTER_API_KEY",
            "url": "https://openrouter.ai/keys",
            "model": "google/gemini-2.0-flash-exp:free",
        },
        LLMProvider.ANTHROPIC: {
            "name": "Anthropic Claude",
            "env_var": "ANTHROPIC_API_KEY",
            "url": "https://console.anthropic.com/settings/keys",
            "model": "claude-3-5-sonnet-20241022",
        },
    }
    
    def __init__(self):
        self.console = Console()
        self.config = self._load_config()
    
    def _load_config(self) -> dict:
        """Load config from file or return defaults"""
        if self.CONFIG_FILE.exists():
            try:
                with open(self.CONFIG_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {}
        return {}
    
    def _save_config(self) -> None:
        """Save config to file"""
        self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(self.CONFIG_FILE, "w") as f:
            json.dump(self.config, f, indent=2)
        # Set restrictive permissions on config file
        os.chmod(self.CONFIG_FILE, 0o600)
    
    def get_api_key(self, provider: LLMProvider) -> Optional[str]:
        """Get API key for provider from config or environment"""
        env_var = self.PROVIDER_INFO[provider]["env_var"]
        
        # Check environment first
        if os.getenv(env_var):
            return os.getenv(env_var)
        
        # Check config file
        return self.config.get("api_keys", {}).get(provider.value)
    
    def set_api_key(self, provider: LLMProvider, key: str) -> None:
        """Store API key in config"""
        if "api_keys" not in self.config:
            self.config["api_keys"] = {}
        self.config["api_keys"][provider.value] = key
        self._save_config()
    
    def get_provider(self) -> Optional[LLMProvider]:
        """Get selected provider"""
        provider_str = self.config.get("provider")
        if provider_str:
            return LLMProvider(provider_str)
        return None
    
    def set_provider(self, provider: LLMProvider) -> None:
        """Set default provider"""
        self.config["provider"] = provider.value
        self._save_config()
    
    def is_configured(self) -> bool:
        """Check if agent is fully configured"""
        provider = self.get_provider()
        if not provider:
            return False
        return self.get_api_key(provider) is not None
    
    def interactive_setup(self) -> bool:
        """Run interactive first-time setup"""
        self.console.print()
        self.console.print(Panel.fit(
            "[bold cyan]🔐 SecCode Agent Setup[/bold cyan]\n\n"
            "Configure your LLM provider for AI-powered security assessments.",
            border_style="cyan",
        ))
        self.console.print()
        
        # Show provider options
        self.console.print("[bold]Available LLM Providers:[/bold]")
        self.console.print()
        self.console.print("  [green]1.[/green] [bold]Google Gemini[/bold] - Free tier available")
        self.console.print("      Get key: https://aistudio.google.com/app/apikey")
        self.console.print()
        self.console.print("  [green]2.[/green] [bold]OpenRouter[/bold] - Multiple models, some free")
        self.console.print("      Get key: https://openrouter.ai/keys")
        self.console.print()
        self.console.print("  [green]3.[/green] [bold]Anthropic Claude[/bold] - Premium quality")
        self.console.print("      Get key: https://console.anthropic.com/settings/keys")
        self.console.print()
        
        # Select provider
        choice = Prompt.ask(
            "[bold]Select provider[/bold]",
            choices=["1", "2", "3"],
            default="1",
        )
        
        provider_map = {
            "1": LLMProvider.GEMINI,
            "2": LLMProvider.OPENROUTER,
            "3": LLMProvider.ANTHROPIC,
        }
        provider = provider_map[choice]
        provider_info = self.PROVIDER_INFO[provider]
        
        self.console.print()
        self.console.print(f"[cyan]Selected: {provider_info['name']}[/cyan]")
        self.console.print()
        
        # Check if key already exists
        existing_key = self.get_api_key(provider)
        if existing_key:
            masked = existing_key[:8] + "..." + existing_key[-4:]
            self.console.print(f"[yellow]Existing key found: {masked}[/yellow]")
            if not Confirm.ask("Use existing key?", default=True):
                existing_key = None
        
        if not existing_key:
            self.console.print(f"[dim]Get your API key from: {provider_info['url']}[/dim]")
            self.console.print()
            api_key = Prompt.ask(
                f"[bold]Enter {provider_info['name']} API Key[/bold]",
                password=True,
            )
            
            if not api_key or len(api_key) < 10:
                self.console.print("[red]Invalid API key. Setup cancelled.[/red]")
                return False
            
            self.set_api_key(provider, api_key)
        
        self.set_provider(provider)
        
        self.console.print()
        self.console.print(Panel.fit(
            "[bold green]✅ Setup Complete![/bold green]\n\n"
            f"Provider: {provider_info['name']}\n"
            f"Model: {provider_info['model']}\n"
            f"Config saved to: {self.CONFIG_FILE}",
            border_style="green",
        ))
        
        return True
    
    def show_status(self) -> None:
        """Display current configuration status"""
        provider = self.get_provider()
        
        if not provider:
            self.console.print("[yellow]⚠️  Not configured. Run setup first.[/yellow]")
            return
        
        provider_info = self.PROVIDER_INFO[provider]
        api_key = self.get_api_key(provider)
        
        if api_key:
            masked = api_key[:8] + "..." + api_key[-4:]
            status = f"[green]✓ Configured[/green]\n  Key: {masked}"
        else:
            status = "[red]✗ API key missing[/red]"
        
        self.console.print(Panel(
            f"[bold]Provider:[/bold] {provider_info['name']}\n"
            f"[bold]Model:[/bold] {provider_info['model']}\n"
            f"[bold]Status:[/bold] {status}",
            title="[bold cyan]SecCode Agent Config[/bold cyan]",
            border_style="cyan",
        ))


def get_llm_client(config: ConfigManager):
    """
    Get LLM client based on configured provider.
    Returns a unified interface for all providers.
    """
    provider = config.get_provider()
    api_key = config.get_api_key(provider)
    
    if not api_key:
        raise ValueError(f"API key not found for {provider.value}")
    
    if provider == LLMProvider.GEMINI:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        return GeminiClient(api_key)
    
    elif provider == LLMProvider.OPENROUTER:
        return OpenRouterClient(api_key)
    
    elif provider == LLMProvider.ANTHROPIC:
        return AnthropicClient(api_key)
    
    raise ValueError(f"Unknown provider: {provider}")


class GeminiClient:
    """Gemini API client wrapper"""
    
    def __init__(self, api_key: str):
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-2.0-flash")
    
    async def generate(self, prompt: str, system: str = "") -> str:
        """Generate response from Gemini"""
        if system:
            model = __import__("google.generativeai", fromlist=["GenerativeModel"]).GenerativeModel(
                "gemini-2.0-flash",
                system_instruction=system,
            )
        else:
            model = self.model
        
        response = await model.generate_content_async(prompt)
        return response.text


class OpenRouterClient:
    """OpenRouter API client wrapper"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = "google/gemini-2.0-flash-exp:free"
    
    async def generate(self, prompt: str, system: str = "") -> str:
        """Generate response via OpenRouter"""
        import httpx
        
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://github.com/seccode-agent",
                    "X-Title": "SecCode Agent",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                },
                timeout=60.0,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]


class AnthropicClient:
    """Anthropic Claude API client wrapper"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.anthropic.com/v1"
        self.model = "claude-3-5-sonnet-20241022"
    
    async def generate(self, prompt: str, system: str = "") -> str:
        """Generate response via Anthropic"""
        import httpx
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "max_tokens": 4096,
                    "system": system if system else "You are a helpful assistant.",
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=60.0,
            )
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]


# CLI command for setup
def run_setup():
    """Run interactive setup from command line"""
    config = ConfigManager()
    
    if config.is_configured():
        config.show_status()
        console = Console()
        if Confirm.ask("\n[yellow]Reconfigure?[/yellow]", default=False):
            config.interactive_setup()
    else:
        config.interactive_setup()


if __name__ == "__main__":
    run_setup()
