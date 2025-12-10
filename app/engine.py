from typing import Dict, Optional, List
from .models import (
    GraphDefinition, NodeDefinition, EdgeDefinition, 
    WorkflowState, WorkflowRun, ExecutionLog, NodeType
)
from .tools import toolRegistry
from datetime import datetime
import asyncio
import uuid


class WorkflowEngine:
    def __init__(self):
        self.graphs: Dict[str, GraphDefinition] = {}
        self.runs: Dict[str, WorkflowRun] = {}
    
    def createGraph(self, graphDef: GraphDefinition) -> str:
        graphId = str(uuid.uuid4())
        self.graphs[graphId] = graphDef
        return graphId
    
    def getGraph(self, graphId: str) -> Optional[GraphDefinition]:
        return self.graphs.get(graphId)
    
    def getRun(self, runId: str) -> Optional[WorkflowRun]:
        return self.runs.get(runId)
    
    async def executeGraph(self, graphId: str, initialState: WorkflowState) -> WorkflowRun:
        graph = self.getGraph(graphId)
        if not graph:
            raise ValueError(f"Graph {graphId} not found")
        
        run = WorkflowRun(
            graphId=graphId,
            initialState=initialState,
            currentState=initialState.model_copy(deep=True),
            status="running"
        )
        self.runs[run.runId] = run
        
        try:
            await self._executeFromNode(graph, run, graph.startNode)
            run.status = "completed"
            run.finalState = run.currentState.model_copy(deep=True)
            run.completedAt = datetime.now()
        except Exception as e:
            run.status = "failed"
            run.logs.append(ExecutionLog(
                nodeName="system",
                timestamp=datetime.now(),
                status="failed",
                error=str(e)
            ))
            run.completedAt = datetime.now()
        
        return run
    
    async def _executeFromNode(self, graph: GraphDefinition, run: WorkflowRun, 
                               nodeName: str, visited: Optional[set] = None) -> None:
        if visited is None:
            visited = set()
        
        if nodeName in graph.endNodes:
            return
        
        node = next((n for n in graph.nodes if n.name == nodeName), None)
        if not node:
            raise ValueError(f"Node {nodeName} not found")
        
        if node.nodeType == NodeType.LOOP:
            await self._executeLoopNode(graph, run, node, visited)
        elif node.nodeType == NodeType.CONDITIONAL:
            await self._executeConditionalNode(graph, run, node, visited)
        else:
            await self._executeStandardNode(graph, run, node, visited)
    
    async def _executeStandardNode(self, graph: GraphDefinition, run: WorkflowRun,
                                   node: NodeDefinition, visited: set) -> None:
        run.logs.append(ExecutionLog(
            nodeName=node.name,
            timestamp=datetime.now(),
            status="started"
        ))
        
        try:
            await toolRegistry.execute(node.functionName, run.currentState)
            
            run.logs.append(ExecutionLog(
                nodeName=node.name,
                timestamp=datetime.now(),
                status="completed",
                stateSnapshot=run.currentState.data.copy()
            ))
            
            nextNode = self._getNextNode(graph, node.name)
            if nextNode:
                await self._executeFromNode(graph, run, nextNode, visited)
        except Exception as e:
            run.logs.append(ExecutionLog(
                nodeName=node.name,
                timestamp=datetime.now(),
                status="failed",
                error=str(e)
            ))
            raise
    
    async def _executeConditionalNode(self, graph: GraphDefinition, run: WorkflowRun,
                                      node: NodeDefinition, visited: set) -> None:
        run.logs.append(ExecutionLog(
            nodeName=node.name,
            timestamp=datetime.now(),
            status="started"
        ))
        
        try:
            await toolRegistry.execute(node.functionName, run.currentState)
            conditionResult = self._evaluateCondition(node.condition, run.currentState)
            
            run.logs.append(ExecutionLog(
                nodeName=node.name,
                timestamp=datetime.now(),
                status="completed",
                message=f"Condition: {conditionResult}"
            ))
            
            nextNode = self._getConditionalNextNode(graph, node.name, conditionResult)
            if nextNode:
                await self._executeFromNode(graph, run, nextNode, visited)
        except Exception as e:
            run.logs.append(ExecutionLog(
                nodeName=node.name,
                timestamp=datetime.now(),
                status="failed",
                error=str(e)
            ))
            raise
    
    async def _executeLoopNode(self, graph: GraphDefinition, run: WorkflowRun,
                               node: NodeDefinition, visited: set) -> None:
        iteration = 0
        maxIter = node.maxIterations or 10
        
        while iteration < maxIter:
            run.logs.append(ExecutionLog(
                nodeName=node.name,
                timestamp=datetime.now(),
                status="started",
                message=f"Iteration {iteration + 1}"
            ))
            
            try:
                await toolRegistry.execute(node.functionName, run.currentState)
                shouldContinue = self._evaluateCondition(node.loopCondition, run.currentState)
                
                run.logs.append(ExecutionLog(
                    nodeName=node.name,
                    timestamp=datetime.now(),
                    status="completed",
                    message=f"Iter {iteration + 1} done, continue: {shouldContinue}"
                ))
                
                iteration += 1
                if not shouldContinue:
                    break
            except Exception as e:
                run.logs.append(ExecutionLog(
                    nodeName=node.name,
                    timestamp=datetime.now(),
                    status="failed",
                    error=str(e)
                ))
                raise
        
        nextNode = self._getNextNode(graph, node.name)
        if nextNode:
            await self._executeFromNode(graph, run, nextNode, visited)
    
    def _getNextNode(self, graph: GraphDefinition, currentNode: str) -> Optional[str]:
        edge = next((e for e in graph.edges if e.fromNode == currentNode and e.condition is None), None)
        return edge.toNode if edge else None
    
    def _getConditionalNextNode(self, graph: GraphDefinition, currentNode: str, 
                                conditionResult: bool) -> Optional[str]:
        label = "true" if conditionResult else "false"
        edge = next((e for e in graph.edges if e.fromNode == currentNode and e.label == label), None)
        return edge.toNode if edge else None
    
    def _evaluateCondition(self, condition: Optional[str], state: WorkflowState) -> bool:
        if not condition:
            return True
        
        try:
            context = {"state": state.data, **state.data}
            return eval(condition, {"__builtins__": {}}, context)
        except Exception:
            return False


workflowEngine = WorkflowEngine()
