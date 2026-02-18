"""
Pinecone vector database client.
"""
from pinecone import Pinecone, ServerlessSpec
from typing import List, Dict
import os
import time


class PineconeClient:
    """Client for Pinecone vector database operations."""
    
    def __init__(
        self,
        api_key: str,
        index_name: str = "rag-knowledge-base",
        dimension: int = 384,
        metric: str = "cosine"
    ):
        """
        Initialize Pinecone client.
        
        Args:
            api_key: Pinecone API key
            index_name: Name of the index
            dimension: Vector dimension (384 for MiniLM-L6-v2)
            metric: Distance metric (cosine)
        """
        self.api_key = api_key
        self.index_name = index_name
        self.dimension = dimension
        self.metric = metric
        
        # Initialize Pinecone
        self.pc = Pinecone(api_key=api_key)
        
        # Create or connect to index
        self._setup_index()
    
    def _setup_index(self):
        """Create index if it doesn't exist, otherwise connect to it."""
        try:
            existing_indexes = [index.name for index in self.pc.list_indexes()]
            
            if self.index_name not in existing_indexes:
                print(f"Creating new index: {self.index_name}")
                self.pc.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric=self.metric,
                    spec=ServerlessSpec(
                        cloud="aws",
                        region="us-east-1"
                    )
                )
                # Wait for index to be ready
                print(f"Waiting for index {self.index_name} to be ready...")
                while not self.pc.describe_index(self.index_name).status['ready']:
                    time.sleep(1)
                print(f"Index {self.index_name} is ready!")
            else:
                print(f"Index {self.index_name} already exists")
            
            # Connect to the index
            self.index = self.pc.Index(self.index_name)
            print(f"Successfully connected to index: {self.index_name}")
        except Exception as e:
            print(f"Error setting up Pinecone index: {str(e)}")
            raise
    
    def upsert_embeddings(
        self,
        chunks: List[Dict[str, any]],
        embeddings: List[List[float]]
    ) -> Dict[str, any]:
        """
        Upsert chunk embeddings into Pinecone.
        
        Args:
            chunks: List of chunk dictionaries with metadata
            embeddings: List of embedding vectors
        
        Returns:
            Upsert result
        """
        vectors = []
        
        for chunk, embedding in zip(chunks, embeddings):
            # Build metadata - only include non-null values
            metadata = {
                "file_name": chunk["file_name"],
                "chunk_index": chunk["chunk_index"],
                "text": chunk["text"]
            }
            
            # Only add page_number if it's not None
            if chunk.get("page_number") is not None:
                metadata["page_number"] = chunk["page_number"]
            
            vector = {
                "id": chunk["chunk_id"],
                "values": embedding,
                "metadata": metadata
            }
            vectors.append(vector)
        
        # Upsert in batches
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch)
        
        return {
            "upserted_count": len(vectors),
            "index_name": self.index_name
        }
    
    def query(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        include_metadata: bool = True
    ) -> List[Dict[str, any]]:
        """
        Query Pinecone for similar vectors.
        
        Args:
            query_embedding: Query vector (384D)
            top_k: Number of results to return
            include_metadata: Whether to include metadata
        
        Returns:
            List of matching results with scores and metadata
        """
        results = self.index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=include_metadata
        )
        
        matches = []
        for match in results.matches:
            matches.append({
                "id": match.id,
                "score": match.score,
                "metadata": match.metadata if include_metadata else None
            })
        
        return matches
    
    def delete_all(self):
        """Delete all vectors from the index."""
        self.index.delete(delete_all=True)
    
    def get_index_stats(self) -> Dict[str, any]:
        """Get index statistics."""
        stats = self.index.describe_index_stats()
        # Convert to serializable dict
        return {
            "dimension": stats.dimension if hasattr(stats, 'dimension') else None,
            "index_fullness": stats.index_fullness if hasattr(stats, 'index_fullness') else None,
            "namespaces": dict(stats.namespaces) if hasattr(stats, 'namespaces') else {},
            "total_vector_count": stats.total_vector_count if hasattr(stats, 'total_vector_count') else 0
        }


# Global Pinecone client instance
_pinecone_client = None


def get_pinecone_client(
    api_key: str = None,
    index_name: str = None
) -> PineconeClient:
    """Get or create the global Pinecone client instance."""
    global _pinecone_client
    
    if _pinecone_client is None:
        if api_key is None:
            api_key = os.getenv("PINECONE_API_KEY")
        if index_name is None:
            index_name = os.getenv("PINECONE_INDEX_NAME", "rag-knowledge-base")
        
        print(f"Initializing Pinecone client with index: {index_name}")
        try:
            _pinecone_client = PineconeClient(
                api_key=api_key,
                index_name=index_name
            )
            print("Pinecone client initialized successfully!")
        except Exception as e:
            print(f"Error initializing Pinecone client: {str(e)}")
            raise
    
    return _pinecone_client
