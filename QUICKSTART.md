# Quick Start Guide

## Start Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate    # Windows
pip install -r requirements.txt
python main.py
```

Backend runs on: http://localhost:8000

## Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on: http://localhost:3000

## Test the System

1. Upload a document (TXT, PDF, or DOCX)
2. Wait for processing to complete
3. Ask a question about the document
4. View sources to see retrieved context

## API Keys Required

Add these to `backend/.env`:

- PINECONE_API_KEY
- GEMINI_API_KEY

See README.md for detailed setup instructions.
