// ========================================
// CONFIGURATION & CONSTANTS
// ========================================
const API_BASE = 'http://localhost:8000';
let uploadHistory = [];
let chartInstance = null;

// ========================================
// INITIALIZATION
// ========================================
document.addEventListener('DOMContentLoaded', () => {
    checkServerStatus();
    loadAllData();
    setInterval(loadAllData, 5000);
});

async function checkServerStatus() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        if (res.ok) {
            document.getElementById('serverStatus').textContent = '🟢 Online';
            document.getElementById('serverStatus').className = 'badge bg-success';
        } else {
            setOffline();
        }
    } catch (err) {
        setOffline();
    }
}

function setOffline() {
    document.getElementById('serverStatus').textContent = '🔴 Offline';
    document.getElementById('serverStatus').className = 'badge bg-danger';
}

// ========================================
// MAIN DATA LOADING
// ========================================
async function loadAllData() {
    await loadStats();
    await loadFiles();
    await loadRecent();
    await loadUploadHistory();
    await loadAuditLog();
}

// ========================================
// DASHBOARD - STATS & CHARTS
// ========================================
async function loadStats() {
    try {
        const res = await fetch(`${API_BASE}/api/stats`);
        if (!res.ok) return;
        
        const stats = await res.json();

        // Update stat cards
        document.getElementById('totalFiles').textContent = stats.total_files;
        document.getElementById('avgRisk').textContent = stats.avg_risk_score.toFixed(0);
        document.getElementById('restrictedCount').textContent = stats.by_sensitivity?.restricted || 0;
        document.getElementById('publicCount').textContent = stats.by_sensitivity?.public || 0;

        // Update quick stats
        document.getElementById('qs-restricted').textContent = stats.by_sensitivity?.restricted || 0;
        document.getElementById('qs-confidential').textContent = stats.by_sensitivity?.confidential || 0;
        document.getElementById('qs-internal').textContent = stats.by_sensitivity?.internal || 0;
        document.getElementById('qs-public').textContent = stats.by_sensitivity?.public || 0;

        // Update chart
        updateChart(stats);
    } catch (err) {
        console.error('Error loading stats:', err);
    }
}

function updateChart(stats) {
    const ctx = document.getElementById('chart')?.getContext('2d');
    if (!ctx) return;

    if (chartInstance) {
        chartInstance.destroy();
    }

    chartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['🔴 Restricted', '🟡 Confidential', '🔵 Internal', '🟢 Public'],
            datasets: [{
                data: [
                    stats.by_sensitivity?.restricted || 0,
                    stats.by_sensitivity?.confidential || 0,
                    stats.by_sensitivity?.internal || 0,
                    stats.by_sensitivity?.public || 0
                ],
                backgroundColor: ['#dc3545', '#ffc107', '#0dcaf0', '#198754'],
                borderColor: 'white',
                borderWidth: 3,
                hoverBorderWidth: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        font: { size: 12, weight: 'bold' },
                        padding: 15,
                        usePointStyle: true
                    }
                }
            }
        }
    });
}

// ========================================
// FILE MANAGEMENT
// ========================================
async function loadFiles() {
    try {
        const res = await fetch(`${API_BASE}/files`);
        if (!res.ok) return;

        const files = await res.json();
        renderFilesTable(files);
    } catch (err) {
        console.error('Error loading files:', err);
    }
}

