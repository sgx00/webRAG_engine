# WebRAG Engine

A scalable, web-aware RAG (Retrieval-Augmented Generation) engine that asynchronously ingests web content and provides grounded, fact-based answers through semantic search with Qdrant vector Db.

## Architecture Overview

The WebRAG Engine is built with a microservices architecture that separates concerns and enables horizontal scaling:

```mermaid
graph TB
    subgraph "API Layer"
        A[FastAPI Gateway] --> B[Ingestion API]
        A --> C[Query API]
    end
    
    subgraph "Processing Layer"
        D[Redis Queue] --> E[Celery Workers]
        E --> F[Web Scraper]
        E --> G[Content Chunker]
        E --> H[Embedding Service]
    end
    
    subgraph "Storage Layer"
        I[PostgreSQL<br/>Metadata Store]
        J[Qdrant<br/>Vector Database]
    end
    
    subgraph "External Services"
        K[OpenAI API<br/>Embeddings & LLM]
    end
    
    B --> D
    E --> I
    E --> J
    H --> K
    C --> J
    C --> K
    
    style A fill:#e1f5fe
    style D fill:#fff3e0
    style I fill:#f3e5f5
    style J fill:#e8f5e8
    style K fill:#fff8e1
```

## Key Features

- **Asynchronous Processing**: URL ingestion runs in the background with Redis queue management
- **Scalable Architecture**: Horizontal scaling of worker processes and database clustering
- **Semantic Search**: Vector-based similarity search using OpenAI embeddings
- **Grounded Answers**: LLM-generated responses with source citations
- **Real-time Status**: Track ingestion progress and job status
- **RESTful APIs**: Clean, documented API endpoints with automatic OpenAPI docs
- **Docker Support**: Complete containerization with docker-compose setup

## Tech Stack

### Core Framework
- **FastAPI**: High-performance async web framework with automatic API documentation
- **SQLAlchemy**: Robust ORM with PostgreSQL support
- **Alembic**: Database migration management

### Message Queue & Workers
- **Redis**: In-memory data store for job queuing and caching
- **Celery**: Distributed task queue for background processing

### Vector Database
- **Qdrant**: Purpose-built vector database for similarity search
- **OpenAI Embeddings**: High-quality text vectorization

### Content Processing
- **BeautifulSoup4**: HTML parsing and content extraction
- **Tiktoken**: Text tokenization for chunking
- **aiohttp**: Async HTTP client for web scraping

### LLM Integration
- OpenAI GPT-4: Answer generation with source grounding

## Database Schema

### PostgreSQL Tables

```sql
-- URLs table for tracking ingestion status
CREATE TABLE urls (
    id UUID PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    status ENUM('pending', 'processing', 'completed', 'failed'),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    error_message TEXT,
    metadata JSONB
);

-- Documents table for storing processed content
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    url_id UUID REFERENCES urls(id),
    title TEXT,
    content TEXT,
    chunk_count INTEGER,
    created_at TIMESTAMP
);

-- Chunks table for tracking individual text chunks
CREATE TABLE chunks (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    chunk_index INTEGER,
    content TEXT,
    metadata JSONB,
    created_at TIMESTAMP
);
```

### Qdrant Collections

- **Collection**: `web_content`
- **Vector Size**: 1536 (OpenAI ada-002)
- **Distance Metric**: Cosine similarity
- **Payload**: chunk_id, document_id, url, title, chunk_index, content, metadata

## API Documentation

### Base URL
```
http://localhost:8000
```

### Ingestion Endpoints

#### Submit URL for Processing
```http
POST /ingest/url
Content-Type: application/json

{
  "url": "https://example.com",
  "priority": "normal"
}
```

**Response:**
```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "accepted",
  "message": "URL queued for processing"
}
```

#### Check Ingestion Status
```http
GET /ingest/status/{job_id}
```

**Response:**
```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "completed",
  "progress": 100,
  "document_id": "456e7890-e89b-12d3-a456-426614174001",
  "error_message": null,
  "created_at": "2024-01-01T12:00:00Z",
  "updated_at": "2024-01-01T12:05:00Z"
}
```

#### List URLs
```http
GET /ingest/urls?skip=0&limit=100&status=completed
```

### Query Endpoints

#### Query Knowledge Base
```http
POST /query/
Content-Type: application/json

{
  "question": "What is the main topic of the document?",
  "max_results": 5,
  "include_sources": true
}
```

