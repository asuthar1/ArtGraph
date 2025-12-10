import pandas as pd
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF

# Correct Tate dataset paths
ARTISTS = "data/tate-collection/artist_data.csv"
ARTWORKS = "data/tate-collection/artwork_data.csv"

# Load data
df_artists = pd.read_csv(ARTISTS, low_memory=False)
df_artworks = pd.read_csv(ARTWORKS, low_memory=False)

# Clean artists
df_artists_clean = pd.DataFrame()
df_artists_clean["artist_id"] = df_artists["id"]
df_artists_clean["name"] = df_artists["name"]
df_artists_clean["gender"] = df_artists["gender"]
df_artists_clean["birth"] = df_artists["yearOfBirth"]
df_artists_clean["death"] = df_artists["yearOfDeath"]

# Clean artworks
df_artworks_clean = pd.DataFrame()
df_artworks_clean["artwork_id"] = df_artworks["id"]
df_artworks_clean["title"] = df_artworks["title"]
df_artworks_clean["artist_id"] = df_artworks["artistId"]
df_artworks_clean["medium"] = df_artworks["medium"]
df_artworks_clean["year"] = df_artworks["year"]

# RDF graph init
g = Graph()
ART = Namespace("http://artgraph.org/ontology/")
g.bind("art", ART)

# Add artist triples
for _, row in df_artists_clean.iterrows():
    artist = URIRef(f"http://artgraph.org/tate/artist/{row['artist_id']}")
    g.add((artist, RDF.type, ART.Artist))
    if pd.notna(row["name"]):
        g.add((artist, ART.name, Literal(row["name"])))
    if pd.notna(row["gender"]):
        g.add((artist, ART.gender, Literal(row["gender"])))
    if pd.notna(row["birth"]):
        g.add((artist, ART.birthYear, Literal(int(row["birth"]))))
    if pd.notna(row["death"]):
        g.add((artist, ART.deathYear, Literal(int(row["death"]))))

# Add artwork triples
for _, row in df_artworks_clean.iterrows():
    art = URIRef(f"http://artgraph.org/tate/artwork/{row['artwork_id']}")
    g.add((art, RDF.type, ART.Artwork))

    if pd.notna(row["title"]):
        g.add((art, ART.title, Literal(row["title"])))

    if pd.notna(row["medium"]):
        g.add((art, ART.medium, Literal(row["medium"])))

    # Add creation year only if it's a valid number
    if pd.notna(row["year"]):
        try:
            year_val = int(row["year"])
            g.add((art, ART.creationYear, Literal(year_val)))
        except:
            pass  

    if pd.notna(row["artist_id"]):
        artist_uri = URIRef(f"http://artgraph.org/tate/artist/{row['artist_id']}")
        g.add((art, ART.createdBy, artist_uri))

# Save TTL
g.serialize("cleaned/tate/tate_clean.ttl", format="turtle")

print("Tate ETL complete → cleaned/tate/tate_clean.ttl")
