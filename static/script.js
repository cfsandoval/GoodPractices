// Good Practices Search Application JavaScript

document.addEventListener('DOMContentLoaded', function() {
    const searchForm = document.getElementById('searchForm');
    const loadingIndicator = document.getElementById('loadingIndicator');
    const resultsSection = document.getElementById('resultsSection');
    const terminalSection = document.getElementById('terminalSection');
    const terminalContent = document.getElementById('terminalContent');
    const searchBtn = document.getElementById('searchBtn');

    // Form submission handler
    searchForm.addEventListener('submit', function(e) {
        e.preventDefault();
        performSearch();
    });

    // Terminal logging functions
    function logToTerminal(message, type = 'info') {
        const colors = {
            'info': 'text-info',
            'success': 'text-success', 
            'warning': 'text-warning',
            'error': 'text-danger',
            'command': 'text-light'
        };
        
        const timestamp = new Date().toLocaleTimeString();
        const div = document.createElement('div');
        div.className = colors[type] || 'text-light';
        div.innerHTML = `[${timestamp}] ${message}`;
        terminalContent.appendChild(div);
        
        // Auto-scroll to bottom
        terminalContent.scrollTop = terminalContent.scrollHeight;
    }

    async function performSearch() {
        // Show terminal and loading
        terminalSection.style.display = 'block';
        showLoading();
        
        // Clear previous terminal content
        terminalContent.innerHTML = `
            <div class="text-success">$ sistema de búsqueda inicializado</div>
            <div class="text-info">Base de datos: 19 buenas prácticas latinoamericanas cargadas</div>
        `;
        
        // Collect form data
        const formData = collectFormData();
        logToTerminal(`$ search --query="${formData.query}" --max-results=${formData.max_results} --mode=${formData.search_mode}`, 'command');
        
        if (formData.search_mode === 'enhanced') {
            logToTerminal(`Iniciando scraping avanzado con Puppeteer...`, 'info');
            logToTerminal(`Fuentes: CEPAL, BID, CAF, OECD en tiempo real`, 'info');
        } else {
            logToTerminal(`Procesando búsqueda en base de datos local...`, 'info');
        }
        
        try {
            // Choose API endpoint based on search mode
            const apiEndpoint = formData.search_mode === 'enhanced' ? '/api/enhanced-search' : '/api/search';
            logToTerminal(`Usando endpoint: ${apiEndpoint}`, 'info');
            
            // Perform the search
            const response = await fetch(apiEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            
            // Log search results to terminal
            logToTerminal(`Búsqueda completada: ${data.cards ? data.cards.length : 0} resultados encontrados`, 'success');
            logToTerminal(`Tiempo de procesamiento: ${data.stats?.processing_time_seconds || 0} segundos`, 'info');
            
            if (data.warnings && data.warnings.length > 0) {
                data.warnings.forEach(warning => {
                    logToTerminal(`Warning: ${warning}`, 'warning');
                });
            }
            
            // Display results
            displayResults(data);
            
        } catch (error) {
            console.error('Search error:', error);
            logToTerminal(`Error: ${error.message}`, 'error');
            showError('Error al realizar la búsqueda: ' + error.message);
        } finally {
            hideLoading();
        }
    }

    function collectFormData() {
        const query = document.getElementById('query').value.trim();
        const maxResults = parseInt(document.getElementById('maxResults').value);
        const timeWindow = document.getElementById('timeWindow').value;
        const searchMode = document.querySelector('input[name="searchMode"]:checked').value;
        
        // Collect selected languages
        const languages = [];
        if (document.getElementById('lang_es').checked) languages.push('es');
        if (document.getElementById('lang_pt').checked) languages.push('pt');
        if (document.getElementById('lang_en').checked) languages.push('en');
        
        // Collect domains
        const domainsWhitelist = document.getElementById('domainsWhitelist').value
            .split('\n')
            .map(d => d.trim())
            .filter(d => d.length > 0);
            
        const domainsBlacklist = document.getElementById('domainsBlacklist').value
            .split('\n')
            .map(d => d.trim())
            .filter(d => d.length > 0);

        // Prepare time window
        let timeWindowObj = null;
        if (timeWindow) {
            const now = new Date();
            let fromDate;
            
            switch (timeWindow) {
                case '1year':
                    fromDate = new Date(now.getFullYear() - 1, now.getMonth(), now.getDate());
                    break;
                case '3years':
                    fromDate = new Date(now.getFullYear() - 3, now.getMonth(), now.getDate());
                    break;
                case '5years':
                    fromDate = new Date(now.getFullYear() - 5, now.getMonth(), now.getDate());
                    break;
            }
            
            if (fromDate) {
                timeWindowObj = {
                    from: fromDate.toISOString().split('T')[0],
                    to: now.toISOString().split('T')[0]
                };
            }
        }

        return {
            query: query,
            languages: languages,
            max_results: maxResults,
            domains_whitelist: domainsWhitelist,
            domains_blacklist: domainsBlacklist,
            time_window: timeWindowObj,
            search_mode: searchMode
        };
    }

    function showLoading() {
        loadingIndicator.style.display = 'block';
        resultsSection.style.display = 'none';
        searchBtn.disabled = true;
        searchBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Buscando...';
        
        // Scroll to loading indicator
        loadingIndicator.scrollIntoView({ behavior: 'smooth' });
    }

    function hideLoading() {
        loadingIndicator.style.display = 'none';
        searchBtn.disabled = false;
        searchBtn.innerHTML = '<i class="fas fa-search me-2"></i>Buscar Buenas Prácticas';
    }

    function displayResults(data) {
        // Show results section
        resultsSection.style.display = 'block';
        resultsSection.classList.add('fade-in');
        
        // Display statistics
        displayStatistics(data.stats || {});
        
        // Display warnings if any
        displayWarnings(data.warnings || []);
        
        // Display practice cards
        displayPracticeCards(data.cards || []);
        
        // Scroll to results
        resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    function displayStatistics(stats) {
        const statsContainer = document.getElementById('searchStats');
        
        const statsHtml = `
            <div class="col-md-3 col-6">
                <div class="stat-item">
                    <span class="stat-number">${stats.final_count || 0}</span>
                    <span class="stat-label">Resultados</span>
                </div>
            </div>
            <div class="col-md-3 col-6">
                <div class="stat-item">
                    <span class="stat-number">${stats.domains_searched || 0}</span>
                    <span class="stat-label">Fuentes</span>
                </div>
            </div>
            <div class="col-md-3 col-6">
                <div class="stat-item">
                    <span class="stat-number">${Math.round(stats.processing_time_seconds || 0)}s</span>
                    <span class="stat-label">Tiempo</span>
                </div>
            </div>
            <div class="col-md-3 col-6">
                <div class="stat-item">
                    <span class="stat-number">${stats.after_deduplication || 0}</span>
                    <span class="stat-label">Únicos</span>
                </div>
            </div>
        `;
        
        statsContainer.innerHTML = statsHtml;
    }

    function displayWarnings(warnings) {
        const warningsSection = document.getElementById('warningsSection');
        const warningsList = document.getElementById('warningsList');
        
        if (warnings.length > 0) {
            warningsSection.style.display = 'block';
            warningsList.innerHTML = warnings
                .map(warning => `<li>${escapeHtml(warning)}</li>`)
                .join('');
        } else {
            warningsSection.style.display = 'none';
        }
    }

    function displayPracticeCards(cards) {
        const cardsContainer = document.getElementById('practiceCards');
        
        if (cards.length === 0) {
            cardsContainer.innerHTML = `
                <div class="col-12">
                    <div class="card text-center">
                        <div class="card-body py-5">
                            <i class="fas fa-search fa-3x text-muted mb-3"></i>
                            <h5 class="text-muted">No se encontraron buenas prácticas</h5>
                            <p class="text-muted">Intenta con términos de búsqueda diferentes o ajusta los filtros.</p>
                        </div>
                    </div>
                </div>
            `;
            return;
        }

        const cardsHtml = cards.map(card => createPracticeCardHtml(card)).join('');
        cardsContainer.innerHTML = cardsHtml;
    }

    function createPracticeCardHtml(card) {
        const scoreClass = getScoreClass(card.score.overall);
        const evidenceBadgeClass = getEvidenceBadgeClass(card.evidence_level);
        const transferabilityBadgeClass = getTransferabilityBadgeClass(card.transferability);
        
        return `
            <div class="col-12">
                <div class="card practice-card">
                    <div class="card-header">
                        <div class="practice-title">${escapeHtml(card.title)}</div>
                        <div class="practice-meta">
                            <div class="meta-item">
                                <i class="fas fa-building"></i>
                                <span>${escapeHtml(card.publisher)}</span>
                            </div>
                            <div class="meta-item">
                                <i class="fas fa-calendar"></i>
                                <span>${formatDate(card.pub_date)}</span>
                            </div>
                            <div class="meta-item">
                                <i class="fas fa-globe"></i>
                                <span>${escapeHtml(card.country)}</span>
                            </div>
                            <div class="meta-item">
                                <i class="fas fa-layer-group"></i>
                                <span>${escapeHtml(card.jurisdiction)}</span>
                            </div>
                            <div class="meta-item">
                                <i class="fas fa-language"></i>
                                <span>${escapeHtml(card.language.toUpperCase())}</span>
                            </div>
                        </div>
                        
                        <!-- Tags -->
                        <div class="mb-2">
                            ${card.topic_tags.map(tag => 
                                `<span class="badge badge-topic me-1 mb-1">${escapeHtml(tag)}</span>`
                            ).join('')}
                            ${card.sdg_tags.map(tag => 
                                `<span class="badge badge-sdg me-1 mb-1">${escapeHtml(tag)}</span>`
                            ).join('')}
                            <span class="badge ${evidenceBadgeClass} me-1 mb-1">${escapeHtml(card.evidence_level)}</span>
                            <span class="badge ${transferabilityBadgeClass} me-1 mb-1">Transferabilidad: ${escapeHtml(card.transferability)}</span>
                        </div>
                    </div>
                    
                    <div class="card-body">
                        <!-- Summary -->
                        <p class="card-text">${escapeHtml(card.summary)}</p>
                        
                        <!-- Problem and Solution -->
                        ${card.problem ? `
                            <div class="mb-3">
                                <h6 class="text-primary"><i class="fas fa-exclamation-circle me-1"></i>Problema</h6>
                                <p class="text-small">${escapeHtml(card.problem)}</p>
                            </div>
                        ` : ''}
                        
                        ${card.solution ? `
                            <div class="mb-3">
                                <h6 class="text-success"><i class="fas fa-lightbulb me-1"></i>Solución</h6>
                                <p class="text-small">${escapeHtml(card.solution)}</p>
                            </div>
                        ` : ''}
                        
                        <!-- Implementation -->
                        ${createImplementationSection(card.implementation)}
                        
                        <!-- Indicators -->
                        ${card.indicators.length > 0 ? createIndicatorsSection(card.indicators) : ''}
                        
                        <!-- Results -->
                        ${card.results && card.results.length > 0 ? createResultsSection(card.results) : ''}
                        
                        <!-- Scores -->
                        ${createScoreSection(card.score)}
                        
                        <!-- Actions -->
                        <div class="mt-3 d-flex gap-2">
                            <a href="${escapeHtml(card.url)}" target="_blank" class="btn btn-primary btn-sm">
                                <i class="fas fa-external-link-alt me-1"></i>Ver Original
                            </a>
                            ${card.pdf_url ? `
                                <a href="${escapeHtml(card.pdf_url)}" target="_blank" class="btn btn-outline-secondary btn-sm">
                                    <i class="fas fa-file-pdf me-1"></i>PDF
                                </a>
                            ` : ''}
                        </div>
                    </div>
                    
                    <div class="card-footer text-muted text-small">
                        <div class="row">
                            <div class="col-md-6">
                                <i class="fas fa-clock me-1"></i>
                                Recopilado: ${formatDateTime(card.source_trace.collected_at)}
                            </div>
                            <div class="col-md-6 text-md-end">
                                <i class="fas fa-star me-1"></i>
                                Puntuación: ${(card.score.overall * 100).toFixed(0)}%
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    function createImplementationSection(implementation) {
        if (!implementation || !implementation.context) return '';
        
        return `
            <div class="implementation-section">
                <h6><i class="fas fa-cogs me-1"></i>Implementación</h6>
                <p class="text-small"><strong>Contexto:</strong> ${escapeHtml(implementation.context)}</p>
                
                ${implementation.steps && implementation.steps.length > 0 ? `
                    <div class="mb-2">
                        <strong>Pasos:</strong>
                        <ul class="implementation-list mt-1">
                            ${implementation.steps.map(step => 
                                `<li class="text-small">${escapeHtml(step)}</li>`
                            ).join('')}
                        </ul>
                    </div>
                ` : ''}
                
                ${implementation.resources && implementation.resources.length > 0 ? `
                    <div class="mb-2">
                        <strong>Recursos:</strong>
                        <ul class="implementation-list mt-1">
                            ${implementation.resources.map(resource => 
                                `<li class="text-small">${escapeHtml(resource)}</li>`
                            ).join('')}
                        </ul>
                    </div>
                ` : ''}
                
                ${implementation.duration ? `
                    <p class="text-small mb-0"><strong>Duración:</strong> ${escapeHtml(implementation.duration)}</p>
                ` : ''}
            </div>
        `;
    }

    function createIndicatorsSection(indicators) {
        return `
            <div class="indicators-section">
                <h6><i class="fas fa-chart-line me-1"></i>Indicadores</h6>
                <ul class="implementation-list">
                    ${indicators.map(indicator => 
                        `<li class="text-small">${escapeHtml(indicator)}</li>`
                    ).join('')}
                </ul>
            </div>
        `;
    }

    function createResultsSection(results) {
        return `
            <div class="results-section">
                <h6><i class="fas fa-trophy me-1"></i>Resultados</h6>
                <ul class="implementation-list">
                    ${results.map(result => 
                        `<li class="text-small">${escapeHtml(result)}</li>`
                    ).join('')}
                </ul>
            </div>
        `;
    }

    function createScoreSection(score) {
        return `
            <div class="score-container">
                <h6 class="mb-3"><i class="fas fa-analytics me-1"></i>Puntuaciones de Calidad</h6>
                <div class="score-item">
                    <span>Relevancia:</span>
                    <div class="d-flex align-items-center">
                        <div class="score-bar me-2">
                            <div class="score-fill ${getScoreClass(score.relevance)}" 
                                 style="width: ${score.relevance * 100}%"></div>
                        </div>
                        <span class="text-small">${(score.relevance * 100).toFixed(0)}%</span>
                    </div>
                </div>
                <div class="score-item">
                    <span>Evidencia:</span>
                    <div class="d-flex align-items-center">
                        <div class="score-bar me-2">
                            <div class="score-fill ${getScoreClass(score.evidence)}" 
                                 style="width: ${score.evidence * 100}%"></div>
                        </div>
                        <span class="text-small">${(score.evidence * 100).toFixed(0)}%</span>
                    </div>
                </div>
                <div class="score-item">
                    <span>Actualidad:</span>
                    <div class="d-flex align-items-center">
                        <div class="score-bar me-2">
                            <div class="score-fill ${getScoreClass(score.freshness)}" 
                                 style="width: ${score.freshness * 100}%"></div>
                        </div>
                        <span class="text-small">${(score.freshness * 100).toFixed(0)}%</span>
                    </div>
                </div>
                <div class="score-item">
                    <span>Completitud:</span>
                    <div class="d-flex align-items-center">
                        <div class="score-bar me-2">
                            <div class="score-fill ${getScoreClass(score.completeness)}" 
                                 style="width: ${score.completeness * 100}%"></div>
                        </div>
                        <span class="text-small">${(score.completeness * 100).toFixed(0)}%</span>
                    </div>
                </div>
                <div class="score-item">
                    <span><strong>General:</strong></span>
                    <div class="d-flex align-items-center">
                        <div class="score-bar me-2">
                            <div class="score-fill ${getScoreClass(score.overall)}" 
                                 style="width: ${score.overall * 100}%"></div>
                        </div>
                        <span class="text-small"><strong>${(score.overall * 100).toFixed(0)}%</strong></span>
                    </div>
                </div>
            </div>
        `;
    }

    function getScoreClass(score) {
        if (score >= 0.8) return 'excellent';
        if (score >= 0.6) return 'good';
        if (score >= 0.4) return 'fair';
        return 'poor';
    }

    function getEvidenceBadgeClass(evidenceLevel) {
        const map = {
            'experimental': 'badge-evidence',
            'cuasi-experimental': 'badge-evidence',
            'revisión/síntesis': 'badge-evidence',
            'estudio de caso': 'badge-evidence',
            'descriptivo': 'badge-evidence'
        };
        return map[evidenceLevel] || 'badge-evidence';
    }

    function getTransferabilityBadgeClass(transferability) {
        const map = {
            'alta': 'badge-transferability',
            'media': 'badge-transferability',
            'baja': 'badge-transferability'
        };
        return map[transferability] || 'badge-transferability';
    }

    function formatDate(dateString) {
        try {
            const date = new Date(dateString);
            return date.toLocaleDateString('es-ES', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        } catch {
            return dateString;
        }
    }

    function formatDateTime(dateTimeString) {
        try {
            const date = new Date(dateTimeString);
            return date.toLocaleString('es-ES', {
                year: 'numeric',
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });
        } catch {
            return dateTimeString;
        }
    }

    function escapeHtml(text) {
        if (typeof text !== 'string') return text;
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, function(m) { return map[m]; });
    }

    function showError(message) {
        const errorHtml = `
            <div class="col-12">
                <div class="alert alert-danger" role="alert">
                    <h5><i class="fas fa-exclamation-triangle me-2"></i>Error</h5>
                    <p class="mb-0">${escapeHtml(message)}</p>
                </div>
            </div>
        `;
        
        document.getElementById('practiceCards').innerHTML = errorHtml;
        resultsSection.style.display = 'block';
        resultsSection.scrollIntoView({ behavior: 'smooth' });
    }
});
