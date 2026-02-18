# RAG Document Retrieval Chat - System Architecture

## Overview

This is a complete end-to-end Retrieval Augmented Generation (RAG) system that enables users to upload various document formats (TXT, PDF, DOCX, PPTX, and images) and query them using natural language. The system extracts text, converts it into embeddings, stores it in a vector database, and uses an LLM to generate contextual answers.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                               │
│                    React Frontend (Port 3000)                        │
│  - Document Upload                                                   │
│  - Chat Interface                                                    │
│  - Context Viewer                                                    │
└────────────────────────────┬────────────────────────────────────────┘
                             │ REST API (HTTP)
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                      BACKEND SERVER                                  │
│                   FastAPI (Port 8000)                                │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    API ENDPOINTS                             │   │
│  │  - POST /upload    : File upload                            │   │
│  │  - POST /process   : Document processing                    │   │
│  │  - POST /query     : Question answering                     │   │
│  │  - GET  /health    : Health check                           │   │
│  │  - DELETE /clear   : Clear knowledge base                   │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                   PROCESSING MODULES                         │   │
│  │                                                              │   │
│  │  ┌───────────────┐  ┌──────────────┐  ┌─────────────────┐ │   │
│  │  │ Text Extractor│  │   Chunker    │  │    Embedder     │ │   │
│  │  │ - PDF         │→ │ - Semantic   │→ │ - MiniLM-L6-v2  │ │   │
│  │  │ - DOCX        │  │ - Overlap    │  │ - 384D vectors  │ │   │
│  │  │ - PPTX        │  │ - Metadata   │  │                 │ │   │
│  │  │ - Image (OCR) │  │              │  │                 │ │   │
│  │  └───────────────┘  └──────────────┘  └─────────────────┘ │   │
│  │                                                              │   │
│  │  ┌───────────────────────────────────────────────────────┐ │   │
│  │  │              RAG PIPELINE                              │ │   │
│  │  │  1. Query → Embedding                                 │ │   │
│  │  │  2. Vector Search → Retrieved Chunks                  │ │   │
│  │  │  3. Context + Query → Formatted Prompt                │ │   │
│  │  └───────────────────────────────────────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────┘
                             │
        ┌────────────────────┴─────────────────────┐
        │                                          │
┌───────▼─────────┐                    ┌──────────▼──────────┐
│  PINECONE       │                    │   GROQ API          │
│  Vector Database│                    │   (Llama 3.3 70B)   │
│                 │                    │                     │
│ - Store vectors │                    │ - Generate answers  │
│ - Similarity    │                    │ - Natural language  │
│   search        │                    │   responses         │
│ - 384D cosine   │                    │                     │
└─────────────────┘                    └─────────────────────┘
```

## Component Architecture

### 1. Frontend (React + Vite)

**Location**: `frontend/src/App.jsx`

**Responsibilities**:

- User interface for document upload
- Real-time chat interface
- Context viewer for retrieved sources
- State management for upload, processing, and querying

**Key Features**:

- File validation (TXT, PDF, DOCX, PPTX, images)
- Asynchronous upload and processing
- Message display (user, assistant, system, error)
- Context panel with source attribution

**Technologies**:

- React 18.2.0 (UI framework)
- Axios 1.6.2 (HTTP client)
- Vite 5.0.8 (Build tool)

### 2. Backend Server (FastAPI)

**Location**: `backend/main.py`

**Responsibilities**:

- RESTful API endpoints
- Request validation
- Orchestrating document processing pipeline
- Error handling and logging

**Key Endpoints**:
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/upload` | POST | Upload document file |
| `/process` | POST | Extract, chunk, embed, and store document |
| `/query` | POST | Retrieve context and generate answer |
| `/health` | GET | Check backend and Pinecone connection |
| `/clear` | DELETE | Clear all vectors from database |

**Technologies**:

- FastAPI 0.109.0
- Uvicorn (ASGI server)
- Python-multipart (file uploads)
- Python-dotenv (environment variables)

### 3. Text Extraction Module

**Location**: `backend/app/extract_text.py`

**Responsibilities**:

- Extract text from different document formats
- Route to appropriate handler based on file type
- Return structured text with metadata

**Supported Formats**:

