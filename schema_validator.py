import jsonschema
from datetime import datetime

# JSON Schema for PracticeCard as defined in the requirements
PRACTICE_CARD_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "PracticeCard",
    "type": "object",
    "required": [
        "id", "title", "summary", "topic_tags", "jurisdiction", "country", 
        "publisher", "pub_date", "language", "url", "evidence_level", 
        "implementation", "indicators", "transferability", "license", 
        "source_trace", "score"
    ],
    "properties": {
        "id": {"type": "string", "description": "hash estable de la URL principal + título"},
        "title": {"type": "string"},
        "subtitle": {"type": "string"},
        "summary": {"type": "string", "maxLength": 900},
        "problem": {"type": "string", "maxLength": 600},
        "solution": {"type": "string", "maxLength": 600},
        "implementation": {
            "type": "object",
            "required": ["context", "steps", "resources", "duration"],
            "properties": {
                "context": {"type": "string", "maxLength": 500},
                "steps": {"type": "array", "items": {"type": "string"}},
                "resources": {"type": "array", "items": {"type": "string"}},
                "duration": {"type": "string"}
            }
        },
        "indicators": {"type": "array", "items": {"type": "string"}},
        "results": {"type": "array", "items": {"type": "string"}},
        "evidence_level": {
            "type": "string", 
            "enum": ["descriptivo", "estudio de caso", "cuasi-experimental", "experimental", "revisión/síntesis"]
        },
        "transferability": {"type": "string", "enum": ["alta", "media", "baja"]},
        "topic_tags": {"type": "array", "items": {"type": "string"}},
        "sdg_tags": {"type": "array", "items": {"type": "string"}},
        "jurisdiction": {"type": "string", "enum": ["nacional", "regional", "local", "otro"]},
        "country": {"type": "string"},
        "subnational_area": {"type": "string"},
        "publisher": {"type": "string"},
        "authors": {"type": "array", "items": {"type": "string"}},
        "pub_date": {"type": "string", "format": "date"},
        "last_updated": {"type": "string", "format": "date"},
        "language": {"type": "string", "enum": ["es", "pt", "en", "otro"]},
        "url": {"type": "string", "format": "uri"},
        "pdf_url": {"type": "string", "format": "uri"},
        "license": {"type": "string"},
        "doi_or_id": {"type": "string"},
        "source_trace": {
            "type": "object",
            "required": ["collected_at", "crawl_path", "citations"],
            "properties": {
                "collected_at": {"type": "string", "format": "date-time"},
                "crawl_path": {"type": "array", "items": {"type": "string"}},
                "citations": {"type": "array", "items": {"type": "string"}}
            }
        },
        "score": {
            "type": "object",
            "required": ["relevance", "evidence", "freshness", "completeness", "overall"],
            "properties": {
                "relevance": {"type": "number", "minimum": 0, "maximum": 1},
                "evidence": {"type": "number", "minimum": 0, "maximum": 1},
                "freshness": {"type": "number", "minimum": 0, "maximum": 1},
                "completeness": {"type": "number", "minimum": 0, "maximum": 1},
                "overall": {"type": "number", "minimum": 0, "maximum": 1}
            }
        }
    }
}

def validate_practice_card(card_data):
    """
    Validate a practice card against the JSON schema
    
    Args:
        card_data (dict): The practice card data to validate
        
    Returns:
        tuple: (is_valid: bool, errors: list)
    """
    try:
        jsonschema.validate(instance=card_data, schema=PRACTICE_CARD_SCHEMA)
        return True, []
    except jsonschema.exceptions.ValidationError as e:
        return False, [str(e)]
    except Exception as e:
        return False, [f"Validation error: {str(e)}"]

def validate_date_format(date_string):
    """Validate date format (YYYY-MM-DD)"""
    try:
        datetime.strptime(date_string, '%Y-%m-%d')
        return True
    except ValueError:
        return False

def validate_datetime_format(datetime_string):
    """Validate datetime format (ISO format)"""
    try:
        datetime.fromisoformat(datetime_string.replace('Z', '+00:00'))
        return True
    except ValueError:
        return False

def validate_url_format(url):
    """Basic URL validation"""
    import re
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return url_pattern.match(url) is not None

def create_minimal_valid_card(raw_data):
    """
    Create a minimal valid practice card from raw data
    Fills in required fields with defaults if missing
    """
    # Extract basic fields with fallbacks
    card_id = raw_data.get('id', 'unknown')
    title = raw_data.get('title', 'Título no disponible')[:200]
    summary = raw_data.get('summary', 'Resumen no disponible')[:900]
    url = raw_data.get('url', 'https://example.com')
    pub_date = raw_data.get('pub_date', datetime.now().strftime('%Y-%m-%d'))
    language = raw_data.get('language', 'otro')
    collected_at = raw_data.get('collected_at', datetime.now().isoformat())
    
    # Create minimal valid card
    minimal_card = {
        "id": card_id,
        "title": title,
        "summary": summary,
        "topic_tags": ["sin clasificar"],
        "jurisdiction": "otro",
        "country": "Sin especificar",
        "publisher": raw_data.get('source_name', 'Fuente desconocida'),
        "pub_date": pub_date,
        "language": language,
        "url": url,
        "evidence_level": "descriptivo",
        "implementation": {
            "context": "Contexto no especificado",
            "steps": ["Información no disponible"],
            "resources": ["No especificado"],
            "duration": "No especificado"
        },
        "indicators": ["Sin indicadores especificados"],
        "transferability": "media",
        "license": "No especificada",
        "source_trace": {
            "collected_at": collected_at,
            "crawl_path": [url],
            "citations": []
        },
        "score": {
            "relevance": 0.5,
            "evidence": 0.3,
            "freshness": 0.5,
            "completeness": 0.4,
            "overall": 0.43
        }
    }
    
    return minimal_card
