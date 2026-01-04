/**
 * Enterprise AI Engine - Frontend Application
 */

// Auto-detect API URL (works with ngrok and localhost)
const API_BASE_URL = window.location.origin;

// DOM Elements
const form = document.getElementById('requestForm');
const submitBtn = document.getElementById('submitBtn');
const resultSection = document.getElementById('resultSection');
const historyList = document.getElementById('historyList');

// Request History (stored in memory)
let requestHistory = [];

// Department colors for badges
const deptColors = {
    'HR': 'var(--dept-hr)',
    'Finance': 'var(--dept-finance)',
    'Sales': 'var(--dept-sales)',
    'Development': 'var(--dept-development)',
    'QA': 'var(--dept-qa)',
    'Project Management': 'var(--dept-pm)',
};

/**
 * Initialize the application
 */
function init() {
    // Bind form submit
    form.addEventListener('submit', handleSubmit);

    // Check API health on load
    checkHealth();

    // Check health periodically
    setInterval(checkHealth, 30000);
}

/**
 * Handle form submission
 */
async function handleSubmit(e) {
    e.preventDefault();

    const requestText = document.getElementById('requestText').value.trim();
    const currentStage = document.getElementById('currentStage').value;

    if (!requestText) {
        alert('Please enter a request description');
        return;
    }

    // Show loading state
    setLoading(true);

    try {
        const response = await fetch(`${API_BASE_URL}/api/v1/ai/enterprise-assist`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                request_text: requestText,
                current_stage: currentStage
            }),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();

        // Display result
        displayResult(data);

        // Add to history
        addToHistory(requestText, data);

        // Clear form
        document.getElementById('requestText').value = '';

    } catch (error) {
        console.error('Error:', error);
        alert('Error processing request. Please check if the API is running.');
    } finally {
        setLoading(false);
    }
}

/**
 * Display the AI analysis result
 */
function displayResult(data) {
    resultSection.classList.remove('hidden');

    // Department badge
    const deptBadge = document.getElementById('departmentBadge');
    deptBadge.textContent = data.department;
    deptBadge.setAttribute('data-dept', data.department);

    // Confidence
    const confidencePercent = Math.round(data.confidence * 100);
    document.querySelector('.confidence-value').textContent = `${confidencePercent}%`;
    document.querySelector('.confidence-fill').style.width = `${confidencePercent}%`;

    // Set confidence color based on level
    const confFill = document.querySelector('.confidence-fill');
    if (confidencePercent >= 80) {
        confFill.style.background = 'var(--success-color)';
    } else if (confidencePercent >= 60) {
        confFill.style.background = 'var(--warning-color)';
    } else {
        confFill.style.background = 'var(--danger-color)';
    }

    // Intent
    document.getElementById('intentValue').textContent = data.intent;

    // Recommended Action
    document.getElementById('actionValue').textContent = data.recommended_action;

    // Human Approval
    const approvalBadge = document.querySelector('.approval-badge');
    if (data.requires_human_approval) {
        approvalBadge.textContent = 'Required';
        approvalBadge.className = 'approval-badge required';
    } else {
        approvalBadge.textContent = 'Not Required';
        approvalBadge.className = 'approval-badge not-required';
    }

    // Processing Time
    document.getElementById('processingTime').textContent = `${data.processing_time_ms.toFixed(2)} ms`;

    // Alternative Actions
    const alternativesList = document.getElementById('alternativesList');
    const alternativesSection = document.getElementById('alternativesSection');
    if (data.alternative_actions && data.alternative_actions.length > 0) {
        alternativesSection.classList.remove('hidden');
        alternativesList.innerHTML = data.alternative_actions
            .map(action => `<li>${action}</li>`)
            .join('');
    } else {
        alternativesSection.classList.add('hidden');
    }

    // Explanation
    document.getElementById('explanationText').textContent = data.explanation;

    // Confidence Breakdown
    if (data.confidence_breakdown) {
        const breakdown = data.confidence_breakdown;

        // Department confidence
        const deptConf = Math.round(breakdown.department * 100);
        document.getElementById('deptConfidence').style.width = `${deptConf}%`;
        document.getElementById('deptConfidenceValue').textContent = `${deptConf}%`;

        // Intent confidence
        const intentConf = Math.round(breakdown.intent * 100);
        document.getElementById('intentConfidence').style.width = `${intentConf}%`;
        document.getElementById('intentConfidenceValue').textContent = `${intentConf}%`;

        // Action confidence
        const actionConf = Math.round(breakdown.action * 100);
        document.getElementById('actionConfidence').style.width = `${actionConf}%`;
        document.getElementById('actionConfidenceValue').textContent = `${actionConf}%`;

        document.getElementById('confidenceBreakdown').classList.remove('hidden');
    }

    // Scroll to result
    resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Add request to history
 */
function addToHistory(requestText, result) {
    requestHistory.unshift({
        text: requestText,
        result: result,
        timestamp: new Date()
    });

    // Keep only last 10 items
    if (requestHistory.length > 10) {
        requestHistory.pop();
    }

    renderHistory();
}

/**
 * Render request history
 */
function renderHistory() {
    if (requestHistory.length === 0) {
        historyList.innerHTML = '<p class="empty-state">No requests yet. Submit a request above to get started.</p>';
        return;
    }

    historyList.innerHTML = requestHistory.map((item, index) => `
        <div class="history-item" onclick="showHistoryItem(${index})">
            <div class="history-text">${escapeHtml(item.text)}</div>
            <div class="history-meta">
                <span class="history-dept" style="background: ${deptColors[item.result.department] || 'var(--text-secondary)'}">
                    ${item.result.department}
                </span>
                <span>${Math.round(item.result.confidence * 100)}% confidence</span>
                <span>${formatTime(item.timestamp)}</span>
            </div>
        </div>
    `).join('');
}

/**
 * Show a history item's result
 */
function showHistoryItem(index) {
    const item = requestHistory[index];
    if (item) {
        displayResult(item.result);
    }
}

/**
 * Check API health status
 */
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();

        updateStatusDot('apiStatus', data.services?.api === 'operational');
        updateStatusDot('dbStatus', data.services?.database === 'operational');
        updateStatusDot('redisStatus', data.services?.redis === 'operational');
        updateStatusDot('milvusStatus', data.services?.milvus === 'operational');

    } catch (error) {
        console.error('Health check failed:', error);
        updateStatusDot('apiStatus', false);
        updateStatusDot('dbStatus', false);
        updateStatusDot('redisStatus', false);
        updateStatusDot('milvusStatus', false);
    }
}

/**
 * Update status dot color
 */
function updateStatusDot(id, isOperational) {
    const dot = document.getElementById(id);
    if (dot) {
        dot.className = `status-dot ${isOperational ? 'operational' : 'unavailable'}`;
    }
}

/**
 * Set loading state
 */
function setLoading(loading) {
    submitBtn.disabled = loading;
    submitBtn.querySelector('.btn-text').textContent = loading ? 'Analyzing...' : 'Analyze Request';
    submitBtn.querySelector('.spinner').classList.toggle('hidden', !loading);
}

/**
 * Format timestamp
 */
function formatTime(date) {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', init);
