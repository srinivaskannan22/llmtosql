from typing import List, Dict, Any, Set, Tuple
from backend.app.services.vector_service import vector_service
from backend.app.core.logging import logger

class SchemaRetriever:
    def __init__(self):
        self.metadata_cache: Dict[str, Dict[str, Any]] = {}
        self.glossary: Dict[str, List[str]] = {
            "unpaid": ["status = 'unpaid'", "status = 'pending'", "outstanding_balance > 0"],
            "lakhs": ["1 lakh = 100,000", "5 lakhs = 500,000"],
            "delays": ["payment_delay", "due_date", "payment_date"],
            "top": ["order by", "limit"],
            "outstanding": ["balance", "due_amount", "unpaid_invoices"],
            "quarter": ["date_trunc", "extract(quarter from ...)", "3 months"],
            "vendors": ["suppliers", "vendor_id", "vendors_table"],
            "customers": ["clients", "customer_id", "customers_table"]
        }

    def register_schema_metadata(self, metadata: Dict[str, Dict[str, Any]]):
        self.metadata_cache = metadata
        docs = []
        for table_name, details in metadata.items():
            col_desc = ", ".join([f"{col['name']} ({col['type']}): {col.get('description', '')}" for col in details.get("columns", [])])
            fks = ", ".join([f"{fk['column']} references {fk['ref_table']}.{fk['ref_column']}" for fk in details.get("foreign_keys", [])])
            
            doc_text = (
                f"Table: {table_name}. "
                f"Description: {details.get('description', '')}. "
                f"Columns: {col_desc}. "
                f"Foreign Keys: {fks}."
            )
            
            docs.append({
                "id": table_name,
                "text": doc_text,
                "metadata": {
                    "table_name": table_name,
                    "description": details.get("description", ""),
                    "primary_keys": details.get("primary_keys", []),
                    "foreign_keys": details.get("foreign_keys", [])
                }
            })
            
        vector_service.add_documents(docs)
        logger.info(f"Registered {len(metadata)} tables into schema retriever.")

    def _discover_joins_graph(self, initial_tables: Set[str]) -> Set[str]:
        expanded_tables = set(initial_tables)
        added_new = True
        while added_new:
            added_new = False
            current_tables = list(expanded_tables)
            for table in current_tables:
                if table not in self.metadata_cache:
                    continue
                
                for fk in self.metadata_cache[table].get("foreign_keys", []):
                    ref_table = fk["ref_table"]
                    if ref_table not in expanded_tables and ref_table in self.metadata_cache:
                        expanded_tables.add(ref_table)
                        added_new = True
                
                for other_table, details in self.metadata_cache.items():
                    if other_table in expanded_tables:
                        continue
                    for fk in details.get("foreign_keys", []):
                        if fk["ref_table"] == table:
                            if other_table in ["customers", "vendors", "invoices", "payments"]:
                                expanded_tables.add(other_table)
                                added_new = True
                                
        return expanded_tables

    def retrieve_schema(self, query: str, top_k_tables: int = 4) -> Tuple[List[Dict[str, Any]], str]:
        search_results = vector_service.search(query, top_k=top_k_tables)
        
        initial_tables = set()
        score_map = {}
        for doc, score in search_results:
            if score > 0.1:
                table_name = doc["metadata"]["table_name"]
                initial_tables.add(table_name)
                score_map[table_name] = score
                
        final_tables = self._discover_joins_graph(initial_tables)
        
        schema_prompt_parts = []
        retrieved_table_info = []
        
        for table in final_tables:
            if table not in self.metadata_cache:
                continue
            
            details = self.metadata_cache[table]
            retrieved_table_info.append({
                "table_name": table,
                "description": details.get("description", ""),
                "columns": details.get("columns", []),
                "primary_keys": details.get("primary_keys", []),
                "foreign_keys": details.get("foreign_keys", [])
            })
            
            columns_str = "\n  ".join([f"- {col['name']} ({col['type']}): {col.get('description', '')}" for col in details.get("columns", [])])
            pks_str = ", ".join(details.get("primary_keys", []))
            fks_str = "\n  ".join([f"- {fk['column']} references {fk['ref_table']}.{fk['ref_column']}" for fk in details.get("foreign_keys", [])])
            
            table_prompt = (
                f"Table: {table}\n"
                f"Description: {details.get('description', '')}\n"
                f"Columns:\n  {columns_str}\n"
                f"Primary Keys: {pks_str}\n"
            )
            if fks_str:
                table_prompt += f"Foreign Keys:\n  {fks_str}\n"
                
            schema_prompt_parts.append(table_prompt)
            
        schema_context = "\n".join(schema_prompt_parts)
        
        hints = []
        for term, mappings in self.glossary.items():
            if term in query.lower():
                hints.append(f"- Business term '{term}' maps to: {', '.join(mappings)}")
                
        if hints:
            schema_context += "\nBusiness Glossary / Hints:\n" + "\n".join(hints) + "\n"
            
        return retrieved_table_info, schema_context

schema_retriever = SchemaRetriever()
