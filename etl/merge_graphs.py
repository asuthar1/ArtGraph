import rdflib
from rdflib import Graph

g = Graph()

paths = [
    "cleaned/met/met_objects.ttl",
    "cleaned/moma/moma_clean.ttl",
    "cleaned/tate/tate_clean.ttl",
    "cleaned/nga/nga_clean.ttl"
]

for p in paths:
    print(f"Loading {p} ...")
    g.parse(p, format="turtle")

print(f"Total triples loaded: {len(g)}")

g.serialize("cleaned/artgraph.ttl", format="turtle")
print("Merged graph saved → cleaned/artgraph.ttl")
