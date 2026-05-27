import numpy as np
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import os
from config import settings

class TextVectorizer:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.embedding_model
        self.model = None
        self._load_model()

    def _load_model(self):
        try:
            self.model = SentenceTransformer(self.model_name)
        except Exception as e:
            print(f"Warning: Failed to load model {self.model_name}: {e}")
            print("Falling back to basic model...")
            self.model = SentenceTransformer('all-MiniLM-L6-v2')

    def vectorize(self, text: str) -> np.ndarray:
        if not text or not text.strip():
            return np.zeros(self.get_embedding_dimension())

        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding
        except Exception as e:
            print(f"Error vectorizing text: {e}")
            return np.zeros(self.get_embedding_dimension())

    def vectorize_batch(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.array([])

        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return embeddings
        except Exception as e:
            print(f"Error vectorizing batch: {e}")
            return np.array([self.vectorize(t) for t in texts])

    def vectorize_patent_claims(self, claims_data: Dict[str, Any]) -> Dict[str, Any]:
        all_claims = claims_data.get("all_claims", [])
        vectors = {}

        for claim in all_claims:
            claim_num = claim.get("claim_number")
            claim_text = claim.get("text", "")
            vector = self.vectorize(claim_text)
            vectors[f"claim_{claim_num}"] = {
                "vector": vector.tolist(),
                "claim_number": claim_num,
                "text": claim_text
            }

        core_claims = claims_data.get("core_claims", [])
        if core_claims:
            core_texts = " ".join([c.get("text", "") for c in core_claims])
            core_vector = self.vectorize(core_texts)
            vectors["core_claims"] = {
                "vector": core_vector.tolist(),
                "text": core_texts
            }

        return {
            "patent_number": claims_data.get("patent_number", ""),
            "claim_vectors": vectors,
            "dimension": self.get_embedding_dimension()
        }

    def vectorize_patent_full(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        sections = parsed_data.get("sections", {})
        vectors = {}

        for section_name, section_text in sections.items():
            if section_text and section_text.strip():
                vectors[f"section_{section_name}"] = {
                    "vector": self.vectorize(section_text).tolist(),
                    "text": section_text[:500]
                }

        full_text = parsed_data.get("full_text", "")
        if full_text:
            vectors["full_document"] = {
                "vector": self.vectorize(full_text[:5000]).tolist(),
                "text": full_text[:500]
            }

        return {
            "patent_number": parsed_data.get("patent_number", ""),
            "filename": parsed_data.get("filename", ""),
            "section_vectors": vectors
        }

    def get_embedding_dimension(self) -> int:
        if self.model:
            return self.model.get_sentence_embedding_dimension()
        return 384

    def compute_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        if vec1.ndim == 1:
            vec1 = vec1.reshape(1, -1)
        if vec2.ndim == 1:
            vec2 = vec2.reshape(1, -1)

        norm1 = np.linalg.norm(vec1, axis=1)
        norm2 = np.linalg.norm(vec2, axis=1)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = np.dot(vec1, vec2.T) / (norm1 * norm2)
        return float(similarity[0][0])

    def compute_batch_similarity(self, query_vec: np.ndarray, vectors: List[np.ndarray]) -> List[float]:
        if not vectors:
            return []

        vectors_np = np.array(vectors)
        query_np = query_vec.reshape(1, -1)

        norm_query = np.linalg.norm(query_np)
        norms = np.linalg.norm(vectors_np, axis=1)

        if norm_query == 0:
            return [0.0] * len(vectors)

        valid_mask = norms > 0
        similarities = np.zeros(len(vectors))

        if np.any(valid_mask):
            valid_vectors = vectors_np[valid_mask]
            valid_norms = norms[valid_mask]
            dot_products = np.dot(valid_vectors, query_np.T).flatten()
            similarities[valid_mask] = dot_products / (valid_norms * norm_query)

        return similarities.tolist()
