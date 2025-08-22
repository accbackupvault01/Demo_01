"""
Basic functionality tests for the Healthcare Drug Information Chatbot
"""
import pytest
import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config.settings import DevelopmentConfig
from src.pdf_processor.pdf_extractor import PDFExtractor
from src.pdf_processor.text_chunker import TextChunker
from src.web_search.web_searcher import WebSearcher
from src.rag_system.vector_store import HybridVectorStore
from src.chatbot.session_manager import SessionManager

class TestBasicFunctionality:
    """Test basic functionality of core components"""
    
    def setup_method(self):
        """Setup test environment"""
        self.config = {
            'VECTOR_DB_PATH': './test_data/vector_store',
            'PDF_STORAGE_PATH': './test_data/pdfs',
            'EMBEDDING_MODEL': 'sentence-transformers/all-MiniLM-L6-v2',
            'CHUNK_SIZE': 500,
            'CHUNK_OVERLAP': 100,
            'OPENAI_API_KEY': 'test-key',
            'TAVILY_API_KEY': None
        }
        
        # Create test directories
        os.makedirs('./test_data/vector_store', exist_ok=True)
        os.makedirs('./test_data/pdfs', exist_ok=True)
    
    def test_pdf_extractor_initialization(self):
        """Test PDF extractor initialization"""
        extractor = PDFExtractor(self.config['PDF_STORAGE_PATH'])
        assert extractor.storage_path.exists()
    
    def test_text_chunker_initialization(self):
        """Test text chunker initialization"""
        chunker = TextChunker(
            chunk_size=self.config['CHUNK_SIZE'],
            chunk_overlap=self.config['CHUNK_OVERLAP']
        )
        assert chunker.chunk_size == 500
        assert chunker.chunk_overlap == 100
    
    def test_web_searcher_initialization(self):
        """Test web searcher initialization"""
        searcher = WebSearcher(
            tavily_api_key=self.config.get('TAVILY_API_KEY'),
            trusted_domains=['fda.gov', 'drugs.com']
        )
        assert 'fda.gov' in searcher.trusted_domains
        assert 'drugs.com' in searcher.trusted_domains
    
    def test_session_manager_initialization(self):
        """Test session manager initialization"""
        session_manager = SessionManager('./test_data/sessions')
        assert session_manager.session_storage_path.exists()
    
    def test_session_creation(self):
        """Test session creation and management"""
        session_manager = SessionManager('./test_data/sessions')
        
        # Create a new session
        session = session_manager.get_session('test-session-123')
        
        assert session['session_id'] == 'test-session-123'
        assert session['turn_count'] == 0
        assert len(session['conversation_history']) == 0
    
    def test_session_update(self):
        """Test session update functionality"""
        session_manager = SessionManager('./test_data/sessions')
        
        # Create and update session
        session_id = 'test-session-update'
        session_manager.update_session(
            session_id,
            "What are the side effects of aspirin?",
            "Common side effects of aspirin include stomach upset and bleeding.",
            [{'source_type': 'pdf', 'citation': 'Test Document, Page 1'}]
        )
        
        # Retrieve session
        session = session_manager.get_session(session_id)
        
        assert session['turn_count'] == 1
        assert len(session['conversation_history']) == 1
        assert 'aspirin' in session['conversation_history'][0]['user_message']
    
    def test_text_chunking(self):
        """Test text chunking functionality"""
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        
        # Create sample PDF data
        sample_pdf_data = {
            'document_id': 'test-doc-123',
            'filename': 'test_document.pdf',
            'extraction_timestamp': '2024-01-01T00:00:00',
            'pages': [
                {
                    'page_number': 1,
                    'text': 'This is a test document about drug information. ' * 10,
                    'sections': [{'type': 'dosage', 'keyword': 'dosage'}]
                }
            ]
        }
        
        documents = chunker.chunk_pdf_document(sample_pdf_data)
        
        assert len(documents) > 0
        assert documents[0].metadata['document_id'] == 'test-doc-123'
        assert documents[0].metadata['filename'] == 'test_document.pdf'
        assert documents[0].metadata['page_number'] == 1
    
    def test_web_content_chunking(self):
        """Test web content chunking"""
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        
        sample_content = "This is sample web content about drug safety. " * 10
        documents = chunker.chunk_web_content(
            sample_content,
            "https://example.com/drug-info",
            "Drug Safety Information"
        )
        
        assert len(documents) > 0
        assert documents[0].metadata['source_type'] == 'web'
        assert documents[0].metadata['source_url'] == "https://example.com/drug-info"
        assert documents[0].metadata['title'] == "Drug Safety Information"
    
    def test_query_enhancement(self):
        """Test medical query enhancement"""
        searcher = WebSearcher()
        
        # Test query enhancement
        enhanced_query = searcher._enhance_medical_query("side effects of ibuprofen")
        assert "side effects safety information" in enhanced_query
        
        enhanced_query2 = searcher._enhance_medical_query("how much aspirin")
        assert "dosage information FDA" in enhanced_query2
    
    def test_configuration_validation(self):
        """Test configuration validation"""
        # Test valid configuration
        config = DevelopmentConfig()
        config.OPENAI_API_KEY = "test-key"
        
        try:
            config.validate_config()
            # Should not raise an exception
            assert True
        except ValueError:
            assert False, "Valid configuration should not raise ValueError"
    
    def teardown_method(self):
        """Cleanup test environment"""
        import shutil
        
        # Clean up test directories
        if os.path.exists('./test_data'):
            shutil.rmtree('./test_data')

if __name__ == '__main__':
    pytest.main([__file__])