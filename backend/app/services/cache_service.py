import time
import numpy as np
from typing import Dict, Any, Optional
from backend.app.services.vector_service import vector_service
from backend.app.core.logging import logger

class SemanticCache:
    def __init__(self, similarity_threshold: float = 0.95):
        self.cache_store = []
        self.similarity_threshold = similarity_threshold

    def get(self, question: str) -> Optional[Dict[str, Any]]:
        if not self.cache_store:
            return None
            
        query_emb = vector_service.get_embedding(question)
        best_similarity = -1.0
        best_match = None
        
        for entry in self.cache_store:
            entry_emb = entry["embedding"]
            norm_a = np.linalg.norm(query_emb)
            norm_b = np.linalg.norm(entry_emb)
            
            if norm_a == 0 or norm_b == 0:
                similarity = 0.0
            else:
                similarity = np.dot(query_emb, entry_emb) / (norm_a * norm_b)
                
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = entry
                
        if best_match and best_similarity >= self.similarity_threshold:
            if time.time() - best_match["timestamp"] < 3600:
                cached_res = dict(best_match["response"])
                cached_res["cached"] = True
                return cached_res
            else:
                self.cache_store.remove(best_match)
                
        return None

    def set(self, question: str, response: Dict[str, Any]):
        query_emb = vector_service.get_embedding(question)
        self.cache_store = [e for e in self.cache_store if e["question"] != question]
        
        if len(self.cache_store) >= 100:
            self.cache_store.pop(0)
            
        self.cache_store.append({
            "question": question,
            "embedding": query_emb,
            "response": response,
            "timestamp": time.time()
        })

semantic_cache = SemanticCache()
