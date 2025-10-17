"""Vector store service for Qdrant operations."""

import uuid
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue

from app.core.config import settings
from app.services.embedding import embedding_service


class VectorStore:
    """Service for vector database operations."""
    
    def __init__(self):
        self.client = QdrantClient(url=settings.qdrant_url)
        self.collection_name = settings.qdrant_collection_name
        self.vector_size = embedding_service.get_embedding_dimension()
        self._ensure_collection_exists()
    
    def _ensure_collection_exists(self):
        """Ensure the collection exists in Qdrant."""
        try:
            collections = self.client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size,
                        distance=Distance.COSINE
                    )
                )
        except Exception as e:
            raise Exception(f"Failed to ensure collection exists: {str(e)}")
    
    async def add_documents(self, documents: List[Dict[str, Any]]) -> List[str]:
        """Add documents to the vector store."""
        try:
            # Generate embeddings for all documents
            texts = [doc['content'] for doc in documents]
            embeddings = await embedding_service.embed_texts(texts)
            
            # Create points for Qdrant
            points = []
            for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
                point_id = str(uuid.uuid4())
                point = PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        'chunk_id': doc['chunk_id'],
                        'document_id': doc['document_id'],
                        'url': doc['url'],
                        'title': doc.get('title'),
                        'chunk_index': doc['chunk_index'],
                        'content': doc['content'],
                        'metadata': doc.get('metadata', {})
                    }
                )
                points.append(point)
            
            # Insert points into Qdrant
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            return [point.id for point in points]
            
        except Exception as e:
            raise Exception(f"Failed to add documents to vector store: {str(e)}")
    
    async def search_similar(
        self, 
        query: str, 
        limit: int = 5, 
        score_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        try:
            # Generate embedding for the query
            query_embedding = await embedding_service.embed_text(query)
            
            # Search in Qdrant
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                score_threshold=score_threshold
            )
            
            # Format results
            results = []
            for result in search_results:
                results.append({
                    'id': result.id,
                    'score': result.score,
                    'content': result.payload['content'],
                    'chunk_id': result.payload['chunk_id'],
                    'document_id': result.payload['document_id'],
                    'url': result.payload['url'],
                    'title': result.payload.get('title'),
                    'chunk_index': result.payload['chunk_index'],
                    'metadata': result.payload.get('metadata', {})
                })
            
            return results
            
        except Exception as e:
            raise Exception(f"Failed to search vector store: {str(e)}")
    
    def delete_document(self, document_id: str) -> bool:
        """Delete all chunks for a document."""
        try:
            # Create filter for document_id
            filter_condition = Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id)
                    )
                ]
            )
            
            # Delete points matching the filter
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=filter_condition
            )
            
            return True
            
        except Exception as e:
            raise Exception(f"Failed to delete document from vector store: {str(e)}")
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection."""
        try:
            collection_info = self.client.get_collection(self.collection_name)
            return {
                'name': collection_info.config.params.vectors.size,
                'vector_size': collection_info.config.params.vectors.size,
                'distance': collection_info.config.params.vectors.distance,
                'points_count': collection_info.points_count
            }
        except Exception as e:
            raise Exception(f"Failed to get collection info: {str(e)}")


# Global vector store instance
vector_store = VectorStore()
