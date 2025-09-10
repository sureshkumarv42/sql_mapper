**SQL Query Visualization System**

---

### **Project Plan: The "SQL-Mapper" System**

#### 1. System Vision & Core Concept

**Vision:** To demystify complex SQL queries by transforming them from dense blocks of text into clean, structured data and interactive, easy-to-understand mind maps.

**Core Problem It Solves:**
*   **Onboarding:** New developers or analysts can quickly understand the logic of legacy or unfamiliar queries.
*   **Debugging:** Visually tracing data flow from `FROM` to `JOIN` to `WHERE` to `SELECT` makes it easier to spot logical errors.
*   **Optimization:** Highlighting complex joins, subqueries, or chained CTEs can help identify performance bottlenecks.
*   **Documentation:** A visual map of a query is a form of living documentation.

**Example Use Case:**
A data analyst is given a 100-line SQL query with multiple Common Table Expressions (CTEs), several `JOIN`s, and nested subqueries. Instead of spending an hour manually tracing the logic, they paste it into **SQL-Mapper**. The system instantly generates a mind map showing:
*   Each CTE as a distinct, collapsible section.
*   The main query with clear branches for `SELECT`, `FROM`, `JOIN`s, `WHERE`, and `GROUP BY`.
*   The relationships and dependencies between the CTEs and the main query.

---

#### 2. System Architecture & Core Components

The architecture remains similar but the "brains" are now highly specialized for SQL.



**A. Frontend (The User Interface)**
*   **SQL Input Editor:** A proper code editor panel (like Monaco Editor, which powers VS Code) with SQL syntax highlighting.
*   **Vendor Dialect Selector:** A crucial dropdown menu where the user selects the SQL dialect (e.g., PostgreSQL, MySQL, SQL Server, Oracle, BigQuery). This is essential for the parser.
*   **Mind Map Visualization:** The main canvas for rendering the interactive query map. Users can pan, zoom, expand/collapse nodes (e.g., collapse a `WHERE` clause to focus on `JOIN`s).
*   **Structured Data Viewer:** A side panel with tabs to show the structured **JSON** and **YAML** output.

**B. Backend (The SQL Parsing Engine)**
*   **API Gateway:** A single API endpoint (e.g., `/api/parse-sql`) that accepts the SQL string and the selected vendor dialect.
*   **SQL Parsing Service:** This is the core of the backend. It will **not** use regex. Instead, it will use a robust, dedicated **SQL parsing library** that can generate an Abstract Syntax Tree (AST).
*   **AST-to-JSON Transformer:** This service takes the raw, highly detailed AST from the parser and transforms it into a cleaner, standardized, and more "human-readable" JSON structure specifically designed for our mind map.

**C. The "Secret Sauce": The Parser & Transformer**

This is the most critical technical decision. We will not build a parser from scratch. We will use a powerful, off-the-shelf library.

**Recommended Library: `sqlglot` (Python)**
*   **Why?** It's a comprehensive SQL parser, transpiler, and generator with first-class support for **over 20 different SQL dialects**. This is perfect for our "vendor-specific" requirement. It can parse a PostgreSQL query and understand its specific functions and syntax, then do the same for a T-SQL (SQL Server) query.

The process inside the backend will be:
1.  Receive the raw SQL string and the dialect (e.g., `"postgres"`).
2.  Pass both to `sqlglot` to parse the SQL into a raw AST. The AST is a deeply nested tree representing every single keyword, identifier, and expression.
3.  The **AST-to-JSON Transformer** (which we will build) traverses this raw AST. It extracts the key logical components (`SELECT` columns, `FROM` tables, `JOIN` conditions, `WHERE` filters, etc.) and builds our custom, clean JSON. This transformation is our unique value-add, making the complex AST digestible.

---

#### 4. Data Flow: A Concrete Example

Let's trace a query through the system.

**Step 1: User Input**
The user selects the "PostgreSQL" dialect and enters the following SQL:
```sql
SELECT
    c.customer_name,
    COUNT(o.order_id) as order_count
FROM
    customers c
JOIN
    orders o ON c.customer_id = o.customer_id
WHERE
    c.signup_date >= '2023-01-01'
GROUP BY
    c.customer_name
HAVING
    COUNT(o.order_id) > 5;
```

**Step 2: Backend Processing**
1.  The frontend sends the SQL string and `"postgres"` dialect to the `/api/parse-sql` endpoint.
2.  The **SQL Parsing Service** uses `sqlglot` to parse the query.
3.  The **AST-to-JSON Transformer** processes the resulting AST and builds our clean JSON.

**Step 3: Structured JSON Output (Simplified Example)**
The API returns a JSON designed for easy mind map rendering.

