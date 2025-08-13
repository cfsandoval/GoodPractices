// Enhanced Web Scraper using Puppeteer Extra with Stealth Plugin
// Based on best practices from https://medium.com/@joerosborne/web-scraping-with-puppeteer-extra-typescript-aws-lambda-bf4f49d49806

const puppeteer = require('puppeteer-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');
const cheerio = require('cheerio');
const fs = require('fs').promises;

// Add stealth plugin to avoid detection
puppeteer.use(StealthPlugin());

class EnhancedScraper {
    constructor(config = {}) {
        this.config = {
            timeout: 60000,
            maxRetries: 3,
            delayBetweenRequests: 2000,
            userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport: { width: 1920, height: 1080 },
            ...config
        };
        
        this.browser = null;
        
        // Target sources for good practices in Latin America
        this.sources = [
            {
                name: 'CEPAL',
                baseUrl: 'https://www.cepal.org',
                searchPath: '/es/search',
                selectors: {
                    results: '.search-result',
                    title: '.result-title',
                    description: '.result-description',
                    link: 'a[href]'
                }
            },
            {
                name: 'ILPES',
                baseUrl: 'https://www.cepal.org',
                searchPath: '/es/search?filters=ilpes',
                selectors: {
                    results: '.publication-item',
                    title: 'h3',
                    description: '.description',
                    link: 'a'
                }
            },
            {
                name: 'BID',
                baseUrl: 'https://www.iadb.org',
                searchPath: '/es/search',
                selectors: {
                    results: '.search-result-item',
                    title: '.title',
                    description: '.description',
                    link: 'a'
                }
            },
            {
                name: 'CAF',
                baseUrl: 'https://www.caf.com',
                searchPath: '/es/search',
                selectors: {
                    results: '.result-item',
                    title: 'h3',
                    description: '.summary',
                    link: 'a'
                }
            },
            {
                name: 'OECD Better Life Index',
                baseUrl: 'https://www.oecdbetterlifeindex.org',
                searchPath: '/es/search',
                selectors: {
                    results: '.publication',
                    title: '.title',
                    description: '.abstract',
                    link: 'a'
                }
            }
        ];
    }

    async init() {
        console.log('Initializing Enhanced Scraper with Puppeteer...');
        
        try {
            this.browser = await puppeteer.launch({
                headless: 'new',
                args: [
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-accelerated-2d-canvas',
                    '--no-first-run',
                    '--no-zygote',
                    '--disable-gpu',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--single-process'
                ],
                defaultViewport: this.config.viewport
            });
            
            console.log('Browser launched successfully');
            return true;
        } catch (error) {
            console.error('Failed to initialize browser:', error);
            return false;
        }
    }

    async searchPractices(query, maxResults = 20) {
        if (!this.browser) {
            throw new Error('Browser not initialized. Call init() first.');
        }

        console.log(`Starting search for: "${query}"`);
        const allResults = [];
        
        for (const source of this.sources) {
            console.log(`Searching in ${source.name}...`);
            
            try {
                const results = await this.scrapeSource(source, query, maxResults);
                allResults.push(...results);
                
                // Delay between sources to be respectful
                await this.delay(this.config.delayBetweenRequests);
                
            } catch (error) {
                console.error(`Error scraping ${source.name}:`, error.message);
                continue;
            }
        }

        console.log(`Total results collected: ${allResults.length}`);
        return allResults;
    }

    async scrapeSource(source, query, maxResults) {
        const page = await this.browser.newPage();
        const results = [];
        
        try {
            // Set user agent and other headers
            await page.setUserAgent(this.config.userAgent);
            await page.setExtraHTTPHeaders({
                'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
            });

            // Navigate to search page
            const searchUrl = this.buildSearchUrl(source, query);
            console.log(`Navigating to: ${searchUrl}`);
            
            const response = await page.goto(searchUrl, {
                waitUntil: 'domcontentloaded',
                timeout: this.config.timeout
            });

            if (!response.ok()) {
                throw new Error(`HTTP ${response.status()} for ${source.name}`);
            }

            // Wait for content to load
            await page.waitForTimeout(3000);
            
            // Try to detect and handle cookie banners or other popups
            await this.handlePopups(page);
            
            // Extract results using the source's selectors
            const pageResults = await page.evaluate((selectors, sourceName) => {
                const results = [];
                const resultElements = document.querySelectorAll(selectors.results);
                
                resultElements.forEach((element, index) => {
                    if (index >= 20) return; // Limit results per source
                    
                    try {
                        const titleElement = element.querySelector(selectors.title);
                        const descElement = element.querySelector(selectors.description);
                        const linkElement = element.querySelector(selectors.link);
                        
                        if (titleElement && descElement) {
                            results.push({
                                title: titleElement.textContent?.trim() || '',
                                description: descElement.textContent?.trim() || '',
                                url: linkElement ? linkElement.href || linkElement.getAttribute('href') : '',
                                source: sourceName,
                                scrapedAt: new Date().toISOString()
                            });
                        }
                    } catch (e) {
                        console.error('Error extracting result:', e);
                    }
                });
                
                return results;
            }, source.selectors, source.name);

            // Filter results by query relevance
            const relevantResults = this.filterRelevantResults(pageResults, query);
            results.push(...relevantResults.slice(0, maxResults));
            
            console.log(`Found ${relevantResults.length} relevant results from ${source.name}`);
            
        } catch (error) {
            console.error(`Error scraping ${source.name}:`, error);
        } finally {
            await page.close();
        }

        return results;
    }

