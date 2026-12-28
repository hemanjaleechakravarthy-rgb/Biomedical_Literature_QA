
import json
import networkx as nx
from pathlib import Path

BASE = Path("data/knowledge_graph")

GRAPHML = BASE / "biomedical_kg_with_ev0134.graphml"
JSON_FILE = BASE / "biomedical_kg_with_ev0134.json"

G = nx.read_graphml(GRAPHML)

with open(JSON_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

J = nx.node_link_graph(data, edges="edges")

assert G.number_of_nodes() == 22797
assert G.number_of_edges() == 23210

assert J.number_of_nodes() == G.number_of_nodes()
assert J.number_of_edges() == G.number_of_edges()

# Verify four EV_0134 relationships
ev0134 = [
    (s, t, a)
    for s, t, a in G.edges(data=True)
    if a.get("evidence_id") == "EV_0134"
]

assert len(ev0134) == 4

# Verify three EV_0167 relationships
ev0167 = [
    (s, t, a)
    for s, t, a in G.edges(data=True)
    if a.get("evidence_id") == "EV_0167"
]

assert len(ev0167) == 3

# Verify all four metabolites
metabolites = [
    "ENTITY:Tryptophan",
    "ENTITY:Kynurenic Acid",
    "ENTITY:Taurine",
    "ENTITY:Tiglylglycine",
]

for node in metabolites:
    assert node in G
    assert G.nodes[node]["entity_subtype"] == "METABOLITE"

# Verify provenance and scientific limitations
for source, target, attrs in ev0134:
    assert attrs["relationship_type"] == "ASSOCIATED_WITH"
    assert str(attrs["causal_relationship_claimed"]).lower() == "false"
    assert str(attrs["clinical_validation_claimed"]).lower() == "false"
    assert attrs["study_design"] == "CROSS_SECTIONAL"
    assert attrs["evidence_id"] == "EV_0134"

print("EV_0134 GRAPH VALIDATION PASSED")
print("GraphML nodes:", G.number_of_nodes())
print("JSON nodes:", J.number_of_nodes())
print("GraphML relationships:", G.number_of_edges())
print("JSON relationships:", J.number_of_edges())
print("EV_0134 relationships:", len(ev0134))
print("EV_0167 relationships:", len(ev0167))
print("Metabolite entities: VERIFIED")
print("Evidence provenance: VERIFIED")
print("Scientific limitations: VERIFIED")

print("\nEV_0134 RELATIONSHIPS:")
for s, t, attrs in ev0134:
    print(s, "->", attrs["relationship_type"], "->", t)
