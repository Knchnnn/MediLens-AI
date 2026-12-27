
import json
from pathlib import Path


# Locate the medical graph dataset.
GRAPH_FILE = Path(__file__).parent / "medical_graph.json"


def load_knowledge_graph():
    """
    Load medical nodes and relationships from JSON.
    """

    if not GRAPH_FILE.exists():
        raise FileNotFoundError(
            f"Medical graph file not found: {GRAPH_FILE}"
        )

    with open(GRAPH_FILE, "r", encoding="utf-8") as file:
        graph_data = json.load(file)

    nodes = graph_data.get("nodes", [])
    relationships = graph_data.get("relationships", [])

    # Create a lookup dictionary for fast node access.
    node_lookup = {
        node["id"]: node
        for node in nodes
        if "id" in node
    }

    # Validate relationship endpoints.
    for relationship in relationships:
        source = relationship.get("source")
        target = relationship.get("target")

        if source not in node_lookup or target not in node_lookup:
            raise ValueError(
                f"Invalid relationship: {source} -> {target}"
            )

    return {
        "nodes": nodes,
        "relationships": relationships,
        "node_lookup": node_lookup
    }


def find_node(graph, search_term):
    """
    Find a medical concept by its ID or name.
    """

    search_term = search_term.strip().lower()

    for node in graph["nodes"]:
        if (
            node["id"].lower() == search_term
            or node["name"].lower() == search_term
        ):
            return node

    return None


def get_related_concepts(graph, node_id):
    """
    Retrieve concepts directly connected to a node.
    """

    if node_id not in graph["node_lookup"]:
        return []

    related = []

    for relationship in graph["relationships"]:

        if relationship["source"] == node_id:
            target_id = relationship["target"]

            related.append({
                "node": graph["node_lookup"][target_id],
                "relationship": relationship["relation"],
                "direction": "outgoing"
            })

        elif relationship["target"] == node_id:
            source_id = relationship["source"]

            related.append({
                "node": graph["node_lookup"][source_id],
                "relationship": relationship["relation"],
                "direction": "incoming"
            })

    return related


def explore_graph(graph, start_node_id, max_depth=2):
    """
    Explore connected medical concepts up to max_depth.

    Uses breadth-first search (BFS).
    """

    if start_node_id not in graph["node_lookup"]:
        return []

    visited = {start_node_id}
    queue = [(start_node_id, 0)]
    results = []

    while queue:

        current_id, depth = queue.pop(0)

        if depth >= max_depth:
            continue

        related = get_related_concepts(
            graph,
            current_id
        )

        for item in related:

            related_node = item["node"]
            related_id = related_node["id"]

            if related_id in visited:
                continue

            visited.add(related_id)

            results.append({
                "node": related_node,
                "relationship": item["relationship"],
                "depth": depth + 1
            })

            queue.append((related_id, depth + 1))

    return results

