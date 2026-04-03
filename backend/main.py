"""
FastAPI main application for RAG document retrieval chat.
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict
import os
import shutil
from pathlib import Path
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load environment variables before importing app modules.
load_dotenv()

# Support multiple Hugging Face token env names without requiring .env changes.
if os.getenv("HUGGINGFACE_TOKEN") and not os.getenv("HF_TOKEN"):
    os.environ["HF_TOKEN"] = os.getenv("HUGGINGFACE_TOKEN")
if os.getenv("HUGGINGFACE_TOKEN") and not os.getenv("HUGGINGFACEHUB_API_TOKEN"):
    os.environ["HUGGINGFACEHUB_API_TOKEN"] = os.getenv("HUGGINGFACE_TOKEN")

from app.extract_text import extract_text
from app.chunker import chunk_document
from app.embedder import get_embedder
from app.pinecone_client import get_pinecone_client
from app.rag_pipeline import get_rag_pipeline
from app.llm_client import get_groq_client


def build_no_answer_message() -> str:
    """Friendly fallback message when relevant answer is unavailable."""
    return (
        "I could not find a clear answer to that in the uploaded document yet. "
        "Try rephrasing your question or ask about a specific section, keyword, or slide title from the file."
    )


def build_retrieval_query(query: str, chat_history: List["ChatMessage"]) -> str:
    """Build retrieval query using recent chat turns so follow-up questions work better."""
    if not chat_history:
        return query

    recent_messages = chat_history[-6:]
    history_lines = []
    for msg in recent_messages:
        content = msg.content.strip()
        if not content:
            continue
        role = "User" if msg.role == "user" else "Assistant"
        history_lines.append(f"{role}: {content}")

    if not history_lines:
        return query

    return (
        "Conversation so far:\n"
        + "\n".join(history_lines)
        + f"\n\nCurrent user question: {query}"
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup tasks using FastAPI lifespan events."""
    try:
        pinecone_client = get_pinecone_client()
        pinecone_client.delete_all()
        print("Pinecone index cleared on startup.")
    except Exception as e:
        print(f"Warning: Could not clear Pinecone on startup: {e}")

    yield

# Initialize FastAPI app
app = FastAPI(
    title="RAG Document Retrieval Chat API",
    description="End-to-end RAG system for TXT, PDF, DOCX, PPTX, and Images",
    version="1.0.0",
    lifespan=lifespan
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


class ChatMessage(BaseModel):
    """A single chat message."""
    role: str  # 'user' or 'assistant'
    content: str


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    query: str
    top_k: int = 5
    chat_history: List[ChatMessage] = Field(default_factory=list)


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
            "num_characters": len(full_text),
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
        retrieval_query = build_retrieval_query(request.query, request.chat_history)
        rag_result = rag_pipeline.retrieve_and_construct_prompt(
            query=retrieval_query,
            top_k=request.top_k
        )
        
        context_chunks = rag_result["context_chunks"]
        
        # Check if any context was found
        if not context_chunks:
            return QueryResponse(
                answer=build_no_answer_message(),
                context_chunks=[],
                num_chunks=0,
                success=True
            )

        # Keep a relevance filter, but allow a softer fallback when strict filtering returns nothing.
        min_relevance_score = float(os.getenv("RAG_MIN_RELEVANCE_SCORE", "0.20"))
        fallback_relevance_score = float(os.getenv("RAG_FALLBACK_RELEVANCE_SCORE", "0.08"))
        sorted_chunks = sorted(
            context_chunks,
            key=lambda chunk: float(chunk.get("score", 0.0)),
            reverse=True
        )

        relevant_chunks = [
            chunk for chunk in sorted_chunks
            if float(chunk.get("score", 0.0)) >= min_relevance_score
        ]

        if not relevant_chunks:
            best_score = float(sorted_chunks[0].get("score", 0.0))
            if best_score >= fallback_relevance_score:
                # Use top chunks as a soft fallback so paraphrased questions can still be answered.
                relevant_chunks = sorted_chunks[: min(3, len(sorted_chunks))]
            else:
                return QueryResponse(
                    answer=build_no_answer_message(),
                    context_chunks=[],
                    num_chunks=0,
                    success=True
                )

        # Rebuild prompt from only relevant chunks
        prompt = rag_pipeline.construct_rag_prompt(
            query=request.query,
            context_chunks=relevant_chunks
        )
        
        # Step 2: Generate answer using Groq (with conversation history)
        groq_client = get_groq_client()
        chat_history = [
            {"role": msg.role, "content": msg.content}
            for msg in request.chat_history
        ]
        answer = groq_client.answer_query(
            query=request.query,
            context=prompt,
            temperature=0.7,
            chat_history=chat_history
        )

        if not answer.strip():
            answer = build_no_answer_message()

        rigid_fallback = "i can only answer from the uploaded document"
        if answer.strip().lower().startswith(rigid_fallback):
            answer = build_no_answer_message()
        
        # Sanitize context_chunks to avoid serialization issues
        sanitized_chunks = []
        for chunk in relevant_chunks:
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
