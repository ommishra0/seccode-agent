"""
SecCode Agent - Planning Agent Executor
A2A AgentExecutor for handling incoming tasks.
"""

import json
from a2a.server.agent_execution import AgentExecutor
from a2a.server.events import EventQueue
from a2a.server.request_context import RequestContext
from a2a.types import Part, TextPart, DataPart
from a2a.server.events import completed_task, new_artifact
from a2a.server.errors import ServerError

from .agent import PlanningAgent


class PlanningAgentExecutor(AgentExecutor):
    """
    A2A Executor for the Planning Agent.
    Handles incoming messages and returns planning results.
    """
    
    def __init__(self):
        self.agent = PlanningAgent()
    
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute a planning task"""
        
        # Get user input from the message
        query = context.get_user_input()
        
        try:
            # Invoke the planning agent
            result = self.agent.invoke(query, context.context_id)
            
            print(f"[Planning Agent] Result: {json.dumps(result, indent=2)[:500]}")
            
            # Create response artifact
            if isinstance(result, dict):
                parts = [Part(root=DataPart(data=result))]
            else:
                parts = [Part(root=TextPart(text=str(result)))]
            
            # Send completed task event
            await event_queue.enqueue_event(
                completed_task(
                    context.task_id,
                    context.context_id,
                    [new_artifact(parts, f"plan_{context.task_id}")],
                    [context.message],
                )
            )
            
        except FileNotFoundError as e:
            error_msg = f"File not found: {e}"
            print(f"[Planning Agent] Error: {error_msg}")
            parts = [Part(root=TextPart(text=error_msg))]
            await event_queue.enqueue_event(
                completed_task(
                    context.task_id,
                    context.context_id,
                    [new_artifact(parts, f"error_{context.task_id}")],
                    [context.message],
                )
            )
            
        except Exception as e:
            print(f"[Planning Agent] Error: {e}")
            raise ServerError(error=ValueError(f"Planning error: {e}")) from e
    
    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Cancel a running task"""
        # Planning tasks are typically short-running, cancellation not needed
        print(f"[Planning Agent] Cancel requested for task {context.task_id}")