function renderFilesTable(files) {
    if (!files || files.length === 0) {
        document.getElementById('filesTableContainer').innerHTML = 
            '<p class="text-muted text-center py-4"><i class="bi bi-inbox"></i> No files uploaded yet</p>';
        return;
    }

    let html = '<div class="table-responsive"><table class="table table-hover">';
    html += '<thead><tr>';
    html += '<th>File Name</th><th>Sensitivity</th><th>Risk</th><th>Size</th><th>Uploaded</th><th>Actions</th>';
    html += '</tr></thead><tbody>';

    files.forEach(f => {
        const fileName = f.file_key;

        html += `<tr>`;
        html += `<td><strong><i class="bi bi-file"></i> ${fileName}</strong></td>`;
        html += `<td><span class="badge bg-secondary">Loading...</span></td>`;
        html += `<td>-</td>`;
        html += `<td>${formatBytes(f.size)}</td>`;
        html += `<td><small>${new Date(f.created_at).toLocaleString()}</small></td>`;
        html += `<td>
            <button class="btn btn-sm btn-outline-primary" onclick="viewFileDetails('${f.id}')">
                <i class="bi bi-eye"></i> View
            </button>
        </td>`;
        html += `</tr>`;
    });

    html += '</tbody></table></div>';
    document.getElementById('filesTableContainer').innerHTML = html;
    
    files.forEach(f => loadFileClassification(f.id));
}

async function loadFileClassification(fileId) {
    try {
        const res = await fetch(`${API_BASE}/files/${fileId}`);
        if (!res.ok) return;

        const data = await res.json();
        const classification = data.classifications[0];
        
        if (classification) {
            const rows = document.querySelectorAll('tbody tr');
            rows.forEach(row => {
                if (row.querySelector('td:first-child strong')?.textContent.includes(data.file.file_key)) {
                    const colorMap = {
                        'restricted': 'danger',
                        'confidential': 'warning',
                        'internal': 'info',
                        'public': 'success'
                    };
                    const color = colorMap[classification.sensitivity] || 'secondary';
                    row.querySelectorAll('td')[1].innerHTML = 
                        `<span class="badge bg-${color}">${classification.sensitivity.toUpperCase()}</span>`;
                    row.querySelectorAll('td')[2].textContent = classification.risk_score;
                }
            });
        }
    } catch (err) {
        console.error('Error loading file classification:', err);
    }
}

// ========================================
// VIEW FILE DETAILS - COMPLETE IMPLEMENTATION
// ========================================
async function viewFileDetails(fileId) {
    try {
        console.log('📂 Loading file details:', fileId);
        
        // Récupère les détails du fichier
        const res = await fetch(`${API_BASE}/files/${fileId}`);
        if (!res.ok) throw new Error('Failed to load file details');
        
        const data = await res.json();
        const file = data.file;
        const classification = data.classifications[0];
        
        if (!classification) {
            throw new Error('File not classified yet');
        }

        // Crée le contenu de la modal
        const colorMap = {
            'restricted': 'danger',
            'confidential': 'warning',
            'internal': 'info',
            'public': 'success'
        };
        const color = colorMap[classification.sensitivity] || 'secondary';

        const html = `
            <div class="row mb-3">
                <div class="col-md-6">
                    <p><strong>📄 File Name:</strong></p>
                    <p class="text-muted">${file.file_key}</p>
                </div>
                <div class="col-md-6">
                    <p><strong>📋 File ID:</strong></p>
                    <p class="text-muted"><code>${file.id}</code></p>
                </div>
            </div>

            <div class="row mb-3">
                <div class="col-md-6">
                    <p><strong>💾 File Size:</strong></p>
                    <p class="text-muted">${formatBytes(file.size)}</p>
                </div>
                <div class="col-md-6">
                    <p><strong>📅 Uploaded:</strong></p>
                    <p class="text-muted">${new Date(file.created_at).toLocaleString()}</p>
                </div>
            </div>

            <hr>

            <h6><strong>🏷️ Classification Details</strong></h6>
            
            <div class="row mb-3">
                <div class="col-md-6">
                    <p><strong>Sensitivity Level:</strong></p>
                    <p>
                        <span class="badge bg-${color}" style="font-size: 14px; padding: 8px 12px;">
                            ${classification.sensitivity.toUpperCase()}
                        </span>
                    </p>
                </div>
                <div class="col-md-6">
                    <p><strong>Risk Score:</strong></p>
                    <p>
                        <span class="badge bg-warning text-dark" style="font-size: 14px; padding: 8px 12px;">
                            ${classification.risk_score}/100
                        </span>
                    </p>
                </div>
            </div>

            <div class="row mb-3">
                <div class="col-md-12">
                    <p><strong>📍 Storage Location:</strong></p>
                    <p class="text-muted">Bucket: <code>${file.bucket}</code></p>
                </div>
            </div>

            ${classification.llm_response?.categories ? `
                <div class="row mb-3">
                    <div class="col-md-12">
                        <p><strong>🔍 Detected Categories:</strong></p>
                        <div>
                            ${classification.llm_response.categories.map(c => 
                                `<span class="badge bg-info me-2 mb-2">${c}</span>`
                            ).join('')}
                        </div>
                    </div>
                </div>
            ` : ''}

            ${classification.llm_response?.reason ? `
                <div class="row mb-3">
                    <div class="col-md-12">
                        <p><strong>📝 Classification Reason:</strong></p>
                        <p class="text-muted">${classification.llm_response.reason}</p>
                    </div>
                </div>
            ` : ''}

            <div class="alert alert-info mt-3">
                <i class="bi bi-info-circle"></i> 
                <strong>Security Note:</strong> 
                ${classification.sensitivity === 'restricted' 
                    ? '⚠️ This file is RESTRICTED. Download access is logged.' 
                    : '✅ File access is normal. All actions are audited.'}
            </div>
        `;

        // Affiche dans la modal
        document.getElementById('fileDetailsContent').innerHTML = html;
        
        // Configure le bouton Download
        const downloadBtn = document.getElementById('downloadBtn');
        downloadBtn.onclick = () => downloadFile(fileId, file.file_key);

        // Ouvre la modal
        const modal = new bootstrap.Modal(document.getElementById('fileDetailsModal'));
        modal.show();

    } catch (err) {
        console.error('❌ Error loading file details:', err);
        alert('❌ Error: ' + err.message);
    }
}

