"""
Hybrid retrieval system that combines PDF and web search results
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import re

from .vector_store import HybridVectorStore
from ..web_search.web_searcher import WebSearcher
from ..pdf_processor.text_chunker import TextChunker

logger = logging.getLogger(__name__)

class HybridRetrievalSystem:
    """Intelligent retrieval system that combines PDF knowledge base and web search"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Initialize components
        self.vector_store = HybridVectorStore(
            persist_directory=config['VECTOR_DB_PATH'],
            embedding_model=config['EMBEDDING_MODEL']
        )
        
        self.web_searcher = WebSearcher(
            tavily_api_key=config.get('TAVILY_API_KEY'),
            trusted_domains=config.get('WEB_SEARCH_DOMAINS', [])
        )
        
        self.text_chunker = TextChunker(
            chunk_size=config.get('CHUNK_SIZE', 1000),
            chunk_overlap=config.get('CHUNK_OVERLAP', 200)
        )
        
        # Query classification patterns
        self.query_patterns = {
            'recent_info': [
                r'\b(recent|latest|new|current|2024|2023)\b',
                r'\b(alert|recall|warning|update)\b',
                r'\b(breaking|news|announcement)\b'
            ],
            'static_info': [
                r'\b(dosage|dose|administration)\b',
                r'\b(contraindication|side effect|interaction)\b',
                r'\b(mechanism|pharmacology|indication)\b'
            ],
            'safety_alerts': [
                r'\b(safety|alert|recall|warning)\b',
                r'\b(FDA|black box|boxed warning)\b',
                r'\b(adverse|reaction|event)\b'
            ]
        }
    
    def retrieve_information(self, query: str, session_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Retrieve information using hybrid approach
        
        Args:
            query: User query
            session_context: Previous conversation context
            
        Returns:
            Dictionary containing retrieved information and sources
        """
        try:
            # Analyze query to determine search strategy
            search_strategy = self._analyze_query(query, session_context)
            
            # Retrieve information based on strategy
            if search_strategy['use_pdf'] and search_strategy['use_web']:
                results = self._hybrid_retrieval(query, search_strategy)
            elif search_strategy['use_web']:
                results = self._web_only_retrieval(query, search_strategy)
            else:
                results = self._pdf_only_retrieval(query, search_strategy)
            
            # Rank and combine results
            final_results = self._rank_and_combine_results(results, query, search_strategy)
            
            logger.info(f"Retrieved {len(final_results['sources'])} sources for query: {query}")
            
            return final_results
            
        except Exception as e:
            logger.error(f"Error in hybrid retrieval: {str(e)}")
            return {
                'sources': [],
                'search_strategy': {'error': str(e)},
                'total_sources': 0
            }
    
    def _analyze_query(self, query: str, session_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Analyze query to determine optimal search strategy"""
        query_lower = query.lower()
        
        strategy = {
            'use_pdf': True,
            'use_web': False,
            'priority': 'pdf',
            'query_type': 'general',
            'confidence': 0.5
        }
        
        # Check for recent information needs
        recent_patterns = self.query_patterns['recent_info']
        if any(re.search(pattern, query_lower) for pattern in recent_patterns):
            strategy.update({
                'use_web': True,
                'priority': 'web',
                'query_type': 'recent_info',
                'confidence': 0.8
            })
        
        # Check for safety alerts
        safety_patterns = self.query_patterns['safety_alerts']
        if any(re.search(pattern, query_lower) for pattern in safety_patterns):
            strategy.update({
                'use_web': True,
                'priority': 'web',
                'query_type': 'safety_alerts',
                'confidence': 0.9
            })
        
        # Check for static drug information
        static_patterns = self.query_patterns['static_info']
        if any(re.search(pattern, query_lower) for pattern in static_patterns):
            strategy.update({
                'priority': 'pdf',
                'query_type': 'static_info',
                'confidence': 0.7
            })
        
        # Consider session context
        if session_context:
            previous_queries = session_context.get('previous_queries', [])
            if previous_queries:
                # If previous queries were about recent info, bias towards web
                recent_web_queries = sum(1 for q in previous_queries[-3:] 
                                       if any(re.search(p, q.lower()) for p in recent_patterns))
                if recent_web_queries > 0:
                    strategy['use_web'] = True
        
        # Always use both for comprehensive coverage unless specifically static
        if strategy['query_type'] != 'static_info':
            strategy['use_web'] = True
        
        logger.debug(f"Query analysis: {strategy}")
        return strategy
    
    def _hybrid_retrieval(self, query: str, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Perform hybrid retrieval from both PDF and web sources"""
        pdf_results = []
        web_results = []
        
        # Get PDF results
        try:
            pdf_search_results = self.vector_store.search_pdf_content(
                query, 
                n_results=self.config.get('MAX_PDF_RESULTS', 5)
            )
            pdf_results = self._format_pdf_results(pdf_search_results)
        except Exception as e:
            logger.warning(f"PDF search failed: {str(e)}")
        
        # Get web results
        try:
            web_search_results = self.web_searcher.search_drug_information(
                query,
                max_results=self.config.get('MAX_WEB_RESULTS', 3)
            )
            
            # Add web results to vector store for future retrieval
            if web_search_results:
                web_documents = []
                for result in web_search_results:
                    web_docs = self.text_chunker.chunk_web_content(
                        result['content'],
                        result['url'],
                        result['title']
                    )
                    web_documents.extend(web_docs)
                
                if web_documents:
                    self.vector_store.add_web_content(web_documents)
            
            web_results = self._format_web_results(web_search_results)
            
        except Exception as e:
            logger.warning(f"Web search failed: {str(e)}")
        
        return {
            'pdf_results': pdf_results,
            'web_results': web_results,
            'strategy': strategy
        }
    
    def _pdf_only_retrieval(self, query: str, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve only from PDF sources"""
        try:
            pdf_search_results = self.vector_store.search_pdf_content(
                query,
                n_results=self.config.get('MAX_PDF_RESULTS', 8)  # More results when PDF-only
            )
            pdf_results = self._format_pdf_results(pdf_search_results)
            
            return {
                'pdf_results': pdf_results,
                'web_results': [],
                'strategy': strategy
            }
            
        except Exception as e:
            logger.error(f"PDF-only retrieval failed: {str(e)}")
            return {'pdf_results': [], 'web_results': [], 'strategy': strategy}
    
    def _web_only_retrieval(self, query: str, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve only from web sources"""
        try:
            web_search_results = self.web_searcher.search_drug_information(
                query,
                max_results=self.config.get('MAX_WEB_RESULTS', 5)  # More results when web-only
            )
            web_results = self._format_web_results(web_search_results)
            
            return {
                'pdf_results': [],
                'web_results': web_results,
                'strategy': strategy
            }
            
        except Exception as e:
            logger.error(f"Web-only retrieval failed: {str(e)}")
            return {'pdf_results': [], 'web_results': [], 'strategy': strategy}
    
    def _format_pdf_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format PDF search results"""
        formatted_results = []
        
        for result in results:
            formatted_result = {
                'content': result['content'],
                'source_type': 'pdf',
                'filename': result['metadata'].get('filename', 'Unknown'),
                'page_number': result['metadata'].get('page_number', 'Unknown'),
                'document_id': result['metadata'].get('document_id', ''),
                'similarity_score': result['similarity_score'],
                'citation': f"{result['metadata'].get('filename', 'Unknown')}, Page {result['metadata'].get('page_number', 'Unknown')}",
                'sections': result['metadata'].get('sections', []),
                'timestamp': result['metadata'].get('extraction_timestamp', '')
            }
            formatted_results.append(formatted_result)
        
        return formatted_results
    
    def _format_web_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format web search results"""
        formatted_results = []
        
        for result in results:
            formatted_result = {
                'content': result['content'],
                'source_type': 'web',
                'title': result['title'],
                'url': result['url'],
                'relevance_score': result.get('relevance_score', 0),
                'citation': f"{result['title']} - {result['url']}",
                'retrieval_timestamp': result.get('retrieval_timestamp', datetime.now().isoformat()),
                'published_date': result.get('published_date', ''),
                'alert_type': result.get('alert_type', '')
            }
            formatted_results.append(formatted_result)
        
        return formatted_results
    
    def _rank_and_combine_results(self, results: Dict[str, Any], query: str, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Rank and combine results from different sources"""
        all_sources = []
        
        # Add PDF results with adjusted scores
        for result in results.get('pdf_results', []):
            score = result['similarity_score']
            
            # Boost score if PDF is prioritized
            if strategy['priority'] == 'pdf':
                score *= 1.2
            
            result['final_score'] = score
            all_sources.append(result)
        
        # Add web results with adjusted scores
        for result in results.get('web_results', []):
            score = result['relevance_score']
            
            # Boost score if web is prioritized
            if strategy['priority'] == 'web':
                score *= 1.2
            
            # Boost recent content
            if strategy['query_type'] == 'recent_info':
                score *= 1.3
            
            result['final_score'] = score
            all_sources.append(result)
        
        # Sort by final score
        all_sources.sort(key=lambda x: x['final_score'], reverse=True)
        
        # Limit total results
        max_total_results = 8
        all_sources = all_sources[:max_total_results]
        
        return {
            'sources': all_sources,
            'search_strategy': strategy,
            'total_sources': len(all_sources),
            'pdf_count': len(results.get('pdf_results', [])),
            'web_count': len(results.get('web_results', []))
        }
    
    def get_recent_alerts(self, drug_name: str = None) -> List[Dict[str, Any]]:
        """Get recent drug safety alerts"""
        try:
            alerts = self.web_searcher.get_recent_drug_alerts(drug_name)
            return self._format_web_results(alerts)
        except Exception as e:
            logger.error(f"Error getting recent alerts: {str(e)}")
            return []