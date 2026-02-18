"""
Text extraction module for TXT, PDF, DOCX, PPTX, and Images.
"""
import pdfplumber
from docx import Document
from typing import Dict
from .pptx_extractor import extract_text_from_pptx
from .image_processor import get_image_processor


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from TXT file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        raise ValueError(f"Error reading TXT file: {str(e)}")


def extract_text_from_pdf(file_path: str) -> Dict[str, any]:
    """Extract text from PDF file with page information."""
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


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from DOCX file."""
    try:
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text
    except Exception as e:
        raise ValueError(f"Error reading DOCX file: {str(e)}")


def extract_text(file_path: str, file_type: str) -> Dict[str, any]:
    """
    Main extraction function that routes to appropriate handler.
    
    Args:
        file_path: Path to the file
        file_type: File extension (txt, pdf, docx, pptx, jpg, jpeg, png, gif, bmp)
    
    Returns:
        Dictionary with extracted text and metadata
    """
    file_type = file_type.lower()
    
    if file_type == "txt":
        text = extract_text_from_txt(file_path)
        return {
            "full_text": text,
            "text_by_page": None
        }
    elif file_type == "pdf":
        return extract_text_from_pdf(file_path)
    elif file_type == "docx":
        text = extract_text_from_docx(file_path)
        return {
            "full_text": text,
            "text_by_page": None
        }
    elif file_type == "pptx":
        return extract_text_from_pptx(file_path)
    elif file_type in ["jpg", "jpeg", "png", "gif", "bmp"]:
        image_processor = get_image_processor()
        return image_processor.process_image(file_path, file_path.split('\\')[-1])
    else:
        raise ValueError(f"Unsupported file type: {file_type}")
