
from app.knowledge_graph.graph_retriever import (
    retrieve_graph_context,
    format_graph_context
)

from app.rag.retriever import retrieve_medical_knowledge


question = "How are creatinine and kidney function related?"

print("\nQUESTION:")
print(question)


# Test 1: ChromaDB retrieval
print("\n========== CHROMADB RESULTS ==========")

medical_results = retrieve_medical_knowledge(
    question,
    top_k=3
)

for item in medical_results:
    print("\nSource:", item.get("source"))
    print("Title:", item.get("title"))


# Test 2: Knowledge graph retrieval
print("\n========== KNOWLEDGE GRAPH RESULTS ==========")

graph_results = retrieve_graph_context(
    question,
    max_depth=2
)

print(format_graph_context(graph_results))


# Test 3: Combined retrieval
print("\n========== COMBINED RETRIEVAL ==========")

print("ChromaDB chunks:", len(medical_results))
print("Graph concepts:", len(graph_results))

print("\nGraph-enhanced retrieval test completed.")
