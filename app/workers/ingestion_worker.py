"""Background worker for URL ingestion processing."""

import uuid
import asyncio
from typing import Dict, Any
from celery import Celery
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine

from app.core.config import settings
from app.core.database import Base
from app.models.database import URL, URLStatus, Document, Chunk
from app.services.web_scraper import web_scraper
from app.services.vector_store import vector_store

# Create Celery app
celery_app = Celery(
    'webrag_worker',
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

# Create database engine for worker
engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@celery_app.task(bind=True, max_retries=3)
def process_url_task(self, url_id: str):
    """Process a URL for ingestion."""
    db = SessionLocal()
    
    try:
        # Get URL record
        url_record = db.query(URL).filter(URL.id == uuid.UUID(url_id)).first()
        
        if not url_record:
            raise Exception(f"URL record not found: {url_id}")
        
        # Update status to processing
        url_record.status = URLStatus.PROCESSING
        db.commit()
        
        # Process the URL
        result = asyncio.run(_process_url_async(url_record, db))
        
        # Update status to completed
        url_record.status = URLStatus.COMPLETED
        db.commit()
        
        return {
            "status": "completed",
            "url_id": url_id,
            "document_id": str(result["document_id"]),
            "chunks_created": result["chunks_created"]
        }
        
    except Exception as e:
        # Update status to failed
        if 'url_record' in locals():
            url_record.status = URLStatus.FAILED
            url_record.error_message = str(e)
            db.commit()
        
        # Retry if we haven't exceeded max retries
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (2 ** self.request.retries))
        
        return {
            "status": "failed",
            "url_id": url_id,
            "error": str(e)
        }
    
    finally:
        db.close()


async def _process_url_async(url_record: URL, db) -> Dict[str, Any]:
    """Async processing of URL content."""
    
    # Scrape the URL
    scraped_content = await web_scraper.scrape_url(url_record.url)
    
    # Create document record
    document = Document(
        url_id=url_record.id,
        title=scraped_content.get('title'),
        content=scraped_content['content'],
        chunk_count=0
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # Chunk the content
    chunks = web_scraper.chunk_text(scraped_content['content'])
    
    # Create chunk records and prepare for vector store
    chunk_records = []
    vector_documents = []
    
    for i, chunk_content in enumerate(chunks):
        # Create chunk record
        chunk = Chunk(
            document_id=document.id,
            chunk_index=i,
            content=chunk_content,
            metadata={
                'word_count': len(chunk_content.split()),
                'char_count': len(chunk_content)
            }
        )
        db.add(chunk)
        chunk_records.append(chunk)
        
        # Prepare for vector store
        vector_documents.append({
            'chunk_id': str(chunk.id),
            'document_id': str(document.id),
            'url': url_record.url,
            'title': scraped_content.get('title'),
            'chunk_index': i,
            'content': chunk_content,
            'metadata': {
                'word_count': len(chunk_content.split()),
                'char_count': len(chunk_content)
            }
        })
    
    # Commit all chunks
    db.commit()
    
    # Update document chunk count
    document.chunk_count = len(chunks)
    db.commit()
    
    # Add to vector store
    await vector_store.add_documents(vector_documents)
    
    return {
        "document_id": document.id,
        "chunks_created": len(chunks)
    }


# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)
