import os
import re
from typing import List, Dict, Any, Optional
import pdfplumber
from pypdf import PdfReader
from config import settings
from .ocr_engine import OCREngine

class PDFParser:
    def __init__(self):
        self.upload_dir = settings.upload_dir
        self.ocr_engine = OCREngine()

    def parse_pdf(self, file_path: str, use_ocr_fallback: bool = True) -> Dict[str, Any]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        text_content = ""
        metadata = {}
        used_ocr = False

        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n"

                if pdf.metadata:
                    metadata = {
                        "title": pdf.metadata.get("Title", ""),
                        "author": pdf.metadata.get("Author", ""),
                        "subject": pdf.metadata.get("Subject", ""),
                        "pages": len(pdf.pages)
                    }
        except Exception as e:
            try:
                reader = PdfReader(file_path)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n"
                metadata = {
                    "title": reader.metadata.title if reader.metadata else "",
                    "pages": len(reader.pages)
                }
            except Exception as e2:
                if not use_ocr_fallback:
                    raise Exception(f"Failed to parse PDF: {str(e2)}")

        if use_ocr_fallback and len(text_content.strip()) < 500:
            print(f"Standard extraction returned little text, attempting OCR for {file_path}")
            ocr_text, ocr_success = self.ocr_engine.extract_text_with_fallback(file_path)
            if ocr_success and len(ocr_text.strip()) > len(text_content.strip()):
                text_content = ocr_text
                used_ocr = True

        filename = os.path.basename(file_path)
        patent_number = self._extract_patent_number(filename, text_content)

        return {
            "filename": filename,
            "patent_number": patent_number,
            "metadata": metadata,
            "full_text": text_content,
            "sections": self._extract_sections(text_content),
            "used_ocr": used_ocr,
            "text_length": len(text_content)
        }

    def _extract_patent_number(self, filename: str, text: str) -> str:
        patterns = [
            r'US\s?\d{1,3}[,\.]?\d{3}[,\.]?\d{3}',
            r'\b\d{1,3}[,\.]?\d{3}[,\.]?\d{3}\b',
            r'CN\s?\d{10,12}',
            r'EP\s?\d{7,9}'
        ]

        for pattern in patterns:
            match = re.search(pattern, text[:5000], re.IGNORECASE)
            if match:
                return match.group(0)

        name_match = re.search(r'([A-Z]{2}\d+|\d{7,})', filename)
        if name_match:
            return name_match.group(0)

        return filename.replace('.pdf', '')

    def _extract_sections(self, text: str) -> Dict[str, str]:
        sections = {}

        patterns = {
            "abstract": [r'(?i)abstract[\s\S]{0,50}?:', r'(?i)technical field'],
            "background": [r'(?i)background[\s\S]{0,30}?:', r'(?i)summary|brief description'],
            "summary": [r'(?i)(summary|summary of the invention)[\s\S]{0,30}?:', r'(?i)brief description|detailed description'],
            "detailed_description": [r'(?i)detailed description[\s\S]{0,30}?:', r'(?i)claims'],
            "claims": [r'(?i)claims[\s\S]{0,30}?:', r'(?i)abstract|what is claimed|we claim:']
        }

        for section_name, (start_pattern, end_pattern) in patterns.items():
            content = self._extract_section(text, start_pattern, end_pattern)
            if content:
                sections[section_name] = content.strip()

        if "claims" not in sections or len(sections.get("claims", "")) < 100:
            claims = self._extract_claims_fallback(text)
            if claims:
                sections["claims"] = claims

        return sections

    def _extract_section(self, text: str, start_pattern: str, end_pattern: str) -> Optional[str]:
        start_match = re.search(start_pattern, text)
        if not start_match:
            return None

        start_pos = start_match.end()
        remaining_text = text[start_pos:]

        end_match = re.search(end_pattern, remaining_text, re.IGNORECASE)
        if end_match:
            end_pos = end_match.start()
            return remaining_text[:end_pos]
        else:
            return remaining_text[:5000]

    def _extract_claims_fallback(self, text: str) -> str:
        claim_patterns = [
            r'(?i)what is claimed is:([\s\S]*?)(?=\n\s*\n[A-Z][A-Z\s]+:|$)',
            r'(?i)we claim:([\s\S]*?)(?=\n\s*\n[A-Z][A-Z\s]+:|$)',
            r'(?i)claim[s]?\s+\d+[\s\S]{0,10}?:([\s\S]*?)(?=\n\s*\n[A-Z][A-Z\s]+:|$)'
        ]

        for pattern in claim_patterns:
            match = re.search(pattern, text)
            if match and len(match.group(1)) > 100:
                return match.group(1)

        return ""

    def batch_parse(self, file_paths: List[str]) -> List[Dict[str, Any]]:
        results = []
        for file_path in file_paths:
            try:
                result = self.parse_pdf(file_path)
                results.append(result)
            except Exception as e:
                results.append({
                    "filename": os.path.basename(file_path),
                    "error": str(e),
                    "success": False
                })
        return results
