// WebRAG Engine Web Interface JavaScript

class WebRAGInterface {
    constructor() {
        this.apiBase = window.location.origin;
        this.currentTab = 'ingest';
        this.submissions = [];
        this.statusList = [];
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.checkHealth();
        this.loadRecentSubmissions();
        this.loadStatusList();
        
        // Auto-refresh health status every 30 seconds
        setInterval(() => this.checkHealth(), 30000);
    }

    setupEventListeners() {
        // Tab navigation
        document.querySelectorAll('.tab-button').forEach(button => {
            button.addEventListener('click', (e) => {
                const tab = e.currentTarget.dataset.tab;
                this.switchTab(tab);
            });
        });

        // Form submissions
        document.getElementById('ingestForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.submitURL();
        });

        document.getElementById('queryForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.submitQuery();
        });

        // Status refresh
        document.getElementById('refreshStatus').addEventListener('click', () => {
            this.loadStatusList();
        });

        // Status filter
        document.getElementById('statusFilter').addEventListener('change', (e) => {
            this.filterStatusList(e.target.value);
        });
    }

    switchTab(tabName) {
        // Update tab buttons
        document.querySelectorAll('.tab-button').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

        // Update tab content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(tabName).classList.add('active');

        this.currentTab = tabName;

        // Load data for specific tabs
        if (tabName === 'status') {
            this.loadStatusList();
        }
    }

    async checkHealth() {
        try {
            const response = await fetch(`${this.apiBase}/api/health`);
            const data = await response.json();
            
            const indicator = document.getElementById('statusIndicator');
            const text = document.getElementById('statusText');
            
            if (data.status === 'healthy') {
                indicator.className = 'status-indicator healthy';
                text.textContent = 'All Systems Healthy';
            } else {
                indicator.className = 'status-indicator unhealthy';
                text.textContent = 'System Issues Detected';
            }
        } catch (error) {
            const indicator = document.getElementById('statusIndicator');
            const text = document.getElementById('statusText');
            indicator.className = 'status-indicator unhealthy';
            text.textContent = 'Connection Error';
        }
    }

    async submitURL() {
        const urlInput = document.getElementById('urlInput');
        const prioritySelect = document.getElementById('prioritySelect');
        
        const url = urlInput.value.trim();
        const priority = prioritySelect.value;

        if (!url) {
            this.showToast('Please enter a valid URL', 'error');
            return;
        }

        this.showLoading(true);

        try {
            const response = await fetch(`${this.apiBase}/ingest/url`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    url: url,
                    priority: priority
                })
            });

            const result = await response.json();

            if (response.ok) {
                this.showIngestResult(result);
                this.showToast('URL submitted successfully!', 'success');
                urlInput.value = '';
                this.loadRecentSubmissions();
            } else {
                throw new Error(result.detail || 'Failed to submit URL');
            }
        } catch (error) {
            this.showToast(`Error: ${error.message}`, 'error');
        } finally {
            this.showLoading(false);
        }
    }

    async submitQuery() {
        const questionInput = document.getElementById('questionInput');
        const maxResults = document.getElementById('maxResults');
        const includeSources = document.getElementById('includeSources');
        
        const question = questionInput.value.trim();

        if (!question) {
            this.showToast('Please enter a question', 'error');
            return;
        }

        this.showLoading(true);

        try {
            const response = await fetch(`${this.apiBase}/query/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    question: question,
                    max_results: parseInt(maxResults.value),
                    include_sources: includeSources.checked
                })
            });

            const result = await response.json();

            if (response.ok) {
                this.showQueryResult(result);
                this.showToast('Query processed successfully!', 'success');
            } else {
                throw new Error(result.detail || 'Failed to process query');
            }
        } catch (error) {
            this.showToast(`Error: ${error.message}`, 'error');
        } finally {
            this.showLoading(false);
        }
    }

    showIngestResult(result) {
        const resultSection = document.getElementById('ingestResult');
        const resultContent = document.getElementById('ingestResultContent');
        
        const statusClass = result.status === 'accepted' ? 'success' : 
                           result.status === 'already_processed' ? 'warning' : 'error';
        
        resultContent.innerHTML = `
            <div class="result-item ${statusClass}">
                <h4><i class="fas fa-info-circle"></i> ${result.status.toUpperCase()}</h4>
                <p><strong>Job ID:</strong> ${result.job_id}</p>
                <p><strong>Message:</strong> ${result.message}</p>
                ${result.status === 'accepted' ? `
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: 0%"></div>
                    </div>
                    <p><small>Processing started. You can check the status in the "View Status" tab.</small></p>
                ` : ''}
            </div>
        `;
        
        resultSection.style.display = 'block';
        
        // If processing started, poll for status updates
        if (result.status === 'accepted') {
            this.pollJobStatus(result.job_id);
        }
    }

    showQueryResult(result) {
        const resultSection = document.getElementById('queryResult');
        const resultContent = document.getElementById('queryResultContent');
        
        let sourcesHtml = '';
        if (result.sources && result.sources.length > 0) {
            sourcesHtml = `
                <div class="query-sources">
                    <h4><i class="fas fa-link"></i> Sources</h4>
                    ${result.sources.map(source => `
                        <div class="source-item">
                            <a href="${source.url}" target="_blank" class="source-url">
                                ${source.title || source.url}
                            </a>
                            <div class="source-meta">
                                Chunk ${source.chunk_index} • Relevance: ${(source.relevance_score * 100).toFixed(1)}%
                            </div>
                        </div>
                    `).join('')}
                </div>
            `;
        }
        
        resultContent.innerHTML = `
            <div class="query-answer">
                <h4><i class="fas fa-lightbulb"></i> Answer</h4>
                <p>${result.answer}</p>
                <div class="result-meta">
                    <small>
                        <i class="fas fa-clock"></i> Processed in ${result.processing_time.toFixed(2)}s
                        <span style="margin-left: 20px;">
                            <i class="fas fa-chart-line"></i> Confidence: ${(result.confidence * 100).toFixed(1)}%
                        </span>
                    </small>
                </div>
            </div>
            ${sourcesHtml}
        `;
        
        resultSection.style.display = 'block';
    }

    async pollJobStatus(jobId) {
        const maxAttempts = 30; // 5 minutes max
        let attempts = 0;
        
        const poll = async () => {
            try {
                const response = await fetch(`${this.apiBase}/ingest/status/${jobId}`);
                const status = await response.json();
                
                if (status.status === 'completed' || status.status === 'failed') {
                    this.updateProgressBar(100, status.status);
                    this.loadRecentSubmissions();
                    return;
                }
                
                this.updateProgressBar(status.progress, status.status);
                
                attempts++;
                if (attempts < maxAttempts) {
                    setTimeout(poll, 10000); // Poll every 10 seconds
                }
            } catch (error) {
                console.error('Error polling job status:', error);
            }
        };
        
        poll();
    }

    updateProgressBar(progress, status) {
        const progressFill = document.querySelector('.progress-fill');
        if (progressFill) {
            progressFill.style.width = `${progress}%`;
            progressFill.className = `progress-fill ${status}`;
        }
    }

    async loadRecentSubmissions() {
        try {
            const response = await fetch(`${this.apiBase}/ingest/urls?limit=10`);
            const data = await response.json();
            
            this.submissions = data.urls || [];
            this.renderRecentSubmissions();
        } catch (error) {
            console.error('Error loading recent submissions:', error);
        }
    }

    renderRecentSubmissions() {
        const container = document.getElementById('recentSubmissions');
        
        if (this.submissions.length === 0) {
            container.innerHTML = '<p class="no-data">No recent submissions</p>';
            return;
        }
        
        container.innerHTML = this.submissions.map(submission => `
            <div class="submission-item ${submission.status}">
                <div class="submission-info">
                    <div class="submission-url">${submission.url}</div>
                    <div class="submission-meta">
                        Submitted: ${new Date(submission.created_at).toLocaleString()}
                        ${submission.error_message ? `<br>Error: ${submission.error_message}` : ''}
                    </div>
                </div>
                <div class="submission-status ${submission.status}">
                    ${submission.status}
                </div>
            </div>
        `).join('');
    }

    async loadStatusList() {
        try {
            const response = await fetch(`${this.apiBase}/ingest/urls?limit=50`);
            const data = await response.json();
            
            this.statusList = data.urls || [];
            this.renderStatusList();
        } catch (error) {
            console.error('Error loading status list:', error);
            document.getElementById('statusList').innerHTML = 
                '<p class="no-data">Error loading status list</p>';
        }
    }

    renderStatusList() {
        const container = document.getElementById('statusList');
        const filter = document.getElementById('statusFilter').value;
        
        let filteredList = this.statusList;
        if (filter) {
            filteredList = this.statusList.filter(item => item.status === filter);
        }
        
        if (filteredList.length === 0) {
            container.innerHTML = '<p class="no-data">No items found</p>';
            return;
        }
        
        container.innerHTML = filteredList.map(item => `
            <div class="status-item ${item.status}">
                <div>
                    <div class="status-url">${item.url}</div>
                    <div class="status-details">
                        ID: ${item.id} • 
                        Created: ${new Date(item.created_at).toLocaleString()} • 
                        Updated: ${new Date(item.updated_at).toLocaleString()}
                        ${item.error_message ? `<br><strong>Error:</strong> ${item.error_message}` : ''}
                    </div>
                </div>
                <div class="submission-status ${item.status}">
                    ${item.status}
                </div>
                <div class="status-actions">
                    <button class="btn btn-small btn-secondary" onclick="webRAG.refreshJobStatus('${item.id}')">
                        <i class="fas fa-sync-alt"></i> Refresh
                    </button>
                </div>
            </div>
        `).join('');
    }

    filterStatusList(status) {
        this.renderStatusList();
    }

    async refreshJobStatus(jobId) {
        try {
            const response = await fetch(`${this.apiBase}/ingest/status/${jobId}`);
            const status = await response.json();
            
            this.showToast(`Status: ${status.status} (${status.progress}%)`, 'success');
            this.loadStatusList();
        } catch (error) {
            this.showToast(`Error refreshing status: ${error.message}`, 'error');
        }
    }

    showLoading(show) {
        const overlay = document.getElementById('loadingOverlay');
        overlay.style.display = show ? 'flex' : 'none';
    }

    showToast(message, type = 'info') {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const icon = type === 'success' ? 'check-circle' : 
                    type === 'error' ? 'exclamation-circle' : 
                    type === 'warning' ? 'exclamation-triangle' : 'info-circle';
        
        toast.innerHTML = `
            <i class="fas fa-${icon}"></i>
            <span>${message}</span>
        `;
        
        container.appendChild(toast);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 5000);
    }
}

// Initialize the interface when the page loads
let webRAG;
document.addEventListener('DOMContentLoaded', () => {
    webRAG = new WebRAGInterface();
});
