import os
import re
import tempfile
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

try:
    import pytesseract
    from PIL import Image, ImageEnhance, ImageFilter
    import cv2
    from pdf2image import convert_from_path
    OCR_AVAILABLE = True
except ImportError as e:
    print(f"Warning: OCR dependencies not fully available: {e}")
    print("Install with: pip install pytesseract Pillow opencv-python pdf2image")
    OCR_AVAILABLE = False

from config import settings

class OCREngine:
    def __init__(self):
        self.ocr_available = OCR_AVAILABLE
        self.temp_dir = tempfile.mkdtemp()
        self.lang = 'eng+chi_sim'
        
        if self.ocr_available:
            self._check_tesseract()

    def _check_tesseract(self):
        try:
            pytesseract.get_tesseract_version()
        except Exception as e:
            print(f"Warning: Tesseract not found: {e}")
            print("Please install Tesseract OCR engine:")
            print("- Windows: https://github.com/UB-Mannheim/tesseract/wiki")
            print("- Linux: sudo apt-get install tesseract-ocr tesseract-ocr-chi-sim")
            print("- Mac: brew install tesseract tesseract-lang")
            self.ocr_available = False

    def preprocess_image(self, image: Image.Image) -> Image.Image:
        if not self.ocr_available:
            return image

        try:
            img_array = np.array(image)
            
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array

            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            gray = clahe.apply(gray)

            gray = cv2.medianBlur(gray, 3)

            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            kernel = np.ones((1, 1), np.uint8)
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

            coords = np.column_stack(np.where(binary > 0))
            if len(coords) > 0:
                angle = cv2.minAreaRect(coords)[-1]
                if angle < -45:
                    angle = -(90 + angle)
                else:
                    angle = -angle

                if abs(angle) > 0.5:
                    (h, w) = binary.shape[:2]
                    center = (w // 2, h // 2)
                    M = cv2.getRotationMatrix2D(center, angle, 1.0)
                    binary = cv2.warpAffine(binary, M, (w, h),
                                            flags=cv2.INTER_CUBIC,
                                            borderMode=cv2.BORDER_REPLICATE)

            processed_image = Image.fromarray(binary)
            
            enhancer = ImageEnhance.Contrast(processed_image)
            processed_image = enhancer.enhance(2.0)
            
            return processed_image
        except Exception as e:
            print(f"Image preprocessing failed: {e}")
            return image

    def extract_text_from_image(self, image: Image.Image,
                                 preprocess: bool = True) -> str:
        if not self.ocr_available:
            return ""

        try:
            if preprocess:
                image = self.preprocess_image(image)

            custom_config = r'--oem 3 --psm 6'
            text = pytesseract.image_to_string(
                image,
                lang=self.lang,
                config=custom_config
            )

            return self._clean_ocr_text(text)
        except Exception as e:
            print(f"OCR extraction failed: {e}")
            return ""

    def extract_text_from_pdf_scanned(self, pdf_path: str,
                                      dpi: int = 300) -> str:
        if not self.ocr_available:
            return ""

        try:
            images = convert_from_path(pdf_path, dpi=dpi)
            full_text = ""

            for i, image in enumerate(images):
                print(f"Processing page {i+1}/{len(images)} with OCR...")
                text = self.extract_text_from_image(image)
                full_text += f"\n--- Page {i+1} ---\n{text}\n"

            return full_text
        except Exception as e:
            print(f"PDF OCR extraction failed: {e}")
            return ""

    def is_scanned_pdf(self, pdf_path: str, sample_pages: int = 3) -> bool:
        if not self.ocr_available:
            return False

        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                total_pages = len(pdf.pages)
                pages_to_check = min(sample_pages, total_pages)
                
                text_content = 0
                for i in range(pages_to_check):
                    page = pdf.pages[i]
                    text = page.extract_text()
                    if text:
                        text_content += len(text.strip())

                if text_content < 100:
                    return True

                images_count = 0
                for i in range(pages_to_check):
                    page = pdf.pages[i]
                    if hasattr(page, 'images') and page.images:
                        images_count += len(page.images)

                return images_count > 0 and text_content < 500
        except Exception as e:
            print(f"Error checking if PDF is scanned: {e}")
            return False

    def _clean_ocr_text(self, text: str) -> str:
        if not text:
            return text

        text = re.sub(r'[ \t]+', ' ', text)
        
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        text = re.sub(r'(\w)\s+-\s+(\w)', r'\1\2', text)
        
        common_ocr_errors = {
            '0': ['O', 'Q', 'D'],
            '1': ['I', 'l', '|'],
            '2': ['Z', 'z'],
            '5': ['S', 's'],
            '8': ['B'],
            'l': ['1', 'I'],
            'I': ['1', 'l'],
            'O': ['0', 'Q'],
            'S': ['5'],
            'Z': ['2'],
        }
        
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            stripped = line.strip()
            if len(stripped) < 3:
                cleaned_lines.append(line)
                continue
            
            if re.match(r'^\d+\s*[.)]', stripped):
                cleaned_lines.append(line)
                continue
            
            if re.match(r'^[A-Z][a-z]', stripped) or len(stripped) > 50:
                cleaned_lines.append(line)
            else:
                if cleaned_lines and not cleaned_lines[-1].endswith(('.', ';', ':')):
                    cleaned_lines[-1] = cleaned_lines[-1].rstrip() + ' ' + stripped
                else:
                    cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)

    def extract_text_with_fallback(self, pdf_path: str) -> Tuple[str, bool]:
        text = ""
        used_ocr = False

        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"Standard text extraction failed: {e}")

        text_length = len(text.strip())
        
        if text_length < 500:
            print(f"Text extraction returned only {text_length} chars, attempting OCR...")
            ocr_text = self.extract_text_from_pdf_scanned(pdf_path)
            if len(ocr_text.strip()) > text_length:
                text = ocr_text
                used_ocr = True

        return text, used_ocr

    def get_ocr_status(self) -> Dict[str, Any]:
        return {
            "ocr_available": self.ocr_available,
            "tesseract_version": pytesseract.get_tesseract_version() if self.ocr_available else None,
            "languages": self.lang,
            "temp_dir": self.temp_dir
        }
