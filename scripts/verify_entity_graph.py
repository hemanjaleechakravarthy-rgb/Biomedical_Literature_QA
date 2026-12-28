
import json
import networkx as nx

graphml_path = "data/knowledge_graph/biomedical_kg_with_entities.graphml"
json_path = "data/knowledge_graph/biomedical_kg_with_entities.json"

# Verify GraphML
graphml = nx.read_graphml(graphml_path)

# Verify JSON
with open(json_path, encoding="utf-8") as f:
    data = json.load(f)

json_graph = nx.node_link_graph(data, directed=True, multigraph=True)

def count_types(graph):
    counts = {}
    for _, attrs in graph.nodes(data=True):
        node_type = attrs.get("node_type", "UNKNOWN")
        counts[node_type] = counts.get(node_type, 0) + 1
    return counts

def count_relationships(graph):
    counts = {}
    for _, _, attrs in graph.edges(data=True):
        relation = attrs.get("relationship_type", "UNKNOWN")
        counts[relation] = counts.get(relation, 0) + 1
    return counts

print("===== GRAPHML VALIDATION =====")
print("Nodes:", graphml.number_of_nodes())
print("Relationships:", graphml.number_of_edges())
print("Node types:", count_types(graphml))
print("Relationship types:", count_relationships(graphml))

print("\n===== JSON VALIDATION =====")
print("Nodes:", json_graph.number_of_nodes())
print("Relationships:", json_graph.number_of_edges())
print("Node types:", count_types(json_graph))
print("Relationship types:", count_relationships(json_graph))

assert graphml.number_of_nodes() == 22791
assert graphml.number_of_edges() == 23203
assert json_graph.number_of_nodes() == 22791
assert json_graph.number_of_edges() == 23203

assert count_relationships(graphml).get("MENTIONS") == 208
assert count_relationships(json_graph).get("MENTIONS") == 208

print("\nRESULT: BOTH GRAPH EXPORTS PASSED VALIDATION")
