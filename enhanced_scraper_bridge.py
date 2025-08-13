# Enhanced Scraper Bridge - Python interface to JavaScript Puppeteer scraper
# Integrates advanced scraping capabilities with existing Flask application

import subprocess
import json
import logging
import os
import asyncio
from typing import List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class EnhancedScrapingBridge:
    def __init__(self):
        self.script_path = os.path.join(os.path.dirname(__file__), 'enhanced_scraper.js')
        self.node_available = self._check_node_availability()
        
    def _check_node_availability(self) -> bool:
        """Check if Node.js and required packages are available"""
        try:
            result = subprocess.run(['node', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info(f"Node.js available: {result.stdout.strip()}")
                return True
            else:
                logger.warning("Node.js not available")
                return False
        except Exception as e:
            logger.warning(f"Node.js check failed: {e}")
            return False
    
    def scrape_practices_enhanced(self, query: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """
        Use enhanced JavaScript scraper with Puppeteer for difficult websites
        Falls back to basic scraping if Node.js is not available
        """
        logger.info(f"Enhanced scraping request for: {query}")
        
        if not self.node_available:
            logger.warning("Node.js not available, using fallback method")
            return self._fallback_scraping(query, max_results)
        
        try:
            # Run the JavaScript scraper
            logger.info("Launching Puppeteer-based scraper...")
            
            cmd = ['node', self.script_path, query, str(max_results)]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,  # 5 minute timeout
                cwd=os.path.dirname(__file__)
            )
            
            if result.returncode != 0:
                logger.error(f"Scraper failed with code {result.returncode}")
                logger.error(f"Error: {result.stderr}")
                return self._fallback_scraping(query, max_results)
            
            # Look for the generated results file
            results_files = [f for f in os.listdir('.') if f.startswith('results_') and f.endswith('.json')]
            if not results_files:
                logger.warning("No results file found")
                return []
            
            # Get the most recent results file
            latest_file = max(results_files, key=lambda f: os.path.getctime(f))
            
            with open(latest_file, 'r', encoding='utf-8') as f:
                raw_results = json.load(f)
            
            # Clean up the results file
            try:
                os.remove(latest_file)
            except:
                pass
            
            # Process results into our expected format
            processed_results = self._process_enhanced_results(raw_results, query)
            
            logger.info(f"Enhanced scraping completed: {len(processed_results)} results")
            return processed_results
            
        except subprocess.TimeoutExpired:
            logger.error("Scraping timeout - falling back to basic method")
            return self._fallback_scraping(query, max_results)
        except Exception as e:
            logger.error(f"Enhanced scraping error: {e}")
            return self._fallback_scraping(query, max_results)
    
    def _process_enhanced_results(self, raw_results: List[Dict], query: str) -> List[Dict[str, Any]]:
        """Process JavaScript scraper results into our expected format"""
        processed = []
        
        for result in raw_results:
            try:
                # Generate stable ID
                import hashlib
                id_string = f"{result.get('url', '')}_{result.get('title', '')}"
                result_id = hashlib.md5(id_string.encode()).hexdigest()
                
                # Detect language
                language = self._detect_language(result.get('title', '') + ' ' + result.get('description', ''))
                
                # Map source to institution
                source_mapping = {
                    'CEPAL': 'Comisión Económica para América Latina y el Caribe',
                    'ILPES': 'Instituto Latinoamericano y del Caribe de Planificación Económica y Social',
                    'BID': 'Banco Interamericano de Desarrollo',
                    'CAF': 'Banco de Desarrollo de América Latina',
                    'OECD': 'Organización para la Cooperación y el Desarrollo Económicos'
                }
                
                # Determine country from content
                country = self._detect_country(result.get('title', '') + ' ' + result.get('description', ''))
                
                processed_result = {
                    'id': result_id,
                    'title': result.get('title', '')[:200],
                    'summary': result.get('description', '')[:900],
                    'url': result.get('url', ''),
                    'source_name': source_mapping.get(result.get('source', ''), result.get('source', '')),
                    'pub_date': result.get('scrapedAt', datetime.now().isoformat())[:10],
                    'language': language,
                    'country': country,
                    'institution': source_mapping.get(result.get('source', ''), result.get('source', '')),
                    'year': self._extract_year(result.get('description', '')),
                    'source_type': 'institutional',
                    'target_criteria': self._extract_criteria(result.get('description', '')),
                    'results': result.get('description', '')[:500],
                    'key_lessons': self._extract_lessons(result.get('description', '')),
                    'tags': self._generate_tags(result, query),
                    'relevance_score': result.get('relevanceScore', 0.5),
                    'collected_at': datetime.now().isoformat(),
                    'content': f"Título: {result.get('title', '')}\nDescripción: {result.get('description', '')}\nFuente: {result.get('source', '')}"
                }
                
                processed.append(processed_result)
                
            except Exception as e:
                logger.warning(f"Error processing result: {e}")
                continue
        
        return processed
    
    def _detect_language(self, text: str) -> str:
        """Simple language detection based on common words"""
        text_lower = text.lower()
        
        spanish_indicators = ['el', 'la', 'de', 'en', 'para', 'con', 'por', 'desarrollo', 'gestión', 'política']
        portuguese_indicators = ['o', 'a', 'de', 'em', 'para', 'com', 'por', 'desenvolvimento', 'gestão', 'política']
        
        spanish_count = sum(1 for word in spanish_indicators if word in text_lower)
        portuguese_count = sum(1 for word in portuguese_indicators if word in text_lower)
        
        if portuguese_count > spanish_count and 'brasil' in text_lower:
            return 'pt'
        elif spanish_count > 0:
            return 'es'
        else:
            return 'en'
    
    def _detect_country(self, text: str) -> str:
        """Extract country information from text"""
        text_lower = text.lower()
        
        countries = {
            'argentina': 'Argentina',
            'bolivia': 'Bolivia',
            'brasil': 'Brasil',
            'brazil': 'Brasil',
            'chile': 'Chile',
            'colombia': 'Colombia',
            'costa rica': 'Costa Rica',
            'ecuador': 'Ecuador',
            'guatemala': 'Guatemala',
            'méxico': 'México',
            'mexico': 'México',
            'panamá': 'Panamá',
            'panama': 'Panamá',
            'perú': 'Perú',
            'peru': 'Perú',
            'uruguay': 'Uruguay',
            'venezuela': 'Venezuela'
        }
        
        for keyword, country in countries.items():
            if keyword in text_lower:
                return country
        
        return 'América Latina'
    
    def _extract_year(self, text: str) -> int:
        """Extract publication year from text"""
        import re
        current_year = datetime.now().year
        
        # Look for 4-digit years between 2000 and current year
        years = re.findall(r'\b(20[0-2][0-9])\b', text)
        if years:
            return int(years[-1])  # Return the most recent year found
        
        return current_year - 2  # Default to 2 years ago
    
    def _extract_criteria(self, text: str) -> List[str]:
        """Extract target criteria from description"""
        criteria_keywords = [
            'participación ciudadana', 'transparencia', 'eficiencia', 'innovación',
            'coordinación', 'articulación', 'modernización', 'digitalización',
            'inclusión', 'sostenibilidad', 'desarrollo territorial'
        ]
        
        found_criteria = []
        text_lower = text.lower()
        
        for keyword in criteria_keywords:
            if keyword in text_lower:
                found_criteria.append(keyword.title())
        
        return found_criteria[:5] or ['Modernización del Estado']
    
    def _extract_lessons(self, text: str) -> List[str]:
        """Extract key lessons from description"""
        # Simple extraction based on sentence structure
        sentences = text.split('.')[:5]  # Take first 5 sentences
        lessons = []
        
        for sentence in sentences:
            if len(sentence.strip()) > 20:
                lessons.append(sentence.strip())
        
        return lessons or ['Experiencia documentada de modernización estatal']
    
    def _generate_tags(self, result: Dict, query: str) -> List[str]:
        """Generate relevant tags"""
        tags = []
        
        # Add source as tag
        if result.get('source'):
            tags.append(result['source'])
        
        # Add query terms as tags
        for term in query.split():
            if len(term) > 2:
                tags.append(term.lower())
        
        # Add content-based tags
        content = (result.get('title', '') + ' ' + result.get('description', '')).lower()
        
        tag_keywords = {
            'participación': 'participación ciudadana',
            'transparencia': 'transparencia',
            'innovación': 'innovación pública',
            'digital': 'gobierno digital',
            'coordinación': 'coordinación institucional',
            'eficiencia': 'eficiencia administrativa'
        }
        
        for keyword, tag in tag_keywords.items():
            if keyword in content:
                tags.append(tag)
        
        return list(set(tags))[:10]  # Remove duplicates and limit
    
    def _fallback_scraping(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Fallback to basic scraping methods when Puppeteer is not available"""
        logger.info("Using fallback scraping method")
        
        # Import existing scraper as fallback
        try:
            from scraper import PracticeScraper
            scraper = PracticeScraper()
            return scraper.search_practices(query, max_results)
        except ImportError:
            logger.warning("No fallback scraper available")
            return []
    
    def get_scraping_capabilities(self) -> Dict[str, Any]:
        """Return information about available scraping capabilities"""
        return {
            'enhanced_scraping_available': self.node_available,
            'puppeteer_sources': [
                'CEPAL/ILPES',
                'BID', 
                'CAF',
                'OECD'
            ],
            'features': [
                'Anti-detection (Stealth mode)',
                'Cookie banner handling',
                'Dynamic content loading',
                'Multi-source scraping',
                'Relevance scoring'
            ],
            'fallback_available': True
        }