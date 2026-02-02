"""
SecCode Agent - Sandboxed Command Executor
Safe command execution with allowlist enforcement and resource limits.
"""

import asyncio
import re
import shlex
import shutil
import time
from pathlib import Path
from typing import Optional
import yaml

from shared.models import ExecutionResult


class CommandSandbox:
    """
    Sandboxed command execution with safety features:
    - Allowlist/denylist enforcement
    - Timeout limits
    - Output capture and truncation
    - Resource limits (when available)
    """
    
    MAX_OUTPUT_SIZE = 100_000  # 100KB max output
    
    def __init__(self, allowlist_path: str = "config/allowlist.yaml"):
        self.allowed_commands: list[str] = []
        self.denied_commands: list[str] = []
        self.denied_patterns: list[str] = []
        self.metasploit_allowed: list[str] = []
        self.metasploit_denied: list[str] = []
        self.default_timeout: int = 300
        
        self._load_allowlist(allowlist_path)
    
    def _load_allowlist(self, path: str) -> None:
        """Load allowlist configuration"""
        config_path = Path(path)
        
        if not config_path.exists():
            # Use defaults if no config
            self.allowed_commands = [
                "nmap", "ping", "curl", "wget", "dig", "host",
                "grep", "cat", "head", "tail", "wc",
            ]
            self.denied_commands = [
                "rm", "dd", "mkfs", "shutdown", "reboot",
            ]
            self.denied_patterns = [
                "rm -rf", "nc -e", "| bash", "bash -i",
            ]
            return
        
        with open(config_path, "r") as f:
            data = yaml.safe_load(f)
        
        self.allowed_commands = data.get("allowed_commands", [])
        self.denied_commands = data.get("denied_commands", [])
        self.denied_patterns = data.get("denied_patterns", [])
        
        msf = data.get("metasploit", {})
        self.metasploit_allowed = msf.get("allowed_modules", [])
        self.metasploit_denied = msf.get("denied_modules", [])
    
    def is_command_allowed(self, command: str) -> tuple[bool, str]:
        """
        Check if a command is allowed.
        Returns (allowed: bool, reason: str)
        """
        # Parse the command
        try:
            parts = shlex.split(command)
        except ValueError:
            parts = command.split()
        
        if not parts:
            return False, "Empty command"
        
        base_cmd = Path(parts[0]).name  # Get just the binary name
        
        # Check denied commands first
        if base_cmd in self.denied_commands:
            return False, f"Command '{base_cmd}' is in deny list"
        
        # Check denied patterns
        for pattern in self.denied_patterns:
            if pattern.lower() in command.lower():
                return False, f"Command contains denied pattern: '{pattern}'"
        
        # Check if command is in allowlist
        if base_cmd not in self.allowed_commands:
            return False, f"Command '{base_cmd}' is not in allow list"
        
        # Special handling for metasploit
        if base_cmd == "msfconsole":
            return self._check_metasploit(command)
        
        return True, "Command allowed"
    
    def _check_metasploit(self, command: str) -> tuple[bool, str]:
        """Check metasploit command restrictions"""
        # Check for denied modules
        for denied in self.metasploit_denied:
            if denied in command:
                return False, f"Metasploit module type '{denied}' is denied"
        
        # Check if using allowed modules
        has_allowed = any(
            allowed in command
            for allowed in self.metasploit_allowed
        )
        
        if not has_allowed and "-x" in command:
            return False, "Metasploit command must use allowed module types only"
        
        return True, "Metasploit command allowed"
    
    def is_tool_available(self, tool: str) -> bool:
        """Check if a tool is installed on the system"""
        return shutil.which(tool) is not None
    
    def get_missing_tools(self, commands: list[str]) -> list[str]:
        """Get list of tools that need to be installed"""
        missing = []
        for cmd in commands:
            try:
                base_cmd = shlex.split(cmd)[0]
                tool_name = Path(base_cmd).name
                if not self.is_tool_available(tool_name):
                    if tool_name not in missing:
                        missing.append(tool_name)
            except (ValueError, IndexError):
                continue
        return missing
    
    async def execute(
        self,
        command: str,
        timeout: Optional[int] = None,
        cwd: Optional[str] = None,
    ) -> ExecutionResult:
        """
        Execute a command safely in a sandbox.
        
        Args:
            command: The command to execute
            timeout: Timeout in seconds (default: 300)
            cwd: Working directory
        
        Returns:
            ExecutionResult with output and exit code
        """
        timeout = timeout or self.default_timeout
        start_time = time.time()
        
        # Validate command
        allowed, reason = self.is_command_allowed(command)
        if not allowed:
            return ExecutionResult(
                command=command,
                exit_code=-1,
                stdout="",
                stderr=f"BLOCKED: {reason}",
                duration_seconds=0,
            )
        
        try:
            # Create subprocess
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
            )
            
            try:
                # Wait with timeout
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout,
                )
                exit_code = process.returncode
                
            except asyncio.TimeoutError:
                # Kill process on timeout
                process.kill()
                await process.wait()
                return ExecutionResult(
                    command=command,
                    exit_code=-124,
                    stdout="",
                    stderr=f"TIMEOUT: Command exceeded {timeout} second limit",
                    duration_seconds=timeout,
                )
            
            # Decode and truncate output
            stdout = self._decode_and_truncate(stdout_bytes)
            stderr = self._decode_and_truncate(stderr_bytes)
            
            duration = time.time() - start_time
            truncated = (
                len(stdout_bytes) > self.MAX_OUTPUT_SIZE or
                len(stderr_bytes) > self.MAX_OUTPUT_SIZE
            )
            
            return ExecutionResult(
                command=command,
                exit_code=exit_code or 0,
                stdout=stdout,
                stderr=stderr,
                duration_seconds=round(duration, 2),
                truncated=truncated,
            )
            
        except Exception as e:
            duration = time.time() - start_time
            return ExecutionResult(
                command=command,
                exit_code=-1,
                stdout="",
                stderr=f"EXECUTION ERROR: {str(e)}",
                duration_seconds=round(duration, 2),
            )
    
    def _decode_and_truncate(self, data: bytes) -> str:
        """Decode bytes and truncate if necessary"""
        try:
            text = data.decode("utf-8", errors="replace")
        except UnicodeDecodeError:
            text = data.decode("latin-1", errors="replace")
        
        if len(text) > self.MAX_OUTPUT_SIZE:
            text = text[:self.MAX_OUTPUT_SIZE] + "\n[... OUTPUT TRUNCATED ...]"
        
        return text
