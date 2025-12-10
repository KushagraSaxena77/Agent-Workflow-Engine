from typing import Dict, Any, Callable, Optional
from .models import WorkflowState
import asyncio


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Callable] = {}
    
    def register(self, name: str, func: Callable) -> None:
        self._tools[name] = func
    
    def get(self, name: str) -> Optional[Callable]:
        return self._tools.get(name)
    
    def listTools(self) -> list[str]:
        return list(self._tools.keys())
    
    async def execute(self, name: str, state: WorkflowState, **kwargs) -> Any:
        tool = self.get(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found")
        
        if asyncio.iscoroutinefunction(tool):
            return await tool(state, **kwargs)
        return tool(state, **kwargs)


toolRegistry = ToolRegistry()
