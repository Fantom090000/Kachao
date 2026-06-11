// Kachao Frontend Application

const API_BASE = 'http://localhost:8000/api';
let ws = null;
let currentAgent = 'broadcast';
let agents = {};
let conversationLog = [];

// Initialize Application
window.addEventListener('load', () => {
    initializeApp();
});

async function initializeApp() {
    console.log('🚀 Initializing Kachao...');
    
    // Connect WebSocket
    connectWebSocket();
    
    // Load agents
    await loadAgents();
    
    // Set up auto-refresh
    setInterval(refreshStatus, 5000);
    
    updateStatus('online');
}

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/frontend-${Date.now()}`;
    
    ws = new WebSocket(wsUrl);
    
    ws.onopen = () => {
        console.log('✅ WebSocket connected');
        updateStatus('online');
    };
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
    };
    
    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateStatus('offline');
    };
    
    ws.onclose = () => {
        console.log('WebSocket disconnected, reconnecting...');
        updateStatus('offline');
        setTimeout(connectWebSocket, 3000);
    };
}

function handleWebSocketMessage(data) {
    if (data.type === 'response') {
        addMessageToChat(data.agent, data.content, 'assistant');
        conversationLog.push(data);
    } else if (data.type === 'broadcast_response') {
        Object.entries(data.responses).forEach(([agent, response]) => {
            addMessageToChat(agent, response, 'assistant');
        });
    } else if (data.type === 'pong') {
        console.log('Pong received');
    }
}

// ==================== AGENTS ====================

async function loadAgents() {
    try {
        const response = await fetch(`${API_BASE}/agents`);
        const data = await response.json();
        
        agents = {};
        data.agents.forEach(agent => {
            agents[agent.name] = agent;
        });
        
        renderAgentsList();
        updateDashboard();
    } catch (error) {
        console.error('Failed to load agents:', error);
    }
}

function renderAgentsList() {
    const list = document.getElementById('agents-list');
    const select = document.getElementById('agent-select');
    
    list.innerHTML = '';
    select.innerHTML = '<option value="broadcast">📢 Broadcast to All</option>';
    
    Object.values(agents).forEach(agent => {
        // Add to sidebar
        const item = document.createElement('div');
        item.className = 'agent-item';
        item.onclick = () => selectAgent(agent.name);
        item.innerHTML = `
            <div class="agent-item-name">${agent.name}</div>
            <div class="agent-item-status online">${agent.status}</div>
            <div class="agent-item-status">${agent.messages_count} messages</div>
        `;
        list.appendChild(item);
        
        // Add to select
        const option = document.createElement('option');
        option.value = agent.name;
        option.textContent = `${agent.name}`;
        select.appendChild(option);
    });
}

function selectAgent(name) {
    currentAgent = name;
    document.getElementById('agent-select').value = name;
    console.log(`Selected agent: ${name}`);
}

async function addAgent() {
    const type = document.getElementById('new-agent-type').value;
    const apiKey = document.getElementById('new-agent-api-key').value;
    
    try {
        const response = await fetch(`${API_BASE}/agents/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name: `${type}-${Date.now()}`,
                type: type,
                api_key: apiKey || null
            })
        });
        
        if (response.ok) {
            const data = await response.json();
            showNotification(`✅ ${data.message}`);
            closeModal('add-agent-modal');
            await loadAgents();
        } else {
            showNotification('❌ Failed to add agent');
        }
    } catch (error) {
        showNotification(`❌ Error: ${error.message}`);
    }
}

// ==================== MESSAGING ====================

