"""Project-scoped trace validation and explainable change impact."""

from collections import defaultdict, deque

from aet.schema import validate_data
from aet.storage import AetError

_ORDER = {name: index for index, name in enumerate(
    ("requirement", "specification", "component", "scenario", "test",
     "finding", "issue", "implementation", "verification")
)}


def validate_graph(graph: dict) -> dict:
    validate_data("trace-graph", graph)
    nodes = {node["id"]: node for node in graph["nodes"]}
    if len(nodes) != len(graph["nodes"]):
        raise AetError("Trace node IDs must be unique.")
    for edge in graph["edges"]:
        origin, target = nodes.get(edge["from"]), nodes.get(edge["to"])
        if not origin or not target:
            raise AetError("Trace edge refers to an unknown node.")
        if edge["type"] == "lineage" and _ORDER[origin["kind"]] >= _ORDER[target["kind"]]:
            raise AetError("Lineage must move forward through trace stages.")
    return nodes


def impact(graph: dict, changed: list[str]) -> dict:
    nodes = validate_graph(graph)
    outbound, origins = defaultdict(list), defaultdict(list)
    for edge in graph["edges"]:
        outbound[edge["from"]].append(edge["to"])
        if edge["type"] == "lineage":
            origins[edge["to"]].append(edge["from"])

    def traverse(mapping):
        queue = deque((key, [key]) for key in sorted(set(changed) & nodes.keys()))
        result = {}
        while queue:
            node, path = queue.popleft()
            if node in result:
                continue
            result[node] = {"node": nodes[node], "reason_path": path}
            queue.extend((next_node, [*path, next_node]) for next_node in sorted(mapping[node])
                         if next_node not in result)
        return list(result.values())

    affected = traverse(outbound)
    return {"affected": affected, "origins": traverse(origins),
            "tests": sorted(record["node"]["id"] for record in affected if record["node"]["kind"] == "test"),
            "unknown": sorted(set(changed) - nodes.keys())}
