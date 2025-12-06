"""
Text chunking service for splitting documents into smaller pieces.
Uses recursive character splitting with overlap for context preservation.
"""
from typing import List, Optional
import re
import logging

logger = logging.getLogger(__name__)


class TextChunker:
    """Split text into chunks with configurable size and overlap"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Maximum characters per chunk
            chunk_overlap: Number of characters to overlap between chunks
        """
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative")
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")
        
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Separators in order of preference (try to split on these first)
        self.separators = [
            "\n\n",  # Double newline (paragraphs)
            "\n",    # Single newline
            ". ",    # Sentence end
            "! ",    # Exclamation
            "? ",    # Question
            "; ",    # Semicolon
            ", ",    # Comma
            " ",     # Space
            ""       # Character-level split (last resort)
        ]
    
    def chunk_text(self, text: str, metadata: Optional[dict] = None) -> List[dict]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text to split
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        if not text or not text.strip():
            logger.warning("Empty text provided to chunker")
            return []
        
        # Clean text
        text = text.strip()
        
        # If text is smaller than chunk size, return as single chunk
        if len(text) <= self.chunk_size:
            return [{
                "text": text,
                "chunk_index": 0,
                "start_char": 0,
                "end_char": len(text),
                "char_count": len(text),
                **(metadata or {})
            }]
        
        chunks = []
        current_position = 0
        chunk_index = 0
        
        while current_position < len(text):
            # Calculate chunk end position
            chunk_end = min(current_position + self.chunk_size, len(text))
            
            # Extract chunk
            chunk_text = text[current_position:chunk_end]
            
            # If this is not the last chunk, try to find a good break point
            if chunk_end < len(text):
                chunk_text = self._find_breakpoint(chunk_text)
            
            # Store chunk
            chunks.append({
                "text": chunk_text.strip(),
                "chunk_index": chunk_index,
                "start_char": current_position,
                "end_char": current_position + len(chunk_text),
                "char_count": len(chunk_text.strip()),
                **(metadata or {})
            })
            
            # Move position forward (with overlap)
            current_position += len(chunk_text) - self.chunk_overlap
            chunk_index += 1
            
            # Safety check to prevent infinite loops
            if current_position <= chunks[-1]["start_char"]:
                logger.warning("Chunking position not advancing, breaking to prevent infinite loop")
                break
        
        logger.info(f"Split text ({len(text)} chars) into {len(chunks)} chunks")
        return chunks
    
    def _find_breakpoint(self, text: str) -> str:
        """
        Find a good breakpoint in text using separators.
        
        Args:
            text: Text to find breakpoint in
            
        Returns:
            Text up to the breakpoint
        """
        # Try each separator in order of preference
        for separator in self.separators:
            if separator in text:
                # Find last occurrence of separator
                last_index = text.rfind(separator)
                
                # If separator is found and results in reasonable chunk
                if last_index > self.chunk_size * 0.5:  # At least 50% of target size
                    return text[:last_index + len(separator)]
        
        # If no good breakpoint found, return as-is
        return text
    
    def chunk_documents(self, documents: List[dict], text_key: str = "text") -> List[dict]:
        """
        Chunk multiple documents.
        
        Args:
            documents: List of document dictionaries
            text_key: Key in each document dict that contains the text
            
        Returns:
            List of all chunks from all documents
        """
        all_chunks = []
        
        for doc_index, doc in enumerate(documents):
            if text_key not in doc:
                logger.warning(f"Document {doc_index} missing '{text_key}' key, skipping")
                continue
            
            # Prepare metadata
            metadata = {
                "document_index": doc_index,
                **{k: v for k, v in doc.items() if k != text_key}
            }
            
            # Chunk document
            doc_chunks = self.chunk_text(doc[text_key], metadata)
            all_chunks.extend(doc_chunks)
        
        logger.info(f"Chunked {len(documents)} documents into {len(all_chunks)} total chunks")
        return all_chunks
    
    @staticmethod
    def get_chunk_stats(chunks: List[dict]) -> dict:
        """
        Calculate statistics about chunks.
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            Dictionary with statistics
        """
        if not chunks:
            return {
                "total_chunks": 0,
                "total_chars": 0,
                "avg_chunk_size": 0,
                "min_chunk_size": 0,
                "max_chunk_size": 0
            }
        
        sizes = [chunk["char_count"] for chunk in chunks]
        
        return {
            "total_chunks": len(chunks),
            "total_chars": sum(sizes),
            "avg_chunk_size": round(sum(sizes) / len(sizes), 2),
            "min_chunk_size": min(sizes),
            "max_chunk_size": max(sizes)
        }
    
    def preview_chunks(self, text: str, num_chunks: int = 3, preview_length: int = 100) -> None:
        """
        Print a preview of how text would be chunked (for debugging).
        
        Args:
            text: Text to preview chunking for
            num_chunks: Number of chunks to show
            preview_length: Characters to show per chunk preview
        """
        chunks = self.chunk_text(text)
        
        print(f"\nChunking Preview (showing first {num_chunks} of {len(chunks)} chunks):")
        print(f"Chunk size: {self.chunk_size}, Overlap: {self.chunk_overlap}\n")
        
        for i, chunk in enumerate(chunks[:num_chunks]):
            preview = chunk["text"][:preview_length]
            if len(chunk["text"]) > preview_length:
                preview += "..."
            
            print(f"Chunk {i}:")
            print(f"  Range: chars {chunk['start_char']}-{chunk['end_char']}")
            print(f"  Size: {chunk['char_count']} chars")
            print(f"  Text: {preview}")
            print()
        
        stats = self.get_chunk_stats(chunks)
        print(f"Stats: {stats}")
