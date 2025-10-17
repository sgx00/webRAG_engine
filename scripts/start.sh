#!/bin/bash

# WebRAG Engine Startup Script

echo "🚀 Starting WebRAG Engine..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Please copy .env.example to .env and configure it."
    exit 1
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Check if required services are running
echo "🔍 Checking required services..."

# Check PostgreSQL
if ! pg_isready -h localhost -p 5432 > /dev/null 2>&1; then
    echo "❌ PostgreSQL is not running. Please start it first."
    echo "   You can use: docker-compose up -d postgres"
    exit 1
fi

# Check Redis
if ! redis-cli ping > /dev/null 2>&1; then
    echo "❌ Redis is not running. Please start it first."
    echo "   You can use: docker-compose up -d redis"
    exit 1
fi

# Check Qdrant
if ! curl -s http://localhost:6333/health > /dev/null 2>&1; then
    echo "❌ Qdrant is not running. Please start it first."
    echo "   You can use: docker-compose up -d qdrant"
    exit 1
fi

echo "✅ All required services are running!"

# Install dependencies if needed
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

echo "📦 Installing dependencies..."
source venv/bin/activate
pip install -r requirements.txt

# Initialize database
echo "🗄️ Initializing database..."
python scripts/init_db.py

# Start the application
echo "🎯 Starting WebRAG Engine API..."
echo "   API will be available at: http://localhost:8000"
echo "   API docs will be available at: http://localhost:8000/docs"
echo ""
echo "   To start the worker process, run in another terminal:"
echo "   source venv/bin/activate && celery -A app.workers.ingestion_worker worker --loglevel=info"
echo ""

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
