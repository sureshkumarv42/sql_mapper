import React, { useState } from "react";
import MonacoEditor from "@monaco-editor/react";
import ReactFlow, { Background, Controls, MiniMap } from "react-flow-renderer";
import YAML from "yaml";
import "./App.css";

const DIALECTS = [
  "postgres", "mysql", "sqlite", "bigquery", "oracle", "tsql", "duckdb"
];

const MODELS = [
  { value: "codellama:7b", label: "CodeLlama 7B" },
  { value: "phi3:latest", label: "Phi-3" }
];

function defaultSQL() {
  return `SELECT\n    c.customer_name,\n    COUNT(o.order_id) as order_count\nFROM\n    customers c\nJOIN\n    orders o ON c.customer_id = o.customer_id\nWHERE\n    c.signup_date >= '2023-01-01'\nGROUP BY\n    c.customer_name\nHAVING\n    COUNT(o.order_id) > 5;`;
}

function mindmapToFlow(mindmap) {
  if (!mindmap) return { nodes: [], edges: [] };
  const nodes = [];
  const edges = [];
  let id = 0;
  function walk(node, parentId = null, depth = 0) {
    const nodeId = `n${id++}`;
    nodes.push({
      id: nodeId,
      data: { label: node.label },
      position: { x: depth * 200, y: id * 60 },
      type: "default"
    });
    if (parentId) {
      edges.push({ id: `e${parentId}-${nodeId}`, source: parentId, target: nodeId });
    }
    if (node.children) {
      node.children.forEach(child => walk(child, nodeId, depth + 1));
    }
  }
  walk(mindmap);
  return { nodes, edges };
}

function App() {
  const [sql, setSQL] = useState(defaultSQL());
  const [dialect, setDialect] = useState("postgres");
  const [model, setModel] = useState(MODELS[0].value);
  const [mindmap, setMindmap] = useState(null);
  const [jsonTab, setJsonTab] = useState("json");
  const [error, setError] = useState("");
  const [explanation, setExplanation] = useState("");
  const [explaining, setExplaining] = useState(false);

  const handleParse = async () => {
    setError("");
    setMindmap(null);
    setExplanation("");
    try {
      const res = await fetch("/api/parse-sql", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sql, dialect })
      });
      if (!res.ok) {
        const err = await res.json();
        setError(err.detail || "Parse error");
        return;
      }
      const data = await res.json();
      setMindmap(data.mindmap);
    } catch (e) {
      setError(e.message);
    }
  };

  const handleExplain = async () => {
    setError("");
    setExplanation("");
    setExplaining(true);
    try {
      const res = await fetch("/api/explain-sql", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sql, dialect, model })
      });
      if (!res.ok) {
        const err = await res.json();
        setError(err.detail || "Explanation error");
        setExplaining(false);
        return;
      }
      const data = await res.json();
      setExplanation(data.explanation);
    } catch (e) {
      setError(e.message);
    }
    setExplaining(false);
  };

  const { nodes, edges } = mindmapToFlow(mindmap);

  return (
    <div className="container">
      <div className="sidebar">
        <div className="section">
          <label>SQL Dialect:</label>
          <select value={dialect} onChange={e => setDialect(e.target.value)}>
            {DIALECTS.map(d => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="section">
          <label>LLM Model:</label>
          <select value={model} onChange={e => setModel(e.target.value)}>
            {MODELS.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
          </select>
        </div>
        <div className="section">
          <label>SQL Editor:</label>
          <MonacoEditor
            height="250px"
            defaultLanguage="sql"
            value={sql}
            onChange={v => setSQL(v)}
            options={{ fontSize: 14, minimap: { enabled: false } }}
          />
        </div>
        <button className="parse-btn" onClick={handleParse}>Parse & Visualize</button>
        <button className="parse-btn" style={{background: '#10b981', marginBottom: 0}} onClick={handleExplain} disabled={explaining}>
          {explaining ? "Generating..." : "Generate Explanation"}
        </button>
        {error && <div className="error">{error}</div>}
        <div className="section">
          <div className="tabs">
            <button className={jsonTab === "json" ? "active" : ""} onClick={() => setJsonTab("json")}>JSON</button>
            <button className={jsonTab === "yaml" ? "active" : ""} onClick={() => setJsonTab("yaml")}>YAML</button>
          </div>
          <pre className="output-viewer">
            {jsonTab === "json"
              ? JSON.stringify(mindmap, null, 2)
              : YAML.stringify(mindmap || {})}
          </pre>
        </div>
        {explanation && (
          <div className="section">
            <label>Explanation:</label>
            <pre className="output-viewer" style={{whiteSpace: 'pre-wrap'}}>{explanation}</pre>
          </div>
        )}
      </div>
      <div className="main-canvas">
        <ReactFlow nodes={nodes} edges={edges} fitView style={{ width: "100%", height: "100vh" }}>
          <MiniMap />
          <Controls />
          <Background />
        </ReactFlow>
      </div>
    </div>
  );
}

export default App;
