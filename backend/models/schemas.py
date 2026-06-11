from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from enum import Enum

class AgentType(str, Enum):
    CLAUDE = "claude"
    GROK = "grok"
    GPT = "gpt"

class AgentConfig(BaseModel):
    """Agent configuration"""
    name: str = Field(..., description="Agent name")
    type: AgentType = Field(..., description="Agent type")
    api_key: Optional[str] = Field(None, description="API key for the agent")
    enabled: bool = Field(default=True, description="Whether agent is enabled")

class MessageRequest(BaseModel):
    """Message request"""
    agent_name: Optional[str] = Field(None, description="Target agent (None for broadcast)")
    message: str = Field(..., description="Message content")
    context: Optional[Dict] = Field(None, description="Additional context")

class PlanRequest(BaseModel):
    """Plan creation request"""
    task: str = Field(..., description="Task description")
    constraints: Optional[Dict] = Field(None, description="Execution constraints")
    strategy: Optional[str] = Field("adaptive", description="Planning strategy")

class ExecutionResult(BaseModel):
    """Execution result"""
    task: str
    status: str
    steps: List[Dict]
    final_response: Optional[str]
    duration: Optional[float]

class AgentInfo(BaseModel):
    """Agent information"""
    name: str
    model: str
    status: str
    created_at: str
    message_count: int

class ConversationMessage(BaseModel):
    """Conversation message"""
    role: str
    content: str
    timestamp: str
    agent: Optional[str] = None