"""
PowerPoint (PPTX) text extraction module.
"""
from pptx import Presentation
from typing import Dict, List


def extract_text_from_pptx(file_path: str) -> Dict[str, any]:
    """
    Extract text from PPTX file.
    
    Args:
        file_path: Path to PPTX file
    
    Returns:
        Dictionary with full text and text by slide
    """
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
            "text_by_page": text_by_slide  # Using "page" to match PDF structure
        }
    
    except Exception as e:
        raise ValueError(f"Error reading PPTX file: {str(e)}")
