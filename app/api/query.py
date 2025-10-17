"""Query API endpoints."""

import time
from typing import List
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.schemas import QueryRequest, QueryResponse, SourceInfo
from app.services.vector_store import vector_store
from app.services.llm import llm_service

router = APIRouter(prefix="/query", tags=["query"])


@router.post("/", response_model=QueryResponse)
async def query_knowledge_base(
    request: QueryRequest,
    db: Session = Depends(get_db)
):
    """Query the knowledge base for answers."""
    start_time = time.time()
    
    try:
        # Search for relevant chunks
        search_results = await vector_store.search_similar(
            query=request.question,
            limit=request.max_results,
            score_threshold=0.5
        )
        
        if not search_results:
            return QueryResponse(
                answer="I couldn't find any relevant information in the knowledge base to answer your question. Please try rephrasing your question or ensure that relevant content has been ingested.",
                sources=[],
                confidence=0.0,
                processing_time=time.time() - start_time
            )
        
        # Prepare context chunks and sources
        context_chunks = []
        sources = []
        
        for result in search_results:
            context_chunks.append({
                'content': result['content'],
                'score': result['score']
            })
            
            sources.append(SourceInfo(
                url=result['url'],
                title=result.get('title'),
                chunk_index=result['chunk_index'],
                relevance_score=result['score']
            ))
        
        # Generate answer using LLM
        llm_response = await llm_service.generate_answer(
            question=request.question,
            context_chunks=context_chunks,
            sources=sources
        )
        
        # Filter sources if requested
        if not request.include_sources:
            sources = []
        
        processing_time = time.time() - start_time
        
        return QueryResponse(
            answer=llm_response['answer'],
            sources=sources,
            confidence=llm_response['confidence'],
            processing_time=processing_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process query: {str(e)}")


@router.get("/health")
async def query_health_check():
    """Health check for query service."""
    try:
        # Test vector store connection
        collection_info = vector_store.get_collection_info()
        
        return {
            "status": "healthy",
            "vector_store": {
                "status": "connected",
                "collection": collection_info['name'],
                "points_count": collection_info['points_count']
            },
            "llm_service": "available"
        }
        
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Query service unhealthy: {str(e)}")
