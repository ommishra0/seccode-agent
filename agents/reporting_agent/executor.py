"""
SecCode Agent - Reporting Agent Executor
A2A AgentExecutor for handling report generation tasks.
"""

import json
from a2a.server.agent_execution import AgentExecutor
from a2a.server.events import EventQueue
from a2a.server.request_context import RequestContext
from a2a.types import Part, TextPart, DataPart
from a2a.server.events import completed_task, new_artifact
from a2a.server.errors import ServerError

from .agent import ReportingAgent


class ReportingAgentExecutor(AgentExecutor):
    """
    A2A Executor for the Reporting Agent.
    Handles report generation requests.
    """
    
    def __init__(self):
        self.agent = ReportingAgent()
    
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Handle a reporting task"""
        
        query = context.get_user_input()
        
        try:
            result = self.agent.invoke(query, context.context_id)
            
            print(f"[Reporting Agent] {result.get('action', 'unknown')}")
            
            # Create response artifact
            if isinstance(result, dict):
                parts = [Part(root=DataPart(data=result))]
            else:
                parts = [Part(root=TextPart(text=str(result)))]
            
            await event_queue.enqueue_event(
                completed_task(
                    context.task_id,
                    context.context_id,
                    [new_artifact(parts, f"report_{context.task_id}")],
                    [context.message],
                )
            )
            
        except Exception as e:
            print(f"[Reporting Agent] Error: {e}")
            raise ServerError(error=ValueError(f"Reporting error: {e}")) from e
    
    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Cancel a running task"""
        print(f"[Reporting Agent] Cancel requested for task {context.task_id}")
