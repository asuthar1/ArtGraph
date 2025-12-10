import pandas as pd
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF

# FILE PATHS
OBJ = "data/nga-openaccess/data/objects.csv"
CONS = "data/nga-openaccess/data/constituents.csv"
OBJ_CONS = "data/nga-openaccess/data/objects_constituents.csv"

# LOAD DATA WITH REAL COLUMN NAMES
df_obj = pd.read_csv(OBJ, low_memory=False, usecols=[
    "objectid", "title", "displaydate", "medium",
    "classification", "creditline", "provenancetext", "customprinturl"
])

df_cons = pd.read_csv(CONS, low_memory=False, usecols=[
    "constituentid", "preferreddisplayname", "nationality",
    "beginyear", "endyear", "constituenttype"
])

df_links = pd.read_csv(OBJ_CONS, low_memory=False, usecols=[
    "objectid", "constituentid"
])

# RDF GRAPH INIT
g = Graph()
ART = Namespace("http://artgraph.org/ontology/")
g.bind("art", ART)

# ADD ARTISTS (Constituents)
for _, row in df_cons.iterrows():
    artist = URIRef(f"http://artgraph.org/nga/artist/{row['constituentid']}")
    g.add((artist, RDF.type, ART.Artist))

    if pd.notna(row["preferreddisplayname"]):
        g.add((artist, ART.name, Literal(row["preferreddisplayname"])))

    if pd.notna(row["nationality"]):
        g.add((artist, ART.nationality, Literal(row["nationality"])))

    if pd.notna(row["beginyear"]):
        try:
            g.add((artist, ART.birthYear, Literal(int(row["beginyear"]))))
        except:
            pass

    if pd.notna(row["endyear"]):
        try:
            g.add((artist, ART.deathYear, Literal(int(row["endyear"]))))
        except:
            pass

# ADD OBJECTS (Artworks)
for _, row in df_obj.iterrows():
    obj = URIRef(f"http://artgraph.org/nga/object/{row['objectid']}")
    g.add((obj, RDF.type, ART.ManMadeObject))

    if pd.notna(row["title"]):
        g.add((obj, ART.title, Literal(row["title"])))

    if pd.notna(row["displaydate"]):
        g.add((obj, ART.displayDate, Literal(row["displaydate"])))

    if pd.notna(row["medium"]):
        g.add((obj, ART.medium, Literal(row["medium"])))

    if pd.notna(row["classification"]):
        g.add((obj, ART.classification, Literal(row["classification"])))

    if pd.notna(row["creditline"]):
        g.add((obj, ART.creditLine, Literal(row["creditline"])))

    if pd.notna(row["provenancetext"]):
        g.add((obj, ART.provenance, Literal(row["provenancetext"])))

    if pd.notna(row["customprinturl"]):
        g.add((obj, ART.link, Literal(row["customprinturl"])))

# LINK ARTISTS → OBJECTS
for _, row in df_links.iterrows():
    obj_uri = URIRef(f"http://artgraph.org/nga/object/{row['objectid']}")
    artist_uri = URIRef(f"http://artgraph.org/nga/artist/{row['constituentid']}")
    g.add((obj_uri, ART.createdBy, artist_uri))

# SAVE TTL
g.serialize("cleaned/nga/nga_clean.ttl", format="turtle")
print("NGA ETL complete → cleaned/nga/nga_clean.ttl")
