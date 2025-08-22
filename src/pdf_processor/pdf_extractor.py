"""
PDF text extraction and processing for pharmaceutical documents
"""
import logging
import os
import uuid
from pathlib import Path
from typing import List, Dict, Any
import PyPDF2
import pdfplumber
import fitz  # PyMuPDF
from datetime import datetime

logger = logging.getLogger(__name__)

class PDFExtractor:
    """Extract text and metadata from pharmaceutical PDF documents"""
    
    def __init__(self, storage_path: str):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def extract_text_from_pdf(self, pdf_file, filename: str = None) -> Dict[str, Any]:
        """
        Extract text from PDF using multiple methods for best results
        
        Args:
            pdf_file: File object or path to PDF
            filename: Original filename
            
        Returns:
            Dictionary containing extracted text, metadata, and page information
        """
        try:
            # Generate unique document ID
            doc_id = str(uuid.uuid4())
            
            # Save file if it's a file object
            if hasattr(pdf_file, 'read'):
                filename = filename or f"document_{doc_id}.pdf"
                file_path = self.storage_path / filename
                pdf_file.save(str(file_path))
                pdf_path = str(file_path)
            else:
                pdf_path = pdf_file
                filename = os.path.basename(pdf_path)
            
            # Extract text using multiple methods
            text_content = self._extract_with_multiple_methods(pdf_path)
            
            # Extract metadata
            metadata = self._extract_metadata(pdf_path)
            
            # Process and structure the content
            processed_content = self._process_content(text_content, metadata)
            
            result = {
                'document_id': doc_id,
                'filename': filename,
                'file_path': pdf_path,
                'pages': processed_content['pages'],
                'total_pages': len(processed_content['pages']),
                'metadata': metadata,
                'extraction_timestamp': datetime.now().isoformat(),
                'full_text': processed_content['full_text']
            }
            
            logger.info(f"Successfully extracted text from PDF: {filename} ({len(processed_content['pages'])} pages)")
            return result
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF {filename}: {str(e)}")
            raise
    
    def _extract_with_multiple_methods(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract text using multiple PDF libraries for best coverage"""
        pages_content = []
        
        try:
            # Method 1: PyMuPDF (best for complex layouts)
            pages_content = self._extract_with_pymupdf(pdf_path)
            logger.debug(f"PyMuPDF extracted {len(pages_content)} pages")
            
        except Exception as e:
            logger.warning(f"PyMuPDF extraction failed: {str(e)}")
            
        # Method 2: pdfplumber (good for tables and structured data)
        if not pages_content or self._is_extraction_poor(pages_content):
            try:
                pages_content = self._extract_with_pdfplumber(pdf_path)
                logger.debug(f"pdfplumber extracted {len(pages_content)} pages")
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {str(e)}")
        
        # Method 3: PyPDF2 (fallback)
        if not pages_content or self._is_extraction_poor(pages_content):
            try:
                pages_content = self._extract_with_pypdf2(pdf_path)
                logger.debug(f"PyPDF2 extracted {len(pages_content)} pages")
            except Exception as e:
                logger.warning(f"PyPDF2 extraction failed: {str(e)}")
        
        return pages_content
    
    def _extract_with_pymupdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract text using PyMuPDF"""
        pages_content = []
        
        with fitz.open(pdf_path) as doc:
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                
                # Extract additional information
                blocks = page.get_text("dict")
                
                pages_content.append({
                    'page_number': page_num + 1,
                    'text': text,
                    'word_count': len(text.split()),
                    'char_count': len(text),
                    'blocks': len(blocks.get('blocks', [])) if blocks else 0
                })
        
        return pages_content
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract text using pdfplumber"""
        pages_content = []
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                
                # Extract tables if present
                tables = page.extract_tables()
                table_text = ""
                if tables:
                    for table in tables:
                        for row in table:
                            if row:
                                table_text += " | ".join([cell or "" for cell in row]) + "\n"
                
                full_text = text + "\n" + table_text if table_text else text
                
                pages_content.append({
                    'page_number': page_num + 1,
                    'text': full_text,
                    'word_count': len(full_text.split()),
                    'char_count': len(full_text),
                    'has_tables': len(tables) > 0,
                    'table_count': len(tables)
                })
        
        return pages_content
    
    def _extract_with_pypdf2(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract text using PyPDF2"""
        pages_content = []
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text = page.extract_text()
                
                pages_content.append({
                    'page_number': page_num + 1,
                    'text': text,
                    'word_count': len(text.split()),
                    'char_count': len(text)
                })
        
        return pages_content
    
    def _extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Extract PDF metadata"""
        metadata = {}
        
        try:
            with fitz.open(pdf_path) as doc:
                meta = doc.metadata
                metadata.update({
                    'title': meta.get('title', ''),
                    'author': meta.get('author', ''),
                    'subject': meta.get('subject', ''),
                    'creator': meta.get('creator', ''),
                    'producer': meta.get('producer', ''),
                    'creation_date': meta.get('creationDate', ''),
                    'modification_date': meta.get('modDate', ''),
                    'page_count': doc.page_count
                })
        except Exception as e:
            logger.warning(f"Could not extract metadata: {str(e)}")
        
        # Add file information
        file_stat = os.stat(pdf_path)
        metadata.update({
            'file_size': file_stat.st_size,
            'file_modified': datetime.fromtimestamp(file_stat.st_mtime).isoformat()
        })
        
        return metadata
    
    def _process_content(self, pages_content: List[Dict[str, Any]], metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Process and clean extracted content"""
        processed_pages = []
        full_text_parts = []
        
        for page_data in pages_content:
            # Clean and process text
            cleaned_text = self._clean_text(page_data['text'])
            
            # Identify potential drug information sections
            sections = self._identify_drug_sections(cleaned_text)
            
            processed_page = {
                'page_number': page_data['page_number'],
                'text': cleaned_text,
                'word_count': len(cleaned_text.split()),
                'char_count': len(cleaned_text),
                'sections': sections,
                'has_drug_info': len(sections) > 0
            }
            
            # Add additional metadata if available
            for key in ['has_tables', 'table_count', 'blocks']:
                if key in page_data:
                    processed_page[key] = page_data[key]
            
            processed_pages.append(processed_page)
            full_text_parts.append(cleaned_text)
        
        return {
            'pages': processed_pages,
            'full_text': '\n\n'.join(full_text_parts)
        }
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Remove common PDF artifacts
        text = text.replace('\x00', '')  # Null characters
        text = text.replace('\uf0b7', '•')  # Bullet points
        
        return text.strip()
    
    def _identify_drug_sections(self, text: str) -> List[Dict[str, Any]]:
        """Identify sections containing drug information"""
        sections = []
        text_lower = text.lower()
        
        # Define section keywords
        section_keywords = {
            'dosage': ['dosage', 'dose', 'dosing', 'administration'],
            'contraindications': ['contraindications', 'contraindicated', 'should not'],
            'side_effects': ['side effects', 'adverse reactions', 'adverse events'],
            'interactions': ['drug interactions', 'interactions', 'drug-drug'],
            'warnings': ['warnings', 'precautions', 'black box'],
            'indications': ['indications', 'indicated for', 'treatment of']
        }
        
        for section_type, keywords in section_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    # Find the position and extract surrounding context
                    start_pos = text_lower.find(keyword)
                    if start_pos != -1:
                        # Extract context around the keyword
                        context_start = max(0, start_pos - 100)
                        context_end = min(len(text), start_pos + 500)
                        context = text[context_start:context_end]
                        
                        sections.append({
                            'type': section_type,
                            'keyword': keyword,
                            'position': start_pos,
                            'context': context.strip()
                        })
                        break  # Only add one instance per section type
        
        return sections
    
    def _is_extraction_poor(self, pages_content: List[Dict[str, Any]]) -> bool:
        """Check if extraction quality is poor"""
        if not pages_content:
            return True
        
        # Check if most pages have very little text
        low_content_pages = sum(1 for page in pages_content if page['word_count'] < 10)
        return low_content_pages > len(pages_content) * 0.5