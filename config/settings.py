"""
Configuration settings for the Healthcare Drug Information Chatbot
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).parent.parent

class Config:
    """Base configuration class"""
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    FLASK_ENV = os.getenv('FLASK_ENV', 'development')
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    # Server settings
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 12000))
    
    # API Keys
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    TAVILY_API_KEY = os.getenv('TAVILY_API_KEY')
    
    # Database paths
    VECTOR_DB_PATH = os.getenv('VECTOR_DB_PATH', str(BASE_DIR / 'data' / 'vector_store'))
    PDF_STORAGE_PATH = os.getenv('PDF_STORAGE_PATH', str(BASE_DIR / 'data' / 'pdfs'))
    
    # Search configuration
    MAX_PDF_RESULTS = int(os.getenv('MAX_PDF_RESULTS', 5))
    MAX_WEB_RESULTS = int(os.getenv('MAX_WEB_RESULTS', 3))
    SEARCH_TIMEOUT = int(os.getenv('SEARCH_TIMEOUT', 30))
    
    # Session configuration
    SESSION_TYPE = os.getenv('SESSION_TYPE', 'filesystem')
    SESSION_PERMANENT = os.getenv('SESSION_PERMANENT', 'False').lower() == 'true'
    SESSION_USE_SIGNER = os.getenv('SESSION_USE_SIGNER', 'True').lower() == 'true'
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', str(BASE_DIR / 'logs' / 'app.log'))
    
    # AI Model settings
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    CHAT_MODEL = "gpt-3.5-turbo"
    TEMPERATURE = 0.3
    MAX_TOKENS = 1000
    
    # PDF processing settings
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    
    # Web search settings
    WEB_SEARCH_DOMAINS = [
        "fda.gov",
        "drugs.com",
        "webmd.com",
        "mayoclinic.org",
        "medlineplus.gov"
    ]
    
    @classmethod
    def validate_config(cls):
        """Validate required configuration"""
        required_keys = ['OPENAI_API_KEY']
        missing_keys = [key for key in required_keys if not getattr(cls, key)]
        
        if missing_keys:
            raise ValueError(f"Missing required configuration: {', '.join(missing_keys)}")
        
        # Create necessary directories
        os.makedirs(cls.VECTOR_DB_PATH, exist_ok=True)
        os.makedirs(cls.PDF_STORAGE_PATH, exist_ok=True)
        os.makedirs(os.path.dirname(cls.LOG_FILE), exist_ok=True)

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    FLASK_ENV = 'production'

# Configuration mapping
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}