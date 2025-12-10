import requests
import json
import time

BASE_URL = "http://localhost:8000"


def printSection(title):
    print("\n" + "=" * 50)
    print(f"  {title}")
    print("=" * 50 + "\n")


def testHealth():
    printSection("Health Check")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.json()


def createGraph():
    printSection("Creating Graph")
    
    with open("examples/create_graph.json", "r") as f:
        graphData = json.load(f)
    
    response = requests.post(f"{BASE_URL}/graph/create", json=graphData)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Graph ID: {result.get('graphId')}")
    print(f"Message: {result.get('message')}")
    
    return result.get("graphId")


def runWorkflow(graphId):
    printSection("Running Workflow")
    
    sampleText = """
    Artificial intelligence has transformed modern technology in unprecedented ways. 
    Machine learning algorithms now power everything from recommendation systems to autonomous vehicles. 
    Deep learning enables computers to recognize patterns with remarkable accuracy. 
    Neural networks process vast amounts of data to identify complex relationships. 
    Natural language processing allows machines to understand human language. 
    Computer vision systems interpret visual information from the world. 
    These technologies revolutionize industries including healthcare and finance. 
    AI assistants help with daily tasks while predictive analytics inform strategies. 
    Ethical implications of AI development are increasingly important as systems become prevalent. 
    Researchers work to ensure AI is fair transparent and beneficial. 
    Understanding both potential and limitations of AI is crucial for our future.
    """
    
    requestData = {
        "graphId": graphId,
        "initialState": {
            "text": sampleText,
            "chunkSize": 300,
            "targetLength": 200
        }
    }
    
    response = requests.post(f"{BASE_URL}/graph/run", json=requestData)
    print(f"Status: {response.status_code}")
    result = response.json()
    
    print(f"Run ID: {result.get('runId')}")
    print(f"Status: {result.get('status')}")
    
    if result.get('finalState'):
        finalState = result['finalState']
        print(f"\nFinal Summary ({finalState.get('finalLength', 0)} chars):")
        print(f"  {finalState.get('finalSummary', 'N/A')}")
        print(f"\nChunks: {finalState.get('chunkCount', 0)}")
        print(f"Iterations: {finalState.get('iteration', 0)}")
    
    print(f"\nExecution Steps ({len(result.get('logs', []))}):")
    for log in result.get('logs', []):
        msg = log.get('message', '')
        status = log['status']
        print(f"  [{status}] {log['nodeName']} {msg}")
    
    return result.get('runId')


def getState(runId):
    printSection(f"Getting State: {runId[:8]}...")
    
    response = requests.get(f"{BASE_URL}/graph/state/{runId}")
    result = response.json()
    
    print(f"Status: {result.get('status')}")
    print(f"Created: {result.get('createdAt')}")
    print(f"Completed: {result.get('completedAt', 'N/A')}")
    
    return result


def listTools():
    printSection("Registered Tools")
    
    response = requests.get(f"{BASE_URL}/tools")
    result = response.json()
    
    print(f"Total: {result.get('count')}")
    for tool in result.get('tools', []):
        print(f"  - {tool}")
    
    return result


def main():
    print("\n" + "🚀 " * 15)
    print("  WORKFLOW ENGINE TEST")
    print("🚀 " * 15)
    
    try:
        health = testHealth()
        tools = listTools()
        graphId = createGraph()
        
        if not graphId:
            print("\n❌ Graph creation failed")
            return
        
        runId = runWorkflow(graphId)
        
        if not runId:
            print("\n❌ Workflow execution failed")
            return
        
        time.sleep(1)
        state = getState(runId)
        
        printSection("✅ Test Complete")
        print(f"Graph: {graphId[:8]}...")
        print(f"Run: {runId[:8]}...")
        print(f"Status: {state.get('status')}")
        print(f"Tools: {health.get('tools', 0)}")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Cannot connect to server")
        print("Start with: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")


if __name__ == "__main__":
    main()
