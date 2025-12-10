import pandas as pd
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF

# FILE PATHS
ARTISTS = "data/moma-collection/Artists.csv"
ARTWORKS = "data/moma-collection/Artworks.csv"

# LOAD DATA
df_artists = pd.read_csv(ARTISTS, low_memory=False, usecols=[
    "ConstituentID", "DisplayName", "ArtistBio", "Nationality",
    "BeginDate", "EndDate", "Gender"
])

df_artworks = pd.read_csv(ARTWORKS, low_memory=False, usecols=[
    "Title", "ConstituentID", "Date", "Medium",
    "Dimensions", "CreditLine", "AccessionNumber", "Classification"
])

# INIT GRAPH
g = Graph()
ART = Namespace("http://artgraph.org/ontology/")
g.bind("art", ART)

# ARTISTS
for _, row in df_artists.iterrows():
    artist = URIRef(f"http://artgraph.org/moma/artist/{row['ConstituentID']}")
    g.add((artist, RDF.type, ART.Artist))

    if pd.notna(row["DisplayName"]):
        g.add((artist, ART.name, Literal(row["DisplayName"])))

    if pd.notna(row["Nationality"]):
        g.add((artist, ART.nationality, Literal(row["Nationality"])))

    if pd.notna(row["Gender"]):
        g.add((artist, ART.gender, Literal(row["Gender"])))

    if pd.notna(row["ArtistBio"]):
        g.add((artist, ART.bio, Literal(row["ArtistBio"])))

    if pd.notna(row["BeginDate"]):
        try:
            g.add((artist, ART.birthYear, Literal(int(row["BeginDate"]))))
        except:
            pass

    if pd.notna(row["EndDate"]):
        try:
            g.add((artist, ART.deathYear, Literal(int(row["EndDate"]))))
        except:
            pass

# ARTWORKS
for idx, row in df_artworks.iterrows():
    art = URIRef(f"http://artgraph.org/moma/artwork/{idx}")
    g.add((art, RDF.type, ART.Artwork))

    if pd.notna(row["Title"]):
        g.add((art, ART.title, Literal(row["Title"])))

    if pd.notna(row["Medium"]):
        g.add((art, ART.medium, Literal(row["Medium"])))

    if pd.notna(row["Classification"]):
        g.add((art, ART.classification, Literal(row["Classification"])))

    if pd.notna(row["CreditLine"]):
        g.add((art, ART.creditLine, Literal(row["CreditLine"])))

    if pd.notna(row["Date"]):
        g.add((art, ART.creationDate, Literal(row["Date"])))

    if pd.notna(row["ConstituentID"]):
        try:
            ids = str(row["ConstituentID"]).split(",")
            for aid in ids:
                aid = aid.strip()
                artist_uri = URIRef(f"http://artgraph.org/moma/artist/{aid}")
                g.add((art, ART.createdBy, artist_uri))
        except:
            pass

# SAVE TTL
g.serialize("cleaned/moma/moma_clean.ttl", format="turtle")
print("MoMA ETL complete → cleaned/moma/moma_clean.ttl")
