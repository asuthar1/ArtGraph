from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from functools import lru_cache

app = Flask(__name__)
CORS(app)

FUSEKI_URL = "http://localhost:3030/artgraph/query"


# ---------------------------------------
# Helpers
# ---------------------------------------

def _clean_param(value: str) -> str:
    """
    Lightly sanitize user input so it can't break SPARQL.
    (Removes quotes and trims whitespace.)
    """
    if not value:
        return ""
    return value.replace('"', " ").replace("'", " ").strip()


def run_query(sparql: str, timeout: int = 8):
    """
    Centralized Fuseki query helper:
    - Uses a timeout so we never hang forever
    - Catches network / SPARQL errors and returns an empty result
    """
    try:
        # Using GET keeps behavior identical to your original version.
        res = requests.get(
            FUSEKI_URL,
            params={"query": sparql},
            headers={"Accept": "application/sparql-results+json"},
            timeout=timeout,
        )
        res.raise_for_status()
        return res.json()
    except requests.exceptions.RequestException as e:
        # Log to console for debugging, but don't crash the API
        print(f"[run_query] SPARQL request failed: {e}")
    except ValueError as e:
        # JSON decode error
        print(f"[run_query] Failed to decode SPARQL JSON: {e}")

    # Safe fallback: empty result structure
    return {"head": {"vars": []}, "results": {"bindings": []}}


# --------------------------------------------------
# SEARCH ENDPOINT
# --------------------------------------------------
@app.route("/api/search")
def search():
    q = _clean_param(request.args.get("q", ""))
    medium = _clean_param(request.args.get("medium", ""))
    artist = _clean_param(request.args.get("artist", ""))
    country = _clean_param(request.args.get("country", ""))
    culture = _clean_param(request.args.get("culture", ""))

    # Add a type restriction to improve Fuseki performance:
    # only consider real artworks (ManMadeObject).
    sparql = f"""
    PREFIX art: <http://artgraph.org/ontology/>

    SELECT ?art ?title ?artistName ?medium ?country ?culture
    WHERE {{
        ?art a art:ManMadeObject ;
             art:title ?title .
        OPTIONAL {{ ?art art:artistName ?artistName . }}
        OPTIONAL {{ ?art art:medium ?medium . }}
        OPTIONAL {{ ?art art:country ?country . }}
        OPTIONAL {{ ?art art:culture ?culture . }}

        FILTER(CONTAINS(LCASE(STR(?title)), LCASE("{q}")))
    """

    # Additional filters – appended as simple AND conditions
    if medium:
        sparql += f' FILTER(CONTAINS(LCASE(STR(?medium)), LCASE("{medium}"))) '

    if artist:
        sparql += f' FILTER(CONTAINS(LCASE(STR(?artistName)), LCASE("{artist}"))) '

    if country:
        sparql += f' FILTER(CONTAINS(LCASE(STR(?country)), LCASE("{country}"))) '

    if culture:
        sparql += f' FILTER(CONTAINS(LCASE(STR(?culture)), LCASE("{culture}"))) '

    sparql += " } LIMIT 200"

    data = run_query(sparql)
    return jsonify(data)


# --------------------------------------------------
# FILTER OPTIONS ENDPOINT (CACHED)
# --------------------------------------------------

_FILTERS_SPARQL = """
PREFIX art: <http://artgraph.org/ontology/>

SELECT DISTINCT ?medium ?artistName ?country ?culture
WHERE {
    OPTIONAL { ?s art:medium ?medium . }
    OPTIONAL { ?s art:artistName ?artistName . }
    OPTIONAL { ?s art:country ?country . }
    OPTIONAL { ?s art:culture ?culture . }
}
"""


@lru_cache(maxsize=1)
def _cached_filters():
    # Cache the filter result in memory; it rarely changes
    return run_query(_FILTERS_SPARQL)


