"""
Session management for maintaining conversation context
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

logger = logging.getLogger(__name__)

class SessionManager:
    """Manage conversation sessions and context"""
    
    def __init__(self, session_storage_path: str = None):
        self.session_storage_path = Path(session_storage_path or "./data/sessions")
        self.session_storage_path.mkdir(parents=True, exist_ok=True)
        
        # In-memory session cache
        self.active_sessions = {}
        
        # Session configuration
        self.max_session_age = timedelta(hours=24)
        self.max_conversation_history = 20
        self.max_context_length = 4000
    
    def get_session(self, session_id: str) -> Dict[str, Any]:
        """Get or create a session"""
        try:
            # Check in-memory cache first
            if session_id in self.active_sessions:
                session = self.active_sessions[session_id]
                
                # Check if session is still valid
                if self._is_session_valid(session):
                    return session
                else:
                    # Remove expired session
                    del self.active_sessions[session_id]
            
            # Try to load from disk
            session = self._load_session_from_disk(session_id)
            
            if session and self._is_session_valid(session):
                self.active_sessions[session_id] = session
                return session
            
            # Create new session
            session = self._create_new_session(session_id)
            self.active_sessions[session_id] = session
            
            return session
            
        except Exception as e:
            logger.error(f"Error getting session {session_id}: {str(e)}")
            return self._create_new_session(session_id)
    
    def update_session(self, session_id: str, user_message: str, assistant_response: str, 
                      sources: List[Dict[str, Any]] = None, metadata: Dict[str, Any] = None):
        """Update session with new conversation turn"""
        try:
            session = self.get_session(session_id)
            
            # Add conversation turn
            turn = {
                'timestamp': datetime.now().isoformat(),
                'user_message': user_message,
                'assistant_response': assistant_response,
                'sources': sources or [],
                'metadata': metadata or {}
            }
            
            session['conversation_history'].append(turn)
            session['last_updated'] = datetime.now().isoformat()
            session['turn_count'] += 1
            
            # Maintain conversation history limit
            if len(session['conversation_history']) > self.max_conversation_history:
                session['conversation_history'] = session['conversation_history'][-self.max_conversation_history:]
            
            # Update context
            self._update_session_context(session)
            
            # Save to disk
            self._save_session_to_disk(session_id, session)
            
            logger.debug(f"Updated session {session_id} with new conversation turn")
            
        except Exception as e:
            logger.error(f"Error updating session {session_id}: {str(e)}")
    
    def get_conversation_context(self, session_id: str, max_turns: int = 5) -> str:
        """Get formatted conversation context for the AI model"""
        try:
            session = self.get_session(session_id)
            
            if not session['conversation_history']:
                return ""
            
            # Get recent conversation turns
            recent_turns = session['conversation_history'][-max_turns:]
            
            context_parts = []
            for turn in recent_turns:
                context_parts.append(f"User: {turn['user_message']}")
                context_parts.append(f"Assistant: {turn['assistant_response']}")
            
            context = "\n".join(context_parts)
            
            # Truncate if too long
            if len(context) > self.max_context_length:
                context = context[-self.max_context_length:]
                # Find the start of a complete turn
                user_start = context.find("User: ")
                if user_start > 0:
                    context = context[user_start:]
            
            return context
            
        except Exception as e:
            logger.error(f"Error getting conversation context for session {session_id}: {str(e)}")
            return ""
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get session summary and statistics"""
        try:
            session = self.get_session(session_id)
            
            # Extract topics and drugs mentioned
            topics = set()
            drugs_mentioned = set()
            
            for turn in session['conversation_history']:
                # Simple keyword extraction (could be enhanced with NLP)
                message_lower = turn['user_message'].lower()
                
                # Common drug information topics
                topic_keywords = {
                    'dosage': ['dose', 'dosage', 'how much', 'amount'],
                    'side_effects': ['side effect', 'adverse', 'reaction'],
                    'interactions': ['interaction', 'combine', 'together'],
                    'contraindications': ['contraindication', 'should not', 'avoid'],
                    'safety': ['safety', 'warning', 'alert', 'recall']
                }
                
                for topic, keywords in topic_keywords.items():
                    if any(keyword in message_lower for keyword in keywords):
                        topics.add(topic)
                
                # Extract potential drug names (simplified)
                words = message_lower.split()
                for word in words:
                    if len(word) > 4 and word.endswith(('in', 'ol', 'ide', 'ine')):
                        drugs_mentioned.add(word.capitalize())
            
            return {
                'session_id': session_id,
                'created': session['created'],
                'last_updated': session['last_updated'],
                'turn_count': session['turn_count'],
                'topics_discussed': list(topics),
                'drugs_mentioned': list(drugs_mentioned),
                'total_sources_used': sum(len(turn.get('sources', [])) for turn in session['conversation_history'])
            }
            
        except Exception as e:
            logger.error(f"Error getting session summary for {session_id}: {str(e)}")
            return {}
    
    def clear_session(self, session_id: str):
        """Clear a session"""
        try:
            # Remove from memory
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]
            
            # Remove from disk
            session_file = self.session_storage_path / f"{session_id}.json"
            if session_file.exists():
                session_file.unlink()
            
            logger.info(f"Cleared session {session_id}")
            
        except Exception as e:
            logger.error(f"Error clearing session {session_id}: {str(e)}")
    
    def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        try:
            current_time = datetime.now()
            expired_sessions = []
            
            # Check in-memory sessions
            for session_id, session in list(self.active_sessions.items()):
                if not self._is_session_valid(session):
                    expired_sessions.append(session_id)
                    del self.active_sessions[session_id]
            
            # Check disk sessions
            for session_file in self.session_storage_path.glob("*.json"):
                try:
                    with open(session_file, 'r') as f:
                        session = json.load(f)
                    
                    if not self._is_session_valid(session):
                        session_file.unlink()
                        expired_sessions.append(session_file.stem)
                        
                except Exception as e:
                    logger.warning(f"Error checking session file {session_file}: {str(e)}")
            
            if expired_sessions:
                logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
            
        except Exception as e:
            logger.error(f"Error cleaning up expired sessions: {str(e)}")
    
    def _create_new_session(self, session_id: str) -> Dict[str, Any]:
        """Create a new session"""
        session = {
            'session_id': session_id,
            'created': datetime.now().isoformat(),
            'last_updated': datetime.now().isoformat(),
            'conversation_history': [],
            'turn_count': 0,
            'context': {
                'topics': [],
                'drugs_mentioned': [],
                'user_type': 'unknown'  # healthcare_provider, patient, caregiver
            }
        }
        
        return session
    
    def _is_session_valid(self, session: Dict[str, Any]) -> bool:
        """Check if session is still valid"""
        try:
            last_updated = datetime.fromisoformat(session['last_updated'])
            return datetime.now() - last_updated < self.max_session_age
        except:
            return False
    
    def _load_session_from_disk(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Load session from disk"""
        try:
            session_file = self.session_storage_path / f"{session_id}.json"
            
            if session_file.exists():
                with open(session_file, 'r') as f:
                    return json.load(f)
            
            return None
            
        except Exception as e:
            logger.warning(f"Error loading session {session_id} from disk: {str(e)}")
            return None
    
    def _save_session_to_disk(self, session_id: str, session: Dict[str, Any]):
        """Save session to disk"""
        try:
            session_file = self.session_storage_path / f"{session_id}.json"
            
            with open(session_file, 'w') as f:
                json.dump(session, f, indent=2)
                
        except Exception as e:
            logger.warning(f"Error saving session {session_id} to disk: {str(e)}")
    
    def _update_session_context(self, session: Dict[str, Any]):
        """Update session context based on conversation history"""
        try:
            # Extract context from recent conversations
            recent_messages = [turn['user_message'] for turn in session['conversation_history'][-5:]]
            
            # Simple context extraction (could be enhanced with NLP)
            all_text = ' '.join(recent_messages).lower()
            
            # Identify user type
            if any(term in all_text for term in ['patient', 'my medication', 'i take', 'prescribed']):
                session['context']['user_type'] = 'patient'
            elif any(term in all_text for term in ['doctor', 'prescribe', 'clinical', 'treatment']):
                session['context']['user_type'] = 'healthcare_provider'
            elif any(term in all_text for term in ['caring for', 'family member', 'elderly']):
                session['context']['user_type'] = 'caregiver'
            
        except Exception as e:
            logger.warning(f"Error updating session context: {str(e)}")