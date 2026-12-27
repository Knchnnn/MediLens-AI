
from app.knowledge_graph.graph_retriever import (
    retrieve_graph_context,
    format_graph_context
)


question = "How are creatinine and kidney function related?"

context = retrieve_graph_context(
    question,
    max_depth=2
)

print("\nQUESTION:")
print(question)

print("\nRETRIEVED GRAPH CONTEXT:")
print(format_graph_context(context))

print("\nTOTAL CONCEPTS RETRIEVED:")
print(len(context))
