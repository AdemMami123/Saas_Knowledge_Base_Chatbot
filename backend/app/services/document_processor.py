"""
Document text extraction service.
Supports PDF, DOCX, TXT, and DOC formats.
"""
import os
from typing import Tuple
from pathlib import Path
import logging

# PDF extraction
try:
    from PyPDF2 import PdfReader
except ImportError:
    PdfReader = None

# DOCX extraction
try:
    from docx import Document
except ImportError:
    Document = None

logger = logging.getLogger(__name__)


class DocumentProcessorError(Exception):
    """Custom exception for document processing errors"""
    pass


class DocumentProcessor:
    """Extract text from various document formats"""
    
    SUPPORTED_TYPES = {'.pdf', '.docx', '.txt', '.doc'}
    
    @staticmethod
    def extract_text(file_path: str) -> Tuple[str, int]:
        """
        Extract text from a document file.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Tuple of (extracted_text, character_count)
            
        Raises:
            DocumentProcessorError: If extraction fails or format is unsupported
        """
        if not os.path.exists(file_path):
            raise DocumentProcessorError(f"File not found: {file_path}")
        
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension not in DocumentProcessor.SUPPORTED_TYPES:
            raise DocumentProcessorError(
                f"Unsupported file type: {file_extension}. "
                f"Supported types: {', '.join(DocumentProcessor.SUPPORTED_TYPES)}"
            )
        
        try:
            if file_extension == '.pdf':
                text = DocumentProcessor._extract_pdf(file_path)
            elif file_extension in {'.docx', '.doc'}:
                text = DocumentProcessor._extract_docx(file_path)
            elif file_extension == '.txt':
                text = DocumentProcessor._extract_txt(file_path)
            else:
                raise DocumentProcessorError(f"Unsupported file extension: {file_extension}")
            
            # Clean up text
            text = text.strip()
            
            if not text:
                raise DocumentProcessorError("No text content found in document")
            
            char_count = len(text)
            logger.info(f"Extracted {char_count} characters from {file_path}")
            
            return text, char_count
            
        except DocumentProcessorError:
            raise
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {str(e)}")
            raise DocumentProcessorError(f"Failed to extract text: {str(e)}")
    
    @staticmethod
    def _extract_pdf(file_path: str) -> str:
        """Extract text from PDF file"""
        if PdfReader is None:
            raise DocumentProcessorError("PyPDF2 not installed. Install with: pip install PyPDF2")
        
        try:
            reader = PdfReader(file_path)
            text_parts = []
            
            for page_num, page in enumerate(reader.pages, 1):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num}: {str(e)}")
                    continue
            
            if not text_parts:
                raise DocumentProcessorError("No text could be extracted from PDF")
            
            return "\n\n".join(text_parts)
            
        except Exception as e:
            raise DocumentProcessorError(f"PDF extraction failed: {str(e)}")
    
    @staticmethod
    def _extract_docx(file_path: str) -> str:
        """Extract text from DOCX/DOC file"""
        if Document is None:
            raise DocumentProcessorError(
                "python-docx not installed. Install with: pip install python-docx"
            )
        
        try:
            doc = Document(file_path)
            text_parts = []
            
            # Extract from paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        text_parts.append(row_text)
            
            if not text_parts:
                raise DocumentProcessorError("No text found in DOCX file")
            
            return "\n".join(text_parts)
            
        except Exception as e:
            raise DocumentProcessorError(f"DOCX extraction failed: {str(e)}")
    
    @staticmethod
    def _extract_txt(file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            # Try UTF-8 first
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
            except UnicodeDecodeError:
                # Fallback to latin-1
                with open(file_path, 'r', encoding='latin-1') as f:
                    text = f.read()
            
            return text
            
        except Exception as e:
            raise DocumentProcessorError(f"TXT extraction failed: {str(e)}")
    
    @staticmethod
    def validate_file_type(filename: str) -> bool:
        """
        Check if file type is supported.
        
        Args:
            filename: Name of the file to validate
            
        Returns:
            True if supported, False otherwise
        """
        file_extension = Path(filename).suffix.lower()
        return file_extension in DocumentProcessor.SUPPORTED_TYPES
    
    @staticmethod
    def get_file_info(file_path: str) -> dict:
        """
        Get metadata about a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary with file metadata
        """
        if not os.path.exists(file_path):
            raise DocumentProcessorError(f"File not found: {file_path}")
        
        path_obj = Path(file_path)
        stat_info = os.stat(file_path)
        
        return {
            "filename": path_obj.name,
            "extension": path_obj.suffix.lower(),
            "size_bytes": stat_info.st_size,
            "size_mb": round(stat_info.st_size / (1024 * 1024), 2),
            "is_supported": DocumentProcessor.validate_file_type(path_obj.name)
        }
