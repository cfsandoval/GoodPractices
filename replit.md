# Good Practices Search Application

## Overview

This Flask-based web application serves as a discovery and scraping platform for finding good practices in public policies, territorial development, and related areas. The system searches across multiple institutional sources (like CEPAL, ILPES, BID) to collect, normalize, and present structured information about successful public policy implementations across Latin America. The application focuses on multilingual content (Spanish, Portuguese, English) and provides detailed metadata including implementation steps, indicators, transferability assessments, and evidence levels.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Technology Stack**: Vanilla JavaScript with Bootstrap 5 for UI components and Font Awesome for icons
- **Communication Pattern**: Single-page application that communicates with the backend via REST API calls
- **User Interface**: Form-based search interface with dual search modes (local database vs enhanced web scraping) and terminal-style command display
- **Styling**: Custom CSS with CSS variables for theming, responsive design with Bootstrap grid system

### Backend Architecture
- **Framework**: Flask web framework with Python
- **Application Structure**: Hybrid system with both local database search and enhanced web scraping capabilities
- **Core Components**:
  - `LocalSearchService`: Fast search through curated database of 19 Latin American best practices with accent-insensitive matching
  - `EnhancedScrapingBridge`: Python interface to JavaScript-based Puppeteer scraper for real-time web scraping
  - `EnhancedScraper` (JavaScript): Puppeteer-based scraper with stealth capabilities targeting CEPAL, BID, CAF, and OECD
  - `LocalDataProcessor`: Enhanced data processing for structured practice cards with improved topic classification and SDG mapping
  - `schema_validator`: Ensures data consistency using JSON Schema validation
- **API Design**: Dual API endpoints (`/api/search` for local, `/api/enhanced-search` for web scraping) with structured practice card responses

### Data Processing Pipeline
- **Content Extraction**: Uses trafilatura and BeautifulSoup for clean text extraction from web sources
- **Data Enrichment**: Automatic classification of practices by topic, SDG alignment, jurisdiction level, and geographic scope
- **Quality Control**: Multi-step validation including schema compliance and content quality checks
- **Deduplication**: Hash-based identification system to prevent duplicate entries

### Search and Discovery
- **Multi-source Strategy**: Configurable source list including international organizations, government repositories, and academic sources
- **Query Enhancement**: Automatic expansion of search terms using predefined patterns for different practice types
- **Content Filtering**: Support for domain whitelisting/blacklisting, language preferences, and time-based filtering

## External Dependencies

### Web Scraping and Content Processing
- **requests**: HTTP client library for making API calls and fetching web content
- **BeautifulSoup4**: HTML parsing and extraction library
- **trafilatura**: Specialized library for extracting main content from web pages while removing boilerplate
- **fuzzywuzzy**: Fuzzy string matching for content deduplication and similarity detection

### Data Validation and Processing
- **jsonschema**: JSON Schema validation for ensuring data structure compliance
- **hashlib**: Built-in Python library for generating stable content identifiers

### Web Framework
- **Flask**: Lightweight Python web framework for serving the application and API endpoints

### Frontend Libraries (CDN-delivered)
- **Bootstrap 5.1.3**: CSS framework for responsive UI components and layouts
- **Font Awesome 6.0.0**: Icon library for user interface elements

### Target Data Sources
- **CEPAL/ILPES**: Economic Commission for Latin America and the Caribbean institutional repositories
- **BID**: Inter-American Development Bank knowledge resources
- **CAF**: Development Bank of Latin America materials
- **OECD, UNDP, World Bank**: International organization policy repositories
- **Government Sources**: Ministry websites, regional/municipal government repositories
- **Academic Repositories**: SciELO, RedALyC, institutional academic repositories

### Compliance and Ethics
- **robots.txt compliance**: Automated checking of website scraping permissions
- **Rate limiting**: Configurable delays between requests to respect server resources
- **License awareness**: Content licensing detection and appropriate attribution