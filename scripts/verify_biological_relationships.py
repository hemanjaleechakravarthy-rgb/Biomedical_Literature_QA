
import json
import networkx as nx
from pathlib import Path
from collections import Counter

BASE = Path("data/knowledge_graph")

graphml_path = BASE / "biomedical_kg_with_biological_relations.graphml"
json_path = BASE / "biomedical_kg_with_biological_relations.json"
original_path = BASE / "biomedical_kg_with_entities.graphml"

# Load both exports
G = nx.read_graphml(graphml_path)

with open(json_path, encoding="utf-8") as f:
    data = json.load(f)

J = nx.node_link_graph(data)

# 1. Compare graph exports
assert G.number_of_nodes() == J.number_of_nodes()
assert G.number_of_edges() == J.number_of_edges()

# 2. Check exact biological relationships
expected = {
    ("ENTITY:IGFBP2", "ENTITY:Adipose Tissue"),
    ("ENTITY:PPARG", "ENTITY:Adipose Tissue"),
    ("ENTITY:PPARG", "ENTITY:Liver"),
}

actual = set()

for source, target, attrs in G.edges(data=True):
    if attrs.get("relationship_type") == "EXPRESSED_IN":
        actual.add((source, target))

        # 3. Verify provenance
        assert attrs.get("evidence_id") == "EV_0167"
        assert attrs.get("pmcid") == "PMC2815699"
        assert attrs.get("causal_relationship_claimed") in (False, "False")
        assert attrs.get("scientific_decision") == "RETAIN_QA_CANDIDATE"
        assert attrs.get("source_sentence")
        assert attrs.get("scientific_limitation")

assert actual == expected, f"Unexpected relationships: {actual}"

# 4. Verify tissue entities
assert G.nodes["ENTITY:Adipose Tissue"]["entity_type"] == "ORGAN"
assert G.nodes["ENTITY:Liver"]["entity_type"] == "ORGAN"

# 5. Verify original graph remains unchanged
original = nx.read_graphml(original_path)

assert original.number_of_nodes() == 22791
assert original.number_of_edges() == 23203

# 6. Print summary
relation_counts = Counter(
    attrs.get("relationship_type")
    for _, _, attrs in G.edges(data=True)
)

print("BIOLOGICAL GRAPH VALIDATION PASSED")
print("GraphML nodes:", G.number_of_nodes())
print("JSON nodes:", J.number_of_nodes())
print("GraphML relationships:", G.number_of_edges())
print("JSON relationships:", J.number_of_edges())
print("EXPRESSED_IN relationships:", relation_counts["EXPRESSED_IN"])
print("Evidence provenance: VERIFIED")
print("Tissue entity types: VERIFIED")
print("Original graph: UNCHANGED")
print("\nAll three relationships:")
for source, target in sorted(actual):
    print(source, "-> EXPRESSED_IN ->", target)
