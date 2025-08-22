// Healthcare Drug Information Chatbot - Frontend JavaScript

class HealthcareChatbot {
    constructor() {
        this.sessionId = null;
        this.messageCount = 0;
        this.isProcessing = false;
        
        this.initializeElements();
        this.bindEvents();
        this.initializeChat();
    }
    
    initializeElements() {
        // Chat elements
        this.messagesArea = document.getElementById('messagesArea');
        this.messageInput = document.getElementById('messageInput');
        this.sendBtn = document.getElementById('sendBtn');
        
        // UI elements
        this.sessionIdSpan = document.getElementById('sessionId');
        this.messageCountSpan = document.getElementById('messageCount');
        this.pdfCountSpan = document.getElementById('pdfCount');
        
        // Modal elements
        this.uploadModal = document.getElementById('uploadModal');
        this.uploadBtn = document.getElementById('uploadBtn');
        this.clearBtn = document.getElementById('clearBtn');
        this.fileInput = document.getElementById('fileInput');
        this.uploadArea = document.getElementById('uploadArea');
        this.uploadProgress = document.getElementById('uploadProgress');
        
        // Loading overlay
        this.loadingOverlay = document.getElementById('loadingOverlay');
        
        // Quick action buttons
        this.quickBtns = document.querySelectorAll('.quick-btn');
    }
    
