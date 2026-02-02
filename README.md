# 🔒 SecCode Agent

**Autonomous Security Assessment System** powered by Google A2A Protocol and Gemini AI.

A multi-agent system that acts as a junior security engineer, performing authorized security assessments with full transparency and safety guardrails.

## ✨ Features

- **Multi-Agent Architecture** - Specialized agents for Planning, Execution, and Reporting
- **A2A Protocol** - Uses Google's Agent-to-Agent protocol for inter-agent communication
- **Multiple LLM Providers** - Supports Gemini, OpenRouter, and Anthropic Claude
- **Interactive Setup** - Terminal prompts for API key configuration
- **Safety First** - Command allowlisting, sandboxed execution, authorization requirements
- **Professional Reports** - Generates detailed Markdown security assessment reports

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Keys

Run the interactive setup:

```bash
python main.py setup
```

This will prompt you to select an LLM provider and enter your API key:
- **Google Gemini** (Free tier available) - https://aistudio.google.com/app/apikey
- **OpenRouter** (Multiple models) - https://openrouter.ai/keys
- **Anthropic Claude** (Premium) - https://console.anthropic.com/settings/keys

### 3. Start Agent Servers

In separate terminals:

```bash
# Terminal 1: Planning Agent
python -m agents.planning_agent

# Terminal 2: Execution Agent  
python -m agents.execution_agent

# Terminal 3: Reporting Agent
python -m agents.reporting_agent
```

### 4. Run an Assessment

```bash
python main.py assess --scope config/scope.yaml
```

## 📁 Project Structure

```
seccode-agent/
├── agents/
│   ├── planning_agent/     # AI-powered assessment planning
│   ├── execution_agent/    # Sandboxed command execution
│   └── reporting_agent/    # Markdown report generation
├── orchestrator/           # Multi-agent coordination
├── shared/                 # Shared models and utilities
├── config/
│   ├── scope.yaml          # Target definition
│   ├── allowlist.yaml      # Allowed commands
│   └── authorization.yaml  # Authorization proof
├── reports/                # Generated reports
├── main.py                 # CLI entry point
└── requirements.txt
```

## ⚙️ Configuration

### Scope Definition (`config/scope.yaml`)

```yaml
scope:
  name: "My Security Assessment"
  targets:
    - ip: "192.168.1.100"
      ports: [80, 443, 22]
    - domain: "example.local"
  exclusions:
    - "192.168.1.1"
```

### Command Allowlist (`config/allowlist.yaml`)

Control which commands can be executed:

```yaml
allowed_commands:
  - nmap
  - curl
  - nikto
  
denied_commands:
  - rm
  - dd
  
denied_patterns:
  - "rm -rf"
  - "| bash"
```

## 🔐 Safety Features

- **Authorization Required** - Must have valid `authorization.yaml`
- **Command Allowlisting** - Only approved tools can execute
- **Sandboxed Execution** - Timeouts and output limits
- **Explain Before Act** - Every action has documented purpose
- **Full Audit Trail** - All commands and outputs logged

## 🛠️ CLI Commands

```bash
# Show configuration status
python main.py status

# Configure API keys
python main.py setup

# Run assessment
python main.py assess --scope config/scope.yaml

# Non-interactive mode
python main.py assess --auto

# Show version
python main.py version
```

## 🤖 Agent Details

### Planning Agent (Port 8001)
- Parses scope configuration
- Creates assessment plans using AI
- Explains actions and methodology

### Execution Agent (Port 8002)
- Validates commands against allowlist
- Executes in sandboxed environment
- Captures and analyzes output

### Reporting Agent (Port 8003)
- Collects findings
- Generates Markdown reports
- AI-assisted severity rating

## 📝 A2A Protocol

Each agent exposes an AgentCard at `/.well-known/agent.json`:

```bash
curl http://localhost:8001/.well-known/agent.json
```

## 📜 License

MIT License - For authorized security testing only.

## ⚠️ Disclaimer

This tool is for **authorized security assessments only**. Always obtain proper authorization before testing. The authors are not responsible for misuse.
