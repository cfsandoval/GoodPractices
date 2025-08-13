import os

# HTTP Headers for requests
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

# Search patterns for different types of good practices
SEARCH_PATTERNS = [
    'buena práctica',
    'práctica exitosa',
    'best practice',
    'good practice',
    'case study',
    'estudio de caso',
    'lessons learned',
    'lecciones aprendidas',
    'experiencia exitosa',
    'modelo',
    'toolkit',
    'guía',
    'manual'
]

# Source configurations for different organizations and repositories
SOURCES = {
    'cepal': {
        'name': 'CEPAL - Comisión Económica para América Latina y el Caribe',
        'base_url': 'https://www.cepal.org',
        'search_url': 'https://www.cepal.org/es/search?keys={query}',
        'type': 'search',
        'languages': ['es', 'en'],
        'focus': 'regional_development'
    },
    'ilpes': {
        'name': 'ILPES - Instituto Latinoamericano y del Caribe de Planificación Económica y Social',
        'base_url': 'https://www.cepal.org/ilpes',
        'search_url': 'https://www.cepal.org/es/search?keys={query}+ilpes',
        'type': 'search',
        'languages': ['es'],
        'focus': 'planning'
    },
    'bid': {
        'name': 'BID - Banco Interamericano de Desarrollo',
        'base_url': 'https://www.iadb.org',
        'search_url': 'https://www.iadb.org/es/search?q={query}',
        'type': 'search',
        'languages': ['es', 'en', 'pt'],
        'focus': 'development'
    },
    'caf': {
        'name': 'CAF - Banco de Desarrollo de América Latina',
        'base_url': 'https://www.caf.com',
        'search_url': 'https://www.caf.com/es/search/?q={query}',
        'type': 'search',
        'languages': ['es'],
        'focus': 'latin_america'
    },
    'oecd': {
        'name': 'OCDE - Organización para la Cooperación y el Desarrollo Económicos',
        'base_url': 'https://www.oecd.org',
        'search_url': 'https://www.oecd.org/search/?q={query}',
        'type': 'search',
        'languages': ['en', 'es'],
        'focus': 'governance'
    },
    'undp': {
        'name': 'PNUD - Programa de las Naciones Unidas para el Desarrollo',
        'base_url': 'https://www.undp.org',
        'search_url': 'https://www.undp.org/search?q={query}',
        'type': 'search',
        'languages': ['es', 'en'],
        'focus': 'sustainable_development'
    },
    'world_bank': {
        'name': 'Banco Mundial',
        'base_url': 'https://www.worldbank.org',
        'search_url': 'https://www.worldbank.org/en/search?q={query}',
        'type': 'search',
        'languages': ['en', 'es'],
        'focus': 'global_development'
    },
    'eurosocial': {
        'name': 'EUROsociAL+',
        'base_url': 'https://eurosocial.eu',
        'search_url': 'https://eurosocial.eu/?s={query}',
        'type': 'search',
        'languages': ['es'],
        'focus': 'social_cohesion'
    },
    'observatorio_regional': {
        'name': 'Observatorio Regional de Planificación para el Desarrollo',
        'base_url': 'https://observatorioplanificacion.cepal.org',
        'search_url': 'https://observatorioplanificacion.cepal.org/es/search?q={query}',
        'type': 'search',
        'languages': ['es'],
        'focus': 'territorial_planning'
    },
    'scielo': {
        'name': 'SciELO - Scientific Electronic Library Online',
        'base_url': 'https://scielo.org',
        'search_url': 'https://search.scielo.org/?q={query}&lang=es',
        'type': 'search',
        'languages': ['es', 'pt', 'en'],
        'focus': 'academic'
    }
}

# Additional configuration
DEFAULT_TIMEOUT = 10
DEFAULT_RATE_LIMIT = 1.0  # seconds between requests
MAX_RETRIES = 3
MAX_PAGES_PER_SOURCE = 5

# API Keys (from environment variables)
SEARCH_API_KEY = os.getenv('SEARCH_API_KEY', '')
TRANSLATION_API_KEY = os.getenv('TRANSLATION_API_KEY', '')

# File paths
LOG_FILE = 'scraper.log'
CACHE_DIR = 'cache'
OUTPUT_DIR = 'output'
