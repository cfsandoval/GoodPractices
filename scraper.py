import requests
from bs4 import BeautifulSoup
import trafilatura
import time
import re
import logging
from urllib.parse import urljoin, urlparse, quote_plus
from urllib.robotparser import RobotFileParser
from datetime import datetime, timedelta
import hashlib
import os
from config import SOURCES, SEARCH_PATTERNS, HEADERS

logger = logging.getLogger(__name__)

class PracticeScraper:
    def __init__(self, domains_whitelist=None, domains_blacklist=None, languages=None):
        self.domains_whitelist = domains_whitelist or []
        self.domains_blacklist = domains_blacklist or []
        self.languages = languages or ['es', 'pt', 'en']
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.rate_limit_delay = 1.0  # seconds between requests per domain
        self.last_request_times = {}
        self.domains_searched = set()
        self.warnings = []
        
    def get_warnings(self):
        """Return accumulated warnings"""
        return self.warnings.copy()
    
    def can_fetch(self, url):
        """Check if we can fetch URL according to robots.txt"""
        try:
            domain = urlparse(url).netloc
            robots_url = f"https://{domain}/robots.txt"
            
            rp = RobotFileParser()
            rp.set_url(robots_url)
            rp.read()
            
            return rp.can_fetch(HEADERS['User-Agent'], url)
        except Exception as e:
            logger.warning(f"Could not check robots.txt for {url}: {e}")
            return True  # Be permissive if robots.txt check fails
    
    def respect_rate_limit(self, domain):
        """Implement rate limiting per domain"""
        now = time.time()
        if domain in self.last_request_times:
            elapsed = now - self.last_request_times[domain]
            if elapsed < self.rate_limit_delay:
                sleep_time = self.rate_limit_delay - elapsed
                time.sleep(sleep_time)
        
        self.last_request_times[domain] = time.time()
    
    def fetch_content(self, url, timeout=10):
        """Fetch content from URL with proper error handling"""
        try:
            if not self.can_fetch(url):
                self.warnings.append(f"Robots.txt disallows fetching: {url}")
                return None
            
            domain = urlparse(url).netloc
            self.respect_rate_limit(domain)
            self.domains_searched.add(domain)
            
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            
            return response.text
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching {url}: {e}")
            self.warnings.append(f"Failed to fetch {url}: {str(e)}")
            return None
    
    def extract_text_content(self, html_content, url):
        """Extract clean text content using trafilatura"""
        try:
            # Use trafilatura for clean text extraction
            text = trafilatura.extract(html_content, 
                                     include_comments=False,
                                     include_tables=True,
                                     include_formatting=False)
            return text
        except Exception as e:
            logger.error(f"Error extracting text from {url}: {e}")
            return None
    
    def build_search_urls(self, query, source_config):
        """Build search URLs for different sources"""
        urls = []
        
        for pattern in SEARCH_PATTERNS:
            # Create search queries with different variations
            search_terms = [
                f"{query} {pattern}",
                f'"{query}" {pattern}',
                f"{query} AND {pattern}"
            ]
            
            for term in search_terms:
                encoded_term = quote_plus(term)
                
                # Build URLs for different sources
                if source_config['type'] == 'search':
                    url = source_config['search_url'].format(query=encoded_term)
                    urls.append(url)
                elif source_config['type'] == 'api':
                    # Handle API-based sources
                    url = source_config['api_url'].format(query=encoded_term)
                    urls.append(url)
        
        return urls
    
    def extract_practice_data(self, content, url, source_name):
        """Extract structured data from content"""
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Extract basic metadata
            title = self.extract_title(soup)
            summary = self.extract_summary(content, soup)
            pub_date = self.extract_date(soup)
            language = self.detect_language(content)
            
            # Generate stable ID
            id_string = f"{url}_{title}"
            practice_id = hashlib.md5(id_string.encode()).hexdigest()
            
            return {
                'id': practice_id,
                'title': title,
                'summary': summary,
                'url': url,
                'source_name': source_name,
                'pub_date': pub_date,
                'language': language,
                'content': content,
                'collected_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error extracting data from {url}: {e}")
            return None
    
    def extract_title(self, soup):
        """Extract title from HTML"""
        # Try multiple title extraction methods
        title_selectors = [
            'h1',
            'title',
            '.title',
            '.headline',
            '[data-title]',
            '.document-title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if len(title) > 10:  # Ensure meaningful title
                    return title[:200]  # Limit length
        
        return "Título no disponible"
    
    def extract_summary(self, content, soup):
        """Extract or generate summary"""
        # Try to find existing summary/abstract
        summary_selectors = [
            '.abstract',
            '.summary',
            '.resumen',
            '.executive-summary',
            'meta[name="description"]'
        ]
        
        for selector in summary_selectors:
            if selector.startswith('meta'):
                element = soup.select_one(selector)
                if element:
                    return element.get('content', '')[:900]
            else:
                element = soup.select_one(selector)
                if element:
                    return element.get_text(strip=True)[:900]
        
        # If no summary found, extract first few paragraphs
        paragraphs = soup.find_all('p')
        if paragraphs:
            text_parts = []
            for p in paragraphs[:3]:
                text = p.get_text(strip=True)
                if len(text) > 50:  # Only meaningful paragraphs
                    text_parts.append(text)
            
            if text_parts:
                return ' '.join(text_parts)[:900]
        
        # Fallback to trafilatura content
        clean_text = trafilatura.extract(content)
        if clean_text:
            return clean_text[:900]
        
        return "Resumen no disponible"
    
    def extract_date(self, soup):
        """Extract publication date"""
        date_selectors = [
            'meta[property="article:published_time"]',
            'meta[name="date"]',
            'meta[name="publication_date"]',
            '.date',
            '.published',
            'time[datetime]'
        ]
        
        for selector in date_selectors:
            element = soup.select_one(selector)
            if element:
                if selector.startswith('meta'):
                    date_str = element.get('content', '')
                elif selector == 'time[datetime]':
                    date_str = element.get('datetime', '')
                else:
                    date_str = element.get_text(strip=True)
                
                # Try to parse date
                try:
                    # Handle various date formats
                    for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%d/%m/%Y', '%m/%d/%Y']:
                        try:
                            parsed_date = datetime.strptime(date_str[:10], fmt)
                            return parsed_date.strftime('%Y-%m-%d')
                        except ValueError:
                            continue
                except:
                    pass
        
        # Default to current date if not found
        return datetime.now().strftime('%Y-%m-%d')
    
    def detect_language(self, content):
        """Simple language detection"""
        spanish_words = ['de', 'la', 'el', 'en', 'y', 'a', 'que', 'es', 'se', 'no', 'te', 'lo', 'le', 'da', 'su', 'por', 'son']
        portuguese_words = ['de', 'a', 'o', 'que', 'e', 'do', 'da', 'em', 'um', 'para', 'é', 'com', 'não', 'uma', 'os', 'no', 'se', 'na']
        english_words = ['the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'i', 'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you']
        
        content_lower = content.lower()
        
        spanish_count = sum(1 for word in spanish_words if word in content_lower)
        portuguese_count = sum(1 for word in portuguese_words if word in content_lower)
        english_count = sum(1 for word in english_words if word in content_lower)
        
        max_count = max(spanish_count, portuguese_count, english_count)
        
        if max_count == spanish_count:
            return 'es'
        elif max_count == portuguese_count:
            return 'pt'
        elif max_count == english_count:
            return 'en'
        else:
            return 'otro'
    
    def search_practices(self, query, max_results=50, time_window=None):
        """Main method to search for practices"""
        logger.info(f"Starting search for: {query}")
        
        all_results = []
        results_count = 0
        
        # Filter sources based on whitelist/blacklist
        sources_to_search = {}
        for source_name, config in SOURCES.items():
            domain = urlparse(config.get('base_url', '')).netloc
            
            # Check whitelist
            if self.domains_whitelist and domain not in self.domains_whitelist:
                continue
                
            # Check blacklist
            if domain in self.domains_blacklist:
                continue
                
            sources_to_search[source_name] = config
        
        # Search each source
        for source_name, source_config in sources_to_search.items():
            if results_count >= max_results:
                break
                
            logger.info(f"Searching {source_name}")
            
            try:
                search_urls = self.build_search_urls(query, source_config)
                
                for url in search_urls[:3]:  # Limit URLs per source
                    if results_count >= max_results:
                        break
                    
                    content = self.fetch_content(url)
                    if content:
                        practice_data = self.extract_practice_data(content, url, source_name)
                        if practice_data:
                            all_results.append(practice_data)
                            results_count += 1
                            
                        # Add delay between requests
                        time.sleep(0.5)
                        
            except Exception as e:
                logger.error(f"Error searching {source_name}: {e}")
                self.warnings.append(f"Error searching {source_name}: {str(e)}")
        
        logger.info(f"Search completed: {len(all_results)} results found")
        return all_results
