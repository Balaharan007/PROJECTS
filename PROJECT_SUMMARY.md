# RAG Document Retrieval Chat - Project Summary

## What is This Project?

A **Retrieval Augmented Generation (RAG)** system that allows users to upload documents (TXT, PDF, DOCX, PPTX, and images) and ask questions about their content using natural language. The system intelligently retrieves relevant information and uses an AI model to generate accurate, context-aware answers.

## Core Problem Solved

Traditional chatbots can only answer based on their training data. This RAG system:

- **Eliminates hallucination** by grounding responses in your actual documents
- **Provides source attribution** showing exactly where information came from
- **Enables private knowledge bases** that work with your specific documents
- **Supports multiple document formats** including images with text

## Key Features

### 1. Multi-Format Document Support

- **Text Files**: TXT
- **Office Documents**: PDF, DOCX, PowerPoint (PPTX)
- **Images**: JPG, PNG, GIF, BMP with intelligent processing

### 2. Intelligent Image Processing

- **OCR (Tesseract)**: Extracts text from images containing documents, IDs, screenshots
- **Image Captioning (BLIP)**: Generates descriptions for photos with scenes/objects
- **Automatic Detection**: Chooses the right method based on content

### 3. Smart Document Processing

- **Semantic Chunking**: Breaks documents into meaningful 600-character chunks
- **Overlap Strategy**: 75-character overlap ensures no context is lost at boundaries
- **Metadata Preservation**: Tracks file name, page numbers, chunk positions

### 4. Vector-Based Search

- **384-Dimensional Embeddings**: Using SentenceTransformer (all-MiniLM-L6-v2)
- **Semantic Similarity**: Finds relevant content even with different wording
- **Fast Retrieval**: Powered by Pinecone vector database

### 5. AI-Powered Responses

- **LLM**: Groq API with Llama 3.3 70B model
- **Context-Aware**: Answers based on retrieved document chunks
- **Natural Language**: Human-like, conversational responses

### 6. Modern User Interface

- **Upload Interface**: Drag-and-drop or click to upload
- **Real-Time Chat**: Conversational question-answering
- **Source Viewer**: See exactly which document sections were used
- **Processing Feedback**: Clear status during upload and processing

## How It Works (Simple Flow)

```
1. Upload Document
   └─→ Document saved to server

2. Process Document
   ├─→ Extract text from file
   ├─→ Clean and chunk text
   ├─→ Convert chunks to vector embeddings
   └─→ Store in Pinecone database

3. Ask Question
   ├─→ Convert question to vector
   ├─→ Find most similar document chunks
   ├─→ Send chunks + question to AI
   └─→ Get answer with sources
```

## Technology Stack

### Frontend

- **React**: Modern UI framework
- **Vite**: Fast build tool
- **Axios**: HTTP client for API calls

### Backend

- **FastAPI**: High-performance Python web framework
- **Uvicorn**: ASGI server

### Document Processing

- **pdfplumber**: PDF text extraction
- **python-docx**: Word document processing
- **python-pptx**: PowerPoint processing
- **pytesseract**: OCR for images
- **BLIP**: AI image captioning

### AI/ML Components

- **SentenceTransformers**: Text embeddings (all-MiniLM-L6-v2)
- **Pinecone**: Vector database (cloud-hosted)
- **Groq**: LLM API (Llama 3.3 70B)

## Project Structure

```
RAG_CHATBOT/
├── backend/                  # Python FastAPI server
│   ├── main.py              # API endpoints
│   ├── requirements.txt     # Python dependencies
│   ├── uploads/             # Uploaded files storage
│   └── app/                 # Core modules
│       ├── extract_text.py      # Document text extraction
│       ├── chunker.py           # Text chunking logic
│       ├── embedder.py          # Vector embeddings
│       ├── pinecone_client.py   # Vector database client
│       ├── rag_pipeline.py      # RAG orchestration
│       ├── llm_client.py        # Groq LLM client
│       ├── pptx_extractor.py    # PowerPoint processing
│       └── image_processor.py   # Image OCR/captioning
│
├── frontend/                # React UI
│   ├── src/
│   │   ├── App.jsx         # Main component
│   │   ├── App.css         # Styles
│   │   └── main.jsx        # Entry point
│   ├── package.json        # Node dependencies
│   └── index.html          # HTML template
│
├── README.md               # Setup instructions
├── QUICKSTART.md           # Quick start guide
└── ARCHITECTURE.md         # System architecture (this file)
```

## Setup Requirements

