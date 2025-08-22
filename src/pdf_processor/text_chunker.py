"""
Text chunking and preprocessing for RAG system
"""
import logging
import re
from typing import List, Dict, Any
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document

logger = logging.getLogger(__name__)

class TextChunker:
    """Chunk text documents for vector storage and retrieval"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def chunk_pdf_document(self, pdf_data: Dict[str, Any]) -> List[Document]:
        """
        Chunk a PDF document into smaller pieces for vector storage
        
        Args:
            pdf_data: Dictionary containing PDF extraction results
            
        Returns:
            List of Document objects with chunked text and metadata
        """
        try:
            documents = []
            
            # Process each page
            for page_data in pdf_data['pages']:
                page_chunks = self._chunk_page(page_data, pdf_data)
                documents.extend(page_chunks)
            
            logger.info(f"Created {len(documents)} chunks from PDF {pdf_data['filename']}")
            return documents
            
        except Exception as e:
            logger.error(f"Error chunking PDF document: {str(e)}")
            raise
    
    def _chunk_page(self, page_data: Dict[str, Any], pdf_data: Dict[str, Any]) -> List[Document]:
        """Chunk a single page into smaller pieces"""
        page_text = page_data['text']
        page_number = page_data['page_number']
        
        if not page_text or len(page_text.strip()) < 50:
            return []
        
        # Split the page text into chunks
        chunks = self.text_splitter.split_text(page_text)
        
        documents = []
        for i, chunk in enumerate(chunks):
            if len(chunk.strip()) < 20:  # Skip very small chunks
                continue
            
            # Create metadata for the chunk
            metadata = {
                'document_id': pdf_data['document_id'],
                'filename': pdf_data['filename'],
                'page_number': page_number,
                'chunk_index': i,
                'chunk_id': f"{pdf_data['document_id']}_p{page_number}_c{i}",
                'source_type': 'pdf',
                'extraction_timestamp': pdf_data['extraction_timestamp']
            }
            
            # Add PDF metadata
            if 'metadata' in pdf_data:
                metadata.update({
                    'pdf_title': pdf_data['metadata'].get('title', ''),
                    'pdf_author': pdf_data['metadata'].get('author', ''),
                    'pdf_subject': pdf_data['metadata'].get('subject', '')
                })
            
            # Add section information if available
            if 'sections' in page_data and page_data['sections']:
                relevant_sections = self._find_relevant_sections(chunk, page_data['sections'])
                if relevant_sections:
                    metadata['sections'] = [s['type'] for s in relevant_sections]
                    metadata['section_keywords'] = [s['keyword'] for s in relevant_sections]
            
            # Enhance chunk with context
            enhanced_chunk = self._enhance_chunk_context(chunk, page_data, pdf_data)
            
            # Create document
            document = Document(
                page_content=enhanced_chunk,
                metadata=metadata
            )
            
            documents.append(document)
        
        return documents
    
    def _find_relevant_sections(self, chunk: str, sections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find sections that are relevant to the current chunk"""
        relevant_sections = []
        chunk_lower = chunk.lower()
        
        for section in sections:
            if section['keyword'].lower() in chunk_lower:
                relevant_sections.append(section)
        
        return relevant_sections
    
    def _enhance_chunk_context(self, chunk: str, page_data: Dict[str, Any], pdf_data: Dict[str, Any]) -> str:
        """Enhance chunk with additional context for better retrieval"""
        enhanced_parts = []
        
        # Add document context
        if pdf_data.get('metadata', {}).get('title'):
            enhanced_parts.append(f"Document: {pdf_data['metadata']['title']}")
        
        enhanced_parts.append(f"Source: {pdf_data['filename']} (Page {page_data['page_number']})")
        
        # Add section context if available
        if 'sections' in page_data and page_data['sections']:
            relevant_sections = self._find_relevant_sections(chunk, page_data['sections'])
            if relevant_sections:
                section_types = [s['type'].replace('_', ' ').title() for s in relevant_sections]
                enhanced_parts.append(f"Sections: {', '.join(section_types)}")
        
        # Add the actual chunk content
        enhanced_parts.append(chunk)
        
        return '\n'.join(enhanced_parts)
    
    def chunk_web_content(self, content: str, source_url: str, title: str = None) -> List[Document]:
        """
        Chunk web content for vector storage
        
        Args:
            content: Web page content
            source_url: URL of the source
            title: Page title
            
        Returns:
            List of Document objects with chunked text and metadata
        """
        try:
            if not content or len(content.strip()) < 50:
                return []
            
            # Clean the content
            cleaned_content = self._clean_web_content(content)
            
            # Split into chunks
            chunks = self.text_splitter.split_text(cleaned_content)
            
            documents = []
            for i, chunk in enumerate(chunks):
                if len(chunk.strip()) < 20:
                    continue
                
                metadata = {
                    'chunk_id': f"web_{hash(source_url)}_{i}",
                    'source_url': source_url,
                    'source_type': 'web',
                    'chunk_index': i,
                    'title': title or 'Web Content',
                    'retrieval_timestamp': None  # Will be set when retrieved
                }
                
                # Enhance chunk with web context
                enhanced_chunk = self._enhance_web_chunk_context(chunk, source_url, title)
                
                document = Document(
                    page_content=enhanced_chunk,
                    metadata=metadata
                )
                
                documents.append(document)
            
            logger.info(f"Created {len(documents)} chunks from web content: {source_url}")
            return documents
            
        except Exception as e:
            logger.error(f"Error chunking web content: {str(e)}")
            raise
    
    def _clean_web_content(self, content: str) -> str:
        """Clean web content for better processing"""
        if not content:
            return ""
        
        # Remove HTML tags if any remain
        content = re.sub(r'<[^>]+>', '', content)
        
        # Remove excessive whitespace
        content = re.sub(r'\s+', ' ', content)
        
        # Remove common web artifacts
        content = re.sub(r'(Cookie|Privacy Policy|Terms of Service).*?(?=\n|$)', '', content, flags=re.IGNORECASE)
        
        return content.strip()
    
    def _enhance_web_chunk_context(self, chunk: str, source_url: str, title: str = None) -> str:
        """Enhance web chunk with additional context"""
        enhanced_parts = []
        
        if title:
            enhanced_parts.append(f"Web Page: {title}")
        
        enhanced_parts.append(f"Source: {source_url}")
        enhanced_parts.append(chunk)
        
        return '\n'.join(enhanced_parts)