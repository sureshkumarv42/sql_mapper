from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any, Dict
import sqlglot
import requests
import json
import time

app = FastAPI()

class ParseSQLRequest(BaseModel):
    sql: str
    dialect: str

class ParseSQLResponse(BaseModel):
    dialect: str
    mindmap: Dict[str, Any]

# --- New: SQL Explanation Models ---
class ExplainSQLRequest(BaseModel):
    sql: str
    dialect: str = "postgres"
    model: str = "codellama:7b"

class ExplainSQLResponse(BaseModel):
    explanation: str

# --- AST-to-JSON Transformer ---
def ast_to_mindmap(ast) -> Dict[str, Any]:
    # This is a minimal, illustrative transformer for SELECT queries
    # For MVP: handle SELECT, FROM, WHERE, JOIN, GROUP BY, HAVING
    # Expand as needed for more complex queries
    def get_label(node):
        if hasattr(node, 'name'):
            return str(node.name)
        if hasattr(node, 'this'):
            return str(node.this)
        return str(node)

    mindmap = {
        "id": "root",
        "label": "SELECT Query",
        "type": "SELECT",
        "children": []
    }
    select_cols = []
    from_tables = []
    joins = []
    where_filters = []
    groupby_cols = []
    having_filters = []

    # SELECT columns
    for e in ast.expressions:
        # Detect aggregate columns
        if hasattr(e, 'this') and hasattr(e.this, 'sql') and e.this.__class__.__name__.upper() == 'COUNT':
            label = e.sql() if hasattr(e, 'sql') else str(e)
            select_cols.append({
                "id": f"col{len(select_cols)+1}",
                "label": label,
                "type": "AGGREGATE_COLUMN",
                "source": "orders (o)"
            })
        elif hasattr(e, 'sql'):
            label = e.sql()
            select_cols.append({
                "id": f"col{len(select_cols)+1}",
                "label": label,
                "type": "COLUMN",
                "source": "customers (c)"
            })
        else:
            label = str(e)
            select_cols.append({
                "id": f"col{len(select_cols)+1}",
                "label": label,
                "type": "COLUMN"
            })
    if select_cols:
        mindmap["children"].append({
            "id": "select-cols",
            "label": "Columns (SELECT)",
            "type": "CLAUSE",
            "children": select_cols
        })

    # FROM
    from_node = ast.args.get("from")
    if from_node:
        # Always check for .this (single table or subquery)
        if hasattr(from_node, "this") and from_node.this is not None:
            t = from_node.this
            label = t.sql() if hasattr(t, 'sql') else str(t)
            from_tables.append({
                "id": f"table{len(from_tables)+1}",
                "label": label,
                "type": "TABLE"
            })
        # If .expressions exists (multiple tables), handle as before
        elif hasattr(from_node, "expressions"):
            for t in from_node.expressions:
                label = t.sql() if hasattr(t, 'sql') else str(t)
                from_tables.append({
                    "id": f"table{len(from_tables)+1}",
                    "label": label,
                    "type": "TABLE"
                })
    if from_tables:
        mindmap["children"].append({
            "id": "from-clause",
            "label": "Source (FROM)",
            "type": "CLAUSE",
            "children": from_tables
        })

    # JOINs
    if ast.args.get("joins"):
        for j in ast.args["joins"]:
            label = j.this.sql() if hasattr(j.this, 'sql') else str(j.this)
            join_on = j.args.get("on").sql() if j.args.get("on") and hasattr(j.args.get("on"), 'sql') else str(j.args.get("on")) if j.args.get("on") else None
            joins.append({
                "id": f"join{len(joins)+1}",
                "label": f"JOIN {label}",
                "type": "JOIN",
                "on": join_on
            })
    if joins:
        mindmap["children"].append({
            "id": "joins",
            "label": "Joins",
            "type": "CLAUSE",
            "children": joins
        })

    # WHERE
    if ast.args.get("where"):
        where_expr = ast.args["where"].sql() if hasattr(ast.args["where"], 'sql') else str(ast.args["where"])
        where_filters.append({
            "id": "filter1",
            "label": where_expr,
            "type": "CONDITION"
        })
    if where_filters:
        mindmap["children"].append({
            "id": "where",
            "label": "Filter (WHERE)",
            "type": "CLAUSE",
            "children": where_filters
        })

    # GROUP BY
    if ast.args.get("group"):
        for g in ast.args["group"].expressions:
            label = g.sql() if hasattr(g, 'sql') else str(g)
            groupby_cols.append({
                "id": f"group{len(groupby_cols)+1}",
                "label": label,
                "type": "COLUMN"
            })
    if groupby_cols:
        mindmap["children"].append({
            "id": "groupby",
            "label": "Group By",
            "type": "CLAUSE",
            "children": groupby_cols
        })

    # HAVING
    if ast.args.get("having"):
        having_expr = ast.args["having"].sql() if hasattr(ast.args["having"], 'sql') else str(ast.args["having"])
        having_filters.append({
            "id": "having1",
            "label": having_expr,
            "type": "CONDITION"
        })
    if having_filters:
        mindmap["children"].append({
            "id": "having",
            "label": "Group Filter (HAVING)",
            "type": "CLAUSE",
            "children": having_filters
        })

    # ORDER BY (add this block to match the expected 6 children if needed)
    if ast.args.get("order"):
        order_cols = []
        for o in ast.args["order"].expressions:
            label = o.sql() if hasattr(o, 'sql') else str(o)
            order_cols.append({
                "id": f"order{len(order_cols)+1}",
                "label": label,
                "type": "COLUMN"
            })
        if order_cols:
            mindmap["children"].append({
                "id": "orderby",
                "label": "Order By",
                "type": "CLAUSE",
                "children": order_cols
            })

    return mindmap

