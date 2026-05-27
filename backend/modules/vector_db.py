import chromadb
from chromadb.config import Settings
import numpy as np
from typing import List, Dict, Any, Optional
import uuid
from config import settings

class VectorDatabase:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or settings.chroma_db_path
        self.client = None
        self.collections = {}
        self._init_client()

    def _init_client(self):
        try:
            self.client = chromadb.PersistentClient(
                path=self.db_path,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )

            self.collections["patents"] = self._get_or_create_collection("patents")
            self.collections["claims"] = self._get_or_create_collection("claims")
            self.collections["fulltext"] = self._get_or_create_collection("fulltext")
        except Exception as e:
            print(f"Error initializing vector database: {e}")
            raise

    def _get_or_create_collection(self, name: str):
        try:
            return self.client.get_collection(name)
        except Exception:
            return self.client.create_collection(
                name=name,
                metadata={"description": f"Collection for {name}"}
            )

    def add_patent(self, patent_data: Dict[str, Any], vectors: Dict[str, Any]) -> str:
        patent_id = patent_data.get("patent_number", str(uuid.uuid4()))
        filename = patent_data.get("filename", "")

        metadata = {
            "patent_number": patent_id,
            "filename": filename,
            "type": "patent",
            "title": patent_data.get("metadata", {}).get("title", "")
        }

        section_vectors = vectors.get("section_vectors", {})
        if "full_document" in section_vectors:
            doc_vector = section_vectors["full_document"]["vector"]
            doc_text = section_vectors["full_document"]["text"]

            self.collections["patents"].add(
                ids=[f"patent_{patent_id}"],
                embeddings=[doc_vector],
                metadatas=[metadata],
                documents=[doc_text]
            )

        claim_vectors = vectors.get("claim_vectors", {})
        for claim_key, claim_data in claim_vectors.items():
            if claim_key == "core_claims":
                continue

            claim_metadata = {
                **metadata,
                "claim_number": claim_data.get("claim_number", 0),
                "type": "claim"
            }

            self.collections["claims"].add(
                ids=[f"claim_{patent_id}_{claim_data.get('claim_number', 0)}"],
                embeddings=[claim_data["vector"]],
                metadatas=[claim_metadata],
                documents=[claim_data["text"]]
            )

        if "core_claims" in claim_vectors:
            core_metadata = {
                **metadata,
                "type": "core_claims"
            }
            self.collections["claims"].add(
                ids=[f"core_{patent_id}"],
                embeddings=[claim_vectors["core_claims"]["vector"]],
                metadatas=[core_metadata],
                documents=[claim_vectors["core_claims"]["text"]]
            )

        return patent_id

    def search_similar_patents(self, query_vector: np.ndarray, top_k: int = 10,
                                filter_metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        results = self.collections["patents"].query(
            query_embeddings=[query_vector.tolist()],
            n_results=top_k,
            where=filter_metadata
        )

        return self._format_results(results)

    def search_similar_claims(self, query_vector: np.ndarray, top_k: int = 10,
                               filter_metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        results = self.collections["claims"].query(
            query_embeddings=[query_vector.tolist()],
            n_results=top_k,
            where=filter_metadata
        )

        return self._format_results(results)

    def semantic_search(self, query_text: str, vectorizer, top_k: int = 10,
                        search_type: str = "all") -> Dict[str, Any]:
        query_vector = vectorizer.vectorize(query_text)

        results = {}

        if search_type in ["all", "patents"]:
            results["patents"] = self.search_similar_patents(query_vector, top_k)

        if search_type in ["all", "claims"]:
            results["claims"] = self.search_similar_claims(query_vector, top_k)

        return results

    def get_patent(self, patent_id: str) -> Optional[Dict[str, Any]]:
        try:
            result = self.collections["patents"].get(
                ids=[f"patent_{patent_id}"],
                include=["metadatas", "documents", "embeddings"]
            )

            if result["ids"] and len(result["ids"]) > 0:
                return {
                    "id": result["ids"][0],
                    "metadata": result["metadatas"][0] if result["metadatas"] else {},
                    "document": result["documents"][0] if result["documents"] else "",
                    "embedding": result["embeddings"][0] if result["embeddings"] else None
                }
        except Exception as e:
            print(f"Error getting patent: {e}")

        return None

    def get_patent_claims(self, patent_id: str) -> List[Dict[str, Any]]:
        try:
            result = self.collections["claims"].get(
                where={"patent_number": patent_id},
                include=["metadatas", "documents", "embeddings"]
            )

            claims = []
            for i, claim_id in enumerate(result["ids"]):
                claims.append({
                    "id": claim_id,
                    "metadata": result["metadatas"][i] if result["metadatas"] else {},
                    "text": result["documents"][i] if result["documents"] else "",
                    "embedding": result["embeddings"][i] if result["embeddings"] else None
                })

            return claims
        except Exception as e:
            print(f"Error getting patent claims: {e}")
            return []

    def delete_patent(self, patent_id: str) -> bool:
        try:
            self.collections["patents"].delete(
                ids=[f"patent_{patent_id}"]
            )

            claims = self.get_patent_claims(patent_id)
            claim_ids = [c["id"] for c in claims]
            if claim_ids:
                self.collections["claims"].delete(ids=claim_ids)

            return True
        except Exception as e:
            print(f"Error deleting patent: {e}")
            return False

    def list_all_patents(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        try:
            result = self.collections["patents"].get(
                limit=limit,
                offset=offset,
                include=["metadatas", "documents"]
            )

            patents = []
            for i, patent_id in enumerate(result["ids"]):
                patents.append({
                    "id": patent_id,
                    "metadata": result["metadatas"][i] if result["metadatas"] else {},
                    "snippet": result["documents"][i][:200] if result["documents"] else ""
                })

            return patents
        except Exception as e:
            print(f"Error listing patents: {e}")
            return []

    def get_stats(self) -> Dict[str, Any]:
        try:
            return {
                "patents_count": self.collections["patents"].count(),
                "claims_count": self.collections["claims"].count(),
                "fulltext_count": self.collections["fulltext"].count()
            }
        except Exception as e:
            print(f"Error getting stats: {e}")
            return {}

    def _format_results(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        formatted = []

        ids = results.get("ids", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        documents = results.get("documents", [[]])[0]

        for i in range(len(ids)):
            similarity = 1.0 / (1.0 + distances[i]) if distances[i] is not None else 0.0

            formatted.append({
                "id": ids[i],
                "similarity": float(similarity),
                "distance": float(distances[i]) if distances[i] is not None else None,
                "metadata": metadatas[i] if metadatas and i < len(metadatas) else {},
                "document": documents[i] if documents and i < len(documents) else ""
            })

        return sorted(formatted, key=lambda x: x["similarity"], reverse=True)

    def reset_database(self):
        try:
            self.client.reset()
            self.collections = {}
            self._init_client()
            return True
        except Exception as e:
            print(f"Error resetting database: {e}")
            return False
