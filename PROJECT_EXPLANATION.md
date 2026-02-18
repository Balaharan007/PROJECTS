# RAG Document Retrieval Chat - Complete Project Explanation

## Table of Contents

1. [Project Workflow Overview](#project-workflow-overview)
2. [Frontend Implementation](#frontend-implementation)
3. [Backend API Layer](#backend-api-layer)
4. [Document Processing Pipeline](#document-processing-pipeline)
5. [RAG Retrieval System](#rag-retrieval-system)
6. [Module-by-Module Code Explanation](#module-by-module-code-explanation)
7. [Data Structures and Formats](#data-structures-and-formats)
8. [Error Handling and Reliability](#error-handling-and-reliability)

---

## Project Workflow Overview

### Complete End-to-End Flow

```
┌──────────────────────────────────────────────────────────────────┐
│ PHASE 1: DOCUMENT UPLOAD                                         │
├──────────────────────────────────────────────────────────────────┤
│ User Action: Select file in browser                             │
│      ↓                                                           │
│ Frontend: handleFileChange() validates extension                │
│      ↓                                                           │
│ Frontend: handleUpload() creates FormData                       │
│      ↓                                                           │
│ API Call: POST /upload                                          │
│      ↓                                                           │
│ Backend: Saves file to uploads/ directory                       │
│      ↓                                                           │
│ Response: {filename, file_path, success}                        │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│ PHASE 2: DOCUMENT PROCESSING                                     │
├──────────────────────────────────────────────────────────────────┤
│ Frontend: Automatically triggers POST /process                   │
│      ↓                                                           │
│ Backend: extract_text(file_path, file_type)                     │
│      ├─ TXT: Direct file read                                   │
│      ├─ PDF: pdfplumber page-by-page extraction                │
│      ├─ DOCX: python-docx paragraph extraction                 │
│      ├─ PPTX: python-pptx slide-by-slide extraction            │
│      └─ Image: OCR (Tesseract) or Captioning (BLIP)            │
│      ↓                                                           │
│ Returns: {full_text, text_by_page}                             │
│      ↓                                                           │
│ Backend: chunk_document(full_text, file_name)                   │
│      ├─ clean_text(): Remove excess whitespace, normalize       │
│      ├─ create_chunks(): Split with overlap, sentence-aware     │
│      └─ Add metadata: chunk_id, file_name, chunk_index, page    │
│      ↓                                                           │
│ Returns: List of chunk dictionaries                             │
│      ↓                                                           │
│ Backend: embedder.embed_texts(chunk_texts)                      │
│      ├─ Load SentenceTransformer (all-MiniLM-L6-v2)            │
│      ├─ Convert each chunk to 384D vector                       │
│      └─ Return list of embeddings                               │
│      ↓                                                           │
│ Returns: List of 384D embedding vectors                         │
│      ↓                                                           │
│ Backend: pinecone_client.upsert_embeddings(chunks, embeddings)  │
│      ├─ Build vector objects with IDs and metadata              │
│      ├─ Batch upsert (100 vectors at a time)                    │
│      └─ Store in Pinecone index                                 │
│      ↓                                                           │
│ Response: {num_chunks, upserted_count, success}                │
│      ↓                                                           │
│ Frontend: Display success message in chat                       │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│ PHASE 3: QUERY AND RETRIEVAL                                     │
├──────────────────────────────────────────────────────────────────┤
│ User Action: Type question and click Send                       │
│      ↓                                                           │
│ Frontend: handleSendMessage() sends query                       │
│      ↓                                                           │
│ API Call: POST /query {query, top_k: 5}                        │
│      ↓                                                           │
│ Backend: rag_pipeline.retrieve_and_construct_prompt()           │
│      ├─ embedder.embed_query(query) → 384D vector              │
│      ├─ pinecone_client.query(query_vector, top_k=5)           │
│      │   └─ Returns top 5 similar chunks with scores            │
│      └─ construct_rag_prompt(query, context_chunks)            │
│          └─ Formats context with sources and query              │
│      ↓                                                           │
│ Returns: {prompt, context_chunks}                               │
│      ↓                                                           │
│ Backend: groq_client.answer_query(query, context)              │
│      ├─ Build chat message with RAG prompt                      │
│      ├─ Call Groq API (Llama 3.3 70B)                          │
│      ├─ Retry with exponential backoff if rate limited          │
│      └─ Extract answer from response                            │
│      ↓                                                           │
│ Response: {answer, context_chunks, num_chunks, success}        │
│      ↓                                                           │
│ Frontend: Display answer in chat with "View Sources" button     │
└──────────────────────────────────────────────────────────────────┘
```

---

## Frontend Implementation

### File: `frontend/src/App.jsx`

#### State Management

```javascript
// File upload state
const [file, setFile] = useState(null);
const [uploadedFiles, setUploadedFiles] = useState([]);

// Chat state
const [messages, setMessages] = useState([]);
const [inputMessage, setInputMessage] = useState("");

// Loading states
const [isUploading, setIsUploading] = useState(false);
const [isProcessing, setIsProcessing] = useState(false);
const [isQuerying, setIsQuerying] = useState(false);

// UI state
const [error, setError] = useState(null);
const [showContext, setShowContext] = useState(false);
const [currentContext, setCurrentContext] = useState([]);
```

**Logic**: Uses React hooks to manage component state. Each state variable has a specific purpose and is updated through setter functions.

#### File Upload Handler

```javascript
const handleFileChange = (e) => {
  const selectedFile = e.target.files[0];
  if (selectedFile) {
    const fileExt = selectedFile.name.split(".").pop().toLowerCase();
    // Validation: Only allowed extensions
    if (
      ![
        "txt",
        "pdf",
        "docx",
        "pptx",
        "jpg",
        "jpeg",
        "png",
        "gif",
        "bmp",
      ].includes(fileExt)
    ) {
      setError("Only TXT, PDF, DOCX, PPTX, and image files are supported");
      setFile(null);
      return;
    }
    setFile(selectedFile);
    setError(null);
  }
};
```

**Logic**:

1. Extract file from input event
2. Get file extension by splitting filename on "."
3. Validate against allowed extensions
4. Set error or update file state

#### Upload and Process Handler

```javascript
const handleUpload = async () => {
  if (!file) {
    setError("Please select a file first");
    return;
  }

  setIsUploading(true);
  setError(null);

  const formData = new FormData();
  formData.append("file", file);

  try {
    // Step 1: Upload file
    const uploadResponse = await axios.post(
      `${API_BASE_URL}/upload`,
      formData,
      {
        headers: { "Content-Type": "multipart/form-data" },
      },
    );

    if (uploadResponse.data.success) {
      setUploadedFiles([...uploadedFiles, uploadResponse.data.filename]);

      // Step 2: Automatically process the file
      setIsProcessing(true);
      const processResponse = await axios.post(
        `${API_BASE_URL}/process`,
        null,
        { params: { filename: uploadResponse.data.filename } },
      );

      if (processResponse.data.success) {
        // Add success message to chat
        setMessages([
          ...messages,
          {
            type: "system",
            text: `Document "${uploadResponse.data.filename}" uploaded and processed successfully. ${processResponse.data.num_chunks} chunks created and stored.`,
          },
        ]);
        // Reset file input
        setFile(null);
        if (fileInputRef.current) {
          fileInputRef.current.value = "";
        }
      }
    }
  } catch (err) {
    setError(err.response?.data?.detail || "Error uploading/processing file");
  } finally {
    setIsUploading(false);
    setIsProcessing(false);
  }
};
```

**Logic**:

1. Validate file selection
2. Create FormData object for multipart upload
3. Call `/upload` endpoint with file
4. On success, immediately call `/process` endpoint
5. Display system message with processing results
6. Handle errors and reset state

#### Query Handler

```javascript
const handleSendMessage = async (e) => {
  e.preventDefault();

  if (!inputMessage.trim()) return;

  const userMessage = inputMessage.trim();
  setInputMessage("");

  // Add user message to chat immediately
  setMessages([...messages, { type: "user", text: userMessage }]);

  setIsQuerying(true);
  setError(null);

  try {
    const response = await axios.post(`${API_BASE_URL}/query`, {
      query: userMessage,
      top_k: 5,
    });

    if (response.data.success) {
      // Add assistant response to chat
      setMessages((prev) => [
        ...prev,
        {
          type: "assistant",
          text: response.data.answer,
          context: response.data.context_chunks,
          numChunks: response.data.num_chunks,
        },
      ]);
      setCurrentContext(response.data.context_chunks);
    }
  } catch (err) {
    setError(err.response?.data?.detail || "Error querying documents");
    setMessages((prev) => [
      ...prev,
      {
        type: "error",
        text: "Sorry, I encountered an error processing your question.",
      },
    ]);
  } finally {
    setIsQuerying(false);
  }
};
```

**Logic**:

1. Prevent default form submission
2. Validate non-empty message
3. Immediately add user message to chat (optimistic UI)
4. Call `/query` endpoint with query text and top_k=5
5. Add assistant response with context to chat
6. Store context for viewer panel
7. Handle errors with error message in chat

#### Context Viewer

```javascript
const formatContext = (chunks) => {
  return chunks.map((chunk, idx) => (
    <div key={idx} className="context-chunk">
      <div className="context-header">
        <strong>Source {idx + 1}:</strong> {chunk.metadata?.file_name}
        {chunk.metadata?.page_number && ` (Page ${chunk.metadata.page_number})`}
        <span className="context-score">
          Score: {(chunk.score * 100).toFixed(1)}%
        </span>
      </div>
      <div className="context-text">{chunk.metadata?.text}</div>
    </div>
  ));
};
```

**Logic**:

1. Map over context chunks array
2. Display source number, filename, and page number (if available)
3. Show similarity score as percentage
4. Display chunk text content
5. Return array of React components

**Modules Used**:

- **React**: Component framework, hooks (useState, useRef, useEffect)
- **Axios**: HTTP client for API calls
- **CSS**: Styling for components

---

## Backend API Layer

### File: `backend/main.py`

#### FastAPI Application Setup

```python
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="RAG Document Retrieval Chat API",
    description="End-to-end RAG system",
    version="1.0.0"
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Logic**:

- Create FastAPI application with metadata
- Add CORS middleware to allow cross-origin requests from React dev servers
- Configure to allow all methods and headers

**Modules Used**:

- **FastAPI**: Web framework for building APIs
- **CORSMiddleware**: Cross-Origin Resource Sharing handler

#### Upload Endpoint

```python
@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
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
```

**Logic**:

1. Receive file from multipart form data
2. Extract and validate file extension
3. Construct save path in uploads directory
4. Write file to disk using shutil.copyfileobj (efficient for large files)
5. Return success response with file metadata
6. Raise HTTPException on errors

**Modules Used**:

- **UploadFile**: FastAPI's file upload handler
- **shutil**: File operations
- **pathlib**: Path handling

#### Process Endpoint

```python
@app.post("/process")
async def process_document(filename: str):
    file_path = UPLOAD_DIR / filename

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    file_ext = file_path.suffix.lower()[1:]  # Remove dot

    try:
        # Step 1: Extract text
        extraction_result = extract_text(str(file_path), file_ext)
        full_text = extraction_result["full_text"]
        text_by_page = extraction_result.get("text_by_page")

        if not full_text.strip():
            raise HTTPException(status_code=400, detail="No text could be extracted")

        # Step 2: Chunk the document
        chunks = chunk_document(
            full_text=full_text,
            file_name=filename,
            text_by_page=text_by_page,
            chunk_size=600,
            overlap=75
        )

        if not chunks:
            raise HTTPException(status_code=400, detail="No chunks created")

        # Step 3: Generate embeddings
        embedder = get_embedder()
        chunk_texts = [chunk["text"] for chunk in chunks]
        embeddings = embedder.embed_texts(chunk_texts)

        # Step 4: Store in Pinecone
        pinecone_client = get_pinecone_client()
        upsert_result = pinecone_client.upsert_embeddings(chunks, embeddings)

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
        raise HTTPException(status_code=500, detail=f"Error processing: {str(e)}")
```

**Logic**:

1. Verify file exists in uploads directory
2. **Extract**: Call extract_text() to get document text
3. **Chunk**: Call chunk_document() to split into chunks
4. **Embed**: Call embedder.embed_texts() to convert to vectors
5. **Store**: Call pinecone_client.upsert_embeddings() to save
6. Return processing statistics

**Modules Used**:

- **extract_text**: Custom module for text extraction
- **chunk_document**: Custom chunking module
- **get_embedder**: Singleton embedder instance
- **get_pinecone_client**: Singleton Pinecone client

#### Query Endpoint

```python
@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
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
                answer="I couldn't find any relevant information...",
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

        # Sanitize context_chunks for JSON serialization
        sanitized_chunks = []
        for chunk in context_chunks:
            sanitized_chunks.append({
                "id": str(chunk.get("id", "")),
                "score": float(chunk.get("score", 0.0)),
                "metadata": dict(chunk.get("metadata", {}))
            })

        return QueryResponse(
            answer=answer,
            context_chunks=sanitized_chunks,
            num_chunks=len(sanitized_chunks),
            success=True
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error querying: {str(e)}")
```

**Logic**:

1. Receive query and top_k from request
2. **Retrieve**: Call RAG pipeline to get context chunks and prompt
3. Check if context found (handle no results case)
4. **Generate**: Call Groq client to generate answer
5. **Sanitize**: Convert Pinecone objects to JSON-serializable dicts
6. Return response with answer and context

**Modules Used**:

- **Pydantic**: Request/response validation (QueryRequest, QueryResponse)
- **get_rag_pipeline**: Singleton RAG pipeline
- **get_groq_client**: Singleton Groq client

---

## Document Processing Pipeline

### Module 1: Text Extraction

#### File: `backend/app/extract_text.py`

##### TXT Extraction

```python
def extract_text_from_txt(file_path: str) -> str:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        raise ValueError(f"Error reading TXT file: {str(e)}")
```

**Logic**:

- Open file with UTF-8 encoding
- Read entire content
- Return as string
- Handle encoding errors

##### PDF Extraction

```python
def extract_text_from_pdf(file_path: str) -> Dict[str, any]:
    try:
        text_by_page = {}
        full_text = ""

        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text() or ""
                text_by_page[page_num] = page_text
                full_text += page_text + "\n"

        return {
            "full_text": full_text,
            "text_by_page": text_by_page
        }
    except Exception as e:
        raise ValueError(f"Error reading PDF file: {str(e)}")
```

**Logic**:

1. Open PDF with pdfplumber context manager
2. Iterate through pages (enumerate starting at 1)
3. Extract text from each page
4. Store both page-by-page and combined text
5. Return dictionary with both formats

**Module Used**: **pdfplumber** - PDF parsing library

##### DOCX Extraction

```python
def extract_text_from_docx(file_path: str) -> str:
    try:
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text
    except Exception as e:
        raise ValueError(f"Error reading DOCX file: {str(e)}")
```

**Logic**:

1. Open document with python-docx
2. Iterate through all paragraphs
3. Join paragraph texts with newlines
4. Return combined text

**Module Used**: **python-docx** - Word document library

##### Main Router

```python
def extract_text(file_path: str, file_type: str) -> Dict[str, any]:
    file_type = file_type.lower()

    if file_type == "txt":
        text = extract_text_from_txt(file_path)
        return {"full_text": text, "text_by_page": None}
    elif file_type == "pdf":
        return extract_text_from_pdf(file_path)
    elif file_type == "docx":
        text = extract_text_from_docx(file_path)
        return {"full_text": text, "text_by_page": None}
    elif file_type == "pptx":
        return extract_text_from_pptx(file_path)
    elif file_type in ["jpg", "jpeg", "png", "gif", "bmp"]:
        image_processor = get_image_processor()
        return image_processor.process_image(file_path, file_path.split('\\')[-1])
    else:
        raise ValueError(f"Unsupported file type: {file_type}")
```

**Logic**:

- Route to appropriate handler based on file_type
- Normalize return format (full_text, text_by_page)
- Handle images with image_processor
- Raise error for unsupported types

### Module 2: PPTX Extraction

#### File: `backend/app/pptx_extractor.py`

```python
def extract_text_from_pptx(file_path: str) -> Dict[str, any]:
    try:
        prs = Presentation(file_path)

        text_by_slide = {}
        full_text = ""

        for slide_num, slide in enumerate(prs.slides, start=1):
            slide_text = []

            # Extract text from all shapes
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    slide_text.append(shape.text)

                # Extract text from tables
                if shape.has_table:
                    for row in shape.table.rows:
                        for cell in row.cells:
                            slide_text.append(cell.text)

            # Combine slide text
            combined_slide_text = "\n".join(slide_text)
            text_by_slide[slide_num] = combined_slide_text
            full_text += f"\n--- Slide {slide_num} ---\n{combined_slide_text}\n"

        return {
            "full_text": full_text.strip(),
            "text_by_page": text_by_slide
        }
    except Exception as e:
        raise ValueError(f"Error reading PPTX file: {str(e)}")
```

**Logic**:

1. Open presentation with python-pptx
2. Iterate through slides
3. For each slide:
   - Extract text from shapes (text boxes, titles, etc.)
   - Extract text from tables (if present)
4. Combine slide text with slide markers
5. Store both per-slide and combined text

**Module Used**: **python-pptx** - PowerPoint library

### Module 3: Image Processing

#### File: `backend/app/image_processor.py`

##### Text Detection

```python
def has_text(self, image_path: str, threshold: int = 10) -> bool:
    try:
        image = Image.open(image_path)
        # Quick check with PSM 6 for uniform text blocks
        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(image, config=custom_config).strip()
        has_text = len(text) > threshold
        return has_text
    except pytesseract.TesseractNotFoundError:
        print("Tesseract not installed - falling back to BLIP captioning")
        return False
    except Exception as e:
        return False
```

**Logic**:

1. Open image with PIL
2. Run Tesseract with PSM 6 (uniform text block detection)
3. Count extracted characters
4. Return True if > threshold (10 chars)
5. Fallback to False if Tesseract not installed

**PSM Modes**:

- **PSM 6**: Assume single uniform block of text (good for documents)
- **PSM 11**: Sparse text detection (used as fallback)

**Module Used**: **pytesseract** - Tesseract OCR wrapper

##### OCR Extraction

```python
def extract_text_ocr(self, image_path: str) -> str:
    try:
        image = Image.open(image_path)

        # Try PSM 6 first (uniform block)
        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(image, config=custom_config)

        # If minimal text, try PSM 11 (sparse text)
        if len(text.strip()) < 20:
            custom_config = r'--oem 3 --psm 11'
            text = pytesseract.image_to_string(image, config=custom_config)

        return text.strip()
    except Exception as e:
        raise ValueError(f"Error extracting text: {str(e)}")
```

**Logic**:

1. Open image
2. Try PSM 6 configuration first
3. If result < 20 chars, retry with PSM 11
4. Return best result

**Module Used**: **pytesseract** - OCR engine

##### Image Captioning

```python
def generate_caption(self, image_path: str) -> str:
    try:
        self._load_blip()  # Lazy load model

        image = Image.open(image_path).convert('RGB')

        # Process image
        inputs = self.blip_processor(image, return_tensors="pt")

        # Generate caption
        out = self.blip_model.generate(**inputs, max_length=50)
        caption = self.blip_processor.decode(out[0], skip_special_tokens=True)

        return caption
    except Exception as e:
        raise ValueError(f"Error generating caption: {str(e)}")
```

**Logic**:

1. Lazy load BLIP model (only when needed)
2. Open and convert image to RGB
3. Preprocess image with BLIP processor
4. Generate caption with model (max 50 tokens)
5. Decode output to text
6. Return caption

**Modules Used**:

- **transformers**: Hugging Face library
- **BlipProcessor**: Image preprocessing
- **BlipForConditionalGeneration**: Caption generation model

##### Main Processing Logic

```python
def process_image(self, image_path: str, file_name: str) -> Dict[str, any]:
    # Check if image has text
    if self.has_text(image_path):
        text = self.extract_text_ocr(image_path)
        method = "ocr"
    else:
        text = self.generate_caption(image_path)
        method = "caption"

    return {
        "full_text": f"[Image: {file_name}]\n{text}",
        "text_by_page": None,
        "method": method,
        "file_name": file_name
    }
```

**Logic**:

1. Determine if image has text
2. If yes: Use OCR
3. If no: Use captioning
4. Format output with image marker
5. Return with method used

### Module 4: Text Chunking

#### File: `backend/app/chunker.py`

##### Text Cleaning

```python
def clean_text(text: str) -> str:
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)

    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,!?;:()\-\']', '', text)

    # Strip leading/trailing whitespace
    text = text.strip()

    return text
```

**Logic**:

1. Collapse multiple whitespace to single space (regex `\s+`)
2. Remove special characters except basic punctuation
3. Strip edges
4. Return normalized text

**Module Used**: **re** - Regular expressions

##### Chunk Creation

```python
def create_chunks(
    text: str,
    chunk_size: int = 600,
    overlap: int = 75,
    file_name: str = "",
    text_by_page: Dict[int, str] = None
) -> List[Dict[str, any]]:
    cleaned_text = clean_text(text)

    chunks = []
    start = 0
    chunk_id = 0

    while start < len(cleaned_text):
        end = start + chunk_size
        chunk_text = cleaned_text[start:end]

        # Try to break at sentence boundary
        if end < len(cleaned_text):
            last_period = chunk_text.rfind('.')
            last_question = chunk_text.rfind('?')
            last_exclamation = chunk_text.rfind('!')

            break_point = max(last_period, last_question, last_exclamation)

            # Only break if past halfway point
            if break_point > chunk_size * 0.5:
                chunk_text = chunk_text[:break_point + 1]
                end = start + break_point + 1

        # Determine page number
        page_number = None
        if text_by_page:
            char_count = 0
            for page_num, page_text in sorted(text_by_page.items()):
                char_count += len(clean_text(page_text))
                if start < char_count:
                    page_number = page_num
                    break

        # Create chunk with metadata
        chunk = {
            "chunk_id": f"{file_name}_chunk_{chunk_id}",
            "file_name": file_name,
            "chunk_index": chunk_id,
            "text": chunk_text.strip(),
            "page_number": page_number
        }

        chunks.append(chunk)

        # Move to next chunk with overlap
        start = end - overlap
        chunk_id += 1

    return chunks
```

**Logic**:

1. Clean text first
2. Loop through text with sliding window
3. For each window:
   - Set initial end point (start + chunk_size)
   - Look for sentence boundary (., ?, !)
   - If found after halfway point, break there
   - Determine page number by tracking character count
   - Create chunk dictionary with metadata
4. Move window forward by (chunk_size - overlap)
5. Return list of chunks

**Key Insight**: Overlap ensures context continuity across chunks

### Module 5: Embeddings

#### File: `backend/app/embedder.py`

```python
class Embedder:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self.dimension = 384

    def embed_text(self, text: str) -> List[float]:
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        return self.embed_text(query)
```

**Logic**:

1. Initialize SentenceTransformer with model name
2. **embed_text**: Encode single text to 384D vector
3. **embed_texts**: Batch encode multiple texts (more efficient)
4. **embed_query**: Alias for embed_text (semantic clarity)
5. Convert numpy arrays to lists for JSON serialization

**Model**: all-MiniLM-L6-v2

- Size: ~90MB
- Dimension: 384
- Speed: ~1000 sentences/second on CPU
- Use case: Semantic similarity search

**Module Used**: **sentence-transformers** - Embedding library

---

## RAG Retrieval System

### Module 6: Pinecone Client

#### File: `backend/app/pinecone_client.py`

##### Initialization

```python
class PineconeClient:
    def __init__(self, api_key: str, index_name: str = "rag-knowledge-base",
                 dimension: int = 384, metric: str = "cosine"):
        self.api_key = api_key
        self.index_name = index_name
        self.dimension = dimension
        self.metric = metric

        self.pc = Pinecone(api_key=api_key)
        self._setup_index()
```

**Logic**:

1. Store configuration
2. Initialize Pinecone client with API key
3. Setup index (create if doesn't exist)

##### Index Setup

```python
def _setup_index(self):
    existing_indexes = [index.name for index in self.pc.list_indexes()]

    if self.index_name not in existing_indexes:
        self.pc.create_index(
            name=self.index_name,
            dimension=self.dimension,
            metric=self.metric,
            spec=ServerlessSpec(cloud="aws", region="us-east-1")
        )
        # Wait for index to be ready
        while not self.pc.describe_index(self.index_name).status['ready']:
            time.sleep(1)

    self.index = self.pc.Index(self.index_name)
```

**Logic**:

1. List existing indexes
2. If index doesn't exist:
   - Create with specified dimension and metric
   - Use Serverless spec (auto-scaling)
   - Wait for ready status
3. Connect to index

**Metric**: Cosine similarity (good for normalized embeddings)

##### Upsert Embeddings

```python
def upsert_embeddings(self, chunks: List[Dict], embeddings: List[List[float]]):
    vectors = []

    for chunk, embedding in zip(chunks, embeddings):
        metadata = {
            "file_name": chunk["file_name"],
            "chunk_index": chunk["chunk_index"],
            "text": chunk["text"]
        }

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
```

**Logic**:

1. Iterate through chunks and embeddings together (zip)
2. Build metadata dictionary (only non-null values)
3. Create vector object with:
   - id: unique chunk identifier
   - values: 384D embedding
   - metadata: searchable/returnable data
4. Batch upsert (100 vectors at a time)
5. Return statistics

**Batching**: Improves throughput for large uploads

##### Query

```python
def query(self, query_embedding: List[float], top_k: int = 5,
          include_metadata: bool = True):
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
```

**Logic**:

1. Query index with vector and top_k
2. Pinecone returns nearest neighbors by cosine similarity
3. Convert results to dictionaries
4. Return list of matches with scores and metadata

**Module Used**: **pinecone-client** - Vector database SDK

### Module 7: RAG Pipeline

#### File: `backend/app/rag_pipeline.py`

##### Context Retrieval

```python
def retrieve_context(self, query: str, top_k: int = 5):
    # Convert query to embedding
    query_embedding = self.embedder.embed_query(query)

    # Query Pinecone
    matches = self.pinecone_client.query(
        query_embedding=query_embedding,
        top_k=top_k,
        include_metadata=True
    )

    return matches
```

**Logic**:

1. Embed query using same model as documents
2. Query Pinecone with query vector
3. Get top_k most similar chunks
4. Return matches with scores and metadata

##### Prompt Construction

```python
def construct_rag_prompt(self, query: str, context_chunks: List[Dict]):
    context_texts = []
    for i, chunk in enumerate(context_chunks, start=1):
        metadata = chunk.get("metadata", {})
        text = metadata.get("text", "")
        file_name = metadata.get("file_name", "Unknown")
        page_number = metadata.get("page_number")

        chunk_header = f"[Source {i}: {file_name}"
        if page_number:
            chunk_header += f", Page {page_number}"
        chunk_header += "]"

        context_texts.append(f"{chunk_header}\n{text}")

    context_section = "\n\n".join(context_texts)

    prompt = f"""Use the following context to answer the user's question.

CONTEXT:
{context_section}

QUESTION:
{query}

Please provide a clear and accurate answer based on the context provided.
If the context doesn't contain enough information to answer the question, please say so."""

    return prompt
```

**Logic**:

1. Iterate through context chunks
2. Extract metadata (text, file_name, page_number)
3. Format each chunk with source attribution
4. Combine all chunks into context section
5. Build final prompt with:
   - Instruction
   - Context section
   - Question
   - Guidance for handling insufficient context
6. Return formatted prompt

**Purpose**: Creates structured prompt for LLM with all necessary context

##### Complete Pipeline

```python
def retrieve_and_construct_prompt(self, query: str, top_k: int = 5):
    # Retrieve context
    context_chunks = self.retrieve_context(query, top_k)

    # Construct prompt
    prompt = self.construct_rag_prompt(query, context_chunks)

    return {
        "prompt": prompt,
        "context_chunks": context_chunks,
        "num_chunks": len(context_chunks)
    }
```

**Logic**:

1. Call retrieve_context to get relevant chunks
2. Call construct_rag_prompt to format prompt
3. Return both prompt and raw chunks (for frontend display)

### Module 8: LLM Client

#### File: `backend/app/llm_client.py`

##### Response Generation

```python
def generate_response(self, prompt: str, temperature: float = 0.7,
                     max_tokens: int = 2048, max_retries: int = 3):
    last_error = None

    for attempt in range(max_retries):
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )

            answer = response.choices[0].message.content

            return {
                "answer": answer,
                "model": self.model_name,
                "success": True
            }

        except Exception as e:
            last_error = e
            error_str = str(e).lower()

            # Check for rate limit
            if "429" in error_str or "quota" in error_str or "rate" in error_str:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    time.sleep(wait_time)
                    continue
                else:
                    return {
                        "answer": "API quota exceeded. Please try again later.",
                        "model": self.model_name,
                        "success": False,
                        "error": str(e)
                    }
            else:
                break  # Don't retry other errors

    return {
        "answer": f"Error generating response: {str(last_error)}",
        "model": self.model_name,
        "success": False,
        "error": str(last_error)
    }
```

**Logic**:

1. Retry loop (max 3 attempts)
2. Call Groq API with:
   - Model: llama-3.3-70b-versatile
   - Messages: User prompt
   - Temperature: Controls randomness (0.7 = balanced)
   - Max tokens: Response length limit
3. Extract answer from response
4. On error:
   - Check if rate limit (429, quota, rate keywords)
   - If rate limit and retries left: exponential backoff (2^attempt seconds)
   - If other error: don't retry
5. Return structured response

**Modules Used**: **groq** - Groq API client

**Exponential Backoff**:

- Attempt 1: Wait 1 second (2^0)
- Attempt 2: Wait 2 seconds (2^1)
- Attempt 3: Wait 4 seconds (2^2)

---

## Data Structures and Formats

### Chunk Dictionary

```python
{
    "chunk_id": "document.pdf_chunk_0",
    "file_name": "document.pdf",
    "chunk_index": 0,
    "text": "This is the chunk text...",
    "page_number": 3  # Optional, only for PDF/PPTX
}
```

### Embedding Vector

```python
[0.123, -0.456, 0.789, ..., 0.234]  # 384 floats
```

### Pinecone Vector Object

```python
{
    "id": "document.pdf_chunk_0",
    "values": [0.123, -0.456, ...],  # 384D
    "metadata": {
        "file_name": "document.pdf",
        "chunk_index": 0,
        "text": "This is the chunk text...",
        "page_number": 3
    }
}
```

### Pinecone Query Result

```python
{
    "id": "document.pdf_chunk_0",
    "score": 0.8523,  # Cosine similarity (0-1)
    "metadata": {
        "file_name": "document.pdf",
        "chunk_index": 0,
        "text": "This is the chunk text...",
        "page_number": 3
    }
}
```

### RAG Prompt Format

```
Use the following context to answer the user's question.

CONTEXT:
[Source 1: document.pdf, Page 3]
This is the first relevant chunk...

[Source 2: document.pdf, Page 5]
This is the second relevant chunk...

QUESTION:
What is the main topic discussed?

Please provide a clear and accurate answer based on the context provided.
If the context doesn't contain enough information to answer the question, please say so.
```

---

## Error Handling and Reliability

### Frontend Error Handling

1. **File Validation**: Check extensions before upload
2. **Empty Input**: Prevent empty queries
3. **API Errors**: Display user-friendly error messages
4. **Loading States**: Show spinners during async operations

### Backend Error Handling

1. **File Not Found**: HTTP 404 with descriptive message
2. **Invalid File Type**: HTTP 400 with allowed types
3. **Processing Errors**: HTTP 500 with sanitized error details
4. **Empty Extraction**: HTTP 400 if no text extracted

### Retry Mechanisms

1. **LLM Rate Limits**: 3 retries with exponential backoff
2. **Pinecone Failures**: Not implemented (Pinecone is reliable)

### Graceful Degradation

1. **No Context Found**: Return helpful message instead of error
2. **Tesseract Missing**: Fallback to BLIP captioning
3. **BLIP Lazy Loading**: Only load when needed (saves memory)

---

## Summary of All Modules

| Module           | File               | Purpose                 | Key Dependencies                     |
| ---------------- | ------------------ | ----------------------- | ------------------------------------ |
| Frontend         | App.jsx            | User interface          | React, Axios                         |
| API Server       | main.py            | REST endpoints          | FastAPI, Uvicorn                     |
| Text Extraction  | extract_text.py    | Document parsing        | pdfplumber, python-docx, python-pptx |
| PPTX Extraction  | pptx_extractor.py  | PowerPoint processing   | python-pptx                          |
| Image Processing | image_processor.py | OCR and captioning      | pytesseract, transformers, BLIP      |
| Text Chunking    | chunker.py         | Document segmentation   | re (regex)                           |
| Embeddings       | embedder.py        | Vector conversion       | sentence-transformers                |
| Vector Database  | pinecone_client.py | Storage and search      | pinecone-client                      |
| RAG Pipeline     | rag_pipeline.py    | Retrieval orchestration | embedder, pinecone_client            |
| LLM Client       | llm_client.py      | Answer generation       | groq                                 |

---

## Conclusion

This RAG system demonstrates a complete end-to-end implementation of:

- **Multi-format document processing**
- **Vector embeddings and similarity search**
- **Retrieval augmented generation**
- **Modern web application architecture**

Each module has a specific responsibility and works together to provide accurate, source-attributed answers to user questions about their documents.
