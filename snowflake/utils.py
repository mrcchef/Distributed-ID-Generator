from typing import Dict

from .models import Node


def generate_for_node(node: Node, count: int) -> Dict[int, Dict[str, int]]:
    """
    Generate 'count' IDs on the given node and return a mapping:
      id -> { "cluster_id": <datacenter_id>, "node_id": <machine_id> }
    """
    results: Dict[int, Dict[str, int]] = {}
    ids = node.generate_ids(count)
    meta = {"cluster_id": node.datacenter.datacenter_id, "node_id": node.machine_id}
    for id_value in ids:
        results[id_value] = meta
    return results
