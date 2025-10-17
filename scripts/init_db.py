#!/usr/bin/env python3
"""Initialize the database with tables and sample data."""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.core.database import engine, Base
from app.models.database import URL, Document, Chunk, URLStatus
from app.core.config import settings


def init_database():
    """Initialize the database."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")


def create_sample_data():
    """Create sample data for testing."""
    from sqlalchemy.orm import sessionmaker
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Check if sample data already exists
        existing_url = db.query(URL).filter(URL.url == "https://example.com").first()
        if existing_url:
            print("Sample data already exists, skipping...")
            return
        
        # Create sample URL
        sample_url = URL(
            url="https://example.com",
            status=URLStatus.COMPLETED,
            metadata={"priority": "normal", "sample": True}
        )
        db.add(sample_url)
        db.commit()
        db.refresh(sample_url)
        
        # Create sample document
        sample_document = Document(
            url_id=sample_url.id,
            title="Example Document",
            content="This is a sample document for testing the WebRAG engine. It contains information about artificial intelligence and machine learning.",
            chunk_count=1
        )
        db.add(sample_document)
        db.commit()
        db.refresh(sample_document)
        
        # Create sample chunk
        sample_chunk = Chunk(
            document_id=sample_document.id,
            chunk_index=0,
            content="This is a sample document for testing the WebRAG engine. It contains information about artificial intelligence and machine learning.",
            metadata={"word_count": 20, "char_count": 120}
        )
        db.add(sample_chunk)
        db.commit()
        
        print("Sample data created successfully!")
        
    except Exception as e:
        print(f"Error creating sample data: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    init_database()
    create_sample_data()
