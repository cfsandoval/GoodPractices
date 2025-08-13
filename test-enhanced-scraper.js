// Simple test script for the enhanced scraper
const { scrapePractices } = require('./enhanced_scraper.js');

async function testScraper() {
    console.log('🚀 Testing Enhanced Scraper with Puppeteer...\n');
    
    const testQueries = [
        'participación ciudadana',
        'gobierno digital',
        'transparencia'
    ];
    
    for (const query of testQueries) {
        console.log(`\n📊 Testing query: "${query}"`);
        console.log('─'.repeat(50));
        
        try {
            const startTime = Date.now();
            const results = await scrapePractices(query, 5);
            const endTime = Date.now();
            
            console.log(`✅ Results: ${results.length} practices found`);
            console.log(`⏱️  Time: ${endTime - startTime}ms`);
            
            if (results.length > 0) {
                console.log('\n📋 Sample result:');
                const sample = results[0];
                console.log(`   Title: ${sample.title.substring(0, 80)}...`);
                console.log(`   Source: ${sample.source}`);
                console.log(`   Score: ${sample.relevanceScore || 'N/A'}`);
            }
            
        } catch (error) {
            console.error(`❌ Error testing "${query}":`, error.message);
        }
    }
    
    console.log('\n🏁 Test completed!');
}

// Run if called directly
if (require.main === module) {
    testScraper().catch(console.error);
}

module.exports = { testScraper };