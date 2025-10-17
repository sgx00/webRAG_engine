"""URL ingestion API endpoints."""

import uuid
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import get_redis
from app.models.database import URL, URLStatus
from app.models.schemas import URLIngestRequest, URLIngestResponse, URLStatusResponse
from app.workers.ingestion_worker import process_url_task

router = APIRouter(prefix="/ingest", tags=["ingestion"])


@router.post("/url", response_model=URLIngestResponse)
async def ingest_url(
    request: URLIngestRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    redis_client = Depends(get_redis)
):
    """Submit a URL for processing."""
    try:
        # Check if URL already exists
        existing_url = db.query(URL).filter(URL.url == str(request.url)).first()
        
        if existing_url:
            if existing_url.status == URLStatus.COMPLETED:
                return URLIngestResponse(
                    job_id=existing_url.id,
                    status="already_processed",
                    message="URL has already been processed successfully"
                )
            elif existing_url.status == URLStatus.PROCESSING:
                return URLIngestResponse(
                    job_id=existing_url.id,
                    status="processing",
                    message="URL is currently being processed"
                )
            else:
                # Reset status for retry
                existing_url.status = URLStatus.PENDING
                existing_url.error_message = None
                db.commit()
                job_id = existing_url.id
        else:
            # Create new URL record
            new_url = URL(
                url=str(request.url),
                status=URLStatus.PENDING,
                metadata={"priority": request.priority}
            )
            db.add(new_url)
            db.commit()
            db.refresh(new_url)
            job_id = new_url.id
        
        # Queue the job for processing
        task = process_url_task.delay(str(job_id))
        
        # Store task ID in Redis for tracking
        redis_client.set(f"task:{job_id}", task.id, ex=3600)  # Expire in 1 hour
        
        return URLIngestResponse(
            job_id=job_id,
            status="accepted",
            message="URL queued for processing"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to queue URL for processing: {str(e)}")


@router.get("/status/{job_id}", response_model=URLStatusResponse)
async def get_ingestion_status(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    redis_client = Depends(get_redis)
):
    """Get the status of a URL ingestion job."""
    try:
        # Get URL record
        url_record = db.query(URL).filter(URL.id == job_id).first()
        
        if not url_record:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Calculate progress based on status
        progress_map = {
            URLStatus.PENDING: 0,
            URLStatus.PROCESSING: 50,
            URLStatus.COMPLETED: 100,
            URLStatus.FAILED: 0
        }
        
        progress = progress_map.get(url_record.status, 0)
        
        # Get document ID if completed
        document_id = None
        if url_record.status == URLStatus.COMPLETED:
            from app.models.database import Document
            document = db.query(Document).filter(Document.url_id == job_id).first()
            if document:
                document_id = document.id
        
        return URLStatusResponse(
            job_id=job_id,
            status=url_record.status.value,
            progress=progress,
            document_id=document_id,
            error_message=url_record.error_message,
            created_at=url_record.created_at,
            updated_at=url_record.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get job status: {str(e)}")


@router.get("/urls")
async def list_urls(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    db: Session = Depends(get_db)
):
    """List all URLs with optional filtering."""
    try:
        query = db.query(URL)
        
        if status:
            try:
                status_enum = URLStatus(status)
                query = query.filter(URL.status == status_enum)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid status value")
        
        urls = query.offset(skip).limit(limit).all()
        
        return {
            "urls": [
                {
                    "id": str(url.id),
                    "url": url.url,
                    "status": url.status.value,
                    "created_at": url.created_at,
                    "updated_at": url.updated_at,
                    "error_message": url.error_message
                }
                for url in urls
            ],
            "total": query.count(),
            "skip": skip,
            "limit": limit
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list URLs: {str(e)}")
