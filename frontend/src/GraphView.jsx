import React, { useEffect, useState, useRef } from "react";
import ForceGraph2D from "react-force-graph-2d";
import axios from "axios";

function GraphView({ searchParams, onNodeClick }) {
  const fgRef = useRef();
  const [graph, setGraph] = useState({ nodes: [], links: [] });
  const [hoveredNode, setHoveredNode] = useState(null);

  useEffect(() => {
    axios
      .get("http://localhost:5000/api/graph", { params: searchParams })
      .then((res) => setGraph(res.data));
  }, [searchParams]);

  const colorMap = {
    artwork: "#7f5bff",
    artist: "#ff8f3f",
    medium: "#3fffe0",
    country: "#ff3fa1",
    culture: "#ffd53f",
  };

  return (
    <div style={{ width: "100%", height: "100%", position: "relative" }}>
      {/* ---------- Legend ---------- */}
      <div style={legendBox}>
        <h4 style={{ margin: 0, marginBottom: 6 }}>Legend</h4>
        {Object.entries(colorMap).map(([type, color]) => (
          <div key={type} style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <div style={{ width: 12, height: 12, borderRadius: "50%", background: color }} />
            <span>{type}</span>
          </div>
        ))}
      </div>

      <ForceGraph2D
        ref={fgRef}
        graphData={graph}
        backgroundColor="#000"
        linkColor={() => "#555"}
        linkWidth={0.8}
        cooldownTicks={120}
        onEngineStop={() => fgRef.current.zoomToFit(400, 50)}

        nodeColor={(node) => colorMap[node.type] || "#aaa"}
        nodeRelSize={6}

        onNodeClick={onNodeClick}
        onNodeHover={setHoveredNode}

        nodeLabel={(node) => `${node.label} (${node.type})`}

        nodeCanvasObjectMode={(node) =>
          node === hoveredNode ? "after" : undefined
        }
        nodeCanvasObject={(node, ctx, scale) => {
          if (node !== hoveredNode) return;
          const fontSize = 14 / scale;
          ctx.font = `${fontSize}px Arial`;
          ctx.fillStyle = "white";
          ctx.textAlign = "center";
          ctx.fillText(node.label, node.x, node.y + 10);
        }}
      />
    </div>
  );
}

const legendBox = {
  position: "absolute",
  top: 10,
  left: 10,
  background: "rgba(0,0,0,0.6)",
  padding: "10px 14px",
  borderRadius: "8px",
  border: "1px solid #333",
  color: "white",
  fontSize: "14px",
  zIndex: 20,
};

export default GraphView;
