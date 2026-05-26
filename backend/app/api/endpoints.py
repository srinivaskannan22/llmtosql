import time
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Set

from backend.app.db.session import get_db
from backend.app.schemas.query import (
    NLPQueryRequest, NLPQueryResponse,
    QueryExplanationRequest, QueryExplanationResponse,
    SchemaRetrievalResponse, SchemaTableInfo,
    UserLogin, Token
)
from backend.app.core.security import verify_token, create_access_token, get_password_hash, verify_password
from backend.app.core.logging import logger
from backend.app.services.schema_retriever import schema_retriever
from backend.app.services.llm_service import llm_service
from backend.app.services.sql_validator import sql_validator
from backend.app.services.executor import sql_executor
from backend.app.services.cache_service import semantic_cache

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

MOCK_USER = {
    "username": "admin",
    "password_hash": get_password_hash("admin123")
}

def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    username = verify_token(token)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username

@router.post("/auth/login", response_model=Token)
def login(user_data: UserLogin):
    if user_data.username != MOCK_USER["username"] or not verify_password(user_data.password, MOCK_USER["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(subject=user_data.username)
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/query", response_model=NLPQueryResponse)
def execute_nlp_query(request: NLPQueryRequest, db: Session = Depends(get_db), current_user: str = Depends(get_current_user)):
    start_time = time.time()
    
    if not request.bypass_cache:
        cached_response = semantic_cache.get(request.question)
        if cached_response:
            cached_response["execution_time_ms"] = float((time.time() - start_time) * 1000)
            return cached_response

    retrieved_tables, schema_context = schema_retriever.retrieve_schema(request.question)
    allowed_tables = {table["table_name"] for table in retrieved_tables}
    
    max_retries = 2
    retry_count = 0
    sql = ""
    explanation = ""
    confidence = 0.0
    validation_error = None
    
    current_prompt_context = schema_context
    
    while retry_count <= max_retries:
        if retry_count > 0:
            correction_instruction = (
                f"\n\n[ATTENTION: Previous SQL attempt failed validation check with error: {validation_error}. "
                "Please regenerate the SQL correcting this issue. Ensure it is a valid SELECT statement "
                "conforming to the table and column names in the schema context.]"
            )
            current_prompt_context += correction_instruction

        sql, explanation, confidence = llm_service.generate_sql(
            request.question, 
            current_prompt_context, 
            temperature=0.1 * retry_count
        )
        
        is_valid, validation_error = sql_validator.validate_sql(sql, allowed_tables)
        if is_valid:
            break
            
        retry_count += 1
        
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Generated query safety validation failure: {validation_error}. SQL tried: {sql}"
        )

    columns, rows, row_count, exec_error = sql_executor.execute_query(db, sql)
    if exec_error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Database execution error: {exec_error}. SQL executed: {sql}"
        )

    total_time_ms = float((time.time() - start_time) * 1000)
    
    response_data = {
        "question": request.question,
        "sql": sql,
        "columns": columns,
        "data": rows,
        "row_count": row_count,
        "explanation": explanation,
        "confidence_score": confidence,
        "execution_time_ms": total_time_ms,
        "cached": False,
        "tables_used": list(allowed_tables)
    }

    semantic_cache.set(request.question, response_data)
    return response_data

@router.post("/explain", response_model=QueryExplanationResponse)
def explain_sql_query(request: QueryExplanationRequest, current_user: str = Depends(get_current_user)):
    sql_lower = request.sql.lower()
    joins = sql_lower.count("join")
    subqueries = sql_lower.count("select") - 1
    
    if joins >= 3 or subqueries >= 2:
        complexity = "HIGH"
        opts = [
            "Ensure index coverage on join keys.",
            "Consider replacing subqueries with Common Table Expressions (CTEs) for readability."
        ]
    elif joins > 0 or subqueries > 0:
        complexity = "MEDIUM"
        opts = ["Verify join conditions use primary/foreign indexes."]
    else:
        complexity = "LOW"
        opts = ["Query is optimal. Ensure single table columns are index-covered in WHERE bounds."]
        
    explanation = (
        f"This SQL query accesses fields to return specific datasets. "
        f"It references {joins} joins and {subqueries} sub-queries."
    )
    
    if request.schema_context:
        _, llm_exp, _ = llm_service.generate_sql(f"Explain query: {request.sql}", request.schema_context)
        if llm_exp:
            explanation = llm_exp
            
    return {
        "sql": request.sql,
        "explanation": explanation,
        "complexity": complexity,
        "potential_optimizations": opts
    }

@router.get("/schema", response_model=SchemaRetrievalResponse)
def get_retrieved_schema(query: str, current_user: str = Depends(get_current_user)):
    retrieved_tables, _ = schema_retriever.retrieve_schema(query)
    score_map = {}
    table_infos = []
    for table in retrieved_tables:
        table_infos.append(SchemaTableInfo(
            table_name=table["table_name"],
            description=table["description"],
            columns=table["columns"],
            primary_keys=table["primary_keys"],
            foreign_keys=table["foreign_keys"]
        ))
        score_map[table["table_name"]] = 1.0
        
    return {
        "query": query,
        "retrieved_tables": table_infos,
        "score_map": score_map
    }

@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "services": {
            "vector_store": "online",
            "llm_provider": llm_service.provider,
            "semantic_cache": "online"
        }
    }
