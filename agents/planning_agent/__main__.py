"""
SecCode Agent - Planning Agent Server Entry Point
Run with: python -m agents.planning_agent
"""

import argparse
import os
import uvicorn

from a2a.server.request_handler import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.apps import A2AStarletteApplication

from .agent_card import get_planning_agent_card
from .executor import PlanningAgentExecutor


def main():
    parser = argparse.ArgumentParser(description="SecCode Planning Agent (A2A Server)")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8001, help="Port to listen on")
    args = parser.parse_args()
    
    host = args.host
    port = args.port
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                 SecCode Planning Agent                        ║
║                    A2A Protocol Server                        ║
╠══════════════════════════════════════════════════════════════╣
║  Host: {host:<15}  Port: {port:<6}                          ║
║  Card: http://{host}:{port}/.well-known/agent.json            ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    # Check for Gemini API key
    if not os.getenv("GEMINI_API_KEY"):
        print("⚠️  WARNING: GEMINI_API_KEY not set!")
        print("   Set it with: export GEMINI_API_KEY=your_key_here")
        print()
    
    # Create agent card
    agent_card = get_planning_agent_card(host, port)
    
    # Create request handler with executor
    request_handler = DefaultRequestHandler(
        agent_executor=PlanningAgentExecutor(),
        task_store=InMemoryTaskStore(),
    )
    
    # Create A2A server application
    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )
    
    # Run with uvicorn
    uvicorn.run(
        server.build(),
        host=host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
