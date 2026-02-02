"""
SecCode Agent - Execution Agent Executor
A2A AgentExecutor for handling command execution tasks.
"""

import json
from a2a.server.agent_execution import AgentExecutor
from a2a.server.events import EventQueue
from a2a.server.request_context import RequestContext
from a2a.types import Part, TextPart, DataPart
from a2a.server.events import completed_task, new_artifact
from a2a.server.errors import ServerError

from .agent import ExecutionAgent


class ExecutionAgentExecutor(AgentExecutor):
    """
    A2A Executor for the Execution Agent.
    Handles command execution requests safely.
    """
    
    def __init__(self, allowlist_path: str = "config/allowlist.yaml"):
        self.agent = ExecutionAgent(allowlist_path)
    
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute a command request"""
        
        query = context.get_user_input()
        
        try:
            result = self.agent.invoke(query, context.context_id)
            
            print(f"[Execution Agent] {result.get('action', 'unknown')}: "
                  f"{result.get('command', query)[:50]}")
            
            # Create response artifact
            if isinstance(result, dict):
                parts = [Part(root=DataPart(data=result))]
            else:
                parts = [Part(root=TextPart(text=str(result)))]
            
            await event_queue.enqueue_event(
                completed_task(
                    context.task_id,
                    context.context_id,
                    [new_artifact(parts, f"exec_{context.task_id}")],
                    [context.message],
                )
            )
            
        except Exception as e:
            print(f"[Execution Agent] Error: {e}")
            raise ServerError(error=ValueError(f"Execution error: {e}")) from e
    
    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Cancel a running command"""
        print(f"[Execution Agent] Cancel requested for task {context.task_id}")
        # TODO: Implement process termination if needed