**Response:**
```json
{
  "answer": "The main topic is about artificial intelligence and machine learning...",
  "sources": [
    {
      "url": "https://example.com",
      "title": "AI and ML Guide",
      "chunk_index": 0,
      "relevance_score": 0.95
    }
  ],
  "confidence": 0.87,
  "processing_time": 1.23
}
```

### Health Check
```http
GET /health
```

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+ (for local development)
- OpenAI API key

### 1. Clone and Setup
```bash
git clone <repository-url>
cd webRAG_engine
cp .env.example .env
```

### 2. Configure Environment
Edit `.env` file with your settings:
```env
OPENAI_API_KEY=your_openai_api_key_here
DATABASE_URL=postgresql://user:password@localhost:5432/webrag_db
REDIS_URL=redis://localhost:6379/0
QDRANT_URL=http://localhost:6333
```

### 3. Start Services
```bash
# Start all services with Docker Compose
docker-compose up -d

# Or start individual services
docker-compose up -d postgres redis qdrant
```

### 4. Run Application
```bash
# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn app.main:app --reload

# Start worker processes (in separate terminal)
celery -A app.workers.ingestion_worker worker --loglevel=info
```

### 5. Test the API
```bash
# Health check
curl http://localhost:8000/health

# Ingest a URL
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://en.wikipedia.org/wiki/Artificial_intelligence"}'

# Query the knowledge base
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is artificial intelligence?", "max_results": 3}'
```

## Usage Examples

### Python Client Example
```python
import requests
import time

# Submit URL for processing
response = requests.post("http://localhost:8000/ingest/url", json={
    "url": "https://example.com/article",
    "priority": "high"
})
job_id = response.json()["job_id"]

# Wait for processing to complete
while True:
    status_response = requests.get(f"http://localhost:8000/ingest/status/{job_id}")
    status = status_response.json()
    
    if status["status"] == "completed":
        print(f"Processing completed! Document ID: {status['document_id']}")
        break
    elif status["status"] == "failed":
        print(f"Processing failed: {status['error_message']}")
        break
    
    print(f"Status: {status['status']}, Progress: {status['progress']}%")
    time.sleep(5)

# Query the knowledge base
query_response = requests.post("http://localhost:8000/query/", json={
    "question": "What are the key points discussed?",
    "max_results": 5
})

answer = query_response.json()
print(f"Answer: {answer['answer']}")
print(f"Sources: {[s['url'] for s in answer['sources']]}")
```

### cURL Examples

#### Ingest Multiple URLs
```bash
# Ingest a Wikipedia article
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://en.wikipedia.org/wiki/Machine_learning"}'

# Ingest a news article
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/news/ai-breakthrough"}'
```

#### Query with Different Parameters
```bash
# Simple query
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is machine learning?"}'

# Query with custom parameters
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the latest developments in AI?",
    "max_results": 10,
    "include_sources": true
  }'
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | Required |
| `REDIS_URL` | Redis connection string | Required |
| `QDRANT_URL` | Qdrant server URL | Required |
| `OPENAI_API_KEY` | OpenAI API key | Required |
| `OPENAI_EMBEDDING_MODEL` | Embedding model name | `text-embedding-ada-002` |
| `OPENAI_CHAT_MODEL` | Chat model name | `gpt-4` |
| `CHUNK_SIZE` | Text chunk size in tokens | `1000` |
| `CHUNK_OVERLAP` | Overlap between chunks | `200` |
| `MAX_CONTENT_LENGTH` | Max content length to process | `1000000` |

### Performance Tuning

#### Worker Configuration
```python
# In celery configuration
CELERY_WORKER_CONCURRENCY = 4  # Number of worker processes
CELERY_TASK_TIME_LIMIT = 1800  # 30 minutes
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
```

#### Database Optimization
```sql
-- Add indexes for better performance
CREATE INDEX idx_urls_status ON urls(status);
CREATE INDEX idx_urls_created_at ON urls(created_at);
CREATE INDEX idx_documents_url_id ON documents(url_id);
CREATE INDEX idx_chunks_document_id ON chunks(document_id);
```

```

## Monitoring and Observability

### Health Checks
- **API Health**: `GET /health` - Overall system health
- **Query Health**: `GET /query/health` - Query service specific health
- **Database**: Connection and query performance
- **Redis**: Queue status and memory usage
- **Qdrant**: Vector database health and collection stats


```

### Metrics to Monitor
- Ingestion queue length
- Processing time per URL
- Query response time
- Vector database size
- Error rates by endpoint




  



---

