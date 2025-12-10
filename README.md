# Agent Workflow Engine

A lightweight workflow execution engine for building agent based systems. Simple, clean, and easy to extend.

## What It Does

Build workflows as graphs where nodes execute functions, state flows through the system, and you can branch or loop based on conditions. Perfect for multi step agent tasks.

## Features

- **Node based execution** Sequential, conditional, and loop patterns
- **State management** Shared state flows between nodes
- **Tool registry** Reusable functions for workflow steps
- **REST API** Create and execute workflows via HTTP
- **WebSocket streaming** Real time execution logs
- **Example workflow** Text summarisation with iterative refinement

## Quick Start

```bash
# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run
uvicorn app.main:app --reload

# Test
python test_workflow.py
```

API docs at `http://localhost:8000/docs`

## Project Structure

```
app/
├── models.py          # Data models (state, nodes, graphs)
├── engine.py          # Core workflow execution
├── tools.py           # Tool registry
├── main.py            # FastAPI endpoints
└── workflows/
    └── summarization.py   # Example workflow

examples/
├── create_graph.json      # Graph definition
└── run_workflow.json      # Run request
```

## Example: Text Summarization

The included workflow demonstrates the engine's capabilities:

1. **Split** Break text into chunks
2. **Summarize** Generate summaries for each chunk
3. **Merge** Combine summaries
4. **Refine** Loop until target length met (max 3 iterations)
5. **Finalize** Check final length

### Create the workflow

```bash
curl -X POST "http://localhost:8000/graph/create" \
  -H "Content-Type: application/json" \
  -d @examples/create_graph.json
```

Save the `graphId` from response.

### Run it

Update `graphId` in `examples/run_workflow.json`, then:

```bash
curl -X POST "http://localhost:8000/graph/run" \
  -H "Content-Type: application/json" \
  -d @examples/run_workflow.json
```

## How It Works

### Defining Workflows

Workflows are JSON graphs with nodes and edges:

```json
{
  "graph": {
    "name": "my_workflow",
    "nodes": [
      {
        "name": "step1",
        "nodeType": "standard",
        "functionName": "myFunction"
      },
      {
        "name": "loop_step",
        "nodeType": "loop",
        "functionName": "refineFn",
        "loopCondition": "score < 80 and iteration < 5",
        "maxIterations": 5
      }
    ],
    "edges": [
      {"fromNode": "step1", "toNode": "loop_step"}
    ],
    "startNode": "step1",
    "endNodes": ["loop_step"]
  }
}
```

### Node Types

- **standard** Execute once, move to next
- **conditional** Branch based on state evaluation
- **loop** Repeat until condition met or max iterations

### State Flow

State is a dict that gets passed through nodes:

```python
def myFunction(state: WorkflowState) -> None:
    inputData = state.data.get("input")
    result = process(inputData)
    state.data["output"] = result
```

### Registering Tools

```python
from app.tools import toolRegistry

def customTool(state: WorkflowState) -> None:
    state.data["result"] = "processed"

toolRegistry.register("customTool", customTool)
```

## API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/graph/create` | POST | Create workflow graph |
| `/graph/{graphId}` | GET | Get graph definition |
| `/graph/run` | POST | Execute workflow |
| `/graph/state/{runId}` | GET | Get run state |
| `/tools` | GET | List registered tools |
| `/ws/{runId}` | WS | Stream execution logs |
| `/health` | GET | Health check |

## Design Choices

**Why simple eval?** Loop conditions need runtime evaluation. Limited scope with `__builtins__` disabled for safety.

**Why in-memory?** Simpler for demo. Production would use Redis/Postgres for persistence.

**Why async?** Enables non blocking execution for long running workflows.

## What's Next

With more time, I'd add:

- **Persistence** Store graphs/runs in DB
- **Parallel execution** Run independent nodes concurrently
- **Subgraphs** Workflows calling other workflows
- **Better error handling** Retry logic, compensation flows
- **Metrics** Execution time, success rates
- **Visual editor** Web UI for building graphs
- **More examples** Data pipelines, chatbots, code analysis

## Testing

```bash
# Start server
uvicorn app.main:app --reload

# Run tests
python test_workflow.py

# Or manual
curl http://localhost:8000/health
```

## Requirements

- Python 3.9+
- FastAPI, Pydantic, Uvicorn (see requirements.txt)

---

Built for clarity and extensibility. Easy to understand, easy to modify, ready to extend.
