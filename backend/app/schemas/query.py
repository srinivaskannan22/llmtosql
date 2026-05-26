from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class NLPQueryRequest(BaseModel):
    question: str = Field(...)
    user_id: Optional[str] = Field("anonymous")
    temperature: Optional[float] = Field(0.0)
    bypass_cache: Optional[bool] = Field(False)

class NLPQueryResponse(BaseModel):
    question: str
    sql: str
    columns: List[str] = Field(default=[])
    data: List[Dict[str, Any]] = Field(default=[])
    row_count: int = 0
    explanation: str
    confidence_score: float = 0.0
    execution_time_ms: float = 0.0
    cached: bool = False
    tables_used: List[str] = Field(default=[])

class QueryExplanationRequest(BaseModel):
    sql: str
    schema_context: Optional[str] = None

class QueryExplanationResponse(BaseModel):
    sql: str
    explanation: str
    complexity: str
    potential_optimizations: List[str]

class SchemaTableInfo(BaseModel):
    table_name: str
    description: str
    columns: List[Dict[str, str]]
    primary_keys: List[str]
    foreign_keys: List[Dict[str, str]]

class SchemaRetrievalResponse(BaseModel):
    query: str
    retrieved_tables: List[SchemaTableInfo]
    score_map: Dict[str, float]
