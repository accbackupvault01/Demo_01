"""
Web search integration for real-time drug information retrieval
"""
import logging
import requests
from typing import List, Dict, Any, Optional
from datetime import datetime
import re
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class WebSearcher:
    """Handle real-time web searches for drug information"""
    
    def __init__(self, tavily_api_key: str = None, trusted_domains: List[str] = None):
        self.tavily_api_key = tavily_api_key
        self.trusted_domains = trusted_domains or [
            "fda.gov",
            "drugs.com", 
            "webmd.com",
            "mayoclinic.org",
            "medlineplus.gov",
            "nih.gov",
            "cdc.gov"
        ]
        
        # Initialize Tavily client if API key is provided
        self.tavily_client = None
        if tavily_api_key:
            try:
                from tavily import TavilyClient
                self.tavily_client = TavilyClient(api_key=tavily_api_key)
                logger.info("Tavily search client initialized")
            except ImportError:
                logger.warning("Tavily client not available, falling back to basic search")
    
    def search_drug_information(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Search for drug information using web search
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            
        Returns:
            List of search results with content and metadata
        """
        try:
            # Enhance query for medical context
            enhanced_query = self._enhance_medical_query(query)
            
            # Use Tavily if available, otherwise fallback
            if self.tavily_client:
                results = self._search_with_tavily(enhanced_query, max_results)
            else:
                results = self._search_with_fallback(enhanced_query, max_results)
            
            # Filter and rank results
            filtered_results = self._filter_and_rank_results(results, query)
            
            logger.info(f"Found {len(filtered_results)} relevant results for query: {query}")
            return filtered_results[:max_results]
            
        except Exception as e:
            logger.error(f"Error searching for drug information: {str(e)}")
            return []
    
    def _enhance_medical_query(self, query: str) -> str:
        """Enhance query with medical context"""
        medical_terms = [
            "drug information", "medication", "pharmaceutical", 
            "FDA", "safety", "dosage", "side effects"
        ]
        
        # Add medical context if not already present
        query_lower = query.lower()
        has_medical_context = any(term in query_lower for term in medical_terms)
        
        if not has_medical_context:
            # Add relevant medical context based on query content
            if any(word in query_lower for word in ["dose", "dosing", "how much"]):
                query += " dosage information FDA"
            elif any(word in query_lower for word in ["side effect", "adverse", "reaction"]):
                query += " side effects safety information"
            elif any(word in query_lower for word in ["interaction", "combine", "together"]):
                query += " drug interactions safety"
            else:
                query += " drug information FDA"
        
        return query
    
    def _search_with_tavily(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Search using Tavily API"""
        try:
            # Configure search parameters
            search_params = {
                "query": query,
                "search_depth": "advanced",
                "max_results": max_results * 2,  # Get more results for filtering
                "include_raw_content": True,
                "include_domains": self.trusted_domains
            }
            
            response = self.tavily_client.search(**search_params)
            
            results = []
            for item in response.get('results', []):
                result = {
                    'title': item.get('title', ''),
                    'url': item.get('url', ''),
                    'content': item.get('content', ''),
                    'raw_content': item.get('raw_content', ''),
                    'score': item.get('score', 0),
                    'published_date': item.get('published_date'),
                    'source_type': 'web_tavily'
                }
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Tavily search failed: {str(e)}")
            return []
    
    def _search_with_fallback(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Fallback search method using direct requests"""
        results = []
        
        # Search specific trusted medical sites
        for domain in self.trusted_domains[:3]:  # Limit to top 3 domains
            try:
                domain_results = self._search_domain(query, domain)
                results.extend(domain_results)
                
                if len(results) >= max_results:
                    break
                    
            except Exception as e:
                logger.warning(f"Failed to search {domain}: {str(e)}")
                continue
        
        return results
    
    def _search_domain(self, query: str, domain: str) -> List[Dict[str, Any]]:
        """Search a specific domain (simplified implementation)"""
        # This is a simplified implementation
        # In production, you might use domain-specific APIs or scraping
        
        results = []
        
        # Example for drugs.com
        if domain == "drugs.com":
            results.extend(self._search_drugs_com(query))
        elif domain == "fda.gov":
            results.extend(self._search_fda_gov(query))
        
        return results
    
    def _search_drugs_com(self, query: str) -> List[Dict[str, Any]]:
        """Search drugs.com (example implementation)"""
        # This would typically use their API or structured scraping
        # For now, return placeholder structure
        return [{
            'title': f"Drug Information for {query}",
            'url': f"https://www.drugs.com/search.php?searchterm={query.replace(' ', '+')}",
            'content': f"Drug information and details about {query} from Drugs.com",
            'source_type': 'web_drugs_com',
            'score': 0.8
        }]
    
    def _search_fda_gov(self, query: str) -> List[Dict[str, Any]]:
        """Search FDA.gov (example implementation)"""
        return [{
            'title': f"FDA Information for {query}",
            'url': f"https://www.fda.gov/search/?s={query.replace(' ', '+')}",
            'content': f"FDA safety and regulatory information about {query}",
            'source_type': 'web_fda',
            'score': 0.9
        }]
    
    def _filter_and_rank_results(self, results: List[Dict[str, Any]], original_query: str) -> List[Dict[str, Any]]:
        """Filter and rank search results by relevance and trustworthiness"""
        if not results:
            return []
        
        # Score results based on multiple factors
        scored_results = []
        
        for result in results:
            score = self._calculate_result_score(result, original_query)
            result['relevance_score'] = score
            scored_results.append(result)
        
        # Sort by score (descending)
        scored_results.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        # Add retrieval timestamp
        timestamp = datetime.now().isoformat()
        for result in scored_results:
            result['retrieval_timestamp'] = timestamp
        
        return scored_results
    
    def _calculate_result_score(self, result: Dict[str, Any], query: str) -> float:
        """Calculate relevance score for a search result"""
        score = 0.0
        
        # Base score from search engine
        if 'score' in result:
            score += result['score'] * 0.4
        
        # Domain trustworthiness
        url = result.get('url', '')
        domain = urlparse(url).netloc.lower()
        
        domain_scores = {
            'fda.gov': 1.0,
            'nih.gov': 0.95,
            'cdc.gov': 0.9,
            'mayoclinic.org': 0.85,
            'drugs.com': 0.8,
            'webmd.com': 0.75,
            'medlineplus.gov': 0.9
        }
        
        for trusted_domain, domain_score in domain_scores.items():
            if trusted_domain in domain:
                score += domain_score * 0.3
                break
        
        # Content relevance
        content = (result.get('content', '') + ' ' + result.get('title', '')).lower()
        query_terms = query.lower().split()
        
        term_matches = sum(1 for term in query_terms if term in content)
        if query_terms:
            score += (term_matches / len(query_terms)) * 0.3
        
        return min(score, 1.0)  # Cap at 1.0
    
    def get_recent_drug_alerts(self, drug_name: str = None) -> List[Dict[str, Any]]:
        """Get recent drug safety alerts and recalls"""
        try:
            if drug_name:
                query = f"FDA drug safety alert recall {drug_name} 2024"
            else:
                query = "FDA drug safety alerts recalls 2024"
            
            # Search for recent alerts
            results = self.search_drug_information(query, max_results=5)
            
            # Filter for recent content
            recent_results = []
            for result in results:
                # Check if content mentions recent dates or alerts
                content_lower = result.get('content', '').lower()
                if any(term in content_lower for term in ['alert', 'recall', 'warning', '2024', '2023']):
                    result['alert_type'] = self._identify_alert_type(content_lower)
                    recent_results.append(result)
            
            return recent_results
            
        except Exception as e:
            logger.error(f"Error getting recent drug alerts: {str(e)}")
            return []
    
    def _identify_alert_type(self, content: str) -> str:
        """Identify the type of drug alert"""
        content_lower = content.lower()
        
        if 'recall' in content_lower:
            return 'recall'
        elif 'black box' in content_lower or 'boxed warning' in content_lower:
            return 'black_box_warning'
        elif 'safety alert' in content_lower:
            return 'safety_alert'
        elif 'drug shortage' in content_lower:
            return 'shortage'
        else:
            return 'general_alert'