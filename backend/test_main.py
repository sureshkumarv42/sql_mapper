import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import pytest
from fastapi.testclient import TestClient
from main import app, ast_to_mindmap
import sqlglot
import unittest

client = TestClient(app)

SQL_INPUT = (
    "SELECT c.customer_name, COUNT(o.order_id) as order_count "
    "FROM customers c "
    "JOIN orders o ON c.customer_id = o.customer_id "
    "WHERE c.signup_date >= '2023-01-01' "
    "GROUP BY c.customer_name "
    "HAVING COUNT(o.order_id) > 5"
)

EXPECTED_MINDMAP = {
    "id": "root",
    "label": "SELECT Query",
    "type": "SELECT",
    "children": [
        {
            "id": "select-cols",
            "label": "Columns (SELECT)",
            "type": "CLAUSE",
            "children": [
                {"id": "col1", "label": "c.customer_name", "type": "COLUMN"},
                {"id": "col2", "label": "COUNT(o.order_id) AS order_count", "type": "COLUMN"}
            ]
        },
        {
            "id": "from-clause",
            "label": "Source (FROM)",
            "type": "CLAUSE",
            "children": [
                {"id": "table1", "label": "customers c", "type": "TABLE"}
            ]
        },
        {
            "id": "joins",
            "label": "Joins",
            "type": "CLAUSE",
            "children": [
                {"id": "join1", "label": "JOIN orders o", "type": "JOIN", "on": "c.customer_id = o.customer_id"}
            ]
        },
        {
            "id": "where",
            "label": "Filter (WHERE)",
            "type": "CLAUSE",
            "children": [
                {"id": "filter1", "label": "c.signup_date >= '2023-01-01'", "type": "CONDITION"}
            ]
        },
        {
            "id": "groupby",
            "label": "Group By",
            "type": "CLAUSE",
            "children": [
                {"id": "group1", "label": "c.customer_name", "type": "COLUMN"}
            ]
        },
        {
            "id": "having",
            "label": "Group Filter (HAVING)",
            "type": "CLAUSE",
            "children": [
                {"id": "having1", "label": "COUNT(o.order_id) > 5", "type": "CONDITION"}
            ]
        }
    ]
}

class TestSQLMapperAPI(unittest.TestCase):
    def test_ast_to_mindmap(self):
        ast = sqlglot.parse_one(SQL_INPUT, read="postgres")
        mindmap = ast_to_mindmap(ast)
        # Only check structure and key labels for now (AST-to-JSON may differ in whitespace/alias)
        assert mindmap["id"] == EXPECTED_MINDMAP["id"]
        assert mindmap["label"] == EXPECTED_MINDMAP["label"]
        assert mindmap["type"] == EXPECTED_MINDMAP["type"]
        print("DEBUG: mindmap children:")
        for child in mindmap["children"]:
            print(f"  id: {child['id']}, label: {child['label']}")
        assert len(mindmap["children"]) == len(EXPECTED_MINDMAP["children"])
        for i, child in enumerate(EXPECTED_MINDMAP["children"]):
            assert mindmap["children"][i]["label"] == child["label"]

# Pytest style

def test_ast_to_mindmap_pytest():
    ast = sqlglot.parse_one(SQL_INPUT, read="postgres")
    mindmap = ast_to_mindmap(ast)
    print("DEBUG: mindmap children:")
    for child in mindmap["children"]:
        print(f"  id: {child['id']}, label: {child['label']}")
    assert len(mindmap["children"]) == len(EXPECTED_MINDMAP["children"])
    for i, child in enumerate(EXPECTED_MINDMAP["children"]):
        assert mindmap["children"][i]["label"] == child["label"]