@app.route("/api/filters")
def filters():
    sparql = """
    PREFIX art: <http://artgraph.org/ontology/>

    SELECT DISTINCT ?medium ?artistName ?country ?culture
    WHERE {
        {
            SELECT DISTINCT ?medium WHERE {
                ?s a art:ManMadeObject ;
                   art:medium ?medium .
            }
        }
        UNION
        {
            SELECT DISTINCT ?artistName WHERE {
                ?s a art:ManMadeObject ;
                   art:artistName ?artistName .
            }
        }
        UNION
        {
            SELECT DISTINCT ?country WHERE {
                ?s a art:ManMadeObject ;
                   art:country ?country .
            }
        }
        UNION
        {
            SELECT DISTINCT ?culture WHERE {
                ?s a art:ManMadeObject ;
                   art:culture ?culture .
            }
        }
    }
    """
    return jsonify(run_query(sparql))




# --------------------------------------------------
# GRAPH DATA ENDPOINT
# --------------------------------------------------
@app.get("/api/graph")
def graph_view():
    q = _clean_param(request.args.get("q", ""))
    medium = _clean_param(request.args.get("medium", ""))
    artist = _clean_param(request.args.get("artist", ""))
    country = _clean_param(request.args.get("country", ""))
    culture = _clean_param(request.args.get("culture", ""))

    filters = []

    if q:
        filters.append(
            f"""
            FILTER (
              CONTAINS(LCASE(?title), LCASE("{q}")) ||
              CONTAINS(LCASE(?artistName), LCASE("{q}")) ||
              CONTAINS(LCASE(?medium), LCASE("{q}"))
            )
            """
        )

    if medium:
        filters.append(
            f'FILTER(CONTAINS(LCASE(STR(?medium)), LCASE("{medium}")))'
        )

    if artist:
        filters.append(
            f'FILTER(CONTAINS(LCASE(STR(?artistName)), LCASE("{artist}")))'
        )

    if country:
        filters.append(
            f'FILTER(CONTAINS(LCASE(STR(?country)), LCASE("{country}")))'
        )

    if culture:
        filters.append(
            f'FILTER(CONTAINS(LCASE(STR(?culture)), LCASE("{culture}")))'
        )

    filter_block = "\n".join(filters)

    sparql = f"""
PREFIX art: <http://artgraph.org/ontology/>

SELECT ?art ?title ?artistName ?medium ?country ?culture
WHERE {{
  ?art a art:ManMadeObject ;
       art:title ?title ;
       art:medium ?medium .

  OPTIONAL {{ ?art art:artistName ?artistName . }}
  OPTIONAL {{ ?art art:country ?country . }}
  OPTIONAL {{ ?art art:culture ?culture . }}

  {filter_block}
}}
LIMIT 200
"""

    data = run_query(sparql)
    bindings = data.get("results", {}).get("bindings", [])

    nodes = {}
    links = []

    def add_node(node_id, label, type_):
        """Idempotent node creation."""
        if not node_id:
            return
        # setdefault avoids duplicate checks
        nodes.setdefault(
            node_id,
            {"id": node_id, "label": label, "type": type_},
        )

    for b in bindings:
        art_uri = b["art"]["value"]
        title = b["title"]["value"]

        # Artwork node
        add_node(art_uri, title, "artwork")

        # Artist node
        artist_val = b.get("artistName", {}).get("value")
        if artist_val:
            aid = f"artist:{artist_val}"
            add_node(aid, artist_val, "artist")
            links.append({"source": art_uri, "target": aid, "label": "createdBy"})

        # Medium node
        medium_val = b.get("medium", {}).get("value")
        if medium_val:
            mid = f"medium:{medium_val}"
            add_node(mid, medium_val, "medium")
            links.append({"source": art_uri, "target": mid, "label": "hasMedium"})

        # Country node
        country_val = b.get("country", {}).get("value")
        if country_val:
            cid = f"country:{country_val}"
            add_node(cid, country_val, "country")
            links.append({"source": art_uri, "target": cid, "label": "fromCountry"})

        # Culture node
        culture_val = b.get("culture", {}).get("value")
        if culture_val:
            cuid = f"culture:{culture_val}"
            add_node(cuid, culture_val, "culture")
            links.append({"source": art_uri, "target": cuid, "label": "hasCulture"})

    return jsonify({"nodes": list(nodes.values()), "links": links})