```json
{
  "dialect": "postgres",
  "mindmap": {
    "id": "root",
    "label": "SELECT Query",
    "type": "SELECT",
    "children": [
      {
        "id": "select-cols",
        "label": "Columns (SELECT)",
        "type": "CLAUSE",
        "children": [
          { "id": "col1", "label": "customer_name", "type": "COLUMN", "source": "customers (c)" },
          { "id": "col2", "label": "order_count (COUNT)", "type": "AGGREGATE_COLUMN", "source": "orders (o)" }
        ]
      },
      {
        "id": "from-clause",
        "label": "Source (FROM)",
        "type": "CLAUSE",
        "children": [
          { "id": "table1", "label": "customers (c)", "type": "TABLE" }
        ]
      },
      {
        "id": "joins",
        "label": "Joins",
        "type": "CLAUSE",
        "children": [
          { "id": "join1", "label": "JOIN orders (o)", "type": "JOIN", "on": "c.customer_id = o.customer_id" }
        ]
      },
      {
        "id": "where",
        "label": "Filter (WHERE)",
        "type": "CLAUSE",
        "children": [
          { "id": "filter1", "label": "c.signup_date >= '2023-01-01'", "type": "CONDITION" }
        ]
      },
      {
        "id": "groupby",
        "label": "Group By",
        "type": "CLAUSE",
        "children": [
          { "id": "group1", "label": "c.customer_name", "type": "COLUMN" }
        ]
      },
      {
        "id": "having",
        "label": "Group Filter (HAVING)",
        "type": "CLAUSE",
        "children": [
          { "id": "having1", "label": "COUNT(o.order_id) > 5", "type": "CONDITION" }
        ]
      }
    ]
  }
}
```

**Step 4: Frontend Visualization**
The frontend receives this JSON and a library like React Flow renders it.

*   A central node **"SELECT Query"**.
*   It has primary branches for **"Columns"**, **"Source (FROM)"**, **"Joins"**, **"Filter (WHERE)"**, etc.
*   Each branch can be expanded. Clicking on "Joins" would show the `JOIN orders (o)` node, and clicking that node could show the `ON` condition in a details panel.

The result is a clear, navigable map of the query's execution logic.

---

#### 5. Recommended Technology Stack

*   **Frontend:**
    *   **Framework:** **React** or Vue.js.
    *   **Mind Map Library:** **React Flow** is an excellent choice. It's highly flexible, modern, and well-suited for this kind of node-and-edge graph visualization.
    *   **SQL Editor:** **@monaco-editor/react** for a VS Code-like editing experience.
*   **Backend:**
    *   **Language/Framework:** **Python** with **FastAPI**. Python is the natural choice because of `sqlglot`. FastAPI is modern, fast, and has automatic API documentation.
    *   **SQL Parser:** **`sqlglot`**. This is the non-negotiable core of the backend.
*   **Database (Optional, for Phase 3):**
    *   **PostgreSQL** or **SQLite** for storing user accounts, saved queries, and shared maps.

---

#### 6. Phased Development Plan (Roadmap)

**Phase 1: Minimum Viable Product (MVP)**
*   **Goal:** Prove the core pipeline: SQL -> JSON -> Mind Map for a single dialect.
*   **Tasks:**
    1.  Set up the FastAPI backend with one endpoint.
    2.  Integrate `sqlglot`. Hardcode the dialect to "postgres" for now.
    3.  Develop the initial **AST-to-JSON Transformer** for basic `SELECT`, `FROM`, `WHERE`, and `JOIN` clauses.
    4.  Set up the React frontend with a basic text area and React Flow.
    5.  Fetch the JSON from the backend and render it as a static mind map.
*   **Outcome:** A functional demo that can take a simple PostgreSQL query and draw it.

**Phase 2: Core Features & Vendor Support**
*   **Goal:** Build the full, vendor-aware system.
*   **Tasks:**
    1.  Implement the **Vendor Dialect Selector** on the frontend.
    2.  Update the backend endpoint to accept the `dialect` parameter and pass it to `sqlglot`.
    3.  Enhance the **AST-to-JSON Transformer** to handle more complex SQL constructs (CTEs, subqueries, window functions, `GROUP BY`, `HAVING`).
    4.  Make the mind map fully interactive: collapsible nodes, panning, zooming.
    5.  Add the Monaco editor for a better SQL writing experience.
    6.  Add the JSON/YAML output viewer.

**Phase 3: Advanced Features & Polish**
*   **Goal:** Turn the tool into a professional-grade utility.
*   **Tasks:**
    1.  **Query Sharing:** Generate a unique URL for a visualized query that others can view.
    2.  **User Accounts:** Allow users to save their query history.
    3.  **Error Highlighting:** If the SQL is invalid, use the parser's error message to highlight the exact line/character in the editor.
    4.  **Optimization Insights (Ambitious):** Analyze the JSON to provide simple tips. For example, flag `SELECT *` or joins without an index (this would require more complex analysis).
    5.  **Export:** Allow users to export the mind map as a PNG/SVG image.

This plan provides a robust and feasible path to creating a highly valuable tool for anyone who works with SQL. We can begin with Phase 1 as soon as you give the green light.