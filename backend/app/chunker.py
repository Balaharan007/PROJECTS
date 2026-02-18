"""
Text chunking module with cleaning and overlap logic.
"""
import re
from typing import List, Dict


def clean_text(text: str) -> str:
    """
    Clean and normalize text.
    
    Args:
        text: Raw text string
    
    Returns:
        Cleaned text
    """
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,!?;:()\-\']', '', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def create_chunks(
    text: str,
    chunk_size: int = 600,
    overlap: int = 75,
    file_name: str = "",
    text_by_page: Dict[int, str] = None
) -> List[Dict[str, any]]:
    """
    Split text into overlapping chunks with metadata.
    
    Args:
        text: Full text to chunk
        chunk_size: Target size of each chunk in characters
        overlap: Number of characters to overlap between chunks
        file_name: Name of source file
        text_by_page: Optional dictionary mapping page numbers to text
    
    Returns:
        List of chunk dictionaries with metadata
    """
    # Clean the text
    cleaned_text = clean_text(text)
    
    chunks = []
    start = 0
    chunk_id = 0
    
    while start < len(cleaned_text):
        end = start + chunk_size
        chunk_text = cleaned_text[start:end]
        
        # Try to break at sentence boundary if not at the end
        if end < len(cleaned_text):
            # Look for sentence endings
            last_period = chunk_text.rfind('.')
            last_question = chunk_text.rfind('?')
            last_exclamation = chunk_text.rfind('!')
            
            break_point = max(last_period, last_question, last_exclamation)
            
            if break_point > chunk_size * 0.5:  # Only break if we're past halfway
                chunk_text = chunk_text[:break_point + 1]
                end = start + break_point + 1
        
        # Determine page number if PDF
        page_number = None
        if text_by_page:
            # Find which page this chunk belongs to
            char_count = 0
            for page_num, page_text in sorted(text_by_page.items()):
                char_count += len(clean_text(page_text))
                if start < char_count:
                    page_number = page_num
                    break
        
        # Create chunk metadata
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


def chunk_document(
    full_text: str,
    file_name: str,
    text_by_page: Dict[int, str] = None,
    chunk_size: int = 600,
    overlap: int = 75
) -> List[Dict[str, any]]:
    """
    Main chunking function.
    
    Args:
        full_text: Complete document text
        file_name: Name of the source file
        text_by_page: Optional page-level text for PDFs
        chunk_size: Target chunk size
        overlap: Overlap between chunks
    
    Returns:
        List of chunks with metadata
    """
    return create_chunks(
        text=full_text,
        chunk_size=chunk_size,
        overlap=overlap,
        file_name=file_name,
        text_by_page=text_by_page
    )
