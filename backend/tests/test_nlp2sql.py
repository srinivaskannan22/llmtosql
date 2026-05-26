import pytest
import numpy as np
from backend.app.services.vector_service import VectorService
from backend.app.services.schema_retriever import SchemaRetriever
from backend.app.services.sql_validator import SQLValidator
from backend.app.services.cache_service import SemanticCache

def test_vector_service_similarity():
    service = VectorService()
    service.model = None
    
    docs = [
        {"id": "table_invoices", "text": "invoice_id amount status customer_id"},
        {"id": "table_vendors", "text": "vendor_id vendor_name payment_terms rating"}
    ]
    service.add_documents(docs)
    
    results = service.search("invoice amount", top_k=1)
    assert len(results) == 1
    assert results[0][0]["id"] == "table_invoices"

def test_autonomous_join_discovery():
    retriever = SchemaRetriever()
    mock_metadata = {
        "customers": {
            "description": "Stores client billing information",
            "primary_keys": ["customer_id"],
            "foreign_keys": [],
            "columns": [{"name": "customer_id", "type": "INT"}, {"name": "customer_name", "type": "VARCHAR"}]
        },
        "invoices": {
            "description": "Customer bills",
            "primary_keys": ["invoice_id"],
            "foreign_keys": [
                {"column": "customer_id", "ref_table": "customers", "ref_column": "customer_id"}
            ],
            "columns": [{"name": "invoice_id", "type": "INT"}, {"name": "customer_id", "type": "INT"}]
        }
    }
    retriever.register_schema_metadata(mock_metadata)
    
    expanded = retriever._discover_joins_graph({"invoices"})
    assert "customers" in expanded
    assert "invoices" in expanded

def test_sql_safety_validator():
    validator = SQLValidator()
    allowed_tables = {"invoices", "customers", "vendors"}
    
    ok, err = validator.validate_sql("SELECT amount FROM invoices WHERE status = 'unpaid';", allowed_tables)
    assert ok is True
    
    ok, err = validator.validate_sql("DROP TABLE invoices;", allowed_tables)
    assert ok is False
    assert "SELECT" in err
    
    ok, err = validator.validate_sql("SELECT amount FROM invoices; INSERT INTO customers VALUES (1, 'Hacker');", allowed_tables)
    assert ok is False
    
    ok, err = validator.validate_sql("SELECT pg_sleep(10) FROM invoices;", allowed_tables)
    assert ok is False
    assert "Forbidden" in err or "Security violation" in err

def test_semantic_cache():
    cache = SemanticCache(similarity_threshold=0.9)
    test_res = {"sql": "SELECT * FROM invoices;", "explanation": "Retrieve all invoices."}
    cache.set("Show me invoices", test_res)
    
    res = cache.get("Retrieve invoices")
    assert res is not None
    assert res["sql"] == "SELECT * FROM invoices;"
    
    res = cache.get("Top 10 departments")
    assert res is None
