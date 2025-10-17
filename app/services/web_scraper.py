"""Web scraping service for content extraction."""

import asyncio
import aiohttp
import ssl
from typing import Optional, Dict, Any, List
from urllib.parse import urljoin, urlparse
import re
from bs4 import BeautifulSoup
import tiktoken

from app.core.config import settings


class WebScraper:
    """Service for scraping and cleaning web content."""
    
    def __init__(self):
        self.max_content_length = settings.max_content_length
        self.request_timeout = settings.request_timeout
        self.max_retries = settings.max_retries
        self.encoding = tiktoken.get_encoding("cl100k_base")
    
    async def scrape_url(self, url: str) -> Dict[str, Any]:
        """Scrape content from a URL."""
        for attempt in range(self.max_retries):
            try:
                # Create SSL context that doesn't verify certificates
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
                
                # Create connector with SSL context
                connector = aiohttp.TCPConnector(ssl=ssl_context)
                
                async with aiohttp.ClientSession(
                    connector=connector,
                    timeout=aiohttp.ClientTimeout(total=self.request_timeout)
                ) as session:
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                    }
                    
                    async with session.get(url, headers=headers) as response:
                        if response.status == 200:
                            content = await response.text()
                            return await self._extract_content(content, url)
                        else:
                            raise Exception(f"HTTP {response.status}: {response.reason}")
                            
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise Exception(f"Failed to scrape URL after {self.max_retries} attempts: {str(e)}")
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
    
    async def _extract_content(self, html_content: str, url: str) -> Dict[str, Any]:
        """Extract and clean content from HTML."""
        # Use html.parser instead of lxml to avoid segfaults
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Extract title
        title = None
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text().strip()
        
        # Extract main content
        content_selectors = [
            'main', 'article', '[role="main"]', 
            '.content', '.post-content', '.entry-content',
            '#content', '#main-content'
        ]
        
        main_content = None
        for selector in content_selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        if not main_content:
            main_content = soup.find('body')
        
        if main_content:
            # Extract text content
            text_content = main_content.get_text(separator=' ', strip=True)
            
            # Clean up whitespace
            text_content = re.sub(r'\s+', ' ', text_content)
            
            # Truncate if too long
            if len(text_content) > self.max_content_length:
                text_content = text_content[:self.max_content_length] + "..."
            
            return {
                'title': title,
                'content': text_content,
                'url': url,
                'word_count': len(text_content.split()),
                'char_count': len(text_content)
            }
        else:
            raise Exception("Could not extract content from the page")
    
    def chunk_text(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        """Split text into overlapping chunks."""
        if chunk_size is None:
            chunk_size = settings.chunk_size
        if overlap is None:
            overlap = settings.chunk_overlap
        
        # Tokenize the text
        tokens = self.encoding.encode(text)
        
        chunks = []
        start = 0
        
        while start < len(tokens):
            end = start + chunk_size
            chunk_tokens = tokens[start:end]
            chunk_text = self.encoding.decode(chunk_tokens)
            chunks.append(chunk_text)
            
            if end >= len(tokens):
                break
                
            start = end - overlap
        
        return chunks


# Global web scraper instance
web_scraper = WebScraper()
