"""
SecCode Agent - Reporting Agent Server Entry Point
Run with: python -m agents.reporting_agent
"""

import argparse
import uvicorn

from a2a.server.request_handler import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.apps import A2AStarletteApplication

from .agent_card import get_reporting_agent_card
from .executor import ReportingAgentExecutor


def main():
    parser = argparse.ArgumentParser(description="SecCode Reporting Agent (A2A Server)")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8003, help="Port to listen on")
    args = parser.parse_args()
    
    host = args.host
    port = args.port
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                SecCode Reporting Agent                        ║
║                   A2A Protocol Server                         ║
╠══════════════════════════════════════════════════════════════╣
║  Host: {host:<15}  Port: {port:<6}                          ║
║  Card: http://{host}:{port}/.well-known/agent.json            ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    # Create agent card
    agent_card = get_reporting_agent_card(host, port)
    
    # Create request handler
    request_handler = DefaultRequestHandler(
        agent_executor=ReportingAgentExecutor(),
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
