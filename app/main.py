from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import asyncio

from .models import GraphDefinition, WorkflowState
from .engine import workflowEngine
from .tools import toolRegistry
from .workflows import registerSummarizationTools


app = FastAPI(
    title="Agent Workflow Engine",
    description="Workflow execution engine for agent systems",
    version="1.0.0"
)

@app.on_event("startup")
async def startupEvent():
    registerSummarizationTools()
    print("✓ Tools registered")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateGraphRequest(BaseModel):
    graph: GraphDefinition


class CreateGraphResponse(BaseModel):
    graphId: str
    message: str


class RunGraphRequest(BaseModel):
    graphId: str
    initialState: Dict[str, Any]


class RunGraphResponse(BaseModel):
    runId: str
    status: str
    finalState: Optional[Dict[str, Any]]
    logs: List[Dict[str, Any]]


class ConnectionManager:
    def __init__(self):
        self.activeConnections: Dict[str, WebSocket] = {}
    
    async def connect(self, runId: str, websocket: WebSocket):
        await websocket.accept()
        self.activeConnections[runId] = websocket
    
    def disconnect(self, runId: str):
        if runId in self.activeConnections:
            del self.activeConnections[runId]
    
    async def sendLog(self, runId: str, message: dict):
        if runId in self.activeConnections:
            try:
                await self.activeConnections[runId].send_json(message)
            except Exception:
                self.disconnect(runId)


manager = ConnectionManager()


@app.get("/")
async def root():
    return {
        "message": "Agent Workflow Engine",
        "version": "1.0.0",
        "endpoints": {
            "create_graph": "POST /graph/create",
            "run_graph": "POST /graph/run",
            "get_state": "GET /graph/state/{runId}",
            "get_graph": "GET /graph/{graphId}",
            "list_tools": "GET /tools"
        }
    }


@app.post("/graph/create", response_model=CreateGraphResponse)
async def createGraph(request: CreateGraphRequest):
    try:
        graphId = workflowEngine.createGraph(request.graph)
        return CreateGraphResponse(
            graphId=graphId,
            message=f"Graph '{request.graph.name}' created"
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/graph/{graphId}")
async def getGraph(graphId: str):
    graph = workflowEngine.getGraph(graphId)
    if not graph:
        raise HTTPException(status_code=404, detail=f"Graph {graphId} not found")
    return graph


@app.post("/graph/run", response_model=RunGraphResponse)
async def runGraph(request: RunGraphRequest):
    try:
        initialState = WorkflowState(data=request.initialState)
        run = await workflowEngine.executeGraph(request.graphId, initialState)
        
        return RunGraphResponse(
            runId=run.runId,
            status=run.status,
            finalState=run.finalState.data if run.finalState else None,
            logs=[log.model_dump() for log in run.logs]
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/state/{runId}")
async def getRunState(runId: str):
    run = workflowEngine.getRun(runId)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {runId} not found")
    
    return {
        "runId": run.runId,
        "graphId": run.graphId,
        "status": run.status,
        "currentState": run.currentState.data,
        "finalState": run.finalState.data if run.finalState else None,
        "logs": [log.model_dump() for log in run.logs],
        "createdAt": run.createdAt.isoformat(),
        "completedAt": run.completedAt.isoformat() if run.completedAt else None
    }


@app.get("/tools")
async def listTools():
    return {
        "tools": toolRegistry.listTools(),
        "count": len(toolRegistry.listTools())
    }


@app.websocket("/ws/{runId}")
async def websocketEndpoint(websocket: WebSocket, runId: str):
    await manager.connect(runId, websocket)
    try:
        while True:
            run = workflowEngine.getRun(runId)
            if run:
                if run.logs:
                    latestLog = run.logs[-1]
                    await websocket.send_json({
                        "type": "log",
                        "data": latestLog.model_dump()
                    })
                
                if run.status in ["completed", "failed"]:
                    await websocket.send_json({
                        "type": "status",
                        "status": run.status,
                        "finalState": run.finalState.data if run.finalState else None
                    })
                    break
            
            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        manager.disconnect(runId)
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
        manager.disconnect(runId)


@app.get("/health")
async def healthCheck():
    return {
        "status": "healthy",
        "graphs": len(workflowEngine.graphs),
        "runs": len(workflowEngine.runs),
        "tools": len(toolRegistry.listTools())
    }
