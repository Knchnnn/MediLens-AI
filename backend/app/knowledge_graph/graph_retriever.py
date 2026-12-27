
from app.knowledge_graph.graph_loader import (
    load_knowledge_graph,
    explore_graph
)


def retrieve_graph_context(question, max_depth=2):
    """
    Find medical concepts mentioned in a question
    and retrieve their connected graph information.
    """

    if not question or not question.strip():
        return []

    graph = load_knowledge_graph()
    question = question.lower()

    matched_nodes = []

    # Step 1: Find concepts mentioned in the question.
    for node in graph["nodes"]:

        node_name = node["name"].lower()
        node_id = node["id"].lower()

        if node_name in question or node_id in question:
            matched_nodes.append(node)

    # Step 2: Explore connected concepts.
    retrieved_context = []

    seen_nodes = set()

    for matched_node in matched_nodes:

        node_id = matched_node["id"]

        if node_id not in seen_nodes:
            seen_nodes.add(node_id)

            retrieved_context.append({
                "name": matched_node["name"],
                "type": matched_node["type"],
                "description": matched_node["description"],
                "depth": 0,
                "relationship": "matched_question"
            })

        related_nodes = explore_graph(
            graph,
            node_id,
            max_depth=max_depth
        )

        for item in related_nodes:

            related_node = item["node"]
            related_id = related_node["id"]

            if related_id in seen_nodes:
                continue

            seen_nodes.add(related_id)

            retrieved_context.append({
                "name": related_node["name"],
                "type": related_node["type"],
                "description": related_node["description"],
                "depth": item["depth"],
                "relationship": item["relationship"]
            })

    return retrieved_context


def format_graph_context(context):
    """
    Convert retrieved graph information into readable text.
    """

    if not context:
        return "No matching medical concepts found in the knowledge graph."

    formatted = []

    for item in context:
        formatted.append(
            f"Concept: {item['name']}\n"
            f"Type: {item['type']}\n"
            f"Description: {item['description']}\n"
            f"Relationship: {item['relationship']}\n"
            f"Graph depth: {item['depth']}"
        )

    return "\n\n".join(formatted)
