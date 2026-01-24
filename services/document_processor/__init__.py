"""
Document Processor Service
Handles OCR and text extraction from various file formats
"""

from .interface import DocumentProcessorService, DocumentProcessorController
from .engine import DocumentProcessorEngine

__all__ = ['DocumentProcessorService', 'DocumentProcessorController', 'DocumentProcessorEngine']
