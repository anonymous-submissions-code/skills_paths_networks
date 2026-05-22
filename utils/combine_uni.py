import networkx as nx


def combine_graphs_sum_weights(G1: nx.DiGraph, G2: nx.DiGraph) -> nx.DiGraph:
    """_summary_

    Args:
        G1 (nx.DiGraph): DAG 1
        G2 (nx.DiGraph): DAG 2

    Returns:
        nx.DiGraph: a combined DAG
    """
    combined = nx.DiGraph()

    for u, v, data in G1.edges(data=True):
        combined.add_edge(u, v, **data)

    for u, v, data in G2.edges(data=True):
        weight = data.get("weight", 1)
        if combined.has_edge(u, v):
            combined[u][v]["weight"] += weight
        else:
            combined.add_edge(u, v, **data)

    return combined

def combine_graphs_sum_weights_with_dept_labels(G1: nx.DiGraph, G2: nx.DiGraph) -> nx.DiGraph:
    """
    Combine two DAGs by summing edge weights and concatenating node attribute lists.

    Args:
        G1 (nx.DiGraph): DAG 1
        G2 (nx.DiGraph): DAG 2

    Returns:
        nx.DiGraph: a combined DAG
    """
    combined = nx.DiGraph()

    # --- Add nodes with concatenated lists ---
    for G in (G1, G2):
        for node, attrs in G.nodes(data=True):
            if node not in combined:
                combined.add_node(node, **attrs)
            else:
                key, val = next(iter(attrs.items()))  # since there's only one attribute
                combined.nodes[node][key] = combined.nodes[node].get(key, []) + val

    # --- Add edges with summed weights ---
    for G in (G1, G2):
        for u, v, data in G.edges(data=True):
            weight = data.get("weight", 1)
            if combined.has_edge(u, v):
                combined[u][v]["weight"] += weight
            else:
                combined.add_edge(u, v, **data)

    return combined