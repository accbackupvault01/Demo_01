# Healthcare Drug Information Chatbot - Setup Guide

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- Git
- At least 4GB of RAM (for embedding models)
- Internet connection (for web search functionality)

## Required API Keys

### OpenAI API Key (Required)
1. Visit [OpenAI Platform](https://platform.openai.com/)
2. Create an account or sign in
3. Navigate to API Keys section
4. Create a new API key
5. Copy the key for configuration

### Tavily API Key (Optional but Recommended)
1. Visit [Tavily](https://tavily.com/)
2. Sign up for an account
3. Get your API key from the dashboard
4. Copy the key for configuration

*Note: Without Tavily API key, the system will use fallback web search methods with limited functionality.*

## Installation Steps

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Demo_01
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv healthcare_chatbot_env

# Activate virtual environment
# On Windows:
healthcare_chatbot_env\Scripts\activate
# On macOS/Linux:
source healthcare_chatbot_env/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit the .env file with your API keys
nano .env  # or use your preferred editor
```

Update the following variables in `.env`:
```env
OPENAI_API_KEY=your_actual_openai_api_key_here
TAVILY_API_KEY=your_actual_tavily_api_key_here
SECRET_KEY=your_secure_secret_key_here
```

### 5. Create Required Directories

```bash
mkdir -p data/pdfs data/vector_store data/sessions logs
```

### 6. Download Required Models

The system will automatically download the sentence transformer model on first run. This may take a few minutes.

### 7. Run Tests (Optional)

```bash
python run_tests.py
```

### 8. Start the Application

```bash
python app.py
```

The application will be available at:
- Local: `http://localhost:12000`
- Network: `http://0.0.0.0:12000`

## Configuration Options

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `OPENAI_API_KEY` | OpenAI API key for chat completions | - | Yes |
| `TAVILY_API_KEY` | Tavily API key for web search | - | No |
| `FLASK_ENV` | Flask environment | development | No |
| `FLASK_DEBUG` | Enable Flask debug mode | True | No |
| `SECRET_KEY` | Flask secret key | - | Yes |
| `HOST` | Server host | 0.0.0.0 | No |
| `PORT` | Server port | 12000 | No |
| `VECTOR_DB_PATH` | Vector database storage path | ./data/vector_store | No |
| `PDF_STORAGE_PATH` | PDF files storage path | ./data/pdfs | No |
| `MAX_PDF_RESULTS` | Maximum PDF search results | 5 | No |
| `MAX_WEB_RESULTS` | Maximum web search results | 3 | No |
| `CHUNK_SIZE` | Text chunk size for processing | 1000 | No |
| `CHUNK_OVERLAP` | Text chunk overlap | 200 | No |

### Model Configuration

The system uses the following models by default:
- **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2`
- **Chat Model**: `gpt-3.5-turbo`
- **Temperature**: 0.3 (for consistent responses)

## Directory Structure

```
healthcare-chatbot/
├── app.py                 # Main Flask application
├── config/
│   └── settings.py        # Configuration settings
├── src/
│   ├── pdf_processor/     # PDF processing modules
│   ├── web_search/        # Web search integration
│   ├── rag_system/        # RAG implementation
│   ├── chatbot/           # Conversational AI
│   └── utils/             # Utility functions
├── static/                # Web interface assets
├── templates/             # HTML templates
├── data/                  # Data storage
│   ├── pdfs/              # Uploaded PDF files
│   ├── vector_store/      # Vector database
│   └── sessions/          # Session data
├── tests/                 # Test files
├── docs/                  # Documentation
└── logs/                  # Application logs
```

## Troubleshooting

### Common Issues

#### 1. Import Errors
```bash
# Ensure you're in the virtual environment
source healthcare_chatbot_env/bin/activate  # macOS/Linux
# or
healthcare_chatbot_env\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

#### 2. API Key Issues
- Verify your OpenAI API key is valid and has sufficient credits
- Check that the API key is correctly set in the `.env` file
- Ensure there are no extra spaces or quotes around the API key

#### 3. Memory Issues
- The embedding model requires significant RAM
- Close other applications to free up memory
- Consider using a smaller embedding model if needed

#### 4. Port Already in Use
```bash
# Change the port in .env file
PORT=12001

# Or kill the process using the port
# On Windows:
netstat -ano | findstr :12000
taskkill /PID <PID> /F

# On macOS/Linux:
lsof -ti:12000 | xargs kill -9
```

#### 5. PDF Processing Issues
- Ensure PDF files are not password-protected
- Check that PDF files are not corrupted
- Verify sufficient disk space for processing

### Performance Optimization

#### 1. Vector Database
- The ChromaDB database will grow over time
- Consider periodic cleanup of old web content
- Monitor disk space usage

#### 2. Memory Usage
- The system loads embedding models into memory
- Restart the application periodically if memory usage grows
- Consider using GPU acceleration for better performance

#### 3. API Rate Limits
- OpenAI API has rate limits based on your plan
- Implement request queuing for high-traffic scenarios
- Monitor API usage in the OpenAI dashboard

## Security Considerations

### 1. API Keys
- Never commit API keys to version control
- Use environment variables for all sensitive data
- Rotate API keys regularly

### 2. File Uploads
- PDF uploads are limited to 10MB by default
- Only PDF files are accepted
- Files are stored locally - ensure proper access controls

### 3. Session Management
- Sessions are stored locally by default
- Consider using Redis for production deployments
- Implement session cleanup for expired sessions

### 4. Network Security
- The application binds to 0.0.0.0 by default
- Use a reverse proxy (nginx) for production
- Implement HTTPS for secure communication

## Production Deployment

### 1. Environment Setup
```bash
# Set production environment
FLASK_ENV=production
FLASK_DEBUG=False

# Use a strong secret key
SECRET_KEY=your_very_secure_random_secret_key
```

### 2. Web Server
```bash
# Install gunicorn
pip install gunicorn

# Run with gunicorn
gunicorn -w 4 -b 0.0.0.0:12000 app:app
```

### 3. Process Management
Consider using systemd, supervisor, or Docker for process management.

### 4. Monitoring
- Monitor application logs in `logs/app.log`
- Set up health check endpoints
- Monitor API usage and costs

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the application logs in `logs/app.log`
3. Run the test suite: `python run_tests.py`
4. Check the API documentation in `docs/API.md`

## Next Steps

After successful setup:
1. Upload some pharmaceutical PDF documents
2. Test the chat functionality with sample queries
3. Explore the web search integration
4. Review the citation system
5. Customize the configuration for your needs