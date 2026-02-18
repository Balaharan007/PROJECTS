"""
Image processing module for OCR and captioning.
"""
from PIL import Image
import pytesseract
from transformers import BlipProcessor, BlipForConditionalGeneration
import torch
from typing import Dict
import os


class ImageProcessor:
    """Processor for extracting text and captions from images."""
    
    def __init__(self):
        """Initialize image processor with OCR and BLIP."""
        # Set Tesseract path - try common Windows installation locations
        tesseract_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
            r'C:\Tesseract-OCR\tesseract.exe'
        ]
        
        tesseract_found = False
        for path in tesseract_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                tesseract_found = True
                print(f"Tesseract found at: {path}")
                break
        
        if not tesseract_found:
            print("WARNING: Tesseract not found. Image text extraction will use BLIP captioning as fallback.")
        
        # Initialize BLIP model (lazy loading)
        self.blip_processor = None
        self.blip_model = None
        self._blip_loaded = False
    
    def _load_blip(self):
        """Lazy load BLIP model."""
        if not self._blip_loaded:
            print("Loading BLIP model for image captioning...")
            self.blip_processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
            self.blip_model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")
            self._blip_loaded = True
            print("BLIP model loaded successfully!")
    
    def has_text(self, image_path: str, threshold: int = 10) -> bool:
        """
        Determine if image contains text.
        Uses OCR with custom config to detect text presence.
        
        Args:
            image_path: Path to image file
            threshold: Minimum characters to consider as text
        
        Returns:
            True if image contains text
        """
        try:
            image = Image.open(image_path)
            # Quick check with PSM 6 for uniform text blocks
            custom_config = r'--oem 3 --psm 6'
            text = pytesseract.image_to_string(image, config=custom_config).strip()
            has_text = len(text) > threshold
            print(f"Text detection: {len(text)} characters found")
            return has_text
        except pytesseract.TesseractNotFoundError:
            print("Tesseract not installed - falling back to BLIP captioning")
            return False
        except Exception as e:
            print(f"Error checking text in image: {str(e)}")
            return False
    
    def extract_text_ocr(self, image_path: str) -> str:
        """
        Extract text from image using Tesseract OCR.
        Uses enhanced config for better text extraction from IDs and documents.
        
        Args:
            image_path: Path to image file
        
        Returns:
            Extracted text
        """
        try:
            image = Image.open(image_path)
            
            # Use custom config for better OCR results
            # PSM 6: Assume a single uniform block of text
            # PSM 11: Sparse text. Find as much text as possible in no particular order
            custom_config = r'--oem 3 --psm 6'
            
            # Try with default config first
            text = pytesseract.image_to_string(image, config=custom_config)
            
            # If minimal text found, try with PSM 11 for sparse text
            if len(text.strip()) < 20:
                custom_config = r'--oem 3 --psm 11'
                text = pytesseract.image_to_string(image, config=custom_config)
            
            extracted = text.strip()
            print(f"Extracted {len(extracted)} characters")
            return extracted
        except pytesseract.TesseractNotFoundError:
            raise ValueError("Tesseract OCR is not installed. Please install it from: https://github.com/UB-Mannheim/tesseract/wiki")
        except Exception as e:
            raise ValueError(f"Error extracting text from image: {str(e)}")
    
    def generate_caption(self, image_path: str) -> str:
        """
        Generate caption for image using BLIP.
        
        Args:
            image_path: Path to image file
        
        Returns:
            Generated caption
        """
        try:
            self._load_blip()
            
            image = Image.open(image_path).convert('RGB')
            
            # Process image
            inputs = self.blip_processor(image, return_tensors="pt")
            
            # Generate caption
            out = self.blip_model.generate(**inputs, max_length=50)
            caption = self.blip_processor.decode(out[0], skip_special_tokens=True)
            
            return caption
        except Exception as e:
            raise ValueError(f"Error generating caption: {str(e)}")
    
    def process_image(self, image_path: str, file_name: str) -> Dict[str, any]:
        """
        Main processing function for images.
        
        Args:
            image_path: Path to image file
            file_name: Name of the image file
        
        Returns:
            Dictionary with extracted text/caption
        """
        print(f"Processing image: {file_name}")
        
        # Check if image has text
        if self.has_text(image_path):
            print("Image contains text - using OCR")
            text = self.extract_text_ocr(image_path)
            method = "ocr"
        else:
            print("Image appears to be scene/object - using BLIP captioning")
            text = self.generate_caption(image_path)
            method = "caption"
        
        return {
            "full_text": f"[Image: {file_name}]\n{text}",
            "text_by_page": None,
            "method": method,
            "file_name": file_name
        }


# Global image processor instance
_image_processor = None


def get_image_processor() -> ImageProcessor:
    """Get or create the global image processor instance."""
    global _image_processor
    if _image_processor is None:
        _image_processor = ImageProcessor()
    return _image_processor
