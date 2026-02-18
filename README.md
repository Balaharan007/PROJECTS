# RAG Document Retrieval Chat Application

A complete end-to-end Retrieval Augmented Generation (RAG) system for document-based question answering. Upload TXT, PDF, DOCX, PPTX files and images, then ask questions about their content using natural language.

## Features

- **Document Support**: TXT, PDF, DOCX, PPTX files and images (JPG, PNG, GIF, BMP)
- **Intelligent Image Processing**:
  - OCR (Tesseract) for images containing text
  - BLIP image captioning for images with objects/scenes
  - Automatic detection to choose the right method
- **Intelligent Chunking**: Semantic text chunking with overlap
- **Vector Embeddings**: SentenceTransformer (all-MiniLM-L6-v2) with 384D embeddings
- **Vector Database**: Pinecone for fast similarity search
- **AI-Powered Responses**: Groq API with Llama 3.3 70B for natural language generation
- **Modern UI**: React.js frontend with real-time chat interface

## Architecture

```
┌─────────────────┐
│  React Frontend │
│   (Port 3000)   │
└────────┬────────┘
         │ REST API
         ▼
┌─────────────────┐
│  FastAPI Backend│
│   (Port 8000)   │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌─────────┐ ┌──────────┐
│ Pinecone│ │   Groq   │
│ Vector  │ │  Llama   │
│   DB    │ │ 3.3 70B  │
└─────────┘ └──────────┘
```

## Technology Stack

### Backend

- **FastAPI**: Modern Python web framework
- **SentenceTransformers**: Embedding generation
- **Pinecone**: Vector database
- **Groq API**: LLM for response generation (Llama 3.3 70B)
- **pdfplumber**: PDF text extraction
- **python-docx**: DOCX text extraction
- **python-pptx**: PowerPoint text extraction
- **pytesseract**: OCR for images with text
- **transformers + BLIP**: Image captioning for visual content

### Frontend

- **React.js**: UI framework
- **Vite**: Build tool
- **Axios**: HTTP client

## Project Structure

```
chatbot/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── extract_text.py      # Document text extraction
│   │   ├── chunker.py            # Text chunking logic
│   │   ├── embedder.py           # Embedding generation
│   │   ├── pinecone_client.py    # Pinecone operations
│   │   ├── rag_pipeline.py       # RAG retrieval pipeline
│   │   └── llm_client.py         # Groq LLM client
│   ├── uploads/                  # Uploaded documents
│   ├── main.py                   # FastAPI application
│   ├── requirements.txt          # Python dependencies
│   ├── .env                      # Environment variables
│   └── .env.example              # Environment template
├── frontend/
│   ├── src/
│   │   ├── App.jsx               # Main React component
│   │   ├── App.css               # Styling
│   │   ├── main.jsx              # React entry point
│   │   └── index.css             # Global styles
│   ├── index.html                # HTML template
│   ├── package.json              # Node dependencies
│   └── vite.config.js            # Vite configuration
└── README.md                     # This file
```

## Installation & Setup

### Prerequisites

- Python 3.9 or higher
- Node.js 16 or higher
- Pinecone account and API key
- Groq account with API access (free tier available)

### Backend Setup

1. **Navigate to backend directory**:

   ```bash
   cd backend
   ```

2. **Create virtual environment**:

   ```bash
   python -m venv venv
   ```

3. **Activate virtual environment**:

   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

5. **Configure environment variables**:

   - Copy `.env.example` to `.env`
   - Add your API keys:
     ```env
     PINECONE_API_KEY=your_pinecone_api_key
     PINECONE_INDEX_NAME=rag-knowledge-base
     GROQ_API_KEY=your_groq_api_key
     EMBEDDING_MODEL=all-MiniLM-L6-v2
     EMBED_DIM=384
     ```

6. **Run the backend**:

   ```bash
   python main.py
   ```

   The API will be available at `http://localhost:8000`

### Frontend Setup

1. **Navigate to frontend directory**:

   ```bash
   cd frontend
   ```

2. **Install dependencies**:

   ```bash
   npm install
   ```

3. **Start development server**:

   ```bash
   npm run dev
   ```

   The application will open at `http://localhost:3000`

## Usage

### 1. Upload Documents

- Click "Choose File" and select a TXT, PDF, or DOCX file
- Click "Upload & Process"
- The system will:
  - Extract text from the document
  - Split into semantic chunks
  - Generate 384D embeddings
  - Store in Pinecone vector database

### 2. Ask Questions

- Type your question in the chat input
- Press "Send" or hit Enter
- The system will:
  - Convert your query to an embedding
  - Retrieve top 5 relevant chunks from Pinecone
  - Construct a RAG prompt with context
  - Generate an answer using Groq API (Llama 3.3 70B)

### 3. View Sources

- Click "View Sources" on any assistant response
- See the retrieved document chunks used to generate the answer
- View relevance scores and source information

