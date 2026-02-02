"""
SecCode Agent - Shared Data Models
Pydantic models for scope, findings, plans, and execution results.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class Severity(str, Enum):
    """Vulnerability severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class TaskState(str, Enum):
    """Assessment task states"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Target(BaseModel):
    """Assessment target definition"""
    ip: Optional[str] = None
    domain: Optional[str] = None
    ports: list[int] = Field(default_factory=list)
    description: Optional[str] = None


class Scope(BaseModel):
    """Parsed scope configuration"""
    name: str
    description: Optional[str] = None
    targets: list[Target] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    max_steps: int = 100
    command_timeout: int = 300


class Authorization(BaseModel):
    """Authorization proof"""
    authorizer_name: str
    authorizer_org: str
    start_date: str
    end_date: str
    authorized_targets: list[str]
    limitations: list[str] = Field(default_factory=list)


class AssessmentStep(BaseModel):
    """Single step in an assessment plan"""
    step_number: int
    phase: str  # recon, enumeration, vulnerability, exploitation
    action: str
    command: Optional[str] = None
    purpose: str
    expected_outcome: str
    risk_level: str = "low"


class AssessmentPlan(BaseModel):
    """Complete assessment plan"""
    scope_name: str
    created_at: datetime = Field(default_factory=datetime.now)
    steps: list[AssessmentStep] = Field(default_factory=list)
    total_phases: int = 4
    estimated_duration: Optional[str] = None


class ExecutionResult(BaseModel):
    """Result of command execution"""
    command: str
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    timestamp: datetime = Field(default_factory=datetime.now)
    truncated: bool = False


class Finding(BaseModel):
    """Security finding/vulnerability"""
    id: str
    title: str
    severity: Severity
    description: str
    evidence: str
    affected_target: str
    remediation: str
    cvss_score: Optional[float] = None
    cve_id: Optional[str] = None
    discovered_at: datetime = Field(default_factory=datetime.now)


class AssessmentSession(BaseModel):
    """Active assessment session tracking"""
    session_id: str
    scope: Scope
    plan: Optional[AssessmentPlan] = None
    current_step: int = 0
    findings: list[Finding] = Field(default_factory=list)
    execution_log: list[ExecutionResult] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.now)
    state: TaskState = TaskState.PENDING


class AgentMessage(BaseModel):
    """Message between agents"""
    from_agent: str
    to_agent: str
    action: str
    payload: dict
    context_id: Optional[str] = None
    task_id: Optional[str] = None
