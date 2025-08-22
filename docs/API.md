# Healthcare Drug Information Chatbot - API Documentation

## Overview

The Healthcare Drug Information Chatbot provides a RESTful API for interacting with the hybrid search system. The API supports chat interactions, PDF document uploads, and session management.

## Base URL

```
http://localhost:12000/api
```

## Authentication

Currently, the API does not require authentication. In production environments, consider implementing proper authentication and authorization.

## Endpoints

### 1. Chat Endpoint

Send a message to the chatbot and receive a response with sources.

**Endpoint:** `POST /api/chat`

**Request Body:**
```json
{
    "message": "What are the side effects of aspirin?"
}
```

**Response:**
```json
{
    "response": "Common side effects of aspirin include stomach upset, heartburn, and increased bleeding risk. Always consult your healthcare provider for personalized advice.",
    "sources": [
        {
            "id": 1,
            "content": "Aspirin may cause stomach irritation and bleeding...",
            "source_type": "pdf",
            "citation": "Aspirin_Prescribing_Information.pdf, Page 3",
            "filename": "Aspirin_Prescribing_Information.pdf",
            "page_number": 3,
            "score": 0.89
        },
        {
            "id": 2,
            "content": "Recent FDA safety communication regarding aspirin...",
            "source_type": "web",
            "citation": "FDA Safety Communication - FDA.gov",
            "title": "FDA Safety Communication",
            "url": "https://www.fda.gov/drugs/drug-safety-communications/...",
            "retrieval_timestamp": "2024-01-15T10:30:00",
            "recency_indicator": "Retrieved today",
            "score": 0.85
        }
    ],
    "search_strategy": {
        "use_pdf": true,
        "use_web": true,
        "priority": "pdf",
        "query_type": "static_info",
        "confidence": 0.7
    },
    "session_id": "abc123-def456-ghi789",
    "timestamp": "2024-01-15T10:30:00"
}
```

**Error Response:**
```json
{
    "error": "Message is required"
}
```

**Status Codes:**
- `200 OK`: Successful response
- `400 Bad Request`: Invalid request body
- `500 Internal Server Error`: Server error

### 2. PDF Upload Endpoint

Upload a pharmaceutical PDF document to the knowledge base.

**Endpoint:** `POST /api/upload-pdf`

**Request:** Multipart form data with file upload

**cURL Example:**
```bash
curl -X POST \
  http://localhost:12000/api/upload-pdf \
  -F "file=@/path/to/document.pdf"
```

**Response:**
```json
{
    "message": "PDF uploaded and processed successfully",
    "document_id": "doc-abc123-def456",
    "pages_processed": 25,
    "chunks_created": 87,
    "filename": "document.pdf",
    "status": "success"
}
```

**Error Response:**
```json
{
    "error": "Only PDF files are allowed"
}
```

**Status Codes:**
- `200 OK`: File uploaded successfully
- `400 Bad Request`: Invalid file or no file provided
- `500 Internal Server Error`: Processing error

**File Requirements:**
- File type: PDF only
- Maximum size: 10MB
- File must not be password-protected

### 3. Health Check Endpoint

Check the health status of the API.

**Endpoint:** `GET /api/health`

**Response:**
```json
{
    "status": "healthy",
    "timestamp": "2024-01-15T10:30:00",
    "version": "1.0.0"
}
```

**Status Codes:**
- `200 OK`: Service is healthy

### 4. Clear Session Endpoint

Clear the current chat session and conversation history.

**Endpoint:** `POST /api/session/clear`

**Response:**
```json
{
    "message": "Session cleared successfully"
}
```

**Error Response:**
```json
{
    "error": "An error occurred clearing the session"
}
```

**Status Codes:**
- `200 OK`: Session cleared successfully
- `500 Internal Server Error`: Error clearing session

## Data Models

### Message Object

```json
{
    "message": "string"  // Required: User's message/question
}
```

### Source Object

```json
{
    "id": "integer",           // Source identifier
    "content": "string",       // Relevant content excerpt
    "source_type": "string",   // "pdf" or "web"
    "citation": "string",      // Human-readable citation
    "score": "float",          // Relevance score (0-1)
    
    // PDF-specific fields
    "filename": "string",      // PDF filename
    "page_number": "integer",  // Page number
    "document_id": "string",   // Document identifier
    "sections": ["string"],    // Identified sections
    
    // Web-specific fields
    "title": "string",         // Web page title
    "url": "string",           // Source URL
    "retrieval_timestamp": "string",  // ISO timestamp
    "published_date": "string",       // Publication date if available
    "recency_indicator": "string"     // Human-readable recency
}
```

### Search Strategy Object

```json
{
    "use_pdf": "boolean",      // Whether PDF sources were used
    "use_web": "boolean",      // Whether web sources were used
    "priority": "string",      // "pdf" or "web" - which was prioritized
    "query_type": "string",    // "recent_info", "static_info", "safety_alerts", "general"
    "confidence": "float"      // Confidence in strategy selection (0-1)
}
```

