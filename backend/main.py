"""
FastAPI main application for RAG document retrieval chat.
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

from app.extract_text import extract_text
from app.chunker import chunk_document
from app.embedder import get_embedder
from app.pinecone_client import get_pinecone_client
from app.rag_pipeline import get_rag_pipeline
from app.llm_client import get_groq_client

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="RAG Document Retrieval Chat API",
    description="End-to-end RAG system for TXT, PDF, DOCX, PPTX, and Images",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Upload directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {".txt", ".pdf", ".docx", ".pptx", ".jpg", ".jpeg", ".png", ".gif", ".bmp"}


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    query: str
    top_k: int = 5


class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    answer: str
    context_chunks: List[Dict]
    num_chunks: int
    success: bool


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "RAG Document Retrieval Chat API",
        "version": "1.0.0",
        "endpoints": ["/upload", "/process", "/query", "/health"]
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check Pinecone connection
        pinecone_client = get_pinecone_client()
        stats = pinecone_client.get_index_stats()
        
        return {
            "status": "healthy",
            "pinecone_connected": True,
            "index_stats": stats
        }
    except Exception as e:
        print(f"Health check error: {str(e)}")
        return {
            "status": "degraded",
            "pinecone_connected": False,
            "error": str(e),
            "message": "Backend is running but Pinecone connection failed"
        }


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a document file (TXT, PDF, or DOCX).
    
    Args:
        file: Uploaded file
    
    Returns:
        File information and upload status
    """
    # Check file extension
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Only {', '.join(ALLOWED_EXTENSIONS)} are allowed."
        )
    
    # Save file
    file_path = UPLOAD_DIR / file.filename
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return {
            "message": "File uploaded successfully",
            "filename": file.filename,
            "file_path": str(file_path),
            "file_type": file_ext[1:],  # Remove the dot
            "success": True
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")


@app.post("/process")
async def process_document(filename: str):
    """
    Process an uploaded document: extract, chunk, embed, and store in Pinecone.
    
    Args:
        filename: Name of the uploaded file
    
    Returns:
        Processing results
    """
    file_path = UPLOAD_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Get file extension
    file_ext = file_path.suffix.lower()[1:]  # Remove dot
    
    try:
        # Step 1: Extract text
        print(f"Extracting text from {filename}...")
        extraction_result = extract_text(str(file_path), file_ext)
        full_text = extraction_result["full_text"]
        text_by_page = extraction_result.get("text_by_page")
        
        if not full_text.strip():
            raise HTTPException(status_code=400, detail="No text could be extracted from file")
        
        print(f"Extracted {len(full_text)} characters")
        
        # Step 2: Chunk the document
        print(f"Chunking document...")
        chunks = chunk_document(
            full_text=full_text,
            file_name=filename,
            text_by_page=text_by_page,
            chunk_size=600,
            overlap=75
        )
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No chunks created from document")
        
        print(f"Created {len(chunks)} chunks")
        
        # Step 3: Generate embeddings
        print(f"Generating embeddings...")
        embedder = get_embedder()
        chunk_texts = [chunk["text"] for chunk in chunks]
        embeddings = embedder.embed_texts(chunk_texts)
        print(f"Generated {len(embeddings)} embeddings")
        
        # Step 4: Store in Pinecone
        print(f"Storing embeddings in Pinecone...")
        pinecone_client = get_pinecone_client()
        upsert_result = pinecone_client.upsert_embeddings(chunks, embeddings)
        print(f"Successfully stored {upsert_result['upserted_count']} vectors")
        
        return {
            "message": "Document processed successfully",
            "filename": filename,
            "num_chunks": len(chunks),
            "num_embeddings": len(embeddings),
            "upserted_count": upsert_result["upserted_count"],
            "index_name": upsert_result["index_name"],
            "success": True
        }
    
    except Exception as e:
        print(f"ERROR in process_document: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query the document knowledge base using RAG.
    
    Args:
        request: Query request with query text and top_k
    
    Returns:
        RAG response with answer and context
    """
    try:
        # Step 1: Retrieve context and construct RAG prompt
        rag_pipeline = get_rag_pipeline()
        rag_result = rag_pipeline.retrieve_and_construct_prompt(
            query=request.query,
            top_k=request.top_k
        )
        
        prompt = rag_result["prompt"]
        context_chunks = rag_result["context_chunks"]
        
        # Check if any context was found
        if not context_chunks:
            return QueryResponse(
                answer="I couldn't find any relevant information in the knowledge base to answer your question.",
                context_chunks=[],
                num_chunks=0,
                success=True
            )
        
        # Step 2: Generate answer using Groq
        groq_client = get_groq_client()
        answer = groq_client.answer_query(
            query=request.query,
            context=prompt,
            temperature=0.7
        )
        
        # Sanitize context_chunks to avoid serialization issues
        sanitized_chunks = []
        for chunk in context_chunks:
            sanitized_chunks.append({
                "id": str(chunk.get("id", "")),
                "score": float(chunk.get("score", 0.0)),
                "metadata": dict(chunk.get("metadata", {})) if chunk.get("metadata") else {}
            })
        
        return QueryResponse(
            answer=answer,
            context_chunks=sanitized_chunks,
            num_chunks=len(sanitized_chunks),
            success=True
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error querying documents: {str(e)}")


@app.delete("/clear")
async def clear_knowledge_base():
    """
    Clear all vectors from Pinecone index.
    
    Returns:
        Confirmation message
    """
    try:
        pinecone_client = get_pinecone_client()
        pinecone_client.delete_all()
        
        return {
            "message": "Knowledge base cleared successfully",
            "success": True
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing knowledge base: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
