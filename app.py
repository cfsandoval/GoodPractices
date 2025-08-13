from flask import Flask, render_template, request, jsonify
import json
import logging
from datetime import datetime
from local_search_service import LocalSearchService
from schema_validator import validate_practice_card
from local_data_processor import LocalDataProcessor
from enhanced_scraper_bridge import EnhancedScrapingBridge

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
        
        # Initialize local search service and processor
        search_service = LocalSearchService(
            domains_whitelist=domains_whitelist,
            domains_blacklist=domains_blacklist,
            languages=languages
        )
        
        processor = LocalDataProcessor()
        
        # Perform search in local database
        start_time = datetime.now()
        raw_results = search_service.search_practices(query, max_results, time_window)
        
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
            "domains_searched": 1,  # Using local database
            "errors_encountered": len(warnings)
        }
        
        # Add search service warnings
        warnings.extend(search_service.get_warnings())
        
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

@app.route('/api/database-stats', methods=['GET'])
def database_stats():
    """Get statistics about the local best practices database"""
    try:
        search_service = LocalSearchService()
        stats = search_service.get_database_statistics()
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Database stats error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/enhanced-search', methods=['POST'])
def enhanced_search():
    """Enhanced search using Puppeteer-based web scraping"""
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        max_results = min(data.get('max_results', 20), 50)
        
        if not query:
            return jsonify({
                "error": "Query is required",
                "cards": [],
                "stats": {},
                "warnings": ["Query parameter is required"]
            }), 400
        
        logger.info(f"Enhanced search request: {query}")
        
        # Initialize enhanced scraper
        enhanced_scraper = EnhancedScrapingBridge()
        processor = LocalDataProcessor()
        
        # Perform enhanced scraping
        start_time = datetime.now()
        raw_results = enhanced_scraper.scrape_practices_enhanced(query, max_results)
        
        if not raw_results:
            return jsonify({
                "cards": [],
                "stats": {"total_found": 0, "processing_time_seconds": 0},
                "warnings": ["No results found with enhanced scraping"],
                "scraping_info": enhanced_scraper.get_scraping_capabilities()
            })
        
        # Process results into practice cards
        processed_cards = []
        warnings = []
        
        for raw_result in raw_results:
            try:
                card = processor.create_practice_card(raw_result)
                
                # Validate card
                validation_result = validate_practice_card(card)
                if validation_result['valid']:
                    processed_cards.append(card)
                else:
                    warnings.append(f"Invalid card for: {raw_result.get('title', 'Unknown')}")
                    
            except Exception as e:
                logger.warning(f"Error processing card: {e}")
                warnings.append(f"Processing error: {str(e)}")
        
        # Deduplicate
        deduplicated_cards = processor.deduplicate_cards(processed_cards)
        
        # Sort by relevance score
        sorted_cards = sorted(deduplicated_cards, 
                            key=lambda x: x.get('score', {}).get('overall', 0), 
                            reverse=True)
        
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
            "enhanced_scraping": True,
            "errors_encountered": len(warnings)
        }
        
        logger.info(f"Enhanced search completed: {len(final_cards)} cards returned")
        
        return jsonify({
            "cards": final_cards,
            "stats": stats,
            "warnings": warnings,
            "scraping_info": enhanced_scraper.get_scraping_capabilities()
        })
        
    except Exception as e:
        logger.error(f"Enhanced search error: {e}")
        return jsonify({
            "error": str(e),
            "cards": [],
            "stats": {},
            "warnings": [f"Enhanced search error: {str(e)}"]
        }), 500

@app.route('/api/scraping-capabilities', methods=['GET'])
def scraping_capabilities():
    """Get information about available scraping capabilities"""
    try:
        enhanced_scraper = EnhancedScrapingBridge()
        capabilities = enhanced_scraper.get_scraping_capabilities()
        return jsonify(capabilities)
    except Exception as e:
        logger.error(f"Capabilities check error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
