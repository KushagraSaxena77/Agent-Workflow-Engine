from typing import Dict, Any, Callable, Optional, List, Literal
from pydantic import BaseModel, Field
from enum import Enum
import uuid
from datetime import datetime


class NodeType(str, Enum):
    STANDARD = "standard"
    CONDITIONAL = "conditional"
    LOOP = "loop"


class WorkflowState(BaseModel):
    data: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        arbitrary_types_allowed = True


class NodeDefinition(BaseModel):
    name: str
    nodeType: NodeType = NodeType.STANDARD
    functionName: str
    condition: Optional[str] = None
    loopCondition: Optional[str] = None
    maxIterations: Optional[int] = 10
    

class EdgeDefinition(BaseModel):
    fromNode: str
    toNode: str
    condition: Optional[str] = None
    label: Optional[str] = None


class GraphDefinition(BaseModel):
    name: str
    description: Optional[str] = None
    nodes: List[NodeDefinition]
    edges: List[EdgeDefinition]
    startNode: str
    endNodes: List[str] = Field(default_factory=list)


class ExecutionLog(BaseModel):
    nodeName: str
    timestamp: datetime
    status: Literal["started", "completed", "failed", "skipped"]
    message: Optional[str] = None
    stateSnapshot: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class WorkflowRun(BaseModel):
    runId: str = Field(default_factory=lambda: str(uuid.uuid4()))
    graphId: str
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    initialState: WorkflowState
    currentState: WorkflowState
    finalState: Optional[WorkflowState] = None
    logs: List[ExecutionLog] = Field(default_factory=list)
    createdAt: datetime = Field(default_factory=datetime.now)
    completedAt: Optional[datetime] = None
    
    class Config:
        arbitrary_types_allowed = True
