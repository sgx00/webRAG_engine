"""LLM service for answer generation."""

from typing import List, Dict, Any
import openai
from openai import AsyncOpenAI

from app.core.config import settings
from app.models.schemas import SourceInfo


class LLMService:
    """Service for generating answers using LLM."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_chat_model
    
    async def generate_answer(
        self, 
        question: str, 
        context_chunks: List[Dict[str, Any]], 
        sources: List[SourceInfo]
    ) -> Dict[str, Any]:
        """Generate an answer based on the question and context."""
        
        # Prepare context from chunks
        context_text = "\n\n".join([
            f"Source {i+1}:\n{chunk['content']}" 
            for i, chunk in enumerate(context_chunks)
        ])
        
        # Prepare source citations
        source_citations = "\n".join([
            f"[{i+1}] {source.url} - {source.title or 'Untitled'}"
            for i, source in enumerate(sources)
        ])
        
        # Create the prompt
        prompt = f"""You are a helpful AI assistant that answers questions based on provided web content. 
        Use only the information from the provided context to answer the question. If the context doesn't 
        contain enough information to answer the question, say so clearly.

        Context:
        {context_text}

        Question: {question}

        Instructions:
        1. Answer the question based only on the provided context
        2. Be specific and cite sources using [1], [2], etc.
        3. If you're not sure about something, say so
        4. Keep your answer concise but comprehensive
        5. Include relevant details from the context

        Sources:
        {source_citations}

        Answer:"""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful AI assistant that provides accurate, well-sourced answers based on provided context."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            answer = response.choices[0].message.content
            
            # Calculate confidence based on response length and source usage
            confidence = min(0.9, 0.5 + (len(answer) / 1000) * 0.3)
            
            return {
                "answer": answer,
                "confidence": confidence,
                "sources_used": len(sources)
            }
            
        except Exception as e:
            raise Exception(f"Failed to generate answer: {str(e)}")


# Global LLM service instance
llm_service = LLMService()