# --------------------------------------------------
# DETAIL ENDPOINT
# --------------------------------------------------
@app.route("/api/artwork/<path:uri>")
def artwork_details(uri):
    sparql = f"""
    SELECT ?p ?o
    WHERE {{
        <{uri}> ?p ?o .
    }}
    LIMIT 200
    """
    data = run_query(sparql)
    return jsonify(data)


# --------------------------------------------------
# RUN SERVER
# --------------------------------------------------
if __name__ == "__main__":
    print("Backend running on http://localhost:5000")
    app.run(port=5000, debug=True)



# from flask import Flask, request, jsonify
# from flask_cors import CORS
# import requests

# app = Flask(__name__)
# CORS(app)

# FUSEKI_URL = "http://localhost:3030/artgraph/query"


# # ---------------------------------------
# # Helper Function (previously missing!)
# # ---------------------------------------
# def run_query(sparql):
#     res = requests.get(
#         FUSEKI_URL,
#         params={"query": sparql},
#         headers={"Accept": "application/sparql-results+json"}
#     )
#     return res.json()


# # --------------------------------------------------
# # SEARCH ENDPOINT
# # --------------------------------------------------
# @app.route("/api/search")
# def search():
#     q = request.args.get("q", "")
#     medium = request.args.get("medium", "")
#     artist = request.args.get("artist", "")
#     country = request.args.get("country", "")
#     culture = request.args.get("culture", "")

#     sparql = f"""
#     PREFIX art: <http://artgraph.org/ontology/>

#     SELECT ?art ?title ?artistName ?medium ?country ?culture
#     WHERE {{
#         ?art art:title ?title .
#         OPTIONAL {{ ?art art:artistName ?artistName . }}
#         OPTIONAL {{ ?art art:medium ?medium . }}
#         OPTIONAL {{ ?art art:country ?country . }}
#         OPTIONAL {{ ?art art:culture ?culture . }}

#         FILTER(CONTAINS(LCASE(str(?title)), LCASE("{q}")))
#     """

#     if medium:
#         sparql += f' FILTER(CONTAINS(LCASE(str(?medium)), LCASE("{medium}"))) '

#     if artist:
#         sparql += f' FILTER(CONTAINS(LCASE(str(?artistName)), LCASE("{artist}"))) '

#     if country:
#         sparql += f' FILTER(CONTAINS(LCASE(str(?country)), LCASE("{country}"))) '

#     if culture:
#         sparql += f' FILTER(CONTAINS(LCASE(str(?culture)), LCASE("{culture}"))) '

#     sparql += " } LIMIT 200"

#     data = run_query(sparql)
#     return jsonify(data)


# # --------------------------------------------------
# # FILTER OPTIONS ENDPOINT
# # --------------------------------------------------
# @app.route("/api/filters")
# def filters():
#     sparql = """
#     PREFIX art: <http://artgraph.org/ontology/>

#     SELECT DISTINCT ?medium ?artistName ?country ?culture
#     WHERE {
#         OPTIONAL { ?s art:medium ?medium . }
#         OPTIONAL { ?s art:artistName ?artistName . }
#         OPTIONAL { ?s art:country ?country . }
#         OPTIONAL { ?s art:culture ?culture . }
#     }
#     """
#     data = run_query(sparql)
#     return jsonify(data)


# # --------------------------------------------------
# # GRAPH DATA ENDPOINT
# # --------------------------------------------------
# @app.get("/api/graph")
# def graph_view():
#     q = request.args.get("q", "")
#     medium = request.args.get("medium", "")
#     artist = request.args.get("artist", "")
#     country = request.args.get("country", "")
#     culture = request.args.get("culture", "")