## API Endpoints

### `GET /`

Root endpoint with API information

### `GET /health`

Health check and Pinecone connection status

### `POST /upload`

Upload a document file

**Request**: `multipart/form-data` with file
**Response**:

```json
{
  "message": "File uploaded successfully",
  "filename": "document.pdf",
  "file_type": "pdf",
  "success": true
}
```

### `POST /process`

Process uploaded document (extract, chunk, embed, store)

**Query Parameters**: `filename`
**Response**:

```json
{
  "message": "Document processed successfully",
  "filename": "document.pdf",
  "num_chunks": 25,
  "num_embeddings": 25,
  "upserted_count": 25,
  "success": true
}
```

### `POST /query`

Query the knowledge base

**Request Body**:

```json
{
  "query": "What is this document about?",
  "top_k": 5
}
```

**Response**:

```json
{
  "answer": "Based on the document...",
  "context_chunks": [...],
  "num_chunks": 5,
  "success": true
}
```

### `DELETE /clear`

Clear all vectors from Pinecone index

## Configuration

### Chunking Parameters

Edit in `backend/main.py`:

```python
chunks = chunk_document(
    full_text=full_text,
    file_name=filename,
    text_by_page=text_by_page,
    chunk_size=600,      # Characters per chunk
    overlap=75           # Overlap between chunks
)
```

### Retrieval Parameters

Edit in RAG query:

```python
rag_result = rag_pipeline.retrieve_and_construct_prompt(
    query=request.query,
    top_k=5  # Number of chunks to retrieve
)
```

### Groq Parameters

Edit in `backend/app/llm_client.py`:

```python
response = self.client.chat.completions.create(
    model="llama-3.1-70b-versatile",
    temperature=0.7,        # Creativity (0-1)
    max_tokens=2048         # Max response length
)
```

## Pinecone Index Configuration

The system automatically creates a Pinecone index with:

- **Name**: `rag-knowledge-base`
- **Dimension**: 384 (matches MiniLM-L6-v2)
- **Metric**: cosine similarity
- **Cloud**: AWS
- **Region**: us-east-1

## Troubleshooting

### Backend won't start

- Verify all API keys are set in `.env`
- Check Python version (3.9+)
- Ensure all dependencies are installed
- Check if port 8000 is available

### Frontend won't connect

- Ensure backend is running on port 8000
- Check CORS configuration in `main.py`
- Verify frontend is running on port 3000

### File upload fails

- Check file extension (only .txt, .pdf, .docx)
- Verify file size is reasonable
- Check uploads directory permissions

### No results from queries

- Ensure documents are processed successfully
- Check Pinecone index has vectors (use `/health` endpoint)
- Verify embeddings are being generated

### Groq API errors

- Verify API key is valid
- Check API quota/limits (free tier has generous limits)
- Ensure network connectivity
- Check for rate limiting errors

## API Keys

You need the following API keys:

1. **Pinecone**: https://www.pinecone.io/

   - Sign up for free tier
   - Create API key in dashboard
   - Use serverless (AWS us-east-1)

2. **Groq**: https://console.groq.com/

   - Sign up for free account
   - Create API key
   - Free tier includes generous rate limits

3. **HuggingFace** (optional): https://huggingface.co/
   - Only needed if model downloads require authentication

## Development

### Adding New Document Types

1. Add parser in `extract_text.py`
2. Update `ALLOWED_EXTENSIONS` in `main.py`
3. Update frontend file input accept attribute

### Customizing Embedding Model

1. Change model in `backend/app/embedder.py`
2. Update `EMBED_DIM` in `.env`
3. Recreate Pinecone index with new dimension

### Changing LLM Provider

1. Create new client in `backend/app/`
2. Update imports in `main.py`
3. Replace Groq calls with new provider
4. Update requirements.txt with new SDK

## Performance Tips

- **Batch Processing**: Process multiple files before querying
- **Chunk Size**: Balance between granularity (smaller) and context (larger)
- **Top-k**: Start with 3-5, increase for complex queries
- **Temperature**: Lower (0.3-0.5) for factual, higher (0.7-0.9) for creative

## Security Notes

- Never commit `.env` file to version control
- Use environment variables for all API keys
- Validate file uploads server-side
- Implement rate limiting for production
- Add authentication for public deployment

## License

This project is provided as-is for educational and development purposes.

## Support

For issues, questions, or contributions:

- Check existing documentation
- Review API endpoint responses
- Verify environment configuration
- Test with simple documents first

## Future Enhancements

- [ ] Multiple document format support
- [ ] Chat history persistence
- [ ] User authentication
- [ ] Document management (delete, update)
- [ ] Advanced filters and search
- [ ] Export conversation history
- [ ] Multi-language support
- [ ] Custom embedding models
- [ ] Response streaming
- [ ] File preview in UI