    bindEvents() {
        // Send message events
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // Auto-resize textarea
        this.messageInput.addEventListener('input', () => {
            this.messageInput.style.height = 'auto';
            this.messageInput.style.height = this.messageInput.scrollHeight + 'px';
        });
        
        // Quick action buttons
        this.quickBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const query = btn.getAttribute('data-query');
                this.messageInput.value = query;
                this.sendMessage();
            });
        });
        
        // Upload modal events
        this.uploadBtn.addEventListener('click', () => this.showUploadModal());
        this.uploadModal.querySelector('.modal-close').addEventListener('click', () => this.hideUploadModal());
        this.uploadModal.addEventListener('click', (e) => {
            if (e.target === this.uploadModal) this.hideUploadModal();
        });
        
        // File upload events
        this.fileInput.addEventListener('change', (e) => this.handleFileSelect(e));
        this.uploadArea.addEventListener('dragover', (e) => this.handleDragOver(e));
        this.uploadArea.addEventListener('drop', (e) => this.handleFileDrop(e));
        this.uploadArea.addEventListener('click', () => this.fileInput.click());
        
        // Clear chat
        this.clearBtn.addEventListener('click', () => this.clearChat());
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey || e.metaKey) {
                switch(e.key) {
                    case 'k':
                        e.preventDefault();
                        this.messageInput.focus();
                        break;
                    case 'u':
                        e.preventDefault();
                        this.showUploadModal();
                        break;
                }
            }
        });
    }
    
    initializeChat() {
        this.messageInput.focus();
        this.updateSessionInfo();
    }
    
    async sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message || this.isProcessing) return;
        
        this.isProcessing = true;
        this.messageInput.value = '';
        this.messageInput.style.height = 'auto';
        
        // Add user message to chat
        this.addMessage(message, 'user');
        
        // Show loading
        this.showLoading();
        
        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message: message })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.error) {
                throw new Error(data.error);
            }
            
            // Update session info
            if (data.session_id) {
                this.sessionId = data.session_id;
                this.updateSessionInfo();
            }
            
            // Add assistant response
            this.addMessage(data.response, 'assistant', data.sources);
            
            // Update message count
            this.messageCount += 2;
            this.updateSessionInfo();
            
        } catch (error) {
            console.error('Error sending message:', error);
            this.addMessage(
                'I apologize, but I encountered an error processing your request. Please try again.',
                'assistant',
                [],
                true
            );
        } finally {
            this.hideLoading();
            this.isProcessing = false;
            this.messageInput.focus();
        }
    }
    
    addMessage(content, sender, sources = [], isError = false) {
        // Remove welcome message if it exists
        const welcomeMessage = this.messagesArea.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.innerHTML = sender === 'user' ? '<i class="fas fa-user"></i>' : '<i class="fas fa-robot"></i>';
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        
        const messageText = document.createElement('div');
        messageText.className = 'message-text';
        
        if (isError) {
            messageText.innerHTML = `<i class="fas fa-exclamation-triangle"></i> ${content}`;
            messageContent.style.borderColor = 'var(--danger-color)';
            messageContent.style.backgroundColor = '#fef2f2';
        } else {
            messageText.innerHTML = this.formatMessageContent(content);
        }
        
        messageContent.appendChild(messageText);
        
        // Add sources if available
        if (sources && sources.length > 0) {
            const sourcesDiv = this.createSourcesDiv(sources);
            messageContent.appendChild(sourcesDiv);
        }
        
        messageDiv.appendChild(avatar);
        messageDiv.appendChild(messageContent);
        
        this.messagesArea.appendChild(messageDiv);
        this.scrollToBottom();
    }
    
    createSourcesDiv(sources) {
        const sourcesDiv = document.createElement('div');
        sourcesDiv.className = 'message-sources';
        
        const sourcesHeader = document.createElement('div');
        sourcesHeader.className = 'sources-header';
        sourcesHeader.innerHTML = '<i class="fas fa-link"></i> Sources:';
        sourcesDiv.appendChild(sourcesHeader);
        
        sources.forEach((source, index) => {
            const sourceItem = document.createElement('div');
            sourceItem.className = 'source-item';
            
            const sourceType = document.createElement('span');
            sourceType.className = `source-type ${source.source_type}`;
            sourceType.textContent = source.source_type === 'pdf' ? 'PDF Document' : 'Web Source';
            
            const sourceCitation = document.createElement('div');
            sourceCitation.className = 'source-citation';
            sourceCitation.textContent = source.citation;
            
            sourceItem.appendChild(sourceType);
            sourceItem.appendChild(sourceCitation);
            
            // Add recency indicator for web sources
            if (source.source_type === 'web' && source.recency_indicator) {
                const recencySpan = document.createElement('span');
                recencySpan.style.fontSize = '0.75rem';
                recencySpan.style.color = 'var(--text-secondary)';
                recencySpan.style.fontStyle = 'italic';
                recencySpan.textContent = ` • ${source.recency_indicator}`;
                sourceCitation.appendChild(recencySpan);
            }
            
            // Add content preview
            if (source.content) {
                const sourceContent = document.createElement('div');
                sourceContent.className = 'source-content';
                sourceContent.textContent = source.content.substring(0, 150) + '...';
                sourceItem.appendChild(sourceContent);
            }
            
            sourcesDiv.appendChild(sourceItem);
        });
        
        return sourcesDiv;
    }
    
    formatMessageContent(content) {
        // Convert markdown-like formatting to HTML
        content = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        content = content.replace(/\*(.*?)\*/g, '<em>$1</em>');
        content = content.replace(/\n/g, '<br>');
        
        // Format lists
        content = content.replace(/^- (.+)$/gm, '<li>$1</li>');
        content = content.replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>');
        
        return content;
    }
    
    showLoading() {
        this.loadingOverlay.style.display = 'flex';
        this.sendBtn.disabled = true;
        this.sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    }
    
    hideLoading() {
        this.loadingOverlay.style.display = 'none';
        this.sendBtn.disabled = false;
        this.sendBtn.innerHTML = '<i class="fas fa-paper-plane"></i>';
    }
    
    scrollToBottom() {
        this.messagesArea.scrollTop = this.messagesArea.scrollHeight;
    }
    
    updateSessionInfo() {
        this.sessionIdSpan.textContent = this.sessionId ? this.sessionId.substring(0, 8) + '...' : 'Not started';
        this.messageCountSpan.textContent = this.messageCount;
    }
    
    // Upload Modal Methods
    showUploadModal() {
        this.uploadModal.classList.add('show');
        this.resetUploadArea();
    }
    
    hideUploadModal() {
        this.uploadModal.classList.remove('show');
    }
    
    resetUploadArea() {
        this.uploadArea.style.display = 'block';
        this.uploadProgress.style.display = 'none';
        this.fileInput.value = '';
    }
    
    handleDragOver(e) {
        e.preventDefault();
        this.uploadArea.style.borderColor = 'var(--primary-color)';
        this.uploadArea.style.backgroundColor = '#f8fafc';
    }
    
    handleFileDrop(e) {
        e.preventDefault();
        this.uploadArea.style.borderColor = 'var(--border-color)';
        this.uploadArea.style.backgroundColor = 'transparent';
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            this.uploadFile(files[0]);
        }
    }
    
    handleFileSelect(e) {
        const file = e.target.files[0];
        if (file) {
            this.uploadFile(file);
        }
    }
    
    async uploadFile(file) {
        if (!file.type.includes('pdf')) {
            alert('Please select a PDF file.');
            return;
        }
        
        if (file.size > 10 * 1024 * 1024) { // 10MB limit
            alert('File size must be less than 10MB.');
            return;
        }
        
        this.uploadArea.style.display = 'none';
        this.uploadProgress.style.display = 'block';
        
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            const response = await fetch('/api/upload-pdf', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.error) {
                throw new Error(data.error);
            }
            
            // Success
            alert(`PDF uploaded successfully! Processed ${data.pages_processed} pages.`);
            this.hideUploadModal();
            
            // Update PDF count (simplified)
            const currentCount = parseInt(this.pdfCountSpan.textContent);
            this.pdfCountSpan.textContent = currentCount + 1;
            
        } catch (error) {
            console.error('Error uploading file:', error);
            alert('Error uploading file: ' + error.message);
            this.resetUploadArea();
        }
    }
    
    async clearChat() {
        if (!confirm('Are you sure you want to clear the chat history?')) {
            return;
        }
        
        try {
            const response = await fetch('/api/session/clear', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            if (response.ok) {
                // Clear the messages area
                this.messagesArea.innerHTML = `
                    <div class="welcome-message">
                        <div class="welcome-content">
                            <i class="fas fa-robot"></i>
                            <h3>Welcome to the Healthcare Drug Information Assistant</h3>
                            <p>I can help you with:</p>
                            <ul>
                                <li><i class="fas fa-check"></i> Drug dosage and administration information</li>
                                <li><i class="fas fa-check"></i> Side effects and contraindications</li>
                                <li><i class="fas fa-check"></i> Drug interactions and safety alerts</li>
                                <li><i class="fas fa-check"></i> Recent FDA updates and recalls</li>
                            </ul>
                            <p class="disclaimer">
                                <i class="fas fa-exclamation-triangle"></i>
                                <strong>Medical Disclaimer:</strong> This information is for educational purposes only and should not replace professional medical advice.
                            </p>
                        </div>
                    </div>
                `;
                
                // Reset session info
                this.sessionId = null;
                this.messageCount = 0;
                this.updateSessionInfo();
                
            } else {
                throw new Error('Failed to clear session');
            }
            
        } catch (error) {
            console.error('Error clearing chat:', error);
            alert('Error clearing chat: ' + error.message);
        }
    }
    
    // Utility Methods
    showNotification(message, type = 'info') {
        // Simple notification system (could be enhanced)
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 1rem 1.5rem;
            border-radius: 8px;
            color: white;
            z-index: 1000;
            animation: slideIn 0.3s ease-out;
        `;
        
        switch(type) {
            case 'success':
                notification.style.backgroundColor = 'var(--success-color)';
                break;
            case 'error':
                notification.style.backgroundColor = 'var(--danger-color)';
                break;
            case 'warning':
                notification.style.backgroundColor = 'var(--warning-color)';
                break;
            default:
                notification.style.backgroundColor = 'var(--primary-color)';
        }
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }
}

// Initialize the chatbot when the page loads
document.addEventListener('DOMContentLoaded', () => {
    window.chatbot = new HealthcareChatbot();
});

// Add CSS for notification animation
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
`;
document.head.appendChild(style);