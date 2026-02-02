"""
SecCode Agent - A2A Client
Handles communication with A2A agent servers.
"""

import httpx
from typing import Optional
from dataclasses import dataclass

from a2a.client import A2AClient
from a2a.types import (
    AgentCard,
    SendMessageRequest,
    Message,
    MessageSendParams,
    Part,
    TextPart,
)


@dataclass
class AgentEndpoint:
    """Agent connection information"""
    name: str
    url: str
    port: int
    card: Optional[AgentCard] = None


class OrchestatorClient:
    """
    A2A Client for orchestrating multi-agent assessments.
    Handles agent discovery and task routing.
    """
    
    DEFAULT_AGENTS = {
        "planning": AgentEndpoint("planning", "http://localhost", 8001),
        "execution": AgentEndpoint("execution", "http://localhost", 8002),
        "reporting": AgentEndpoint("reporting", "http://localhost", 8003),
    }
    
    def __init__(self, agent_urls: Optional[dict[str, str]] = None):
        """
        Initialize orchestrator client.
        
        Args:
            agent_urls: Optional dict mapping agent names to URLs
                       e.g. {"planning": "http://localhost:8001"}
        """
        self.agents = dict(self.DEFAULT_AGENTS)
        
        # Override with custom URLs if provided
        if agent_urls:
            for name, url in agent_urls.items():
                if name in self.agents:
                    # Parse URL to get host/port
                    parts = url.rsplit(":", 1)
                    host = parts[0]
                    port = int(parts[1]) if len(parts) > 1 else 80
                    self.agents[name] = AgentEndpoint(name, host, port)
        
        self.http_client = httpx.AsyncClient(timeout=60.0)
        self.clients: dict[str, A2AClient] = {}
    
    async def discover_agent(self, name: str) -> Optional[AgentCard]:
        """
        Discover an agent by fetching its AgentCard.
        
        Args:
            name: Agent name (planning, execution, reporting)
        
        Returns:
            AgentCard if found, None otherwise
        """
        if name not in self.agents:
            return None
        
        agent = self.agents[name]
        card_url = f"{agent.url}:{agent.port}/.well-known/agent.json"
        
        try:
            response = await self.http_client.get(card_url)
            response.raise_for_status()
            
            card_data = response.json()
            card = AgentCard(**card_data)
            agent.card = card
            
            # Create A2A client for this agent
            self.clients[name] = A2AClient(
                httpx_client=self.http_client,
                base_url=f"{agent.url}:{agent.port}",
            )
            
            return card
            
        except Exception as e:
            print(f"Failed to discover agent '{name}': {e}")
            return None
    
    async def discover_all(self) -> dict[str, AgentCard]:
        """Discover all configured agents"""
        discovered = {}
        
        for name in self.agents:
            card = await self.discover_agent(name)
            if card:
                discovered[name] = card
        
        return discovered
    
    async def send_message(
        self,
        agent_name: str,
        message: str,
        context_id: Optional[str] = None,
    ) -> dict:
        """
        Send a message to an agent and wait for response.
        
        Args:
            agent_name: Target agent (planning, execution, reporting)
            message: The message/query to send
            context_id: Optional conversation context ID
        
        Returns:
            Response data from the agent
        """
        if agent_name not in self.clients:
            # Try to discover first
            await self.discover_agent(agent_name)
        
        if agent_name not in self.clients:
            return {"error": f"Agent '{agent_name}' not available"}
        
        client = self.clients[agent_name]
        
        try:
            # Create message request
            request = SendMessageRequest(
                params=MessageSendParams(
                    message=Message(
                        role="user",
                        parts=[Part(root=TextPart(text=message))],
                        messageId=None,
                        contextId=context_id,
                    ),
                ),
            )
            
            # Send and await response
            response = await client.send_message(request)
            
            # Extract result from response
            if hasattr(response, "result"):
                result = response.result
                if hasattr(result, "artifacts") and result.artifacts:
                    # Return first artifact's data
                    for artifact in result.artifacts:
                        for part in artifact.parts:
                            if hasattr(part.root, "data"):
                                return part.root.data
                            elif hasattr(part.root, "text"):
                                return {"text": part.root.text}
            
            return {"status": "completed", "raw": str(response)}
            
        except Exception as e:
            return {"error": str(e)}
    
    async def check_agents_health(self) -> dict[str, bool]:
        """Check which agents are running and healthy"""
        health = {}
        
        for name, agent in self.agents.items():
            try:
                response = await self.http_client.get(
                    f"{agent.url}:{agent.port}/.well-known/agent.json",
                    timeout=5.0,
                )
                health[name] = response.status_code == 200
            except Exception:
                health[name] = False
        
        return health
    
    async def close(self):
        """Clean up resources"""
        await self.http_client.aclose()
