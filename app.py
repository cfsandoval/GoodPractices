from flask import Flask, render_template, request, jsonify
import json
import logging
from datetime import datetime
from scraper import PracticeScraper
from schema_validator import validate_practice_card
from data_processor import DataProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.route('/')
def index():
    """Serve the main interface"""
    return render_template('index.html')

@app.route('/api/search', methods=['POST'])
def search_practices():
    """Main API endpoint for searching practices"""
    try:
        # Get request data
        data = request.get_json()
        
        # Validate required fields
        if not data or 'query' not in data:
            return jsonify({
                "error": "Missing required field 'query'",
                "cards": [],
                "stats": {},
                "warnings": ["Invalid request format"]
            }), 400
        
        # Extract parameters with defaults
        query = data['query']
        domains_whitelist = data.get('domains_whitelist', [])
        domains_blacklist = data.get('domains_blacklist', [])
        languages = data.get('languages', ['es', 'pt', 'en'])
        max_results = data.get('max_results', 50)
        time_window = data.get('time_window', None)
        
        logger.info(f"Processing search request: {query}")
        
        # Initialize scraper and processor
        scraper = PracticeScraper(
            domains_whitelist=domains_whitelist,
            domains_blacklist=domains_blacklist,
            languages=languages
        )
        
        processor = DataProcessor()
        
        # Perform search and scraping
        start_time = datetime.now()
        raw_results = scraper.search_practices(query, max_results, time_window)
        
        # Process and normalize results
        processed_cards = []
        warnings = []
        
        for raw_result in raw_results:
            try:
                # Process the raw result into a practice card
                card = processor.create_practice_card(raw_result)
                
                # Validate against schema
                is_valid, validation_errors = validate_practice_card(card)
                if is_valid:
                    processed_cards.append(card)
                else:
                    warnings.append(f"Validation failed for {card.get('title', 'Unknown')}: {validation_errors}")
                    
            except Exception as e:
                warnings.append(f"Processing error: {str(e)}")
                logger.error(f"Error processing result: {e}")
        
        # Deduplicate results
        deduplicated_cards = processor.deduplicate_cards(processed_cards)
        
        # Sort by overall score
        sorted_cards = sorted(deduplicated_cards, key=lambda x: x['score']['overall'], reverse=True)
        
        # Limit results
        final_cards = sorted_cards[:max_results]
        
        # Calculate statistics
        end_time = datetime.now()
        stats = {
            "total_found": len(raw_results),
            "after_processing": len(processed_cards),
            "after_deduplication": len(deduplicated_cards),
            "final_count": len(final_cards),
            "processing_time_seconds": (end_time - start_time).total_seconds(),
            "domains_searched": len(scraper.domains_searched),
            "errors_encountered": len(warnings)
        }
        
        # Add scraper warnings
        warnings.extend(scraper.get_warnings())
        
        # Return results
        response = {
            "cards": final_cards,
            "stats": stats,
            "warnings": warnings
        }
        
        logger.info(f"Search completed: {len(final_cards)} cards returned")
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Search endpoint error: {e}")
        return jsonify({
            "error": str(e),
            "cards": [],
            "stats": {},
            "warnings": [f"Internal server error: {str(e)}"]
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