## Error Handling

### Error Response Format

```json
{
    "error": "string",         // Error message
    "details": "string",       // Optional: Additional error details
    "timestamp": "string"      // ISO timestamp
}
```

### Common Error Codes

| Status Code | Description |
|-------------|-------------|
| 400 | Bad Request - Invalid input data |
| 404 | Not Found - Endpoint not found |
| 413 | Payload Too Large - File too large |
| 415 | Unsupported Media Type - Invalid file type |
| 429 | Too Many Requests - Rate limit exceeded |
| 500 | Internal Server Error - Server error |

## Rate Limiting

Currently, no rate limiting is implemented. For production use, consider implementing rate limiting based on:
- IP address
- Session ID
- API key (if authentication is added)

## Session Management

### Session Lifecycle

1. **Session Creation**: Automatically created on first chat message
2. **Session Persistence**: Maintained across multiple requests
3. **Session Expiration**: Sessions expire after 24 hours of inactivity
4. **Session Cleanup**: Expired sessions are automatically cleaned up

### Session Context

The system maintains conversation context including:
- Previous messages and responses
- User type identification (patient, healthcare provider, caregiver)
- Topics discussed
- Drugs mentioned

## Search Behavior

### Query Analysis

The system analyzes queries to determine the optimal search strategy:

1. **Recent Information Queries**: Prioritize web search
   - Keywords: "recent", "latest", "new", "2024", "alert", "recall"
   - Example: "Are there any recent recalls for ibuprofen?"

2. **Static Information Queries**: Prioritize PDF sources
   - Keywords: "dosage", "contraindication", "side effect", "mechanism"
   - Example: "What is the recommended dosage for aspirin?"

3. **Safety Alert Queries**: Prioritize web search with high confidence
   - Keywords: "safety", "alert", "warning", "FDA", "black box"
   - Example: "Are there any FDA warnings for this medication?"

### Source Prioritization

1. **PDF Sources**: 
   - Official pharmaceutical documents
   - Prescribing information
   - Clinical trial data

2. **Web Sources**:
   - FDA.gov (highest trust)
   - NIH.gov
   - Mayo Clinic
   - Drugs.com
   - WebMD

## Integration Examples

### JavaScript/Frontend Integration

```javascript
// Send chat message
async function sendMessage(message) {
    const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: message })
    });
    
    const data = await response.json();
    return data;
}

// Upload PDF
async function uploadPDF(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch('/api/upload-pdf', {
        method: 'POST',
        body: formData
    });
    
    const data = await response.json();
    return data;
}
```

### Python Integration

```python
import requests

# Send chat message
def send_message(message, base_url="http://localhost:12000"):
    response = requests.post(
        f"{base_url}/api/chat",
        json={"message": message}
    )
    return response.json()

# Upload PDF
def upload_pdf(file_path, base_url="http://localhost:12000"):
    with open(file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(
            f"{base_url}/api/upload-pdf",
            files=files
        )
    return response.json()
```

### cURL Examples

```bash
# Send chat message
curl -X POST http://localhost:12000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What are the side effects of aspirin?"}'

# Upload PDF
curl -X POST http://localhost:12000/api/upload-pdf \
  -F "file=@document.pdf"

# Health check
curl -X GET http://localhost:12000/api/health

# Clear session
curl -X POST http://localhost:12000/api/session/clear
```

## Best Practices

### 1. Message Formatting
- Use clear, specific questions
- Include drug names when relevant
- Specify the type of information needed (dosage, side effects, etc.)

### 2. Error Handling
- Always check response status codes
- Handle network errors gracefully
- Implement retry logic for transient errors

### 3. File Uploads
- Validate file type and size before uploading
- Show upload progress for large files
- Handle upload failures gracefully

### 4. Session Management
- Store session IDs for context continuity
- Handle session expiration
- Clear sessions when appropriate

## Security Considerations

### 1. Input Validation
- All user inputs are validated and sanitized
- File uploads are restricted to PDF format
- Maximum file size limits are enforced

### 2. Data Privacy
- No personal health information is stored permanently
- Session data is automatically cleaned up
- PDF content is processed locally

### 3. API Security
- Consider implementing authentication for production
- Use HTTPS in production environments
- Implement rate limiting to prevent abuse

## Monitoring and Logging

### Application Logs
- All API requests are logged
- Error details are captured for debugging
- Performance metrics are tracked

### Health Monitoring
- Use the `/api/health` endpoint for monitoring
- Monitor response times and error rates
- Set up alerts for service degradation

## Future Enhancements

### Planned Features
1. Authentication and authorization
2. User management and profiles
3. Advanced analytics and reporting
4. Webhook support for real-time updates
5. Bulk PDF processing
6. Custom model fine-tuning

### API Versioning
Future API versions will be available at:
- `/api/v2/...`
- `/api/v3/...`

Current version (v1) will remain available for backward compatibility.