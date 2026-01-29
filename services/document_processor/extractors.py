"""
File Format Extractors - Extract text from various document types
"""

import io
import os
from typing import Dict, Optional, List
from pathlib import Path


class BaseExtractor:
    """Base class for file extractors"""

    def extract(self, file_path: str) -> Dict:
        """
        Extract text and metadata from file
        Returns: {"text": str, "metadata": dict, "error": str or None}
        """
        raise NotImplementedError


class PDFExtractor(BaseExtractor):
    """Extract text from PDF files (with OCR fallback)"""

    def extract(self, file_path: str) -> Dict:
        try:
            import pdfplumber
            import os

            # Validate file exists and is readable
            if not os.path.exists(file_path):
                return {
                    "text": "",
                    "metadata": {},
                    "error": f"File not found: {file_path}"
                }
            
            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                return {
                    "text": "",
                    "metadata": {},
                    "error": "PDF file is empty"
                }

            text_parts = []
            metadata = {
                "pages": 0,
                "has_text": False,
                "used_ocr": False,
                "file_size": file_size
            }

            # Try text extraction first
            with pdfplumber.open(file_path) as pdf:
                metadata["pages"] = len(pdf.pages)

                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        text_parts.append(page_text)
                        metadata["has_text"] = True

            # If no text found, try OCR
            if not metadata["has_text"]:
                ocr_result = self._extract_with_ocr(file_path)
                if ocr_result["text"]:
                    text_parts.append(ocr_result["text"])
                    metadata["used_ocr"] = True

            return {
                "text": "\n\n".join(text_parts),
                "metadata": metadata,
                "error": None
            }

        except Exception as e:
            return {
                "text": "",
                "metadata": {},
                "error": f"PDF extraction failed: {str(e)}"
            }

    def _extract_with_ocr(self, file_path: str) -> Dict:
        """Use OCR for scanned PDFs"""
        try:
            from pdf2image import convert_from_path
            import pytesseract
            from PIL import Image
            import os
            
            # Configure Tesseract path for Windows
            pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

            # Convert PDF pages to images
            images = convert_from_path(file_path, dpi=300)

            text_parts = []
            for i, image in enumerate(images):
                # Run OCR on each page
                page_text = pytesseract.image_to_string(image, lang='eng')
                if page_text.strip():
                    text_parts.append(page_text)

            return {
                "text": "\n\n".join(text_parts),
                "pages": len(images)
            }

        except Exception as e:
            return {
                "text": "",
                "error": f"OCR failed: {str(e)}"
            }


class WordExtractor(BaseExtractor):
    """Extract text from Word documents (.docx)"""

    def extract(self, file_path: str) -> Dict:
        try:
            from docx import Document

            doc = Document(file_path)
            text_parts = []

            # Extract paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)

            # Extract tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        text_parts.append(row_text)

            metadata = {
                "paragraphs": len(doc.paragraphs),
                "tables": len(doc.tables),
                "sections": len(doc.sections)
            }

            return {
                "text": "\n\n".join(text_parts),
                "metadata": metadata,
                "error": None
            }

        except Exception as e:
            return {
                "text": "",
                "metadata": {},
                "error": f"Word extraction failed: {str(e)}"
            }


class ExcelExtractor(BaseExtractor):
    """Extract text from Excel files (.xlsx, .xls)"""

    def extract(self, file_path: str) -> Dict:
        try:
            import openpyxl

            workbook = openpyxl.load_workbook(file_path, data_only=True)
            text_parts = []

            metadata = {
                "sheets": len(workbook.sheetnames),
                "sheet_names": workbook.sheetnames
            }

            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                text_parts.append(f"=== Sheet: {sheet_name} ===")

                for row in sheet.iter_rows(values_only=True):
                    row_text = " | ".join(str(cell) if cell is not None else "" for cell in row)
                    if row_text.strip(" |"):
                        text_parts.append(row_text)

            return {
                "text": "\n".join(text_parts),
                "metadata": metadata,
                "error": None
            }

        except Exception as e:
            return {
                "text": "",
                "metadata": {},
                "error": f"Excel extraction failed: {str(e)}"
            }


