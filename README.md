# Enterprise AI Data Assistant (NLP-to-SQL Platform)

A highly scalable, secure, and performant AI-powered NLP-to-SQL platform built to translate natural language business questions into optimized, verified, and executable SQL queries over complex enterprise databases.

---

## 🏗️ Architecture & Pipeline Flow

The platform utilizes a multi-tiered pipeline designed to isolate AI reasoning, guarantee SQL execution safety, optimize database performance, and maximize response caching efficiency.

```
                    ┌─────────────────────────────────┐
                    │     Natural Language Query      │
                    └────────────────┬────────────────┘
                                     │
                        [1] Semantic Cache Lookup
                                     │
                          ┌──────────┴──────────┐
                          │  Semantic Cache Hit?├───────Yes──────┐
                          └──────────┬──────────┘                │
                                     │ No                        │
                      [2] Embeddings Vector Search               │
                                     │                           │
                   [3] Graph Autonomous Join Discovery           │
                                     │                           │
                      [4] LLM SQL Generator (Gemini/OpenAI)      │
                                     │                           │
                     [5] SQLGlot Security & AST Check            │
                                     │                           │
                               ┌─────┴──────┐                    │
                               │ SQL Safe?  ├───────No──────┐    │
                               └─────┬──────┘               │    │
                                     │ Yes            Self-Correction
                                     │                    Loop   │
                       [6] DB Transaction Executor          │    │
                                     │                      │    │
                          ┌──────────┴──────────┐           │    │
                          │   Execution OK?     ├───────────┘    │
                          └──────────┬──────────┘                │
                                     │ Yes                       │
                       [7] Structured Business Response <────────┴────┘
```

---

## 🌟 Advanced & Core Features

### 1. Graph-Based Autonomous Join Discovery
- Extends traditional vector search. When initial tables are matched via embeddings, the retriever traverses foreign-key relationships as a graph database (BFS search).
- If table $A$ is retrieved and holds a key reference to $B$ (e.g. `invoices` $\rightarrow$ `customers`), table $B$ is automatically injected into the LLM context prompt to ensure perfect joins.

### 2. Semantic Caching Engine (NumPy-based)
- Caches results by encoding questions and computing cosine similarity.
- Queries like *"Show unpaid invoices over 5 lakhs"* and *"Fetch pending invoices above 500000"* yield matching vector weights and trigger **Cache Hits**, reducing LLM cost/latency to under $10\text{ms}$.

