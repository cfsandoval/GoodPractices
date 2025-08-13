# Local Search Service - Uses pre-defined best practices database
# Replaces web scraping with structured local data

import hashlib
import logging
from datetime import datetime
from typing import List, Dict, Any
from best_practices_data import BestPracticesDatabase

logger = logging.getLogger(__name__)

class LocalSearchService:
    def __init__(self, domains_whitelist=None, domains_blacklist=None, languages=None):
        self.domains_whitelist = domains_whitelist or []
        self.domains_blacklist = domains_blacklist or []
        self.languages = languages or ['es', 'pt', 'en']
        self.database = BestPracticesDatabase()
        self.warnings = []
        
    def get_warnings(self):
        """Return accumulated warnings"""
        return self.warnings.copy()
    
    def search_practices(self, query: str, max_results=50, time_window=None):
        """Search for practices in the local database"""
        logger.info(f"Searching local database for: {query}")
        
        try:
            # Apply language filtering if specified
            countries_filter = None
            if self.languages:
                # Map languages to countries (simplified mapping)
                country_mapping = {
                    'es': ['Colombia', 'México', 'Chile', 'Perú', 'Guatemala', 'Costa Rica', 'Ecuador', 'Uruguay'],
                    'pt': ['Brasil'],
                    'en': ['República Dominicana']  # Some practices might be documented in English
                }
                
                countries_filter = []
                for lang in self.languages:
                    if lang in country_mapping:
                        countries_filter.extend(country_mapping[lang])
            
            # Search the database
            results = self.database.search_practices(
                query=query,
                countries=countries_filter,
                max_results=max_results,
                time_window=time_window
            )
            
            # Convert to the expected format
            formatted_results = []
            for practice in results:
                # Generate stable ID
                id_string = f"{practice['source_url']}_{practice['title']}"
                practice_id = hashlib.md5(id_string.encode()).hexdigest()
                
                # Detect language based on country
                language = self._detect_language_by_country(practice['country'])
                
                formatted_result = {
                    'id': practice_id,
                    'title': practice['title'],
                    'summary': practice['description'],
                    'url': practice['source_url'],
                    'source_name': practice['institution'],
                    'pub_date': f"{practice['year']}-01-01",  # Approximate date
                    'language': language,
                    'country': practice['country'],
                    'institution': practice['institution'],
                    'year': practice['year'],
                    'source_type': practice['source_type'],
                    'target_criteria': practice['target_criteria'],
                    'results': practice['results'],
                    'key_lessons': practice['key_lessons'],
                    'tags': practice['tags'],
                    'relevance_score': practice.get('relevance_score', 0.5),
                    'collected_at': datetime.now().isoformat(),
                    'content': self._build_content_text(practice)
                }
                
                formatted_results.append(formatted_result)
            
            logger.info(f"Local search completed: {len(formatted_results)} results found")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error in local search: {e}")
            self.warnings.append(f"Error in local search: {str(e)}")
            return []
    
    def _detect_language_by_country(self, country: str) -> str:
        """Detect language based on country"""
        portuguese_countries = ['Brasil']
        english_countries = ['República Dominicana']  # Some practices documented in English
        
        if country in portuguese_countries:
            return 'pt'
        elif country in english_countries:
            return 'en'
        else:
            return 'es'  # Default to Spanish for Latin American countries
    
    def _build_content_text(self, practice: Dict) -> str:
        """Build a comprehensive content text for processing"""
        content_parts = [
            f"Título: {practice['title']}",
            f"Descripción: {practice['description']}",
            f"País: {practice['country']}",
            f"Institución: {practice['institution']}",
            f"Año: {practice['year']}",
            f"Criterios objetivo: {'; '.join(practice['target_criteria'])}",
            f"Resultados: {practice['results']}",
            "Lecciones clave:"
        ]
        
        for lesson in practice['key_lessons']:
            content_parts.append(f"- {lesson}")
            
        content_parts.append(f"Etiquetas: {', '.join(practice['tags'])}")
        
        return '\n'.join(content_parts)
    
    def get_database_statistics(self):
        """Get statistics about the local database"""
        return self.database.get_statistics()