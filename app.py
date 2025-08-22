"""
Healthcare Drug Information Chatbot with Hybrid Search
Main Flask application
"""
import os
import logging
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from flask_session import Session
import uuid
from datetime import datetime

from config.settings import config
from src.chatbot.healthcare_chatbot import HealthcareChatbot
from src.utils.logger import setup_logger

def create_app(config_name=None):
    """Application factory"""
    app = Flask(__name__)
    
    # Load configuration
    config_name = config_name or os.getenv('FLASK_ENV', 'development')
    app.config.from_object(config[config_name])
    
    # Validate configuration
    config[config_name].validate_config()
    
    # Initialize extensions
    CORS(app, supports_credentials=True)
    Session(app)
    
    # Setup logging
    setup_logger(app.config['LOG_LEVEL'], app.config['LOG_FILE'])
    logger = logging.getLogger(__name__)
    
    # Initialize chatbot
    chatbot = HealthcareChatbot(app.config)
    
    @app.route('/')
    def index():
        """Main page"""
        return render_template('index.html')
    
    @app.route('/api/chat', methods=['POST'])
    def chat():
        """Chat endpoint"""
        try:
            data = request.get_json()
            
            if not data or 'message' not in data:
                return jsonify({'error': 'Message is required'}), 400
            
            user_message = data['message']
            
            # Get or create session ID
            if 'session_id' not in session:
                session['session_id'] = str(uuid.uuid4())
            
            session_id = session['session_id']
            
            # Process the message
            response = chatbot.process_message(user_message, session_id)
            
            logger.info(f"Chat request processed for session {session_id}")
            
            return jsonify({
                'response': response['answer'],
                'sources': response['sources'],
                'session_id': session_id,
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"Error processing chat request: {str(e)}")
            return jsonify({'error': 'An error occurred processing your request'}), 500
    
    @app.route('/api/upload-pdf', methods=['POST'])
    def upload_pdf():
        """Upload PDF endpoint"""
        try:
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            
            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400
            
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are allowed'}), 400
            
            # Process the PDF
            result = chatbot.add_pdf_document(file)
            
            logger.info(f"PDF uploaded and processed: {file.filename}")
            
            return jsonify({
                'message': 'PDF uploaded and processed successfully',
                'document_id': result['document_id'],
                'pages_processed': result['pages_processed']
            })
            
        except Exception as e:
            logger.error(f"Error uploading PDF: {str(e)}")
            return jsonify({'error': 'An error occurred uploading the PDF'}), 500
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0'
        })
    
    @app.route('/api/session/clear', methods=['POST'])
    def clear_session():
        """Clear chat session"""
        try:
            if 'session_id' in session:
                session_id = session['session_id']
                chatbot.clear_session(session_id)
                session.pop('session_id', None)
                
            return jsonify({'message': 'Session cleared successfully'})
            
        except Exception as e:
            logger.error(f"Error clearing session: {str(e)}")
            return jsonify({'error': 'An error occurred clearing the session'}), 500
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Endpoint not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error'}), 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(
        host=app.config['HOST'],
        port=app.config['PORT'],
        debug=app.config['DEBUG']
    )