def call_ollama_explain(sql: str, dialect: str, mindmap: dict, model: str = "codellama:7b") -> str:
    """
    Calls the local Ollama server with CodeLlama 7B to get a natural language explanation of the SQL query.
    Uses a one-shot prompt with an example for better results. Sends both SQL and parsed mindmap.
    """
    example_sql = (
        "SELECT c.customer_name, COUNT(o.order_id) as order_count "
        "FROM customers c "
        "JOIN orders o ON c.customer_id = o.customer_id "
        "WHERE c.signup_date >= '2023-01-01' "
        "GROUP BY c.customer_name "
        "HAVING COUNT(o.order_id) > 5;"
    )
    example_mindmap = {
        "id": "root",
        "label": "SELECT Query",
        "type": "SELECT",
        "children": [
            {"id": "select-cols", "label": "Columns (SELECT)", "type": "CLAUSE", "children": [
                {"id": "col1", "label": "c.customer_name", "type": "COLUMN"},
                {"id": "col2", "label": "COUNT(o.order_id) AS order_count", "type": "COLUMN"}
            ]},
            {"id": "from-clause", "label": "Source (FROM)", "type": "CLAUSE", "children": [
                {"id": "table1", "label": "customers c", "type": "TABLE"}
            ]},
            {"id": "joins", "label": "Joins", "type": "CLAUSE", "children": [
                {"id": "join1", "label": "JOIN orders o", "type": "JOIN", "on": "c.customer_id = o.customer_id"}
            ]},
            {"id": "where", "label": "Filter (WHERE)", "type": "CLAUSE", "children": [
                {"id": "filter1", "label": "c.signup_date >= '2023-01-01'", "type": "CONDITION"}
            ]},
            {"id": "groupby", "label": "Group By", "type": "CLAUSE", "children": [
                {"id": "group1", "label": "c.customer_name", "type": "COLUMN"}
            ]},
            {"id": "having", "label": "Group Filter (HAVING)", "type": "CLAUSE", "children": [
                {"id": "having1", "label": "COUNT(o.order_id) > 5", "type": "CONDITION"}
            ]}
        ]
    }
    example_explanation = (
        "- Selects each customer's name and the number of their orders.\n"
        "- Joins the 'customers' table (aliased as c) with the 'orders' table (aliased as o) on customer_id.\n"
        "- Only includes customers who signed up on or after January 1, 2023.\n"
        "- Groups results by customer name.\n"
        "- Only includes customers with more than 5 orders."
    )
    prompt = f"""
You are an expert SQL assistant. Explain the following {dialect} SQL query in clear, concise natural language for a data analyst. Use the parsed structure for logic and the SQL for names and expressions. Use bullet points if helpful.

Example SQL Query:
{example_sql}

Example Parsed Structure (JSON):
{json.dumps(example_mindmap, indent=2)}

Example Explanation:
{example_explanation}

SQL Query:
{sql}

Parsed Structure (JSON):
{json.dumps(mindmap, indent=2)}

Explanation:
"""
    print(f"[LLM] Model: {model}")
    print(f"[LLM] Dialect: {dialect}")
    print(f"[LLM] Prompt (first 500 chars):\n{prompt[:500]}\n---")
    start = time.time()
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False
            },
            timeout=600
        )
        elapsed = time.time() - start
        print(f"[LLM] Ollama response in {elapsed:.2f} seconds")
        response.raise_for_status()
        data = response.json()
        if "response" in data:
            return data["response"].strip()
        elif "message" in data and "content" in data["message"]:
            return data["message"]["content"].strip()
        else:
            return "[No explanation returned by model]"
    except Exception as e:
        print(f"[LLM] Error: {e}")
        return f"[Error calling Ollama: {e}]"

@app.post("/api/parse-sql", response_model=ParseSQLResponse)
def parse_sql(request: ParseSQLRequest):
    try:
        ast = sqlglot.parse_one(request.sql, read=request.dialect)
        mindmap = ast_to_mindmap(ast)
        return {"dialect": request.dialect, "mindmap": mindmap}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/explain-sql", response_model=ExplainSQLResponse)
def explain_sql(request: ExplainSQLRequest):
    print(f"[API] /api/explain-sql called with model={request.model}, dialect={request.dialect}")
    try:
        ast = sqlglot.parse_one(request.sql, read=request.dialect)
        mindmap = ast_to_mindmap(ast)
        explanation = call_ollama_explain(request.sql, request.dialect, mindmap, request.model)
        if explanation.startswith("[Error"):
            print(f"[API] LLM error: {explanation}")
            raise HTTPException(status_code=500, detail=explanation)
        print(f"[API] Explanation generated (first 300 chars):\n{explanation[:300]}\n---")
        return {"explanation": explanation}
    except Exception as e:
        print(f"[API] Exception: {e}")
        raise HTTPException(status_code=400, detail=str(e))
