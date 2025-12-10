from typing import Dict, Any, List
import re
from ..models import WorkflowState
from ..tools import toolRegistry


def splitText(state: WorkflowState) -> None:
    text = state.data.get("text", "")
    chunkSize = state.data.get("chunkSize", 500)
    
    words = text.split()
    chunks = []
    currentChunk = []
    currentLength = 0
    
    for word in words:
        wordLen = len(word) + 1
        if currentLength + wordLen > chunkSize and currentChunk:
            chunks.append(" ".join(currentChunk))
            currentChunk = []
            currentLength = 0
        currentChunk.append(word)
        currentLength += wordLen
    
    if currentChunk:
        chunks.append(" ".join(currentChunk))
    
    state.data["chunks"] = chunks
    state.data["chunkCount"] = len(chunks)
    state.metadata["step"] = "split"


def generateSummaries(state: WorkflowState) -> None:
    chunks = state.data.get("chunks", [])
    summaries = []
    
    for idx, chunk in enumerate(chunks):
        sentences = [s.strip() for s in re.split(r'[.!?]+', chunk) if s.strip()]
        
        if len(sentences) <= 2:
            summary = chunk[:150]
        else:
            keyPhrases = []
            for sentence in sentences:
                words = sentence.split()
                if len(words) > 5:
                    keyPhrases.append(sentence)
                if len(keyPhrases) >= 2:
                    break
            
            summary = ". ".join(keyPhrases[:2])
            if len(summary) > 200:
                summary = summary[:197] + "..."
        
        summaries.append({
            "chunkId": idx,
            "summary": summary,
            "originalLength": len(chunk)
        })
    
    state.data["summaries"] = summaries
    state.metadata["step"] = "summarize"


def mergeSummaries(state: WorkflowState) -> None:
    summaries = state.data.get("summaries", [])
    
    allSummaries = [s["summary"] for s in summaries]
    merged = " ".join(allSummaries)
    
    state.data["mergedSummary"] = merged
    state.data["mergedLength"] = len(merged)
    state.metadata["step"] = "merge"


def refineSummary(state: WorkflowState) -> None:
    merged = state.data.get("mergedSummary", "")
    targetLength = state.data.get("targetLength", 300)
    
    if len(merged) <= targetLength:
        state.data["finalSummary"] = merged
        state.data["needsRefinement"] = False
        state.metadata["step"] = "refine_done"
        return
    
    sentences = [s.strip() for s in re.split(r'[.!?]+', merged) if s.strip()]
    
    refined = []
    currentLen = 0
    
    for sentence in sentences:
        sentenceLen = len(sentence) + 2
        if currentLen + sentenceLen > targetLength:
            break
        refined.append(sentence)
        currentLen += sentenceLen
    
    finalText = ". ".join(refined)
    if not finalText.endswith('.'):
        finalText += "."
    
    state.data["finalSummary"] = finalText
    state.data["finalLength"] = len(finalText)
    state.data["needsRefinement"] = len(finalText) > targetLength
    
    iteration = state.data.get("iteration", 0) + 1
    state.data["iteration"] = iteration
    state.metadata["step"] = "refine"


def checkLength(state: WorkflowState) -> None:
    finalSummary = state.data.get("finalSummary", "")
    targetLength = state.data.get("targetLength", 300)
    
    state.data["isComplete"] = len(finalSummary) <= targetLength
    state.data["currentLength"] = len(finalSummary)
    state.metadata["step"] = "check"


def registerSummarizationTools():
    toolRegistry.register("splitText", splitText)
    toolRegistry.register("generateSummaries", generateSummaries)
    toolRegistry.register("mergeSummaries", mergeSummaries)
    toolRegistry.register("refineSummary", refineSummary)
    toolRegistry.register("checkLength", checkLength)
