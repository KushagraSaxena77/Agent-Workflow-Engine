# Example Workflows

This directory contains example workflow definitions and sample data for testing the Agent Workflow Engine.

## Files

### Workflow Definitions

- **`create_graph.json`** Text summarization workflow with loop support
- **`conditional_workflow.json`** Example of conditional branching
- **`run_workflow.json`** Sample execution request with initial state

## Summarization Workflow

The main example workflow (`create_graph.json`) implements automated text summarization:

### Workflow Steps

1. **Split** (`splitText`)
   Divides text into manageable chunks
   Configurable chunk size
   Preserves word boundaries

2. **Summarize** (`generateSummaries`)
   Generates summary for each chunk
   Extracts key sentences
   Maintains context

3. **Merge** (`mergeSummaries`)
   Combines all summaries
   Creates intermediate summary
   Preserves information

4. **Refine** (`refineSummary`)
   Trims to target length
   Maintains readability
   Iterates if needed

5. **Finalize** (`checkLength`)
   Validates final length
   Checks completion criteria
   Max 3 iterations

### Using the Workflow

1. **Create the graph:**
```bash
curl -X POST "http://localhost:8000/graph/create" \
  -H "Content-Type: application/json" \
  -d @examples/create_graph.json
```

2. **Update run_workflow.json with your graphId**

3. **Run the workflow:**
```bash
curl -X POST "http://localhost:8000/graph/run" \
  -H "Content-Type: application/json" \
  -d @examples/run_workflow.json
```

## Expected Output

When you run the text summarization workflow, you should see:

- **Chunk Count** Number of text chunks created
- **Summary Length** Length of each summary
- **Merged Summary** Combined summary of all chunks
- **Final Summary** Refined summary at target length
- **Iterations** Number of refinement loops used

The workflow will loop to refine until:
- Final length less than target, OR
- Maximum 3 iterations reached

## Customization

### Change Target Length

Edit the `initialState` in `run_workflow.json`:

```json
{
  "initialState": {
    "text": "...",
    "targetLength": 300
  }
}
```

### Test Your Own Text

Replace the `text` field in `run_workflow.json` with your content:

```json
{
  "initialState": {
    "text": "Your long text here...",
    "chunkSize": 400,
    "targetLength": 250
  }
}
```

### Modify the Workflow

Edit `create_graph.json` to:
- Add new nodes
- Change execution order
- Adjust loop conditions
- Add conditional branches

## Tips

- Start with the default `create_graph.json` to understand the structure
- Use the provided sample text to see the workflow in action
- Try modifying the target length to see different behavior
- Check the execution logs to understand the workflow progression

## Next Steps

1. Run the provided examples
2. Use your own text and see summarization improve
3. Create your own workflow by adapting `create_graph.json`
4. Build custom tools for your specific use case

For more information, see the main [README.md](../README.md).