async function sendMessage() {
    const input = document.getElementById('message-input');
    const message = input.value.trim();
    
    if (!message) return;
    
    const agent = document.getElementById('agent-select').value;
    
    // Add user message to chat
    addMessageToChat('You', message, 'user');
    input.value = '';
    
    try {
        if (agent === 'broadcast') {
            // Broadcast to all agents
            const response = await fetch(`${API_BASE}/broadcast`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: message })
            });
            
            const data = await response.json();
            Object.entries(data.responses).forEach(([agentName, response]) => {
                addMessageToChat(agentName, response, 'assistant');
            });
        } else {
            // Send to specific agent
            const response = await fetch(`${API_BASE}/message`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    agent_name: agent,
                    message: message
                })
            });
            
            const data = await response.json();
            addMessageToChat(agent, data.response, 'assistant');
        }
    } catch (error) {
        addMessageToChat('System', `Error: ${error.message}`, 'assistant');
    }
}

function addMessageToChat(agent, content, role) {
    const messagesDiv = document.getElementById('chat-messages');
    const messageEl = document.createElement('div');
    messageEl.className = `message ${role}`;
    
    const time = new Date().toLocaleTimeString();
    
    messageEl.innerHTML = `
        <div class="message-agent">${agent}</div>
        <div class="message-bubble">${escapeHtml(content)}</div>
        <div class="message-time">${time}</div>
    `;
    
    messagesDiv.appendChild(messageEl);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

// ==================== PLANNING ====================

async function createPlan() {
    const task = document.getElementById('plan-task').value.trim();
    const strategy = document.getElementById('plan-strategy').value;
    
    if (!task) {
        showNotification('⚠️ Please describe a task');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/plan`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                task: task,
                constraints: { strategy: strategy }
            })
        });
        
        const data = await response.json();
        displayPlan(data.plan);
    } catch (error) {
        showNotification(`❌ Error: ${error.message}`);
    }
}

async function executePlan() {
    const task = document.getElementById('plan-task').value.trim();
    const strategy = document.getElementById('plan-strategy').value;
    
    if (!task) {
        showNotification('⚠️ Please describe a task');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                task: task,
                constraints: { strategy: strategy }
            })
        });
        
        const data = await response.json();
        displayExecutionResult(data.execution_result);
        showNotification('✅ Plan executed successfully');
    } catch (error) {
        showNotification(`❌ Error: ${error.message}`);
    }
}

function displayPlan(plan) {
    const output = document.getElementById('plan-output');
    
    let html = `
        <h4>📋 Execution Plan - ${plan.strategy}</h4>
        <p>Estimated time: ${plan.estimated_time}s | Steps: ${plan.steps.length}</p>
    `;
    
    plan.steps.forEach((step, idx) => {
        html += `
            <div class="plan-step">
                <div class="plan-step-num">Step ${step.step}: ${step.agent}</div>
                <div class="plan-step-action">${step.action}</div>
            </div>
        `;
    });
    
    output.innerHTML = html;
}

function displayExecutionResult(result) {
    const output = document.getElementById('plan-output');
    
    let html = `<h4>✅ Execution Result</h4>`;
    
    result.steps.forEach((step, idx) => {
        html += `
            <div class="plan-step">
                <div class="plan-step-num">Step ${idx + 1}: ${step.agent}</div>
                <div class="plan-step-action"><strong>Action:</strong> ${step.action}</div>
                <div class="plan-step-action"><strong>Response:</strong> ${step.response.substring(0, 100)}...</div>
            </div>
        `;
    });
    
    if (result.final_response) {
        html += `
            <div class="plan-step">
                <div class="plan-step-num">📊 Final Summary</div>
                <div class="plan-step-action">${result.final_response.substring(0, 200)}...</div>
            </div>
        `;
    }
    
    output.innerHTML = html;
}

// ==================== LOGS ====================

async function filterLogs() {
    const agent = document.getElementById('log-agent-filter').value;
    
    try {
        let url = `${API_BASE}/logs`;
        if (agent !== 'all') {
            url += `/${agent}`;
        }
        
        const response = await fetch(url);
        const data = await response.json();
        
        displayLogs(data.conversation_history || data);
    } catch (error) {
        console.error('Failed to fetch logs:', error);
    }
}

function displayLogs(logs) {
    const logsList = document.getElementById('logs-list');
    logsList.innerHTML = '';
    
    logs.forEach(log => {
        const entry = document.createElement('div');
        entry.className = 'log-entry';
        
        const time = new Date(log.timestamp).toLocaleTimeString();
        const agent = log.agent || log.role;
        
        entry.innerHTML = `
            <div class="log-time">${time}</div>
            <div class="log-agent">${agent}</div>
            <div class="log-message">${escapeHtml(log.content || log.message)}</div>
        `;
        
        logsList.appendChild(entry);
    });
    
    // Update filter options
    const agentFilter = document.getElementById('log-agent-filter');
    const uniqueAgents = [...new Set(logs.map(l => l.agent || l.role))];
    
    uniqueAgents.forEach(agent => {
        if (!Array.from(agentFilter.options).find(o => o.value === agent)) {
            const option = document.createElement('option');
            option.value = agent;
            option.textContent = agent;
            agentFilter.appendChild(option);
        }
    });
}

async function clearAllLogs() {
    if (confirm('Clear all conversation logs? This cannot be undone.')) {
        try {
            for (const agentName of Object.keys(agents)) {
                await fetch(`${API_BASE}/agents/${agentName}/clear`, {
                    method: 'DELETE'
                });
            }
            showNotification('✅ All logs cleared');
        } catch (error) {
            showNotification(`❌ Error: ${error.message}`);
        }
    }
}

// ==================== DASHBOARD ====================

async function updateDashboard() {
    try {
        const response = await fetch(`${API_BASE}/agents`);
        const data = await response.json();
        
        document.getElementById('agents-count').textContent = data.total;
        
        const totalMessages = Object.values(agents).reduce((sum, a) => sum + (a.messages_count || 0), 0);
        document.getElementById('messages-count').textContent = totalMessages;
        
        renderAgentStatus();
    } catch (error) {
        console.error('Failed to update dashboard:', error);
    }
}

function renderAgentStatus() {
    const statusDiv = document.getElementById('agents-status');
    statusDiv.innerHTML = '<h4>🤖 Agent Status</h4>';
    
    Object.values(agents).forEach(agent => {
        const row = document.createElement('div');
        row.className = 'agent-status-row';
        row.innerHTML = `
            <div>
                <strong>${agent.name}</strong>
                <div style="font-size: 11px; color: #6b7280;">${agent.model}</div>
            </div>
            <div>
                <span>${agent.messages_count || 0} msgs</span>
                <span style="color: #10b981; margin-left: 10px;">● Online</span>
            </div>
        `;
        statusDiv.appendChild(row);
    });
}

// ==================== STATUS & UTILITIES ====================

async function refreshStatus() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        if (response.ok) {
            updateStatus('online');
            await loadAgents();
        }
    } catch (error) {
        updateStatus('offline');
    }
}

function updateStatus(status) {
    const indicator = document.getElementById('status');
    if (status === 'online') {
        indicator.className = 'status-indicator online';
        indicator.textContent = '🟢 Online';
    } else {
        indicator.className = 'status-indicator';
        indicator.textContent = '🟡 Offline';
    }
}

function switchTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Deactivate all buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab
    document.getElementById(`${tabName}-tab`).classList.add('active');
    
    // Activate button
    event.target.classList.add('active');
    
    if (tabName === 'logs') {
        filterLogs();
    } else if (tabName === 'dashboard') {
        updateDashboard();
    }
}

function showAddAgentModal() {
    document.getElementById('add-agent-modal').classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

function showNotification(message) {
    // Simple notification
    console.log(message);
    // You can replace this with a toast notification library
    alert(message);
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Close modals on outside click
window.onclick = function(event) {
    const modal = event.target;
    if (modal.classList && modal.classList.contains('modal')) {
        modal.classList.remove('active');
    }
};