class PowerPointExtractor(BaseExtractor):
    """Extract text from PowerPoint files (.pptx)"""

    def extract(self, file_path: str) -> Dict:
        try:
            from pptx import Presentation

            prs = Presentation(file_path)
            text_parts = []

            for i, slide in enumerate(prs.slides, 1):
                text_parts.append(f"=== Slide {i} ===")

                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        text_parts.append(shape.text)

            metadata = {
                "slides": len(prs.slides)
            }

            return {
                "text": "\n\n".join(text_parts),
                "metadata": metadata,
                "error": None
            }

        except Exception as e:
            return {
                "text": "",
                "metadata": {},
                "error": f"PowerPoint extraction failed: {str(e)}"
            }


class ImageExtractor(BaseExtractor):
    """Extract text from images using OCR"""

    def extract(self, file_path: str) -> Dict:
        try:
            import pytesseract
            from PIL import Image
            import os
            
            # Configure Tesseract path for Windows
            pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

            # Open and process image
            image = Image.open(file_path)

            # Run OCR
            text = pytesseract.image_to_string(image, lang='eng')

            metadata = {
                "size": image.size,
                "mode": image.mode,
                "format": image.format
            }

            return {
                "text": text,
                "metadata": metadata,
                "error": None
            }

        except Exception as e:
            return {
                "text": "",
                "metadata": {},
                "error": f"Image OCR failed: {str(e)}"
            }


class TextExtractor(BaseExtractor):
    """Extract text from plain text files"""

    def extract(self, file_path: str) -> Dict:
        try:
            # Try multiple encodings
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']

            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        text = f.read()

                    metadata = {
                        "encoding": encoding,
                        "size_bytes": os.path.getsize(file_path)
                    }

                    return {
                        "text": text,
                        "metadata": metadata,
                        "error": None
                    }
                except UnicodeDecodeError:
                    continue

            # If all encodings fail
            return {
                "text": "",
                "metadata": {},
                "error": "Could not decode text file with any known encoding"
            }

        except Exception as e:
            return {
                "text": "",
                "metadata": {},
                "error": f"Text extraction failed: {str(e)}"
            }


class CSVExtractor(BaseExtractor):
    """Extract text from CSV files"""

    def extract(self, file_path: str) -> Dict:
        try:
            import csv

            text_parts = []

            with open(file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                for row in reader:
                    row_text = " | ".join(str(cell) for cell in row)
                    if row_text.strip():
                        text_parts.append(row_text)

            metadata = {
                "rows": len(text_parts)
            }

            return {
                "text": "\n".join(text_parts),
                "metadata": metadata,
                "error": None
            }

        except Exception as e:
            return {
                "text": "",
                "metadata": {},
                "error": f"CSV extraction failed: {str(e)}"
            }


class ExtractorFactory:
    """Factory to get appropriate extractor for file type"""

    EXTRACTORS = {
        '.pdf': PDFExtractor,
        '.docx': WordExtractor,
        '.doc': WordExtractor,
        '.xlsx': ExcelExtractor,
        '.xls': ExcelExtractor,
        '.pptx': PowerPointExtractor,
        '.ppt': PowerPointExtractor,
        '.png': ImageExtractor,
        '.jpg': ImageExtractor,
        '.jpeg': ImageExtractor,
        '.tiff': ImageExtractor,
        '.bmp': ImageExtractor,
        '.txt': TextExtractor,
        '.csv': CSVExtractor,
        '.tsv': CSVExtractor,
    }

    @classmethod
    def get_extractor(cls, file_path: str) -> Optional[BaseExtractor]:
        """Get extractor for file type"""
        ext = Path(file_path).suffix.lower()
        extractor_class = cls.EXTRACTORS.get(ext)

        if extractor_class:
            return extractor_class()
        return None

    @classmethod
    def get_supported_formats(cls) -> List[str]:
        """Get list of supported file formats"""
        return list(cls.EXTRACTORS.keys())

    @classmethod
    def is_supported(cls, file_path: str) -> bool:
        """Check if file format is supported"""
        ext = Path(file_path).suffix.lower()
        return ext in cls.EXTRACTORS
