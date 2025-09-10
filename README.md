# SQL-Mapper: SQL Query Visualization & Explanation System


## Overview

SQL-Mapper is a full-stack tool that helps you understand complex SQL queries by:
- Parsing SQL into a structured JSON "mind map" (AST)
- Visualizing the query as an interactive mind map
- Generating natural language explanations using an open-source LLM (Ollama + CodeLlama)

---

## How the Project Works

1. **Frontend (React)**
    - User enters SQL and selects a dialect (e.g., Postgres, MySQL)
    - Clicks "Parse & Visualize" to see a mind map and JSON/YAML output
    - Clicks "Generate Explanation" to get a natural language summary
2. **Backend (FastAPI + sqlglot)**
    - `/api/parse-sql`: Parses SQL to AST, transforms to mind map JSON
    - `/api/explain-sql`: Sends SQL and parsed mind map to Ollama LLM for explanation
3. **Ollama (LLM Inference Server)**
    - Runs locally, serving CodeLlama 7B (or other) model
    - Receives prompt from backend, returns explanation

---

## Quickstart

### 1. Backend (FastAPI)

```sh
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
- Runs at: http://127.0.0.1:8000

### 2. Frontend (React)

```sh
cd app
npm install
npm start
```
- Runs at: http://localhost:3000
- Proxy is set up to forward `/api` requests to the backend

### 3. Ollama (LLM Server)

- [Install Ollama](https://ollama.com/download)
- Pull and run the model (e.g., CodeLlama 7B):

```sh
ollama pull codellama:7b
ollama serve
```
- Ollama runs at: http://localhost:11434

---

## Example Usage

### Example SQL
```
SELECT c.customer_name, COUNT(o.order_id) as order_count
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
WHERE c.signup_date >= '2023-01-01'
GROUP BY c.customer_name
HAVING COUNT(o.order_id) > 5;
```

### Mind Map Output (JSON excerpt)
```json
{
  "id": "root",
  "label": "SELECT Query",
  "type": "SELECT",
  "children": [
    { "id": "select-cols", "label": "Columns (SELECT)", ... },
    { "id": "from-clause", "label": "Source (FROM)", ... },
    { "id": "joins", "label": "Joins", ... },
    { "id": "where", "label": "Filter (WHERE)", ... },
    { "id": "groupby", "label": "Group By", ... },
    { "id": "having", "label": "Group Filter (HAVING)", ... }
  ]
}
```

### Natural Language Explanation (LLM)
```
- Selects each customer's name and the number of their orders.
- Joins the 'customers' table (aliased as c) with the 'orders' table (aliased as o) on customer_id.
- Only includes customers who signed up on or after January 1, 2023.
- Groups results by customer name.
- Only includes customers with more than 5 orders.
```

---

## Project Structure

```
sql_mapper/
├── backend/         # FastAPI backend (main.py, requirements.txt)
├── app/             # React frontend (src/, public/, package.json)
├── plan.md          # Project plan and requirements
└── README.md        # (this file)
```

---

## Notes
- You can use any open-source LLM with Ollama (e.g., CodeLlama, DeepSeek Coder, StarCoder2, Phi-3, etc.)
- The explanation prompt uses both the SQL and the parsed mind map for best results.
- For large models, first response may take a while as the model loads.

---

## Troubleshooting
- If the explanation times out, check Ollama logs and system RAM/VRAM.
- If frontend API calls fail, ensure the backend and Ollama are running, and the React proxy is set up.
- For best results, use a GPU and plenty of RAM.