- **TXT**: Direct file read with UTF-8 encoding
- **PDF**: Page-by-page extraction using `pdfplumber`
- **DOCX**: Paragraph extraction using `python-docx`
- **PPTX**: Slide-by-slide extraction with table support (`python-pptx`)
- **Images**: OCR or captioning based on content type

**Dependencies**:

- pdfplumber 0.10.3
- python-docx 1.1.0
- python-pptx 0.6.23

### 4. Image Processing Module

**Location**: `backend/app/image_processor.py`

**Responsibilities**:

- Intelligent image processing
- OCR for text-heavy images
- Image captioning for scenes/objects

**Processing Logic**:

```
Image Input
    │
    ├─→ Check for text presence (OCR test)
    │
    ├─→ If text detected (>10 chars)
    │   └─→ Use Tesseract OCR (PSM 6/11)
    │
    └─→ If no text detected
        └─→ Use BLIP image captioning
```

**Technologies**:

- pytesseract 0.3.10 (OCR)
- Pillow 10.1.0 (Image handling)
- transformers 4.36.0 (BLIP model)
- BLIP (Salesforce/blip-image-captioning-base)

### 5. PPTX Extraction Module

**Location**: `backend/app/pptx_extractor.py`

**Responsibilities**:

- Extract text from PowerPoint presentations
- Process shapes and tables
- Maintain slide structure

**Features**:

- Slide-by-slide text extraction
- Table content extraction
- Preserves slide numbering

### 6. Text Chunking Module

**Location**: `backend/app/chunker.py`

**Responsibilities**:

- Split documents into manageable chunks
- Clean and normalize text
- Add metadata for retrieval

**Chunking Strategy**:

- **Chunk Size**: 600 characters (configurable)
- **Overlap**: 75 characters (configurable)
- **Boundary Detection**: Sentence-aware splitting at periods, question marks, exclamation points
- **Metadata**: file_name, chunk_id, chunk_index, page_number (if PDF/PPTX)

**Text Cleaning**:

- Remove excessive whitespace
- Normalize special characters
- Preserve basic punctuation

### 7. Embedding Module

**Location**: `backend/app/embedder.py`

**Responsibilities**:

- Convert text to vector embeddings
- Use pre-trained SentenceTransformer model

**Model Details**:

- **Model**: all-MiniLM-L6-v2
- **Dimension**: 384
- **Type**: Dense embedding
- **Use Case**: Semantic text similarity

**Key Methods**:

- `embed_text()`: Single text embedding
- `embed_texts()`: Batch embedding
- `embed_query()`: Query embedding

**Technologies**:

- sentence-transformers 2.3.1

### 8. Pinecone Client Module

**Location**: `backend/app/pinecone_client.py`

**Responsibilities**:

- Vector database operations
- Index management
- Similarity search

**Vector Storage**:

- **Index Name**: rag-knowledge-base (configurable)
- **Dimension**: 384 (matches MiniLM-L6-v2)
- **Metric**: Cosine similarity
- **Deployment**: AWS Serverless (us-east-1)

**Key Operations**:

- `upsert_embeddings()`: Store vectors with metadata
- `query()`: Similarity search with top-k retrieval
- `delete_all()`: Clear knowledge base
- `get_index_stats()`: Index statistics

**Technologies**:

- pinecone-client 3.0.0

### 9. RAG Pipeline Module

**Location**: `backend/app/rag_pipeline.py`

**Responsibilities**:

- Orchestrate retrieval and prompt construction
- Query embedding
- Context formatting

**RAG Workflow**:

```
User Query
    │
    ├─→ Convert query to embedding (384D)
    │
    ├─→ Query Pinecone for top-k similar chunks
    │
    ├─→ Retrieve chunks with metadata (text, file, page, score)
    │
    ├─→ Format context with source attribution
    │
    └─→ Construct final prompt (Context + Query)
```

**Prompt Structure**:

```
Use the following context to answer the user's question.

CONTEXT:
[Source 1: filename.pdf, Page 3]
<chunk text>

[Source 2: filename.pdf, Page 5]
<chunk text>
...

QUESTION:
<user query>

Please provide a clear and accurate answer based on the context provided.
```

### 10. LLM Client Module

**Location**: `backend/app/llm_client.py`

**Responsibilities**:

- Generate natural language responses
- Handle API rate limits
- Retry logic for reliability

**Model Details**:

- **Provider**: Groq
- **Model**: llama-3.3-70b-versatile
- **Temperature**: 0.7 (configurable)
- **Max Tokens**: 2048

