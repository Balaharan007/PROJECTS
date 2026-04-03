"""
LLM client for Groq API.
"""
from groq import Groq
import os
import time
from typing import Dict


class GroqClient:
    """Client for Groq API using Llama 3.1 70B."""
    
    def __init__(self, api_key: str = None):
        """
        Initialize Groq client.
        
        Args:
            api_key: Groq API key
        """
        if api_key is None:
            api_key = os.getenv("GROQ_API_KEY")
        
        if not api_key:
            raise ValueError("GROQ_API_KEY not provided")
        
        # Initialize Groq client
        self.client = Groq(api_key=api_key)
        
        # Using Llama 3.3 70B Versatile - fast, powerful, and free
        self.model_name = "llama-3.3-70b-versatile"
    
    def generate_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        max_retries: int = 3,
        chat_history: list = None
    ) -> Dict[str, any]:
        """
        Generate response from Groq with retry logic.
        
        Args:
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            max_retries: Maximum number of retry attempts
            chat_history: Optional list of previous messages [{"role": ..., "content": ...}]
        
        Returns:
            Dictionary with response and metadata
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                # Build messages list with conversation history
                messages = []
                
                # Add system message
                messages.append({
                    "role": "system",
                    "content": (
                        "You are a friendly assistant for document-based Q&A. "
                        "Answer naturally, clearly, and in a helpful tone. "
                        "Use only the document information included in the user's prompt. "
                        "Do not use outside knowledge and do not guess. "
                        "If information is missing, explain that politely, share any partial answer available, "
                        "and suggest what to ask next for a better result. "
                        "Avoid robotic wording and avoid repeating the same refusal sentence."
                    )
                })
                
                # Add chat history if provided
                if chat_history:
                    for msg in chat_history:
                        messages.append({
                            "role": msg["role"],
                            "content": msg["content"]
                        })
                
                # Add the current prompt as user message
                messages.append({"role": "user", "content": prompt})
                
                # Generate content using Groq
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                
                # Extract text from response
                answer = response.choices[0].message.content
                
                return {
                    "answer": answer,
                    "model": self.model_name,
                    "success": True
                }
            
            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                
                # Check if it's a quota/rate limit error
                if "429" in error_str or "quota" in error_str or "rate" in error_str:
                    if attempt < max_retries - 1:
                        # Exponential backoff: wait 2^attempt seconds
                        wait_time = 2 ** attempt
                        print(f"Rate limit hit, retrying in {wait_time} seconds... (attempt {attempt + 1}/{max_retries})")
                        time.sleep(wait_time)
                        continue
                    else:
                        return {
                            "answer": "I am temporarily unable to answer because the language model quota was exceeded. Please try again in a few minutes.",
                            "model": self.model_name,
                            "success": False,
                            "error": str(e)
                        }
                else:
                    # For other errors, don't retry
                    break
        
        # If we get here, all retries failed
        return {
            "answer": "I ran into an issue while generating the response. Please try your question again.",
            "model": self.model_name,
            "success": False,
            "error": str(last_error)
        }
    
    def answer_query(
        self,
        query: str,
        context: str = None,
        temperature: float = 0.7,
        chat_history: list = None
    ) -> str:
        """
        Answer a query, optionally with context and chat history.
        
        Args:
            query: User query
            context: Optional context
            temperature: Sampling temperature
            chat_history: Optional list of previous messages
        
        Returns:
            Generated answer
        """
        if context:
            prompt = context  # Context should already include query
        else:
            prompt = query
        
        result = self.generate_response(
            prompt,
            temperature=temperature,
            chat_history=chat_history
        )
        return result.get("answer", "")


# Global Groq client instance
_groq_client = None


def get_groq_client(api_key: str = None) -> GroqClient:
    """Get or create the global Groq client instance."""
    global _groq_client
    if _groq_client is None:
        _groq_client = GroqClient(api_key=api_key)
    return _groq_client
