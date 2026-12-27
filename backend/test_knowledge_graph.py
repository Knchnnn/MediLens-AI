
from app.knowledge_graph.graph_loader import (
    load_knowledge_graph,
    find_node,
    get_related_concepts,
    explore_graph
)


graph = load_knowledge_graph()

print("\nTOTAL NODES:", len(graph["nodes"]))
print("TOTAL RELATIONSHIPS:", len(graph["relationships"]))


node = find_node(graph, "creatinine")

if node:
    print("\nSEARCHED CONCEPT:", node["name"])
    print("DESCRIPTION:", node["description"])

    related = get_related_concepts(
        graph,
        node["id"]
    )

    print("\nRELATED MEDICAL CONCEPTS:")

    for item in related:
        print(
            item["node"]["name"],
            "| Relationship:",
            item["relationship"],
            "| Direction:",
            item["direction"]
        )

else:
    print("Concept not found.")

print("\nMULTI-HOP GRAPH EXPLORATION:")

explored = explore_graph(
    graph,
    "rft",
    max_depth=2
)

for item in explored:
    print(
        "Depth:", item["depth"],
        "| Concept:", item["node"]["name"],
        "| Relationship:", item["relationship"]
    )