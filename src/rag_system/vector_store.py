"""
Vector store implementation for hybrid PDF and web content retrieval
"""
import logging
import os
import pickle
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from langchain.docstore.document import Document
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)

class HybridVectorStore:
    """Vector store for both PDF documents and web content"""
    
    def __init__(self, persist_directory: str, embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(embedding_model)
        self.embedding_dimension = self.embedding_model.get_sentence_embedding_dimension()
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Create collections for different content types
        self.pdf_collection = self._get_or_create_collection("pdf_documents")
        self.web_collection = self._get_or_create_collection("web_content")
        
        logger.info(f"Vector store initialized with embedding dimension: {self.embedding_dimension}")
    
    def _get_or_create_collection(self, name: str):
        """Get or create a ChromaDB collection"""
        try:
            collection = self.client.get_collection(name)
            logger.info(f"Loaded existing collection: {name}")
        except:
            collection = self.client.create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Created new collection: {name}")
        
        return collection
    
    def add_pdf_documents(self, documents: List[Document]) -> Dict[str, Any]:
        """Add PDF documents to the vector store"""
        try:
            if not documents:
                return {"added": 0, "errors": 0}
            
            # Prepare data for ChromaDB
            texts = []
            metadatas = []
            ids = []
            
            for doc in documents:
                texts.append(doc.page_content)
                metadatas.append(doc.metadata)
                ids.append(doc.metadata.get('chunk_id', f"pdf_{len(ids)}"))
            
            # Generate embeddings
            embeddings = self.embedding_model.encode(texts).tolist()
            
            # Add to collection
            self.pdf_collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(documents)} PDF document chunks to vector store")
            
            return {
                "added": len(documents),
                "errors": 0,
                "collection": "pdf_documents"
            }
            
        except Exception as e:
            logger.error(f"Error adding PDF documents to vector store: {str(e)}")
            return {"added": 0, "errors": len(documents)}
    
    def add_web_content(self, documents: List[Document]) -> Dict[str, Any]:
        """Add web content to the vector store"""
        try:
            if not documents:
                return {"added": 0, "errors": 0}
            
            # Prepare data for ChromaDB
            texts = []
            metadatas = []
            ids = []
            
            for doc in documents:
                # Add retrieval timestamp
                metadata = doc.metadata.copy()
                metadata['retrieval_timestamp'] = datetime.now().isoformat()
                
                texts.append(doc.page_content)
                metadatas.append(metadata)
                ids.append(doc.metadata.get('chunk_id', f"web_{len(ids)}"))
            
            # Generate embeddings
            embeddings = self.embedding_model.encode(texts).tolist()
            
            # Add to collection
            self.web_collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(documents)} web content chunks to vector store")
            
            return {
                "added": len(documents),
                "errors": 0,
                "collection": "web_content"
            }
            
        except Exception as e:
            logger.error(f"Error adding web content to vector store: {str(e)}")
            return {"added": 0, "errors": len(documents)}
    
    def search_pdf_content(self, query: str, n_results: int = 5, filter_metadata: Dict = None) -> List[Dict[str, Any]]:
        """Search PDF content"""
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query]).tolist()[0]
            
            # Search in PDF collection
            results = self.pdf_collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=filter_metadata
            )
            
            # Format results
            formatted_results = self._format_search_results(results, "pdf")
            
            logger.debug(f"Found {len(formatted_results)} PDF results for query: {query}")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching PDF content: {str(e)}")
            return []
    
    def search_web_content(self, query: str, n_results: int = 3, filter_metadata: Dict = None) -> List[Dict[str, Any]]:
        """Search web content"""
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query]).tolist()[0]
            
            # Search in web collection
            results = self.web_collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=filter_metadata
            )
            
            # Format results
            formatted_results = self._format_search_results(results, "web")
            
            logger.debug(f"Found {len(formatted_results)} web results for query: {query}")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching web content: {str(e)}")
            return []
    
    def hybrid_search(self, query: str, pdf_results: int = 5, web_results: int = 3) -> Dict[str, List[Dict[str, Any]]]:
        """Perform hybrid search across both PDF and web content"""
        try:
            # Search both collections
            pdf_results_data = self.search_pdf_content(query, pdf_results)
            web_results_data = self.search_web_content(query, web_results)
            
            return {
                "pdf_results": pdf_results_data,
                "web_results": web_results_data,
                "total_results": len(pdf_results_data) + len(web_results_data)
            }
            
        except Exception as e:
            logger.error(f"Error performing hybrid search: {str(e)}")
            return {"pdf_results": [], "web_results": [], "total_results": 0}
    
    def _format_search_results(self, results: Dict, source_type: str) -> List[Dict[str, Any]]:
        """Format ChromaDB search results"""
        formatted_results = []
        
        if not results['documents'] or not results['documents'][0]:
            return formatted_results
        
        documents = results['documents'][0]
        metadatas = results['metadatas'][0] if results['metadatas'] else [{}] * len(documents)
        distances = results['distances'][0] if results['distances'] else [0] * len(documents)
        ids = results['ids'][0] if results['ids'] else list(range(len(documents)))
        
        for i, (doc, metadata, distance, doc_id) in enumerate(zip(documents, metadatas, distances, ids)):
            result = {
                'id': doc_id,
                'content': doc,
                'metadata': metadata,
                'similarity_score': 1 - distance,  # Convert distance to similarity
                'source_type': source_type,
                'rank': i + 1
            }
            
            # Add source-specific information
            if source_type == "pdf":
                result.update({
                    'page_number': metadata.get('page_number'),
                    'filename': metadata.get('filename'),
                    'document_id': metadata.get('document_id')
                })
            elif source_type == "web":
                result.update({
                    'source_url': metadata.get('source_url'),
                    'title': metadata.get('title'),
                    'retrieval_timestamp': metadata.get('retrieval_timestamp')
                })
            
            formatted_results.append(result)
        
        return formatted_results
    
    def get_document_stats(self) -> Dict[str, Any]:
        """Get statistics about stored documents"""
        try:
            pdf_count = self.pdf_collection.count()
            web_count = self.web_collection.count()
            
            return {
                "pdf_documents": pdf_count,
                "web_content": web_count,
                "total_chunks": pdf_count + web_count,
                "embedding_dimension": self.embedding_dimension
            }
            
        except Exception as e:
            logger.error(f"Error getting document stats: {str(e)}")
            return {"pdf_documents": 0, "web_content": 0, "total_chunks": 0}
    
    def delete_document(self, document_id: str, source_type: str = "pdf") -> bool:
        """Delete a document and all its chunks"""
        try:
            collection = self.pdf_collection if source_type == "pdf" else self.web_collection
            
            # Find all chunks for this document
            results = collection.get(where={"document_id": document_id})
            
            if results['ids']:
                collection.delete(ids=results['ids'])
                logger.info(f"Deleted document {document_id} with {len(results['ids'])} chunks")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {str(e)}")
            return False
    
    def clear_web_content(self, older_than_hours: int = 24) -> int:
        """Clear old web content"""
        try:
            # This is a simplified implementation
            # In practice, you'd filter by timestamp
            current_count = self.web_collection.count()
            
            # For now, just clear all web content
            # In production, implement timestamp-based filtering
            self.client.delete_collection("web_content")
            self.web_collection = self._get_or_create_collection("web_content")
            
            logger.info(f"Cleared {current_count} web content chunks")
            return current_count
            
        except Exception as e:
            logger.error(f"Error clearing web content: {str(e)}")
            return 0