### 3. AST-Based SQL Security & Validation Layer
- Utilizes `SQLGlot` AST parser to guarantee all generated queries are strictly `SELECT` (read-only) statements.
- Rejects any nested writes (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`) or dangerous administrative execution functions (e.g. `pg_sleep`, execution cells).

### 4. Automatic Retry & Self-Correction Loop
- If SQLGlot or the DB engine flags syntax/column mismatch, the backend sends the parser error back to the LLM.
- The LLM automatically rewrites and optimizes the SQL based on the error context (up to 2 retries).

---

## 📂 Project Directory Structure

```
llmtosql/
├─ backend/
│   ├─ app/
│   │   ├─ api/             # REST Routers (auth, query, explain, schema)
│   │   │   └─ endpoints.py
│   │   ├─ core/            # Configs, logging, metadata
│   │   │   ├─ config.py
│   │   │   ├─ logging.py
│   │   │   ├─ metadata.py
│   │   │   └─ security.py
│   │   ├─ db/              # SQLAlchemy session setup
│   │   │   └─ session.py
│   │   ├─ schemas/         # Pydantic validation structures
│   │   │   └─ query.py
│   │   ├─ services/        # Core pipeline components
│   │   │   ├─ cache_service.py      # Semantic cache
│   │   │   ├─ executor.py           # DB Executor & Mock Data
│   │   │   ├─ llm_service.py        # OpenAI/Gemini/Mock generator
│   │   │   ├─ schema_retriever.py   # Vector search & graph joins
│   │   │   ├─ sql_validator.py      # AST security
│   │   │   └─ vector_service.py     # NumPy embeddings indexer
│   │   └─ main.py          # FastAPI application boot
│   ├─ tests/               # Pytest suite
│   │   └─ test_nlp2sql.py
│   └─ Dockerfile
├─ scripts/
│   └─ seed_database.py     # Database schema creator & mock seeder
├─ docker-compose.yml
├─ requirements.txt
├─ .env
└─ README.md
```

---

## 🚀 Setup & Execution Instructions

The platform supports **both** self-contained mock mode (for offline testing/demo) and connected modes (PostgreSQL + actual Gemini/OpenAI endpoints).

### Prerequisites
- Python 3.10+
- (Optional) Docker & Docker Compose
- (Optional) PostgreSQL

### Local Deployment

1. **Clone & Setup Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/Scripts/activate  # On Windows
   # source venv/bin/activate    # On Linux/macOS
   pip install -r requirements.txt
   ```

2. **Initialize Local Fallback SQLite Database & Seed Data**:
   The script builds the relational schema (`customers`, `invoices`, `payments`, `vendors`, etc.) and seeds rich mock rows.
   ```bash
   python backend/scripts/seed_database.py
   ```

3. **Configure Environment variables (`.env`)**:
   By default, `LLM_PROVIDER=mock` executes local translation heuristics. Change to use API models:
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_key_here
   ```

4. **Boot FastAPI Server**:
   ```bash
   uvicorn backend.app.main:app --reload
   ```
   API docs will be available at: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)

### Docker Compose Deployment
```bash
docker compose up --build -d
```
Ties the FastAPI server with a dedicated PostgreSQL database container.

---

## 🧪 Running Unit & Integration Tests

Run the test suite to verify embedding lookups, security rules, and join reasoning:
```bash
pytest backend/tests/
```

---

## 📡 REST API Specifications

The default security requires JWT authentication. Login to retrieve the bearer token:

### 1. Obtain Access Token
* **URL**: `/api/v1/auth/login`
* **Method**: `POST`
* **Request Body**:
  ```json
  {
    "username": "admin",
    "password": "admin123"
  }
  ```
* **Response**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
    "token_type": "bearer"
  }
  ```

### 2. Execute NLP to SQL Query
* **URL**: `/api/v1/query`
* **Method**: `POST`
* **Headers**: `Authorization: Bearer <access_token>`
* **Request Body**:
  ```json
  {
    "question": "Show unpaid invoices above 5 lakhs from last quarter",
    "bypass_cache": false
  }
  ```
* **Sample Response**:
  ```json
  {
    "question": "Show unpaid invoices above 5 lakhs from last quarter",
    "sql": "SELECT i.invoice_id, i.invoice_number, c.customer_name, i.amount, i.due_date, i.status FROM invoices i JOIN customers c ON i.customer_id = c.customer_id WHERE i.status = 'unpaid' AND i.amount > 500000 AND i.due_date >= date_trunc('quarter', current_date - interval '3 month') AND i.due_date < date_trunc('quarter', current_date) ORDER BY i.amount DESC;",
    "columns": ["invoice_id", "invoice_number", "customer_name", "amount", "due_date", "status"],
    "data": [
      {
        "invoice_id": 102,
        "invoice_number": "INV-2026-042",
        "customer_name": "Apex Global Industries",
        "amount": 750000.00,
        "due_date": "2026-04-15",
        "status": "unpaid"
      }
    ],
    "row_count": 1,
    "explanation": "Retrieved unpaid invoices with an amount exceeding 500,000 (5 lakhs)...",
    "confidence_score": 0.98,
    "execution_time_ms": 1.25,
    "cached": false,
    "tables_used": ["invoices", "customers"]
  }
  ```

### 3. Retrieve Schema Map
* **URL**: `/api/v1/schema`
* **Method**: `GET`
* **Headers**: `Authorization: Bearer <access_token>`
* **Parameters**: `query=unpaid invoices`
* **Response**: Describes the related schema tables matched for prompt construction.
