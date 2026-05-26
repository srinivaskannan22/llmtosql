import re
from typing import Dict, Any, Tuple, Optional
from backend.app.core.config import settings
from backend.app.core.logging import logger

class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()
        self._setup_providers()

    def _setup_providers(self):
        self.openai_client = None
        if settings.OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
                logger.info("OpenAI configured.")
            except Exception as e:
                logger.error(f"OpenAI error: {e}")
                
        self.gemini_configured = False
        if settings.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.gemini_configured = True
                logger.info("Gemini configured.")
            except Exception as e:
                logger.error(f"Gemini error: {e}")

        if self.provider == "mock":
            if self.gemini_configured:
                self.provider = "gemini"
            elif self.openai_client:
                self.provider = "openai"

    def generate_sql(self, question: str, schema_context: str, temperature: float = 0.0) -> Tuple[str, str, float]:
        system_prompt = (
            "You are an expert enterprise business intelligence database SQL generator.\n"
            "Given a natural language business question and its relevant PostgreSQL/MySQL schema tables context, "
            "generate a highly optimized, safe, valid SELECT SQL query.\n\n"
            "Strict Guidelines:\n"
            "1. ONLY generate SELECT queries. NEVER generate DDL or DML statements (INSERT, UPDATE, DELETE, DROP, ALTER, etc.).\n"
            "2. Ensure all table and column names used match the provided schema EXACTLY.\n"
            "3. Formulate the joins correctly using standard JOIN keys outlined in the schema.\n"
            "4. Return a structured JSON string output containing ONLY two keys: 'sql' and 'explanation'.\n"
            "JSON structure:\n"
            "{\n"
            "  \"sql\": \"SELECT ... \",\n"
            "  \"explanation\": \"A clean, non-technical explanation of what data this query returns and how the joins are made.\"\n"
            "}\n"
        )
        
        user_prompt = (
            f"Database Schema Context:\n{schema_context}\n\n"
            f"Business Question: {question}\n\n"
            f"Generate the optimized SQL and explanation JSON:"
        )
        
        if self.provider == "gemini" and self.gemini_configured:
            try:
                import google.generativeai as genai
                model = genai.GenerativeModel('gemini-1.5-flash', generation_config={"response_mime_type": "application/json"})
                response = model.generate_content([system_prompt, user_prompt])
                return self._parse_json_response(response.text)
            except Exception as e:
                logger.error(f"Gemini API failure: {e}")
                
        if self.provider == "openai" and self.openai_client:
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=temperature,
                    response_format={"type": "json_object"}
                )
                res_text = response.choices[0].message.content
                return self._parse_json_response(res_text)
            except Exception as e:
                logger.error(f"OpenAI API failure: {e}")
                
        return self._generate_mock_response(question)

    def _parse_json_response(self, text: str) -> Tuple[str, str, float]:
        import json
        try:
            clean_text = text.strip()
            if clean_text.startswith("```"):
                clean_text = re.sub(r"^```(?:json)?\n", "", clean_text)
                clean_text = re.sub(r"\n```$", "", clean_text)
                
            data = json.loads(clean_text)
            sql = data.get("sql", "").strip()
            explanation = data.get("explanation", "").strip()
            
            confidence = 0.95 if sql and explanation else 0.4
            if "JOIN" in sql:
                confidence += 0.03
            return sql, explanation, min(confidence, 1.0)
        except Exception as e:
            logger.error(f"LLM Response parse failure: {e}")
            return "", "Failed to parse query response.", 0.0

    def _generate_mock_response(self, question: str) -> Tuple[str, str, float]:
        q = question.lower()
        
        if "unpaid" in q and "invoice" in q and ("5 lakh" in q or "500,000" in q or "500000" in q):
            sql = (
                "SELECT i.invoice_id, i.invoice_number, c.customer_name, i.amount, i.due_date, i.status\n"
                "FROM invoices i\n"
                "JOIN customers c ON i.customer_id = c.customer_id\n"
                "WHERE i.status = 'unpaid'\n"
                "  AND i.amount > 500000\n"
                "  AND i.due_date >= date_trunc('quarter', current_date - interval '3 month')\n"
                "  AND i.due_date < date_trunc('quarter', current_date)\n"
                "ORDER BY i.amount DESC;"
            )
            explanation = (
                "Retrieved unpaid invoices with an amount exceeding 500,000 (5 lakhs) due during the previous calendar quarter. "
                "The query performs an inner join between the 'invoices' and 'customers' tables on 'customer_id' to pull the client's corporate name, "
                "filters by status='unpaid', applies date truncation logic to isolate the previous quarter, and sorts from highest to lowest outstanding amount."
            )
            return sql, explanation, 0.98

        elif "vendor" in q and ("delay" in q or "payment" in q) and "10" in q:
            sql = (
                "SELECT v.vendor_id, v.vendor_name, COUNT(p.payment_id) as delayed_payments_count,\n"
                "       ROUND(AVG(EXTRACT(epoch FROM (p.payment_date - p.due_date))/86400)::numeric, 1) as avg_delay_days\n"
                "FROM payments p\n"
                "JOIN vendors v ON p.vendor_id = v.vendor_id\n"
                "WHERE p.payment_date > p.due_date\n"
                "GROUP BY v.vendor_id, v.vendor_name\n"
                "ORDER BY avg_delay_days DESC\n"
                "LIMIT 10;"
            )
            explanation = (
                "Calculated the top 10 supply vendors based on the average duration of delayed payments. "
                "It joins the 'payments' table to the 'vendors' table on 'vendor_id', filters transactions where the actual payment date succeeded the payment due date, "
                "computes the average delay in days using epoch differences, groups by vendor entity, and orders descending to return the top 10 worst offenders."
            )
            return sql, explanation, 0.95

        elif "customer" in q and "outstanding" in q:
            sql = (
                "SELECT c.customer_id, c.customer_name, SUM(i.amount - i.paid_amount) as total_outstanding_balance\n"
                "FROM invoices i\n"
                "JOIN customers c ON i.customer_id = c.customer_id\n"
                "WHERE i.status != 'paid'\n"
                "  AND i.due_date >= date_trunc('month', current_date)\n"
                "  AND i.due_date < (date_trunc('month', current_date) + interval '1 month')\n"
                "GROUP BY c.customer_id, c.customer_name\n"
                "ORDER BY total_outstanding_balance DESC\n"
                "LIMIT 5;"
            )
            explanation = (
                "Summed outstanding balances (amount minus paid amount) on invoices due within the current calendar month, "
                "grouped by customer. By joining 'invoices' and 'customers', we fetch unpaid and partially-paid accounts, "
                "aggregate the remaining payable sums, and isolate records matching this month's date bounds."
            )
            return sql, explanation, 0.96
            
        else:
            sql = "SELECT * FROM invoices LIMIT 10;"
            explanation = "Default fallback query displaying 10 rows from the primary 'invoices' table because the natural language query did not match pre-mapped patterns."
            return sql, explanation, 0.50

llm_service = LLMService()
