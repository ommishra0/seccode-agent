"""
SecCode Agent - Execution Agent Server Entry Point
Run with: python -m agents.execution_agent
"""

import argparse
import uvicorn

from a2a.server.request_handler import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.apps import A2AStarletteApplication

from .agent_card import get_execution_agent_card
from .executor import ExecutionAgentExecutor


def main():
    parser = argparse.ArgumentParser(description="SecCode Execution Agent (A2A Server)")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8002, help="Port to listen on")
    parser.add_argument("--allowlist", default="config/allowlist.yaml", help="Path to allowlist config")
    args = parser.parse_args()
    
    host = args.host
    port = args.port
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                SecCode Execution Agent                        ║
║                   A2A Protocol Server                         ║
╠══════════════════════════════════════════════════════════════╣
║  Host: {host:<15}  Port: {port:<6}                          ║
║  Card: http://{host}:{port}/.well-known/agent.json            ║
║  Allowlist: {args.allowlist:<30}               ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    # Create agent card
    agent_card = get_execution_agent_card(host, port)
    
    # Create request handler
    request_handler = DefaultRequestHandler(
        agent_executor=ExecutionAgentExecutor(args.allowlist),
        task_store=InMemoryTaskStore(),
    )
    
    # Create A2A server
    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )
    
    uvicorn.run(
        server.build(),
        host=host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