async function downloadFile(fileId, fileName) {
    try {
        console.log('📥 Downloading:', fileId);
        
        alert(`
✅ Download initiated for: ${fileName}

NOTE: In production, this would:
1. Check permissions (is user authorized?)
2. Generate a secure download link
3. Log the download in audit trail
4. Enforce time limits (5 min expiry)

For now, use Swagger or MinIO console to download.
        `);
    } catch (err) {
        console.error('❌ Download error:', err);
        alert('❌ Error: ' + err.message);
    }
}

// ========================================
// RECENT CLASSIFICATIONS
// ========================================
async function loadRecent() {
    try {
        const res = await fetch(`${API_BASE}/api/results`);
        if (!res.ok) return;

        const results = await res.json();
        renderRecent(results.slice(0, 5));
    } catch (err) {
        console.error('Error loading recent:', err);
    }
}

function renderRecent(results) {
    if (!results || results.length === 0) {
        document.getElementById('recentContainer').innerHTML = 
            '<p class="text-muted text-center py-4">No classifications yet</p>';
        return;
    }

    let html = '<div class="table-responsive"><table class="table table-sm table-hover">';
    html += '<thead><tr><th>File ID</th><th>Sensitivity</th><th>Risk</th><th>Time</th></tr></thead><tbody>';

    results.forEach(r => {
        const fileId = r.file_id ? r.file_id.substring(0, 12) + '...' : 'unknown';
        const colorMap = {
            'restricted': 'danger',
            'confidential': 'warning',
            'internal': 'info',
            'public': 'success'
        };
        const color = colorMap[r.sensitivity] || 'secondary';
        const time = new Date(r.created_at).toLocaleString();

        html += `<tr>`;
        html += `<td><code>${fileId}</code></td>`;
        html += `<td><span class="badge bg-${color}">${r.sensitivity?.toUpperCase()}</span></td>`;
        html += `<td>${r.risk_score}</td>`;
        html += `<td><small>${time}</small></td>`;
        html += `</tr>`;
    });

    html += '</tbody></table></div>';
    document.getElementById('recentContainer').innerHTML = html;
}