    buildSearchUrl(source, query) {
        const encodedQuery = encodeURIComponent(query);
        const baseUrl = source.baseUrl + source.searchPath;
        
        // Different URL patterns for different sources
        if (source.name === 'CEPAL' || source.name === 'ILPES') {
            return `${baseUrl}?q=${encodedQuery}&type=publications`;
        } else if (source.name === 'BID') {
            return `${baseUrl}?query=${encodedQuery}&content_type=publication`;
        } else if (source.name === 'CAF') {
            return `${baseUrl}?search=${encodedQuery}`;
        } else {
            return `${baseUrl}?q=${encodedQuery}`;
        }
    }

    async handlePopups(page) {
        try {
            // Common selectors for cookie banners and popups
            const popupSelectors = [
                '[data-testid="cookie-banner"] button',
                '.cookie-consent button',
                '#cookie-banner .accept',
                '.modal .btn-close',
                '[aria-label="Close"]',
                '.popup-close'
            ];

            for (const selector of popupSelectors) {
                try {
                    const element = await page.$(selector);
                    if (element) {
                        await element.click();
                        console.log(`Closed popup with selector: ${selector}`);
                        await page.waitForTimeout(1000);
                        break;
                    }
                } catch (e) {
                    // Continue to next selector
                }
            }
        } catch (error) {
            console.log('No popups detected or error handling popups:', error.message);
        }
    }

    filterRelevantResults(results, query) {
        const queryTerms = query.toLowerCase().split(' ');
        
        return results.filter(result => {
            const text = (result.title + ' ' + result.description).toLowerCase();
            return queryTerms.some(term => text.includes(term));
        }).map(result => ({
            ...result,
            relevanceScore: this.calculateRelevanceScore(result, queryTerms)
        })).sort((a, b) => b.relevanceScore - a.relevanceScore);
    }

    calculateRelevanceScore(result, queryTerms) {
        const text = (result.title + ' ' + result.description).toLowerCase();
        let score = 0;
        
        queryTerms.forEach(term => {
            const titleMatches = (result.title.toLowerCase().match(new RegExp(term, 'g')) || []).length;
            const descMatches = (result.description.toLowerCase().match(new RegExp(term, 'g')) || []).length;
            
            score += titleMatches * 3; // Title matches worth more
            score += descMatches * 1;
        });
        
        return score;
    }

    async delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    async close() {
        if (this.browser) {
            await this.browser.close();
            console.log('Browser closed');
        }
    }

    async saveResults(results, filename = 'scraping_results.json') {
        try {
            await fs.writeFile(filename, JSON.stringify(results, null, 2));
            console.log(`Results saved to ${filename}`);
        } catch (error) {
            console.error('Error saving results:', error);
        }
    }
}

// Enhanced scraping function that can be called from Python
async function scrapePractices(query, maxResults = 20) {
    const scraper = new EnhancedScraper();
    let results = [];
    
    try {
        await scraper.init();
        results = await scraper.searchPractices(query, maxResults);
        
        // Save results for debugging
        await scraper.saveResults(results, `results_${Date.now()}.json`);
        
    } catch (error) {
        console.error('Scraping error:', error);
    } finally {
        await scraper.close();
    }
    
    return results;
}

// Export for use in other modules
module.exports = {
    EnhancedScraper,
    scrapePractices
};

// Allow running as standalone script
if (require.main === module) {
    const query = process.argv[2] || 'participación ciudadana';
    const maxResults = parseInt(process.argv[3]) || 20;
    
    console.log(`Running standalone scraper for: "${query}"`);
    
    scrapePractices(query, maxResults)
        .then(results => {
            console.log(`\nScraping completed! Found ${results.length} results`);
            console.log('\nSample results:');
            results.slice(0, 3).forEach((result, index) => {
                console.log(`\n${index + 1}. ${result.title}`);
                console.log(`   Source: ${result.source}`);
                console.log(`   URL: ${result.url}`);
                console.log(`   Description: ${result.description.substring(0, 150)}...`);
            });
        })
        .catch(error => {
            console.error('Failed:', error);
            process.exit(1);
        });
}