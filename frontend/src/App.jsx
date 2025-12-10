import { useState, useEffect } from "react";
import axios from "axios";
import { Virtuoso } from "react-virtuoso";
import GraphView from "./GraphView";
import "./theme.css";

export default function App() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [selected, setSelected] = useState(null);
  const [details, setDetails] = useState([]);

  // FILTER STATES
  const [mediums, setMediums] = useState([]);
  const [artists, setArtists] = useState([]);
  const [countries, setCountries] = useState([]);
  const [cultures, setCultures] = useState([]);

  const [selectedMedium, setSelectedMedium] = useState("");
  const [selectedArtist, setSelectedArtist] = useState("");   
  const [selectedCountry, setSelectedCountry] = useState("");
  const [selectedCulture, setSelectedCulture] = useState("");

  const [viewMode, setViewMode] = useState("table");

  // LOAD FILTERS
  useEffect(() => {
    axios.get("http://localhost:5000/api/filters").then((res) => {
      const rows = res.data?.results?.bindings || [];

      setMediums([...new Set(rows.map(r => r.medium?.value).filter(Boolean))]);
      setArtists([...new Set(rows.map(r => r.artistName?.value).filter(Boolean))]);
      setCountries([...new Set(rows.map(r => r.country?.value).filter(Boolean))]);
      setCultures([...new Set(rows.map(r => r.culture?.value).filter(Boolean))]);
    });
  }, []);

  
  // SEARCH ENDPOINT
  const runSearch = async () => {
    const res = await axios.get("http://localhost:5000/api/search", {
      params: {
        q: query,
        medium: selectedMedium,
        artist: selectedArtist,
        country: selectedCountry,
        culture: selectedCulture,
      },
    });

    const rows = res.data?.results?.bindings || [];

    const parsed = rows.map((b) => ({
      art: b.art?.value || "",
      title: b.title?.value || "",
      artistName: b.artistName?.value || "",
      medium: b.medium?.value || "",
      country: b.country?.value || "",
      culture: b.culture?.value || "",
    }));

    setResults(parsed);
  };

  // DETAILS MODAL
  const openDetails = async (uri) => {
    if (!uri) return;
    setSelected(uri);

    const res = await axios.get(
      `http://localhost:5000/api/artwork/${encodeURIComponent(uri)}`
    );

    const rows = res.data?.results?.bindings || [];
    setDetails(rows);
  };

  const closeDetails = () => {
    setSelected(null);
    setDetails([]);
  };

  const allowedPredicates = [
    "http://artgraph.org/ontology/title",
    "http://artgraph.org/ontology/medium",
    "http://artgraph.org/ontology/artistName",
    "http://artgraph.org/ontology/country",
    "http://artgraph.org/ontology/culture",
    "http://artgraph.org/ontology/link",
  ];

  const filteredDetails = details.filter(
    (d) => allowedPredicates.includes(d.p.value)
  );

  // UI
  return (
    <div style={pageContainer}>
      <h1 style={title}>ArtGraph Search</h1>

      {/* Search Bar */}
      <div style={searchRow}>
        <input
          type="text"
          placeholder="Search artworks..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          style={searchInput}
        />

        <button onClick={runSearch} style={searchButton}>
          Search
        </button>
      </div>

      {/* FILTERS */}
      <div style={filtersRow}>
        <select
          style={selectBox}
          value={selectedMedium}
          onChange={(e) => setSelectedMedium(e.target.value)}
        >
          <option value="">Medium</option>
          {mediums.map((m, i) => (
            <option key={i} value={m}>{m}</option>
          ))}
        </select>

        <select
          style={selectBox}
          value={selectedArtist}
          onChange={(e) => setSelectedArtist(e.target.value)}
        >
          <option value="">Artist</option>
          {artists.map((a, i) => (
            <option key={i} value={a}>{a}</option>
          ))}
        </select>

        <select
          style={selectBox}
          value={selectedCountry}
          onChange={(e) => setSelectedCountry(e.target.value)}
        >
          <option value="">Country</option>
          {countries.map((c, i) => (
            <option key={i} value={c}>{c}</option>
          ))}
        </select>

        <select
          style={selectBox}
          value={selectedCulture}
          onChange={(e) => setSelectedCulture(e.target.value)}
        >
          <option value="">Culture</option>
          {cultures.map((c, i) => (
            <option key={i} value={c}>{c}</option>
          ))}
        </select>
      </div>

      {/* VIEW SWITCH */}
      <div style={viewSwitchRow}>
        <button
          style={viewButton(viewMode === "table")}
          onClick={() => setViewMode("table")}
        >
          Table View
        </button>

        <button
          style={viewButton(viewMode === "graph")}
          onClick={() => setViewMode("graph")}
        >
          Graph View
        </button>
      </div>

      {/* GRAPH VIEW */}
      {viewMode === "graph" && (
        <div style={graphContainer}>
          <GraphView
            searchParams={{
              q: query,
              medium: selectedMedium,
              artist: selectedArtist,
              country: selectedCountry,
              culture: selectedCulture,
            }}
            onNodeClick={(node) => {
              if (node.id.startsWith("http")) openDetails(node.id);
            }}
          />
        </div>
      )}

      {/* TABLE VIEW */}
      {viewMode === "table" && results.length > 0 && (
        <div style={tableContainer}>
          <Virtuoso
            style={{ height: "100%", width: "100%" }}
            totalCount={results.length}
            itemContent={(index) => {
              const r = results[index];
              return (
                <div style={tableRow(index)}>
                  <div>{r.title}</div>
                  <div>{r.artistName || "Unknown"}</div>
                  <div>{r.medium || "Unknown"}</div>
                  <button
                    style={rowViewButton}
                    onClick={() => openDetails(r.art)}
                  >
                    View
                  </button>
                </div>
              );
            }}
          />
        </div>
      )}

      {/* DETAILS MODAL */}
      {selected && (
        <div style={modalOverlay}>
          <div style={modalBox}>
            <h2>Artwork Details</h2>
            <p><b>URI:</b> {selected}</p>

            <table width="100%" style={{ color: "white" }}>
              <tbody>
                {filteredDetails.map((d, i) => (
                  <tr key={i}>
                    <td style={modalCell}>{d.p.value}</td>
                    <td style={modalCell}>{d.o.value}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <button onClick={closeDetails} style={closeModalButton}>
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

/* STYLES */
const pageContainer = {
  margin: "30px auto",
  maxWidth: "1400px",
  padding: "0 24px",
  color: "white",
};

const title = { fontSize: "40px", fontWeight: "bold" };

const searchRow = { display: "flex", gap: "8px", marginTop: "10px" };

const searchInput = {
  padding: "10px",
  flex: 1,
  background: "#222",
  border: "1px solid #444",
  borderRadius: "6px",
  color: "white",
};

const searchButton = {
  padding: "10px 20px",
  background: "#7f5bff",
  border: "none",
  borderRadius: "6px",
  fontWeight: "bold",
  cursor: "pointer",
};

const filtersRow = {
  display: "flex",
  gap: "10px",
  marginTop: "15px",
  position: "relative",
  zIndex: 50,
};

const selectBox = {
  padding: "8px",
  width: "180px",
  background: "#222",
  border: "1px solid #444",
  color: "white",
  borderRadius: "6px",
};

const viewSwitchRow = {
  display: "flex",
  gap: "12px",
  marginTop: "20px",
};

const viewButton = (active) => ({
  padding: "10px 18px",
  background: active ? "#7f5bff" : "#333",
  border: "none",
  borderRadius: "6px",
  color: "white",
  cursor: "pointer",
  fontWeight: "bold",
});

const tableContainer = {
  height: "480px",
  background: "#111",
  border: "1px solid #333",
  marginTop: "20px",
  borderRadius: "8px",
};

const tableRow = (i) => ({
  display: "grid",
  gridTemplateColumns: "2fr 1.4fr 1.4fr 0.6fr",
  padding: "12px",
  borderBottom: "1px solid #222",
  background: i % 2 === 0 ? "#151515" : "#101010",
  alignItems: "center",
});

const rowViewButton = {
  padding: "8px 12px",
  background: "#7f5bff",
  borderRadius: "6px",
  border: "none",
  color: "white",
  cursor: "pointer",
};

const graphContainer = {
  width: "100%",
  height: "650px",
  marginTop: "20px",
  background: "#000",
  border: "1px solid #333",
  borderRadius: "10px",
  overflow: "hidden",
};

const modalOverlay = {
  position: "fixed",
  inset: 0,
  background: "rgba(0,0,0,0.8)",
  display: "flex",
  justifyContent: "center",
  alignItems: "center",
  zIndex: 100,
};

const modalBox = {
  background: "#222",
  padding: "20px",
  width: "550px",
  borderRadius: "10px",
  maxHeight: "80%",
  overflowY: "auto",
};

const modalCell = {
  padding: "8px",
  borderBottom: "1px solid #333",
};

const closeModalButton = {
  marginTop: "20px",
  background: "#7f5bff",
  padding: "10px 18px",
  borderRadius: "6px",
  border: "none",
  color: "white",
  cursor: "pointer",
};
