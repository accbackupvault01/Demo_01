#!/usr/bin/env python3
"""
Simplified Healthcare Drug Information Chatbot Demo
This version works without heavy ML dependencies to demonstrate core functionality
"""
import os
import logging
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import uuid
from datetime import datetime
import json

# Set up basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Simple in-memory storage for demo
sessions_store = {}
demo_responses = {
    "aspirin": {
        "answer": "Aspirin is a common pain reliever and anti-inflammatory medication. **Common side effects** include stomach upset, heartburn, and increased bleeding risk. **Dosage** typically ranges from 325-650mg every 4-6 hours for adults. **Contraindications** include active bleeding disorders and severe liver disease. Always consult your healthcare provider for personalized advice.",
        "sources": [
            {
                "id": 1,
                "content": "Aspirin may cause stomach irritation and bleeding in some patients...",
                "source_type": "pdf",
                "citation": "Aspirin_Prescribing_Information.pdf, Page 3",
                "filename": "Aspirin_Prescribing_Information.pdf",
                "page_number": 3,
                "score": 0.89
            },
            {
                "id": 2,
                "content": "FDA recommends caution when using aspirin in patients with bleeding disorders...",
                "source_type": "web",
                "citation": "FDA Drug Safety Communication - FDA.gov",
                "title": "FDA Drug Safety Communication",
                "url": "https://www.fda.gov/drugs/drug-safety-communications/aspirin-safety",
                "retrieval_timestamp": datetime.now().isoformat(),
                "recency_indicator": "Retrieved today",
                "score": 0.85
            }
        ]
    },
    "ibuprofen": {
        "answer": "Ibuprofen is a nonsteroidal anti-inflammatory drug (NSAID) used for pain relief and reducing inflammation. **Common side effects** include stomach upset, dizziness, and headache. **Dosage** for adults is typically 200-400mg every 4-6 hours, not exceeding 1200mg per day without medical supervision. **Contraindications** include severe heart failure and active peptic ulcer disease.",
        "sources": [
            {
                "id": 1,
                "content": "Ibuprofen should be taken with food to reduce stomach irritation...",
                "source_type": "pdf",
                "citation": "Ibuprofen_Patient_Information.pdf, Page 2",
                "filename": "Ibuprofen_Patient_Information.pdf",
                "page_number": 2,
                "score": 0.92
            }
        ]
    }
}

def create_app():
    """Create Flask application"""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'demo-secret-key'
    CORS(app, supports_credentials=True)
    
    @app.route('/')
    def index():
        """Main page"""
        return render_template('index.html')
    
    @app.route('/api/chat', methods=['POST'])
    def chat():
        """Chat endpoint - simplified demo version"""
        try:
            data = request.get_json()
            
            if not data or 'message' not in data:
                return jsonify({'error': 'Message is required'}), 400
            
            user_message = data['message'].lower()
            
            # Get or create session ID
            if 'session_id' not in session:
                session['session_id'] = str(uuid.uuid4())
            
            session_id = session['session_id']
            
            # Initialize session if not exists
            if session_id not in sessions_store:
                sessions_store[session_id] = {
                    'messages': [],
                    'created': datetime.now().isoformat()
                }
            
            # Simple keyword matching for demo
            response_data = None
            for drug, data in demo_responses.items():
                if drug in user_message:
                    response_data = data
                    break
            
            if not response_data:
                # Default response
                response_data = {
                    "answer": "I can help you with drug information including dosages, side effects, and safety information. Try asking about common medications like aspirin or ibuprofen. **Medical Disclaimer:** This information is for educational purposes only and should not replace professional medical advice.",
                    "sources": []
                }
            
            # Store conversation
            sessions_store[session_id]['messages'].append({
                'user': user_message,
                'assistant': response_data['answer'],
                'timestamp': datetime.now().isoformat()
            })
            
            logger.info(f"Chat request processed for session {session_id}")
            
            return jsonify({
                'response': response_data['answer'],
                'sources': response_data['sources'],
                'session_id': session_id,
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"Error processing chat request: {str(e)}")
            return jsonify({'error': 'An error occurred processing your request'}), 500
    
    @app.route('/api/upload-pdf', methods=['POST'])
    def upload_pdf():
        """PDF upload endpoint - demo version"""
        try:
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            
            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400
            
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are allowed'}), 400
            
            # Simulate PDF processing
            logger.info(f"Demo: PDF uploaded: {file.filename}")
            
            return jsonify({
                'message': 'PDF uploaded and processed successfully (Demo Mode)',
                'document_id': str(uuid.uuid4()),
                'pages_processed': 25,
                'note': 'This is a demo - actual PDF processing requires full installation'
            })
            
        except Exception as e:
            logger.error(f"Error uploading PDF: {str(e)}")
            return jsonify({'error': 'An error occurred uploading the PDF'}), 500
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({
            'status': 'healthy',
            'mode': 'demo',
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0-demo'
        })
    
    @app.route('/api/session/clear', methods=['POST'])
    def clear_session():
        """Clear chat session"""
        try:
            if 'session_id' in session:
                session_id = session['session_id']
                if session_id in sessions_store:
                    del sessions_store[session_id]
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
    print("🏥 Healthcare Drug Information Chatbot - Demo Mode")
    print("=" * 60)
    print("This is a simplified demo version that works without heavy ML dependencies.")
    print("For full functionality, install all requirements and use app.py")
    print("=" * 60)
    
    app = create_app()
    
    print(f"🚀 Starting demo server...")
    print(f"📱 Web interface: http://localhost:8080")
    print(f"🔗 Health check: http://localhost:8080/api/health")
    print("💡 Try asking about 'aspirin' or 'ibuprofen' to see demo responses")
    
    app.run(
        host='0.0.0.0',
        port=8080,
        debug=True
    )