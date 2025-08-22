#!/usr/bin/env python3
"""
Test runner for the Healthcare Drug Information Chatbot
"""
import sys
import os
import subprocess
from pathlib import Path

def run_tests():
    """Run all tests"""
    print("🧪 Running Healthcare Drug Information Chatbot Tests")
    print("=" * 60)
    
    # Add project root to Python path
    project_root = Path(__file__).parent
    sys.path.insert(0, str(project_root))
    
    try:
        # Run pytest
        result = subprocess.run([
            sys.executable, '-m', 'pytest', 
            'tests/', 
            '-v',
            '--tb=short',
            '--color=yes'
        ], cwd=project_root)
        
        if result.returncode == 0:
            print("\n✅ All tests passed!")
        else:
            print("\n❌ Some tests failed!")
            
        return result.returncode
        
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return 1

def run_basic_validation():
    """Run basic validation without external dependencies"""
    print("🔍 Running Basic Validation Tests")
    print("=" * 40)
    
    try:
        # Test imports
        print("Testing imports...")
        
        from config.settings import DevelopmentConfig
        print("✅ Configuration module imported successfully")
        
        from src.pdf_processor.pdf_extractor import PDFExtractor
        print("✅ PDF processor module imported successfully")
        
        from src.web_search.web_searcher import WebSearcher
        print("✅ Web search module imported successfully")
        
        from src.rag_system.vector_store import HybridVectorStore
        print("✅ RAG system module imported successfully")
        
        from src.chatbot.session_manager import SessionManager
        print("✅ Session manager module imported successfully")
        
        from src.chatbot.healthcare_chatbot import HealthcareChatbot
        print("✅ Healthcare chatbot module imported successfully")
        
        # Test basic functionality
        print("\nTesting basic functionality...")
        
        # Test configuration
        config = DevelopmentConfig()
        print("✅ Configuration class instantiated")
        
        # Test session manager
        session_manager = SessionManager('./test_sessions')
        session = session_manager.get_session('test-123')
        assert session['session_id'] == 'test-123'
        print("✅ Session manager working")
        
        # Test web searcher
        searcher = WebSearcher()
        enhanced_query = searcher._enhance_medical_query("side effects")
        assert "side effects safety information" in enhanced_query
        print("✅ Web searcher query enhancement working")
        
        print("\n🎉 Basic validation completed successfully!")
        return 0
        
    except Exception as e:
        print(f"\n❌ Basic validation failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        # Cleanup
        import shutil
        if os.path.exists('./test_sessions'):
            shutil.rmtree('./test_sessions')

if __name__ == '__main__':
    print("Healthcare Drug Information Chatbot - Test Suite")
    print("=" * 60)
    
    # Check if pytest is available
    try:
        import pytest
        exit_code = run_tests()
    except ImportError:
        print("⚠️  pytest not available, running basic validation only")
        exit_code = run_basic_validation()
    
    sys.exit(exit_code)