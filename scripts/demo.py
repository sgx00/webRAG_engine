#!/usr/bin/env python3

"""Demo script to showcase WebRAG Engine functionality."""

import requests
import time
import json
from typing import Dict, Any


class WebRAGDemo:
    """Demo client for WebRAG Engine."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def health_check(self) -> Dict[str, Any]:
        """Check system health."""
        print("🔍 Checking system health...")
        response = self.session.get(f"{self.base_url}/health")
        if response.status_code == 200:
            print("✅ System is healthy!")
            return response.json()
        else:
            print(f"❌ System health check failed: {response.status_code}")
            return {}
    
    def ingest_url(self, url: str, priority: str = "normal") -> str:
        """Ingest a URL and return job ID."""
        print(f"📥 Ingesting URL: {url}")
        
        response = self.session.post(
            f"{self.base_url}/ingest/url",
            json={"url": url, "priority": priority}
        )
        
        if response.status_code == 200:
            data = response.json()
            job_id = data["job_id"]
            print(f"✅ URL queued for processing. Job ID: {job_id}")
            return job_id
        else:
            print(f"❌ Failed to ingest URL: {response.status_code}")
            return ""
    
    def wait_for_completion(self, job_id: str, timeout: int = 300) -> bool:
        """Wait for URL processing to complete."""
        print(f"⏳ Waiting for job {job_id} to complete...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            response = self.session.get(f"{self.base_url}/ingest/status/{job_id}")
            
            if response.status_code == 200:
                data = response.json()
                status = data["status"]
                progress = data["progress"]
                
                print(f"📊 Status: {status} ({progress}%)")
                
                if status == "completed":
                    print("✅ Processing completed!")
                    return True
                elif status == "failed":
                    print(f"❌ Processing failed: {data.get('error_message', 'Unknown error')}")
                    return False
                
                time.sleep(5)
            else:
                print(f"❌ Failed to get status: {response.status_code}")
                return False
        
        print("⏰ Timeout waiting for completion")
        return False
    
    def query(self, question: str, max_results: int = 5) -> Dict[str, Any]:
        """Query the knowledge base."""
        print(f"❓ Querying: {question}")
        
        response = self.session.post(
            f"{self.base_url}/query/",
            json={
                "question": question,
                "max_results": max_results,
                "include_sources": True
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Query successful!")
            return data
        else:
            print(f"❌ Query failed: {response.status_code}")
            return {}
    
    def run_demo(self):
        """Run the complete demo."""
        print("🎯 WebRAG Engine Demo")
        print("=" * 50)
        
        # Health check
        health = self.health_check()
        if not health:
            return
        
        # Sample URLs to ingest
        sample_urls = [
            "https://en.wikipedia.org/wiki/Artificial_intelligence",
            "https://en.wikipedia.org/wiki/Machine_learning",
            "https://en.wikipedia.org/wiki/Deep_learning"
        ]
        
        # Ingest URLs
        job_ids = []
        for url in sample_urls:
            job_id = self.ingest_url(url)
            if job_id:
                job_ids.append(job_id)
        
        if not job_ids:
            print("❌ No URLs were successfully queued")
            return
        
        # Wait for all jobs to complete
        completed_jobs = 0
        for job_id in job_ids:
            if self.wait_for_completion(job_id):
                completed_jobs += 1
        
        print(f"📊 Completed {completed_jobs}/{len(job_ids)} jobs")
        
        if completed_jobs == 0:
            print("❌ No jobs completed successfully")
            return
        
        # Sample queries
        sample_questions = [
            "What is artificial intelligence?",
            "How does machine learning work?",
            "What are the applications of deep learning?",
            "What is the difference between AI and ML?"
        ]
        
        print("\n🔍 Running sample queries...")
        print("=" * 50)
        
        for question in sample_questions:
            result = self.query(question)
            
            if result:
                print(f"\n❓ Question: {question}")
                print(f"💡 Answer: {result['answer']}")
                print(f"📊 Confidence: {result['confidence']:.2f}")
                print(f"⏱️ Processing time: {result['processing_time']:.2f}s")
                
                if result['sources']:
                    print("📚 Sources:")
                    for i, source in enumerate(result['sources'], 1):
                        print(f"   {i}. {source['url']} (score: {source['relevance_score']:.2f})")
                
                print("-" * 50)
        
        print("\n🎉 Demo completed successfully!")


def main():
    """Main function."""
    demo = WebRAGDemo()
    demo.run_demo()


if __name__ == "__main__":
    main()