// ========================================
// UPLOAD & CLASSIFY WORKFLOW
// ========================================
async function uploadAndClassify() {
    const fileInput = document.getElementById('fileInput');
    const file = fileInput.files[0];

    if (!file) {
        alert('Please select a file');
        return;
    }

    try {
        // Step 1: Upload
        showUploadProgress('Uploading file...');
        const formData = new FormData();
        formData.append('file', file);

        console.log('📤 Uploading:', file.name);
        const uploadRes = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!uploadRes.ok) {
            const error = await uploadRes.text();
            throw new Error(`Upload failed: ${error}`);
        }
        const uploadData = await uploadRes.json();
        const fileId = uploadData.file_id;
        console.log('✅ Uploaded:', fileId);

        // Wait a bit for file to be available
        await new Promise(resolve => setTimeout(resolve, 1000));

        // Step 2: Analyze
        showUploadProgress('Analyzing with AI...');
        console.log('🤖 Analyzing:', fileId);
        const analyzeRes = await fetch(`${API_BASE}/files/${fileId}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!analyzeRes.ok) {
            const error = await analyzeRes.text();
            throw new Error(`Analysis failed: ${error}`);
        }
        const analyzeData = await analyzeRes.json();
        console.log('✅ Analyzed:', analyzeData.classification);

        // Step 3: Move to vault
        showUploadProgress('Moving to vault...');
        console.log('🔒 Moving to vault:', fileId);
        const moveRes = await fetch(`${API_BASE}/files/${fileId}/move-to-vault`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!moveRes.ok) {
            const error = await moveRes.text();
            throw new Error(`Move failed: ${error}`);
        }
        const moveData = await moveRes.json();
        console.log('✅ Moved to vault:', moveData.new_bucket);

        // Success!
        const classification = analyzeData.classification;
        showUploadSuccess(`
            <strong>✅ File Classified Successfully!</strong><br>
            <br>
            <strong>File:</strong> ${file.name}<br>
            <strong>Classification:</strong> <span class="badge bg-danger">${classification.sensitivity.toUpperCase()}</span><br>
            <strong>Risk Score:</strong> ${classification.risk_score}/100<br>
            <strong>Location:</strong> ${moveData.new_bucket} vault<br>
            <br>
            <em>File automatically moved to secure storage based on sensitivity level</em>
        `);

        fileInput.value = '';
        uploadHistory.unshift({
            name: file.name,
            sensitivity: classification.sensitivity,
            risk: classification.risk_score,
            time: new Date().toLocaleString(),
            status: 'success'
        });
        
        // Reload data
        await loadAllData();

    } catch (err) {
        console.error('❌ Upload error:', err);
        showUploadError(`❌ Error: ${err.message}`);
    }
}

function showUploadProgress(message) {
    document.getElementById('uploadProgress').style.display = 'block';
    document.getElementById('uploadStatus').textContent = message;
    document.getElementById('uploadResult').style.display = 'none';
}

function showUploadSuccess(html) {
    document.getElementById('uploadProgress').style.display = 'none';
    document.getElementById('uploadResultContent').innerHTML = html;
    document.getElementById('uploadResult').style.display = 'block';
    document.getElementById('uploadResult').className = 'alert alert-success';
}

function showUploadError(message) {
    document.getElementById('uploadProgress').style.display = 'none';
    document.getElementById('uploadResultContent').innerHTML = message;
    document.getElementById('uploadResult').style.display = 'block';
    document.getElementById('uploadResult').className = 'alert alert-danger';
}

// ========================================
// UPLOAD HISTORY
// ========================================
function loadUploadHistory() {
    const html = uploadHistory.length === 0 
        ? '<p class="text-muted text-center py-4">No uploads yet</p>'
        : uploadHistory.map((u, i) => `
            <div class="alert alert-info" key="${i}">
                <strong>${u.name}</strong> - 
                <span class="badge bg-${u.status === 'success' ? 'success' : 'danger'}">${u.sensitivity?.toUpperCase()}</span>
                (Risk: ${u.risk}) - ${u.time}
            </div>
        `).join('');
    
    document.getElementById('uploadHistoryContainer').innerHTML = html;
}

// ========================================
// TEST LLM - DIRECT TEXT CLASSIFICATION
// ========================================
async function classifyText() {
    const text = document.getElementById('testInput').value.trim();

    if (!text) {
        alert('Please enter text to classify');
        return;
    }

    try {
        const res = await fetch(`${API_BASE}/classify`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });

        if (!res.ok) throw new Error('Classification failed');
        const result = await res.json();

        showTestResult(result);
    } catch (err) {
        document.getElementById('testResultContent').innerHTML = `<div class="alert alert-danger">❌ Error: ${err.message}</div>`;
        document.getElementById('testResult').style.display = 'block';
    }
}

function showTestResult(result) {
    const colorMap = {
        'restricted': 'danger',
        'confidential': 'warning',
        'internal': 'info',
        'public': 'success'
    };
    const color = colorMap[result.sensitivity_level] || 'secondary';

    const html = `
        <div class="row">
            <div class="col-md-6">
                <p><strong>Classification:</strong> <span class="badge bg-${color}">${result.sensitivity_level.toUpperCase()}</span></p>
                <p><strong>Risk Score:</strong> <span class="badge bg-warning text-dark">${result.risk_score}/100</span></p>
            </div>
            <div class="col-md-6">
                <p><strong>Categories:</strong></p>
                <div>${result.categories.map(c => `<span class="badge bg-info">${c}</span>`).join(' ')}</div>
            </div>
        </div>
        ${result.reason ? `<p class="mt-3"><strong>Reason:</strong> ${result.reason}</p>` : ''}
    `;

    document.getElementById('testResultContent').innerHTML = html;
    document.getElementById('testResult').style.display = 'block';
}

// ========================================
// AUDIT LOG
// ========================================
async function loadAuditLog() {
    try {
        const res = await fetch(`${API_BASE}/api/results`);
        if (!res.ok) return;

        const results = await res.json();
        renderAuditLog(results);
    } catch (err) {
        console.error('Error loading audit log:', err);
    }
}

function renderAuditLog(results) {
    if (!results || results.length === 0) {
        document.getElementById('auditContainer').innerHTML = 
            '<p class="text-muted text-center py-4">No audit events yet</p>';
        return;
    }

    let html = '<div class="table-responsive"><table class="table table-striped">';
    html += '<thead><tr><th>Time</th><th>Event</th><th>File ID</th><th>Sensitivity</th><th>Risk</th><th>Details</th></tr></thead><tbody>';

    results.forEach(r => {
        const fileId = r.file_id ? r.file_id.substring(0, 12) + '...' : 'unknown';
        const time = new Date(r.created_at).toLocaleString();
        const colorMap = {
            'restricted': 'danger',
            'confidential': 'warning',
            'internal': 'info',
            'public': 'success'
        };
        const color = colorMap[r.sensitivity] || 'secondary';

        html += `<tr>`;
        html += `<td><small>${time}</small></td>`;
        html += `<td><span class="badge bg-primary">CLASSIFICATION</span></td>`;
        html += `<td><code>${fileId}</code></td>`;
        html += `<td><span class="badge bg-${color}">${r.sensitivity?.toUpperCase()}</span></td>`;
        html += `<td><strong>${r.risk_score}</strong></td>`;
        html += `<td><small>LLM Analysis & Policy Applied</small></td>`;
        html += `</tr>`;
    });

    html += '</tbody></table></div>';
    document.getElementById('auditContainer').innerHTML = html;
}

// ========================================
// UTILITY FUNCTIONS
// ========================================
function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}