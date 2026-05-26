import os
import pickle
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from backend.app.core.config import settings
from backend.app.core.logging import logger

class VectorService:
    def __init__(self):
        self.model = None
        self.index_path = os.path.join(settings.VECTOR_DB_PATH, "schema_index.pkl")
        os.makedirs(settings.VECTOR_DB_PATH, exist_ok=True)
        self._init_embedding_model()
        self.documents: List[Dict[str, Any]] = []
        self.embeddings: Optional[np.ndarray] = None
        self.load_index()

    def _init_embedding_model(self):
        try:
            logger.info("Loading embedding model...")
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
            logger.info("Embedding model loaded.")
        except Exception as e:
            logger.warning(f"Embedding load error: {e}. Fallback to basic vectors.")
            self.model = None

    def get_embedding(self, text: str) -> np.ndarray:
        if self.model:
            return self.model.encode(text, convert_to_numpy=True)
        else:
            char_vec = np.zeros(384)
            for i, char in enumerate(text.lower()[:384]):
                char_vec[i] = ord(char) / 255.0
            norm = np.linalg.norm(char_vec)
            if norm > 0:
                char_vec = char_vec / norm
            return char_vec

    def add_documents(self, docs: List[Dict[str, Any]]):
        for doc in docs:
            self.documents = [d for d in self.documents if d["id"] != doc["id"]]
            self.documents.append(doc)
            
        texts = [doc["text"] for doc in self.documents]
        if texts:
            emb_list = []
            for text in texts:
                emb_list.append(self.get_embedding(text))
            self.embeddings = np.stack(emb_list)
            self.save_index()

    def search(self, query: str, top_k: int = 5) -> List[Tuple[Dict[str, Any], float]]:
        if not self.documents or self.embeddings is None:
            return []
            
        query_emb = self.get_embedding(query)
        norms = np.linalg.norm(self.embeddings, axis=1)
        query_norm = np.linalg.norm(query_emb)
        
        if query_norm == 0 or np.any(norms == 0):
            similarities = np.zeros(len(self.documents))
        else:
            similarities = np.dot(self.embeddings, query_emb) / (norms * query_norm)
            
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            results.append((self.documents[idx], float(similarities[idx])))
            
        return results

    def save_index(self):
        try:
            with open(self.index_path, 'wb') as f:
                pickle.dump({
                    "documents": self.documents,
                    "embeddings": self.embeddings
                }, f)
        except Exception as e:
            logger.error(f"Save index error: {e}")

    def load_index(self):
        if os.path.exists(self.index_path):
            try:
                with open(self.index_path, 'rb') as f:
                    data = pickle.load(f)
                    self.documents = data.get("documents", [])
                    self.embeddings = data.get("embeddings")
            except Exception as e:
                logger.error(f"Load index error: {e}")
                self.documents = []
                self.embeddings = None

vector_service = VectorService()
