# Healthcare Drug Information Chatbot with Hybrid Search

A comprehensive GENAI-enabled Q&A chatbot for healthcare documentation that assists healthcare providers, patients, and caregivers by extracting and presenting drug information from both pharmaceutical PDF documents and real-time internet searches.

## Features

### 🔍 Hybrid Information Retrieval
- **PDF Processing**: Extract and process pharmaceutical PDF files from brand websites
- **Internet Search**: Perform real-time web searches for up-to-date drug information
- **Integration**: Combine information from both sources for comprehensive responses

### 💬 Conversational AI
- Contextual awareness with conversation history
- User-friendly, easy-to-understand responses
- Patient-specific advice based on queries
- Follow-up question handling

### 📚 Dual Citation System
- PDF page references from specific documents
- Web source URLs with recency indicators
- Source prioritization and traceability
- Clear distinction between static and dynamic content

### 🏥 Healthcare Information Coverage
- Dosage guidelines
- Administration methods
- Contraindications
- Side effects
- Drug interactions
- Patient precautions
- Recent safety updates and recalls

## Architecture

The system uses a hybrid retrieval-augmented generation (RAG) architecture combining:
- Local PDF vector database for pharmaceutical documentation
- Real-time web search API integration
- Smart routing logic for optimal information sources
- Response synthesis from multiple sources with clear attribution

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. Run the application:
   ```bash
   python app.py
   ```

4. Access the web interface at `http://localhost:12000`

## Project Structure

```
healthcare-chatbot/
├── app.py                 # Main Flask application
├── config/               # Configuration files
├── src/                  # Source code
│   ├── pdf_processor/    # PDF processing modules
│   ├── web_search/       # Web search integration
│   ├── rag_system/       # RAG implementation
│   ├── chatbot/          # Conversational AI
│   └── utils/            # Utility functions
├── static/               # Web interface assets
├── templates/            # HTML templates
├── data/                 # PDF documents and vector stores
├── tests/                # Test files
└── docs/                 # Documentation
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This chatbot is designed to provide information and should not replace professional medical advice. Always consult with healthcare professionals for medical decisions.