**Features**:

- Exponential backoff for rate limits
- Retry mechanism (max 3 attempts)
- Error handling with graceful fallbacks

**Technologies**:

- groq 0.9.0

## Data Flow

### Document Upload & Processing Flow

```
1. USER uploads file via Frontend
        ↓
2. Frontend → POST /upload → Backend
        ↓
3. Backend saves file to uploads/
        ↓
4. Frontend → POST /process → Backend
        ↓
5. Backend → extract_text() → Extract module
        ↓ (returns full_text and text_by_page)
6. Backend → chunk_document() → Chunker module
        ↓ (returns list of chunks with metadata)
7. Backend → get_embedder().embed_texts() → Embedder module
        ↓ (returns 384D embeddings for each chunk)
8. Backend → pinecone_client.upsert_embeddings() → Pinecone
        ↓ (stores vectors with metadata)
9. Backend → Response to Frontend
        ↓
10. Frontend displays success message
```

### Query & Response Flow

```
1. USER types query in Frontend
        ↓
2. Frontend → POST /query → Backend
        ↓
3. Backend → rag_pipeline.retrieve_and_construct_prompt()
        │
        ├─→ embedder.embed_query(query)
        │   ↓ (384D query vector)
        │
        ├─→ pinecone_client.query(query_vector, top_k=5)
        │   ↓ (returns top 5 similar chunks with scores)
        │
        └─→ construct_rag_prompt(query, context_chunks)
            ↓ (formatted prompt with context)
        ↓
4. Backend → groq_client.answer_query(query, context)
        ↓ (LLM generates answer based on context)
5. Backend → Response to Frontend
        ↓
6. Frontend displays answer + context viewer
```

## Security Considerations

- **API Keys**: Stored in `.env` file (not committed to version control)
- **CORS**: Restricted to localhost development servers
- **File Upload**: Extension validation, size limits
- **Error Handling**: Sanitized error messages to prevent information leakage

## Scalability Considerations

- **Batch Processing**: Pinecone upserts in batches of 100 vectors
- **Lazy Loading**: BLIP model loaded only when needed
- **Singleton Pattern**: Embedder, Pinecone client, and RAG pipeline use global instances
- **Serverless Vector DB**: Pinecone scales automatically

## Configuration

Environment variables (`.env`):

```
PINECONE_API_KEY=<your_key>
PINECONE_INDEX_NAME=rag-knowledge-base
GROQ_API_KEY=<your_key>
```

## Deployment Architecture

```
Development:
- Frontend: localhost:3000 (Vite dev server)
- Backend: localhost:8000 (Uvicorn)

Production:
- Frontend: Static build (npm run build) → CDN/Web Server
- Backend: Containerized FastAPI → Cloud hosting
- Pinecone: Managed cloud service
- Groq: Managed cloud API
```

## Technology Stack Summary

| Layer               | Technology                           | Purpose               |
| ------------------- | ------------------------------------ | --------------------- |
| Frontend            | React + Vite                         | User interface        |
| API                 | FastAPI                              | REST endpoints        |
| Embedding           | SentenceTransformers                 | Text vectorization    |
| Vector DB           | Pinecone                             | Similarity search     |
| LLM                 | Groq (Llama 3.3 70B)                 | Answer generation     |
| Document Processing | pdfplumber, python-docx, python-pptx | Text extraction       |
| OCR                 | Tesseract                            | Image text extraction |
| Image Captioning    | BLIP                                 | Scene description     |

## Performance Characteristics

- **Embedding Speed**: ~50-100 texts/second (MiniLM-L6-v2)
- **Vector Search**: Sub-100ms query latency (Pinecone)
- **LLM Response**: 1-5 seconds (Groq Llama 3.3 70B)
- **Document Processing**: Varies by size (PDF: ~1-2 sec/page)

## Future Enhancement Opportunities

1. **Multi-Index Support**: Separate indexes for different document collections
2. **Advanced Chunking**: Semantic chunking with NLP boundaries
3. **Hybrid Search**: Combine vector and keyword search
4. **Streaming Responses**: Real-time LLM streaming
5. **User Authentication**: Multi-user document isolation
6. **Document Management**: Edit, delete, version control
7. **Advanced Image Processing**: Multi-modal embeddings (CLIP)