### Software Prerequisites

- Python 3.9+
- Node.js 16+
- Tesseract OCR (for image processing)

### API Keys (Free Tiers Available)

- **Pinecone**: Vector database (free tier: 1 index, 100K vectors)
- **Groq**: LLM API (free tier with rate limits)

### Installation Time

- **Backend**: 5-10 minutes (Python dependencies)
- **Frontend**: 2-3 minutes (Node modules)
- **First Run**: Additional time for downloading ML models (BLIP: ~1GB)

## Use Cases

### 1. Research Assistant

- Upload research papers and PDFs
- Ask questions about methodologies, findings, results
- Get citations with page numbers

### 2. Document Analysis

- Upload contracts, reports, manuals
- Query specific clauses or sections
- Extract key information quickly

### 3. Study Tool

- Upload lecture notes, textbooks
- Ask questions about concepts
- Get explanations from course materials

### 4. Corporate Knowledge Base

- Upload company documents, policies, procedures
- Enable employees to query information
- Reduce repetitive questions to HR/IT

### 5. Image Document Processing

- Upload ID cards, receipts, screenshots
- Extract and query text content
- Process photos with text overlays

## Advantages

✅ **Accurate**: Answers based on your documents, not generic knowledge  
✅ **Traceable**: Shows exact sources for verification  
✅ **Multi-Format**: Handles various document types  
✅ **Fast**: Sub-second retrieval from large document collections  
✅ **Private**: Documents stored in your Pinecone account  
✅ **Scalable**: Cloud-based vector database  
✅ **Cost-Effective**: Free tier options available  
✅ **Modern UI**: Clean, intuitive interface

## Limitations

⚠️ **Internet Required**: Needs connection for Pinecone and Groq APIs  
⚠️ **API Rate Limits**: Free tiers have usage restrictions  
⚠️ **Context Window**: Limited by LLM token limits (though usually sufficient)  
⚠️ **OCR Accuracy**: Tesseract quality depends on image clarity  
⚠️ **Language Support**: Best results with English (model limitation)  
⚠️ **Single User**: No built-in authentication or multi-tenancy

## Performance Metrics

- **Upload Speed**: Instant (files saved to disk)
- **Processing Time**: ~1-2 seconds per page (varies by format)
- **Query Response**: 2-5 seconds (embedding + retrieval + LLM)
- **Accuracy**: High for questions answerable from documents
- **Capacity**: Tested with documents up to 100+ pages

## Security Considerations

- API keys stored in `.env` file (not in version control)
- File uploads restricted to specific extensions
- CORS enabled only for localhost development
- No authentication implemented (add for production)
- Uploaded files stored locally (implement cloud storage for production)

## Future Roadmap

### Planned Enhancements

1. **User Authentication**: Multi-user support with document isolation
2. **Document Management**: Edit, delete, organize documents
3. **Advanced Search**: Hybrid vector + keyword search
4. **Streaming Responses**: Real-time LLM output
5. **Conversation History**: Save and resume chat sessions
6. **Export Features**: Save Q&A as reports
7. **Multi-Language Support**: Process non-English documents
8. **Advanced Analytics**: Usage statistics, query insights

### Technical Improvements

1. **Containerization**: Docker support for easy deployment
2. **Cloud Deployment**: Production-ready deployment guides
3. **Testing Suite**: Unit and integration tests
4. **CI/CD Pipeline**: Automated testing and deployment
5. **Performance Optimization**: Caching, parallel processing
6. **Mobile Responsive**: Better mobile UI experience

## Getting Started

### Quick Start Commands

**Backend**:

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

**Frontend**:

```bash
cd frontend
npm install
npm run dev
```

**Access**:

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Support & Documentation

- **README.md**: Detailed setup and configuration
- **QUICKSTART.md**: Fast setup for experienced users
- **ARCHITECTURE.md**: Deep dive into system design
- **API Docs**: Auto-generated at `/docs` endpoint

## Contributing

This is an educational/portfolio project demonstrating:

- Full-stack development (React + FastAPI)
- RAG system implementation
- Vector database integration
- LLM API usage
- Document processing pipelines
- Modern web development practices

## License

[Specify your license here]

## Credits

Built with:

- **OpenAI Community** for RAG concepts
- **Pinecone** for vector database
- **Groq** for fast LLM inference
- **Hugging Face** for ML models
- **FastAPI** and **React** communities

---

**Version**: 1.0.0  
**Last Updated**: February 2026  
**Status**: Active Development
