"""
Embedding module using SentenceTransformer all-MiniLM-L6-v2.
"""
from sentence_transformers import SentenceTransformer
from typing import List
import logging

# Keep third-party model loading logs quiet; functionality is unchanged.
logging.getLogger("sentence_transformers").setLevel(logging.ERROR)
logging.getLogger("transformers").setLevel(logging.ERROR)
logging.getLogger("huggingface_hub").setLevel(logging.ERROR)


class Embedder:
    """Wrapper for embedding model."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedding model.
        
        Args:
            model_name: Name of the SentenceTransformer model
        """
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self.dimension = 384  # MiniLM-L6-v2 outputs 384D embeddings
    
    def embed_text(self, text: str) -> List[float]:
        """
        Convert a single text string to embedding.
        
        Args:
            text: Text to embed
        
        Returns:
            384-dimensional embedding vector
        """
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Convert multiple texts to embeddings.
        
        Args:
            texts: List of text strings
        
        Returns:
            List of 384-dimensional embedding vectors
        """
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()
    
    def embed_query(self, query: str) -> List[float]:
        """
        Embed a search query.
        
        Args:
            query: Query text
        
        Returns:
            384-dimensional embedding vector
        """
        return self.embed_text(query)
    
    def get_dimension(self) -> int:
        """Return the embedding dimension."""
        return self.dimension


# Global embedder instance
_embedder = None


def get_embedder() -> Embedder:
    """Get or create the global embedder instance."""
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder
