"""
RAG (Retrieval Augmented Generation) pipeline.
"""
from typing import List, Dict
from .embedder import get_embedder
from .pinecone_client import get_pinecone_client


class RAGPipeline:
    """RAG pipeline for retrieval and prompt construction."""
    
    def __init__(self):
        """Initialize RAG pipeline."""
        self.embedder = get_embedder()
        self.pinecone_client = get_pinecone_client()
    
    def retrieve_context(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, any]]:
        """
        Retrieve relevant context chunks for a query.
        
        Args:
            query: User query
            top_k: Number of chunks to retrieve
        
        Returns:
            List of retrieved chunks with metadata and scores
        """
        # Convert query to embedding
        query_embedding = self.embedder.embed_query(query)
        
        # Query Pinecone
        matches = self.pinecone_client.query(
            query_embedding=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        
        return matches
    
    def construct_rag_prompt(
        self,
        query: str,
        context_chunks: List[Dict[str, any]]
    ) -> str:
        """
        Construct RAG prompt with context and query.
        
        Args:
            query: User query
            context_chunks: Retrieved context chunks
        
        Returns:
            Formatted RAG prompt
        """
        # Extract text from chunks
        context_texts = []
        for i, chunk in enumerate(context_chunks, start=1):
            metadata = chunk.get("metadata", {})
            text = metadata.get("text", "")
            file_name = metadata.get("file_name", "Unknown")
            page_number = metadata.get("page_number")
            
            # Format chunk with source info
            chunk_header = f"[Source {i}: {file_name}"
            if page_number:
                chunk_header += f", Page {page_number}"
            chunk_header += "]"
            
            context_texts.append(f"{chunk_header}\n{text}")
        
        # Construct the prompt
        context_section = "\n\n".join(context_texts)
        
        prompt = f"""You are helping a user understand their uploaded document.

    Reference information:
    {context_section}

    User question: {query}

    Instructions:
    1. Answer in a friendly, clear, and concise way.
    2. Use only the reference information above.
    3. If the question is partially covered, share what is available and clearly mention what is missing.
    4. If the answer is not available in the reference information, say this politely and suggest how the user can rephrase.
    5. Do not invent facts and do not use outside knowledge."""
        
        return prompt
    
    def retrieve_and_construct_prompt(
        self,
        query: str,
        top_k: int = 5
    ) -> Dict[str, any]:
        """
        Complete retrieval and prompt construction.
        
        Args:
            query: User query
            top_k: Number of chunks to retrieve
        
        Returns:
            Dictionary with prompt and retrieved chunks
        """
        # Retrieve context
        context_chunks = self.retrieve_context(query, top_k)
        
        # Construct prompt
        prompt = self.construct_rag_prompt(query, context_chunks)
        
        return {
            "prompt": prompt,
            "context_chunks": context_chunks,
            "num_chunks": len(context_chunks)
        }


# Global RAG pipeline instance
_rag_pipeline = None


def get_rag_pipeline() -> RAGPipeline:
    """Get or create the global RAG pipeline instance."""
    global _rag_pipeline
    if _rag_pipeline is None:
        _rag_pipeline = RAGPipeline()
    return _rag_pipeline
