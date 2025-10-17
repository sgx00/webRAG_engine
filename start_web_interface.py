#!/usr/bin/env python3
"""
Startup script for the WebRAG Engine with web interface.
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import fastapi
        import uvicorn
        import sqlalchemy
        import redis
        import qdrant_client
        print(" All required dependencies are installed")
        return True
    except ImportError as e:
        print(f" Missing dependency: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False

def check_static_files():
    """Check if static files exist."""
    static_dir = Path(__file__).parent / "static"
    required_files = ["index.html", "styles.css", "script.js"]
    
    if not static_dir.exists():
        print(" Static directory not found")
        return False
    
    missing_files = []
    for file in required_files:
        if not (static_dir / file).exists():
            missing_files.append(file)
    
    if missing_files:
        print(f" Missing static files: {', '.join(missing_files)}")
        return False
    
    print(" All static files are present")
    return True

def start_server():
    """Start the FastAPI server."""
    print(" Starting WebRAG Engine with Web Interface...")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        return False
    
    # Check static files
    if not check_static_files():
        return False
    
    print("\n Server Information:")
    print("   • Web Interface: http://localhost:8000")
    print("   • API Documentation: http://localhost:8000/docs")
    print("   • Health Check: http://localhost:8000/api/health")
    print("\n Features Available:")
    print("   • Upload URLs for web content ingestion")
    print("   • Query the knowledge base with natural language")
    print("   • Monitor processing status in real-time")
    print("   • View system health and statistics")
    
    print("\n Starting server...")
    print("   Press Ctrl+C to stop the server")
    print("-" * 50)
    
    try:
        # Start the server
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "app.main:app", 
            "--host", "0.0.0.0", 
            "--port", "8000", 
            "--reload"
        ])
    except KeyboardInterrupt:
        print("\n\n Server stopped by user")
        return True
    except Exception as e:
        print(f"\n Failed to start server: {e}")
        return False

if __name__ == "__main__":
    print("WebRAG Engine - Web Interface Startup")
    
    # Change to the project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    start_server()