#     filters = []

#     if q:
#         q_safe = q.replace('"', '\\"')
#         filters.append(
#             f"""
#             FILTER (
#               CONTAINS(LCASE(?title), LCASE("{q_safe}")) ||
#               CONTAINS(LCASE(?artistName), LCASE("{q_safe}")) ||
#               CONTAINS(LCASE(?medium), LCASE("{q_safe}"))
#             )
#             """
#         )

#     if medium:
#         m_safe = medium.replace('"', '\\"')
#         filters.append(f'FILTER(CONTAINS(LCASE(str(?medium)), "{m_safe.lower()}"))')

#     if artist:
#         a_safe = artist.replace('"', '\\"')
#         filters.append(f'FILTER(CONTAINS(LCASE(str(?artistName)), "{a_safe.lower()}"))')

#     if country:
#         c_safe = country.replace('"', '\\"')
#         filters.append(f'FILTER(CONTAINS(LCASE(str(?country)), "{c_safe.lower()}"))')

#     if culture:
#         cu_safe = culture.replace('"', '\\"')
#         filters.append(f'FILTER(CONTAINS(LCASE(str(?culture)), "{cu_safe.lower()}"))')

#     filter_block = "\n".join(filters)

#     sparql = f"""
# PREFIX art: <http://artgraph.org/ontology/>

# SELECT ?art ?title ?artistName ?medium ?country ?culture
# WHERE {{
#   ?art a art:ManMadeObject ;
#        art:title ?title ;
#        art:medium ?medium .

#   OPTIONAL {{ ?art art:artistName ?artistName . }}
#   OPTIONAL {{ ?art art:country ?country . }}
#   OPTIONAL {{ ?art art:culture ?culture . }}

#   {filter_block}
# }}
# LIMIT 200
# """

#     data = run_query(sparql)
#     bindings = data["results"]["bindings"]

#     nodes = {}
#     links = []

#     def add_node(node_id, label, type_):
#         if node_id not in nodes:
#             nodes[node_id] = {"id": node_id, "label": label, "type": type_}

#     for b in bindings:
#         art_uri = b["art"]["value"]
#         title = b["title"]["value"]

#         add_node(art_uri, title, "artwork")

#         # Artist node
#         artist_val = b.get("artistName", {}).get("value")
#         if artist_val:
#             aid = f"artist:{artist_val}"
#             add_node(aid, artist_val, "artist")
#             links.append({"source": art_uri, "target": aid, "label": "createdBy"})

#         # Medium node
#         medium_val = b.get("medium", {}).get("value")
#         if medium_val:
#             mid = f"medium:{medium_val}"
#             add_node(mid, medium_val, "medium")
#             links.append({"source": art_uri, "target": mid, "label": "hasMedium"})

#         # Country node
#         country_val = b.get("country", {}).get("value")
#         if country_val:
#             cid = f"country:{country_val}"
#             add_node(cid, country_val, "country")
#             links.append({"source": art_uri, "target": cid, "label": "fromCountry"})

#         # Culture node
#         culture_val = b.get("culture", {}).get("value")
#         if culture_val:
#             cuid = f"culture:{culture_val}"
#             add_node(cuid, culture_val, "culture")
#             links.append({"source": art_uri, "target": cuid, "label": "hasCulture"})

#     return jsonify({"nodes": list(nodes.values()), "links": links})


# # --------------------------------------------------
# # DETAIL ENDPOINT
# # --------------------------------------------------
# @app.route("/api/artwork/<path:uri>")
# def artwork_details(uri):
#     sparql = f"""
#     SELECT ?p ?o
#     WHERE {{
#         <{uri}> ?p ?o .
#     }}
#     LIMIT 200
#     """
#     data = run_query(sparql)
#     return jsonify(data)


# # --------------------------------------------------
# # RUN SERVER
# # --------------------------------------------------
# if __name__ == "__main__":
#     print("Backend running on http://localhost:5000")
#     app.run(port=5000, debug=True)
