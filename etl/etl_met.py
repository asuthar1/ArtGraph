import pandas as pd
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS

# Load MET dataset
df = pd.read_csv("data/met-opendata/data/MetObjects.csv", low_memory=False)

# Minimal cleaning: keep essential columns
df_clean = pd.DataFrame()
df_clean["object_id"] = df["Object ID"]
df_clean["title"] = df["Title"]
df_clean["culture"] = df["Culture"]
df_clean["artist"] = df["Artist Display Name"]
df_clean["medium"] = df["Medium"]
df_clean["classification"] = df["Classification"]
df_clean["country"] = df["Country"]
df_clean["object_url"] = df["Link Resource"]

# Drop rows missing object_id
df_clean = df_clean.dropna(subset=["object_id"])

# Create RDF graph
g = Graph()
ART = Namespace("http://artgraph.org/ontology/")
g.bind("art", ART)

for _, row in df_clean.iterrows():
    obj = URIRef(f"http://artgraph.org/object/{row['object_id']}")
    g.add((obj, RDF.type, ART.ManMadeObject))

    if pd.notna(row["title"]):
        g.add((obj, ART.title, Literal(row["title"])))

    if pd.notna(row["artist"]):
        g.add((obj, ART.artistName, Literal(row["artist"])))

    if pd.notna(row["culture"]):
        g.add((obj, ART.culture, Literal(row["culture"])))

    if pd.notna(row["medium"]):
        g.add((obj, ART.medium, Literal(row["medium"])))

    if pd.notna(row["classification"]):
        g.add((obj, ART.classification, Literal(row["classification"])))

    if pd.notna(row["country"]):
        g.add((obj, ART.country, Literal(row["country"])))

    if pd.notna(row["object_url"]):
        g.add((obj, ART.link, Literal(row["object_url"])))

# Save TTL
g.serialize("cleaned/met/met_objects.ttl", format="turtle")

print("Met ETL complete → cleaned/met/met_objects.ttl")
