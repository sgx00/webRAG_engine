"""Pydantic schemas for API request/response models."""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, HttpUrl, Field


# URL Ingestion Schemas
class URLIngestRequest(BaseModel):
    """Request schema for URL ingestion."""
    url: HttpUrl = Field(..., description="URL to ingest")
    priority: str = Field(default="normal", description="Processing priority")


class URLIngestResponse(BaseModel):
    """Response schema for URL ingestion."""
    job_id: uuid.UUID = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Job status")
    message: str = Field(..., description="Status message")


class URLStatusResponse(BaseModel):
    """Response schema for URL status check."""
    job_id: uuid.UUID = Field(..., description="Job identifier")
    status: str = Field(..., description="Current status")
    progress: int = Field(..., description="Progress percentage")
    document_id: Optional[uuid.UUID] = Field(None, description="Document ID if completed")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


# Query Schemas
class QueryRequest(BaseModel):
    """Request schema for querying the knowledge base."""
    question: str = Field(..., description="Question to ask", min_length=1, max_length=1000)
    max_results: int = Field(default=5, description="Maximum number of results", ge=1, le=20)
    include_sources: bool = Field(default=True, description="Include source citations")


class SourceInfo(BaseModel):
    """Source information for query results."""
    url: str = Field(..., description="Source URL")
    title: Optional[str] = Field(None, description="Document title")
    chunk_index: int = Field(..., description="Chunk index in document")
    relevance_score: float = Field(..., description="Relevance score")


class QueryResponse(BaseModel):
    """Response schema for query results."""
    answer: str = Field(..., description="Generated answer")
    sources: List[SourceInfo] = Field(..., description="Source citations")
    confidence: float = Field(..., description="Confidence score")
    processing_time: float = Field(..., description="Processing time in seconds")


# Health Check Schema
class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="Application version")
    timestamp: datetime = Field(..., description="Check timestamp")
    services: Dict[str, str] = Field(..., description="Dependent services status")


# Error Schemas
class ErrorResponse(BaseModel):
    """Error response schema."""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
