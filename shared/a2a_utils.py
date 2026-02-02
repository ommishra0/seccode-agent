"""
SecCode Agent - A2A Protocol Utilities
Helper functions for building A2A messages, artifacts, and handling tasks.
"""

import uuid
from datetime import datetime
from typing import Any, Optional

from a2a.types import (
    AgentCard,
    AgentCapabilities,
    AgentSkill,
    Part,
    TextPart,
    DataPart,
    Message,
    Task,
    TaskState,
    TaskStatus,
    Artifact,
)


def create_agent_card(
    name: str,
    description: str,
    url: str,
    skills: list[dict],
    version: str = "1.0.0",
    streaming: bool = False,
) -> AgentCard:
    """Create an A2A AgentCard for agent discovery"""
    
    agent_skills = [
        AgentSkill(
            id=skill["id"],
            name=skill["name"],
            description=skill["description"],
            tags=skill.get("tags", []),
            examples=skill.get("examples", []),
        )
        for skill in skills
    ]
    
    return AgentCard(
        name=name,
        description=description,
        url=url,
        version=version,
        defaultInputModes=["text", "text/plain", "application/json"],
        defaultOutputModes=["text", "text/plain", "application/json"],
        capabilities=AgentCapabilities(streaming=streaming),
        skills=agent_skills,
    )


def create_text_part(text: str) -> Part:
    """Create a text Part for messages"""
    return Part(root=TextPart(text=text))


def create_data_part(data: dict) -> Part:
    """Create a structured data Part for messages"""
    return Part(root=DataPart(data=data))


def create_message(
    role: str,
    content: str,
    context_id: Optional[str] = None,
    task_id: Optional[str] = None,
) -> Message:
    """Create an A2A Message"""
    return Message(
        messageId=str(uuid.uuid4()),
        role=role,
        parts=[create_text_part(content)],
        contextId=context_id,
        taskId=task_id,
    )


def create_artifact(
    name: str,
    content: str | dict,
    description: Optional[str] = None,
) -> Artifact:
    """Create an A2A Artifact for task outputs"""
    
    if isinstance(content, dict):
        parts = [create_data_part(content)]
    else:
        parts = [create_text_part(content)]
    
    return Artifact(
        artifactId=str(uuid.uuid4()),
        name=name,
        description=description,
        parts=parts,
    )


def create_task_status(
    state: str,
    message: Optional[str] = None,
) -> TaskStatus:
    """Create a TaskStatus object"""
    status_message = None
    if message:
        status_message = create_message(role="agent", content=message)
    
    return TaskStatus(
        state=TaskState(state),
        message=status_message,
        timestamp=datetime.now().isoformat(),
    )


def completed_task(
    task_id: str,
    context_id: str,
    artifacts: list[Artifact],
    history: Optional[list[Message]] = None,
) -> Task:
    """Create a completed Task with artifacts"""
    return Task(
        id=task_id,
        contextId=context_id,
        status=create_task_status("completed", "Task completed successfully"),
        artifacts=artifacts,
        history=history or [],
    )


def failed_task(
    task_id: str,
    context_id: str,
    error_message: str,
    history: Optional[list[Message]] = None,
) -> Task:
    """Create a failed Task"""
    return Task(
        id=task_id,
        contextId=context_id,
        status=create_task_status("failed", error_message),
        artifacts=[],
        history=history or [],
    )


def generate_session_id() -> str:
    """Generate a unique session ID"""
    return f"session_{uuid.uuid4().hex[:12]}"


def generate_task_id() -> str:
    """Generate a unique task ID"""
    return f"task_{uuid.uuid4().hex[:12]}"
