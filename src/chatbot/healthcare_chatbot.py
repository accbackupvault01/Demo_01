"""
Main healthcare chatbot with hybrid search capabilities
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import openai
from openai import OpenAI

from .session_manager import SessionManager
from ..rag_system.retrieval_system import HybridRetrievalSystem
from ..pdf_processor.pdf_extractor import PDFExtractor
from ..pdf_processor.text_chunker import TextChunker

logger = logging.getLogger(__name__)

class HealthcareChatbot:
    """Healthcare Drug Information Chatbot with Hybrid Search"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Initialize OpenAI client
        if not config.get('OPENAI_API_KEY'):
            raise ValueError("OpenAI API key is required")
        
        self.openai_client = OpenAI(api_key=config['OPENAI_API_KEY'])
        
        # Initialize components
        self.session_manager = SessionManager(
            session_storage_path=config.get('VECTOR_DB_PATH', './data') + '/sessions'
        )
        
        self.retrieval_system = HybridRetrievalSystem(config)
        
        self.pdf_extractor = PDFExtractor(config['PDF_STORAGE_PATH'])
        self.text_chunker = TextChunker(
            chunk_size=config.get('CHUNK_SIZE', 1000),
            chunk_overlap=config.get('CHUNK_OVERLAP', 200)
        )
        
        # System prompts
        self.system_prompt = self._create_system_prompt()
        
        logger.info("Healthcare chatbot initialized successfully")
    
    def process_message(self, user_message: str, session_id: str) -> Dict[str, Any]:
        """
        Process user message and generate response
        
        Args:
            user_message: User's message
            session_id: Session identifier
            
        Returns:
            Dictionary containing response and sources
        """
        try:
            # Get session context
            session = self.session_manager.get_session(session_id)
            conversation_context = self.session_manager.get_conversation_context(session_id)
            
            # Retrieve relevant information
            retrieval_results = self.retrieval_system.retrieve_information(
                user_message,
                session_context=session.get('context', {})
            )
            
            # Generate response
            response = self._generate_response(
                user_message,
                retrieval_results,
                conversation_context
            )
            
            # Format sources with citations
            formatted_sources = self._format_sources_with_citations(retrieval_results['sources'])
            
            # Update session
            self.session_manager.update_session(
                session_id,
                user_message,
                response,
                formatted_sources,
                {
                    'search_strategy': retrieval_results.get('search_strategy', {}),
                    'total_sources': retrieval_results.get('total_sources', 0)
                }
            )
            
            return {
                'answer': response,
                'sources': formatted_sources,
                'search_strategy': retrieval_results.get('search_strategy', {}),
                'session_summary': self.session_manager.get_session_summary(session_id)
            }
            
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            return {
                'answer': "I apologize, but I encountered an error processing your request. Please try again or rephrase your question.",
                'sources': [],
                'error': str(e)
            }
    
    def add_pdf_document(self, pdf_file) -> Dict[str, Any]:
        """Add a PDF document to the knowledge base"""
        try:
            # Extract text from PDF
            pdf_data = self.pdf_extractor.extract_text_from_pdf(pdf_file)
            
            # Chunk the document
            documents = self.text_chunker.chunk_pdf_document(pdf_data)
            
            # Add to vector store
            result = self.retrieval_system.vector_store.add_pdf_documents(documents)
            
            logger.info(f"Added PDF document: {pdf_data['filename']} with {len(documents)} chunks")
            
            return {
                'document_id': pdf_data['document_id'],
                'filename': pdf_data['filename'],
                'pages_processed': pdf_data['total_pages'],
                'chunks_created': len(documents),
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Error adding PDF document: {str(e)}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def clear_session(self, session_id: str):
        """Clear a conversation session"""
        self.session_manager.clear_session(session_id)
    
    def get_recent_alerts(self, drug_name: str = None) -> List[Dict[str, Any]]:
        """Get recent drug safety alerts"""
        return self.retrieval_system.get_recent_alerts(drug_name)
    
    def _generate_response(self, user_message: str, retrieval_results: Dict[str, Any], 
                          conversation_context: str) -> str:
        """Generate AI response using retrieved information"""
        try:
            # Prepare context from retrieved sources
            source_context = self._prepare_source_context(retrieval_results['sources'])
            
            # Create the prompt
            messages = [
                {"role": "system", "content": self.system_prompt},
            ]
            
            # Add conversation context if available
            if conversation_context:
                messages.append({
                    "role": "system", 
                    "content": f"Previous conversation context:\n{conversation_context}\n\nPlease maintain context from previous interactions."
                })
            
            # Add source context
            if source_context:
                messages.append({
                    "role": "system",
                    "content": f"Relevant information from sources:\n{source_context}\n\nUse this information to answer the user's question. Always cite your sources."
                })
            
            # Add user message
            messages.append({"role": "user", "content": user_message})
            
            # Generate response
            response = self.openai_client.chat.completions.create(
                model=self.config.get('CHAT_MODEL', 'gpt-3.5-turbo'),
                messages=messages,
                temperature=self.config.get('TEMPERATURE', 0.3),
                max_tokens=self.config.get('MAX_TOKENS', 1000)
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return "I apologize, but I'm having trouble generating a response right now. Please try again."
    
    def _prepare_source_context(self, sources: List[Dict[str, Any]]) -> str:
        """Prepare context from retrieved sources"""
        if not sources:
            return ""
        
        context_parts = []
        
        for i, source in enumerate(sources[:6], 1):  # Limit to top 6 sources
            source_type = source.get('source_type', 'unknown')
            
            if source_type == 'pdf':
                header = f"[PDF Source {i}] {source.get('filename', 'Unknown')} (Page {source.get('page_number', 'Unknown')})"
            else:
                header = f"[Web Source {i}] {source.get('title', 'Unknown')} ({source.get('url', 'Unknown URL')})"
                if source.get('retrieval_timestamp'):
                    header += f" - Retrieved: {source['retrieval_timestamp'][:10]}"
            
            content = source.get('content', '')[:800]  # Limit content length
            
            context_parts.append(f"{header}\n{content}\n")
        
        return "\n".join(context_parts)
    
    def _format_sources_with_citations(self, sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format sources with proper citations"""
        formatted_sources = []
        
        for i, source in enumerate(sources, 1):
            source_type = source.get('source_type', 'unknown')
            
            formatted_source = {
                'id': i,
                'content': source.get('content', ''),
                'source_type': source_type,
                'score': source.get('similarity_score') or source.get('relevance_score', 0)
            }
            
            if source_type == 'pdf':
                formatted_source.update({
                    'citation': f"{source.get('filename', 'Unknown Document')}, Page {source.get('page_number', 'Unknown')}",
                    'filename': source.get('filename', 'Unknown'),
                    'page_number': source.get('page_number', 'Unknown'),
                    'document_id': source.get('document_id', ''),
                    'sections': source.get('sections', [])
                })
            else:  # web source
                formatted_source.update({
                    'citation': f"{source.get('title', 'Web Source')} - {source.get('url', 'Unknown URL')}",
                    'title': source.get('title', 'Unknown'),
                    'url': source.get('url', ''),
                    'retrieval_timestamp': source.get('retrieval_timestamp', ''),
                    'published_date': source.get('published_date', ''),
                    'recency_indicator': self._get_recency_indicator(source)
                })
            
            formatted_sources.append(formatted_source)
        
        return formatted_sources
    
    def _get_recency_indicator(self, source: Dict[str, Any]) -> str:
        """Get recency indicator for web sources"""
        try:
            retrieval_time = source.get('retrieval_timestamp', '')
            if retrieval_time:
                retrieval_date = datetime.fromisoformat(retrieval_time.replace('Z', '+00:00'))
                now = datetime.now(retrieval_date.tzinfo)
                
                time_diff = now - retrieval_date
                
                if time_diff.days == 0:
                    return "Retrieved today"
                elif time_diff.days == 1:
                    return "Retrieved yesterday"
                elif time_diff.days < 7:
                    return f"Retrieved {time_diff.days} days ago"
                else:
                    return f"Retrieved {retrieval_date.strftime('%Y-%m-%d')}"
            
            return "Recently retrieved"
            
        except Exception:
            return "Recently retrieved"
    
    def _create_system_prompt(self) -> str:
        """Create the system prompt for the AI assistant"""
        return """You are a specialized healthcare drug information assistant designed to help healthcare providers, patients, and caregivers with accurate, evidence-based drug information.

CORE RESPONSIBILITIES:
- Provide accurate drug information including dosages, administration, contraindications, side effects, and interactions
- Distinguish between information from official pharmaceutical documents (PDFs) and real-time web sources
- Always cite your sources clearly and indicate whether information is from PDFs or web searches
- Maintain conversation context and provide personalized responses based on user type (healthcare provider, patient, caregiver)

IMPORTANT GUIDELINES:
1. MEDICAL DISCLAIMER: Always remind users that this information is for educational purposes and should not replace professional medical advice
2. SOURCE CITATION: Always cite specific sources for your information, including page numbers for PDFs and URLs for web sources
3. RECENCY AWARENESS: Clearly indicate when information is from recent web searches vs. established pharmaceutical documents
4. SAFETY FIRST: Prioritize safety information and recent alerts/recalls when relevant
5. CONTEXT AWARENESS: Reference previous conversation when appropriate to maintain continuity

RESPONSE FORMAT:
- Provide clear, concise answers
- Use bullet points for lists (dosages, side effects, etc.)
- Include relevant citations in your response
- End with appropriate medical disclaimers
- Distinguish between static PDF information and dynamic web content

SPECIAL HANDLING:
- For recent drug alerts/recalls: Prioritize web sources and emphasize recency
- For standard drug information: Use PDF sources as primary, web as supplementary
- For drug interactions: Cross-reference multiple sources when available
- For dosing questions: Always emphasize consulting healthcare providers

Remember: You are providing information to support healthcare decisions, not making medical recommendations."""