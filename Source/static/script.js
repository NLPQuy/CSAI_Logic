// DOM Elements
const gridInput = document.getElementById('gridInput');
const exampleSelect = document.getElementById('exampleSelect');
const solveBtn = document.getElementById('solveBtn');
const compareBtn = document.getElementById('compareBtn');
const batchBtn = document.getElementById('batchBtn');
const clearBtn = document.getElementById('clearBtn');
const darkModeToggle = document.getElementById('darkModeToggle');
const loading = document.getElementById('loading');
const result = document.getElementById('result');
const gridInfo = document.getElementById('gridInfo');
const comparisonSection = document.getElementById('comparisonSection');
const comparisonResult = document.getElementById('comparisonResult');
const performanceSection = document.getElementById('performanceSection');
const batchSection = document.getElementById('batchSection');
const batchResult = document.getElementById('batchResult');
const canvasContainer = document.getElementById('canvasContainer');
const puzzleCanvas = document.getElementById('puzzleCanvas');

// Global state
let currentSolution = null;
let canvasScale = 1;
let performanceChart = null;
let currentSessionId = null;  // Track current solving session
let isCurrentlySolving = false;  // Track if solving in progress
let allExamples = {};  // Store all examples organized by size

// Event Listeners
exampleSelect.addEventListener('change', loadSelectedExample);
solveBtn.addEventListener('click', solvePuzzle);
compareBtn.addEventListener('click', compareAlgorithms);
batchBtn.addEventListener('click', showBatchTestDialog);
clearBtn.addEventListener('click', clearAll);
darkModeToggle.addEventListener('click', toggleDarkMode);
gridInput.addEventListener('input', updateGridInfo);

// Load examples list on page load
loadExamplesList();

// Add algorithm change listener to cancel current solve
document.querySelectorAll('input[name="algorithm"]').forEach(radio => {
    radio.addEventListener('change', () => {
        if (isCurrentlySolving && currentSessionId) {
            cancelCurrentSolve();
        }
    });
});

// Cancel current solving session
async function cancelCurrentSolve() {
    if (!currentSessionId) return;
    
    try {
        await fetch('/api/cancel', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                session_id: currentSessionId
            })
        });
        
        loading.style.display = 'none';
        isCurrentlySolving = false;
        showError('Previous solving cancelled');
    } catch (e) {
        // Ignore errors
    }
}

// Dark Mode
function toggleDarkMode() {
    document.body.classList.toggle('dark-mode');
    const icon = darkModeToggle.querySelector('i');
    if (document.body.classList.contains('dark-mode')) {
        icon.className = 'fas fa-sun';
        localStorage.setItem('darkMode', 'enabled');
    } else {
        icon.className = 'fas fa-moon';
        localStorage.setItem('darkMode', 'disabled');
    }
}

// Load dark mode preference
if (localStorage.getItem('darkMode') === 'enabled') {
    document.body.classList.add('dark-mode');
    darkModeToggle.querySelector('i').className = 'fas fa-sun';
}

// Load examples list from API
async function loadExamplesList() {
    try {
        const response = await fetch('/api/list_examples');
        const examples = await response.json();
        
        if (examples.error) {
            console.error('Failed to load examples:', examples.error);
            return;
        }
        
        allExamples = examples;
        
        // Populate select dropdown
        exampleSelect.innerHTML = '<option value="">-- Select Example --</option>';
        
        // Sort categories by size
        const categories = Object.keys(examples).sort((a, b) => {
            if (a === 'Mixed') return 1;
            if (b === 'Mixed') return -1;
            const sizeA = parseInt(a.split('x')[0]);
            const sizeB = parseInt(b.split('x')[0]);
            return sizeA - sizeB;
        });
        
        for (const category of categories) {
            const optgroup = document.createElement('optgroup');
            optgroup.label = category;
            
            for (const file of examples[category]) {
                const option = document.createElement('option');
                option.value = file.path;
                option.textContent = `${file.name} (${file.islands} islands)`;
                if (file.size) {
                    option.textContent = `${file.name} - ${file.size} (${file.islands} islands)`;
                }
                optgroup.appendChild(option);
            }
            
            exampleSelect.appendChild(optgroup);
        }
    } catch (error) {
        console.error('Error loading examples:', error);
    }
}

// Load selected example
async function loadSelectedExample() {
    const filePath = exampleSelect.value;
    if (!filePath) {
        showError('Please select an example');
        return;
    }

    try {
        const response = await fetch('/api/load_file', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ path: filePath })
        });
        
        const data = await response.json();

        if (data.error) {
            showError(data.error);
            return;
        }

        gridInput.value = data.grid;
        updateGridInfo();
        showSuccess(`Loaded ${data.filename} (${data.size}, ${data.islands} islands)`);
    } catch (error) {
        showError('Failed to load example: ' + error.message);
    }
}

// Legacy function for backward compatibility (if called elsewhere)
async function loadExample() {
    await loadSelectedExample();
}

// Update grid info
function updateGridInfo() {
    const lines = gridInput.value.trim().split('\n').filter(l => l.trim());
    if (lines.length === 0) {
        gridInfo.innerHTML = '';
        return;
    }

    const rows = lines.length;
    const cols = lines[0].split(',').length;
    let islands = 0;

    lines.forEach(line => {
        const values = line.split(',').map(v => parseInt(v.trim()));
        values.forEach(v => {
            if (v > 0) islands++;
        });
    });

    gridInfo.innerHTML = `
        <strong>Grid Info:</strong> ${rows}x${cols} | Islands: ${islands}
    `;
}

// Solve puzzle
async function solvePuzzle() {
    const grid = gridInput.value.trim();
    if (!grid) {
        showError('Please enter a grid');
        return;
    }

    const algorithm = document.querySelector('input[name="algorithm"]:checked').value;

    // Cancel previous solving session if exists
    if (isCurrentlySolving && currentSessionId) {
        try {
            await fetch('/api/cancel', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    session_id: currentSessionId
                })
            });
        } catch (e) {
            // Ignore cancellation errors
        }
    }

    // Generate new session ID
    currentSessionId = generateSessionId();
    isCurrentlySolving = true;

    console.log('Showing loading indicator...');
    loading.style.display = 'block';
    comparisonSection.style.display = 'none';
    performanceSection.style.display = 'none';  // Hide old performance chart
    canvasContainer.style.display = 'none';  // Hide old canvas
    batchSection.style.display = 'none';  // Hide batch results

    // Clear result div completely
    result.innerHTML = '';

    // Show encoding steps animation FIRST, then start solving
    await showEncodingSteps(algorithm);

    try {
        const response = await fetch('/api/solve', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                grid: grid,
                algorithm: algorithm,
                session_id: currentSessionId
            })
        });

        const data = await response.json();

        loading.style.display = 'none';
        isCurrentlySolving = false;

        if (data.cancelled) {
            showError('Solving was cancelled');
            performanceSection.style.display = 'none';
            canvasContainer.style.display = 'none';
            return;
        }

        if (data.error) {
            showError(data.error);
            performanceSection.style.display = 'none';
            canvasContainer.style.display = 'none';
            return;
        }

        if (data.success) {
            displaySolution(data, algorithm);
        } else {
            showError(data.message || 'No solution found');
            performanceSection.style.display = 'none';
            canvasContainer.style.display = 'none';
        }
    } catch (error) {
        loading.style.display = 'none';
        isCurrentlySolving = false;
        
        showError('Failed to solve puzzle: ' + error.message);
        performanceSection.style.display = 'none';
        canvasContainer.style.display = 'none';
    }
}

// Generate unique session ID
function generateSessionId() {
    return 'session-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
}

// Display solution with Canvas visualization
function displaySolution(data, algorithm) {
    let html = '<div class="success fade-in"><i class="fas fa-check-circle"></i> Solution found!</div>';
    
    currentSolution = data.solution;
    
    // Draw on canvas
    drawSolutionOnCanvas(data.solution);
    canvasContainer.style.display = 'block';
    
    // Text-based grid (backup)
    html += '<div class="solution-grid">';
    data.solution.forEach(row => {
        html += '<div class="solution-row">';
        row.forEach(cell => {
            let cellClass = 'solution-cell';
            if (cell !== '0' && !isNaN(parseInt(cell))) {
                cellClass += ' island';
            } else if (cell === '-') {
                cellClass += ' bridge-h';
            } else if (cell === '=') {
                cellClass += ' bridge-h2';
            } else if (cell === '|') {
                cellClass += ' bridge-v';
            } else if (cell === '$') {
                cellClass += ' bridge-v2';
            }
            html += `<div class="${cellClass}">${cell === '0' ? '' : cell}</div>`;
        });
        html += '</div>';
    });
    html += '</div>';

    html += '<div class="stats fade-in">';
    html += '<h3><i class="fas fa-chart-pie"></i> Statistics</h3>';
    html += '<div class="stats-grid">';
    
    html += `
        <div class="stat-item">
            <div class="stat-label">Algorithm</div>
            <div class="stat-value">${algorithm.toUpperCase()}</div>
        </div>
        <div class="stat-item">
            <div class="stat-label">Time</div>
            <div class="stat-value">${data.time}s</div>
        </div>
    `;

    if (data.stats) {
        if (data.stats.num_clauses !== undefined) {
            html += `
                <div class="stat-item">
                    <div class="stat-label">CNF Clauses</div>
                    <div class="stat-value">${data.stats.num_clauses}</div>
                </div>
            `;
        }
        if (data.stats.iterations !== undefined) {
            html += `
                <div class="stat-item">
                    <div class="stat-label">Iterations</div>
                    <div class="stat-value">${data.stats.iterations}</div>
                </div>
            `;
        }
        if (data.stats.num_bridges !== undefined) {
            html += `
                <div class="stat-item">
                    <div class="stat-label">Bridges</div>
                    <div class="stat-value">${data.stats.num_bridges}</div>
                </div>
            `;
        }
        if (data.stats.num_islands !== undefined) {
            html += `
                <div class="stat-item">
                    <div class="stat-label">Islands</div>
                    <div class="stat-value">${data.stats.num_islands}</div>
                </div>
            `;
        }
    }

    html += '</div></div>';

    result.innerHTML = html;
    
    // Show performance chart
    showPerformanceChart(data);
}

// Draw solution on canvas
function drawSolutionOnCanvas(solution) {
    const ctx = puzzleCanvas.getContext('2d');
    const rows = solution.length;
    const cols = solution[0].length;
    
    const cellSize = 50;
    const canvasWidth = cols * cellSize;
    const canvasHeight = rows * cellSize;
    
    puzzleCanvas.width = canvasWidth;
    puzzleCanvas.height = canvasHeight;
    
    // Clear canvas
    ctx.clearRect(0, 0, canvasWidth, canvasHeight);
    
    // Draw grid
    for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
            const x = c * cellSize;
            const y = r * cellSize;
            const cell = solution[r][c];
            
            // Draw cell background
            if (cell !== '0' && !isNaN(parseInt(cell))) {
                // Island
                const gradient = ctx.createRadialGradient(
                    x + cellSize/2, y + cellSize/2, 0,
                    x + cellSize/2, y + cellSize/2, cellSize/2
                );
                gradient.addColorStop(0, '#f39c12');
                gradient.addColorStop(1, '#e67e22');
                
                ctx.fillStyle = gradient;
                ctx.beginPath();
                ctx.arc(x + cellSize/2, y + cellSize/2, cellSize/2.5, 0, 2 * Math.PI);
                ctx.fill();
                
                // Island number
                ctx.fillStyle = 'white';
                ctx.font = 'bold 24px Arial';
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillText(cell, x + cellSize/2, y + cellSize/2);
            } else if (cell === '-' || cell === '=') {
                // Horizontal bridge
                ctx.strokeStyle = cell === '-' ? '#3498db' : '#2980b9';
                ctx.lineWidth = cell === '-' ? 4 : 8;
                ctx.beginPath();
                ctx.moveTo(x, y + cellSize/2);
                ctx.lineTo(x + cellSize, y + cellSize/2);
                ctx.stroke();
            } else if (cell === '|' || cell === '$') {
                // Vertical bridge
                ctx.strokeStyle = cell === '|' ? '#3498db' : '#2980b9';
                ctx.lineWidth = cell === '|' ? 4 : 8;
                ctx.beginPath();
                ctx.moveTo(x + cellSize/2, y);
                ctx.lineTo(x + cellSize/2, y + cellSize);
                ctx.stroke();
            }
            
            // Grid lines
            ctx.strokeStyle = '#e0e0e0';
            ctx.lineWidth = 1;
            ctx.strokeRect(x, y, cellSize, cellSize);
        }
    }
}

// Show performance chart
function showPerformanceChart(data) {
    if (!data.stats || !data.time) return;
    
    performanceSection.style.display = 'block';
    
    const ctx = document.getElementById('performanceChart');
    
    if (performanceChart) {
        performanceChart.destroy();
    }
    
    performanceChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Time (s)', 'Iterations', 'Clauses'],
            datasets: [{
                label: 'Performance Metrics',
                data: [
                    data.time || 0,
                    (data.stats.iterations || 0) / 10, // Scale down for visibility
                    (data.stats.num_clauses || 0) / 100 // Scale down
                ],
                backgroundColor: [
                    'rgba(46, 204, 113, 0.6)',
                    'rgba(52, 152, 219, 0.6)',
                    'rgba(243, 156, 18, 0.6)'
                ],
                borderColor: [
                    'rgba(46, 204, 113, 1)',
                    'rgba(52, 152, 219, 1)',
                    'rgba(243, 156, 18, 1)'
                ],
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

// Compare all algorithms
async function compareAlgorithms() {
    const grid = gridInput.value.trim();
    if (!grid) {
        showError('Please enter a grid');
        return;
    }

    loading.style.display = 'block';
    result.innerHTML = '';
    comparisonSection.style.display = 'none';

    try {
        const response = await fetch('/api/compare_all', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                grid: grid
            })
        });

        const data = await response.json();

        loading.style.display = 'none';

        if (data.error) {
            showError(data.error);
            return;
        }

        displayComparison(data);
    } catch (error) {
        loading.style.display = 'none';
        showError('Failed to compare algorithms: ' + error.message);
    }
}

// Display comparison
function displayComparison(data) {
    comparisonSection.style.display = 'block';

    let html = '<table class="comparison-table">';
    html += '<thead><tr>';
    html += '<th>Algorithm</th>';
    html += '<th>Status</th>';
    html += '<th>Time (s)</th>';
    html += '<th>Details</th>';
    html += '</tr></thead>';
    html += '<tbody>';

    const algorithms = ['constraint', 'pysat_cnf', 'astar', 'backtracking', 'bruteforce'];
    const names = {
        'constraint': 'Constraint Propagation',
        'pysat_cnf': 'SAT Solver',
        'astar': 'A* Search',
        'backtracking': 'Backtracking',
        'bruteforce': 'Brute Force'
    };

    algorithms.forEach(alg => {
        if (data[alg]) {
            const result = data[alg];
            html += '<tr>';
            html += `<td><strong>${names[alg]}</strong></td>`;
            
            if (result.success) {
                html += '<td class="success-mark">SUCCESS</td>';
                html += `<td>${result.time}</td>`;
                
                let details = [];
                if (result.stats) {
                    if (result.stats.num_clauses) details.push(`Clauses: ${result.stats.num_clauses}`);
                    if (result.stats.iterations) details.push(`Iterations: ${result.stats.iterations}`);
                    if (result.stats.num_bridges) details.push(`Bridges: ${result.stats.num_bridges}`);
                }
                html += `<td>${details.join(', ')}</td>`;
            } else {
                html += '<td class="failed-mark">FAILED</td>';
                html += `<td>${result.time || '-'}</td>`;
                html += `<td>${result.error || 'No solution found'}</td>`;
            }
            
            html += '</tr>';
        }
    });

    html += '</tbody></table>';

    // Show first successful solution
    for (let alg of algorithms) {
        if (data[alg] && data[alg].success && data[alg].solution) {
            html += '<h3 style="margin-top: 20px;">Solution (from ' + names[alg] + ')</h3>';
            html += '<div class="solution-grid">';
            data[alg].solution.forEach(row => {
                html += '<div class="solution-row">';
                row.forEach(cell => {
                    let cellClass = 'solution-cell';
                    if (cell !== '0' && !isNaN(parseInt(cell))) {
                        cellClass += ' island';
                    } else if (cell === '-') {
                        cellClass += ' bridge-h';
                    } else if (cell === '=') {
                        cellClass += ' bridge-h2';
                    } else if (cell === '|') {
                        cellClass += ' bridge-v';
                    } else if (cell === '$') {
                        cellClass += ' bridge-v2';
                    }
                    html += `<div class="${cellClass}">${cell === '0' ? '' : cell}</div>`;
                });
                html += '</div>';
            });
            html += '</div>';
            break;
        }
    }

    comparisonResult.innerHTML = html;
}

// Show error
function showError(message) {
    result.innerHTML = `<div class="error"><strong>Error:</strong> ${message}</div>`;
}

// Show success
function showSuccess(message) {
    result.innerHTML = `<div class="success">${message}</div>`;
    setTimeout(() => {
        result.innerHTML = '';
    }, 3000);
}

// Clear all
function clearAll() {
    gridInput.value = '';
    exampleSelect.value = '';
    result.innerHTML = '';
    gridInfo.innerHTML = '';
    comparisonSection.style.display = 'none';
    comparisonResult.innerHTML = '';
    performanceSection.style.display = 'none';
    batchSection.style.display = 'none';
    canvasContainer.style.display = 'none';
}

// Batch Testing
function showBatchTestDialog() {
    const inputIds = prompt('Enter input IDs to test (comma-separated, e.g., 1,2,3,4,5):', '1,2,3,4,5');
    if (!inputIds) return;
    
    const ids = inputIds.split(',').map(id => parseInt(id.trim())).filter(id => !isNaN(id));
    if (ids.length === 0) {
        showError('No valid input IDs provided');
        return;
    }
    
    const algorithm = document.querySelector('input[name="algorithm"]:checked').value;
    runBatchTest(ids, algorithm);
}

async function runBatchTest(inputIds, algorithm) {
    loading.style.display = 'block';
    batchSection.style.display = 'none';
    result.innerHTML = '';
    comparisonSection.style.display = 'none';
    performanceSection.style.display = 'none';
    
    try {
        const response = await fetch('/api/batch_test', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                input_ids: inputIds,
                algorithm: algorithm
            })
        });
        
        const data = await response.json();
        loading.style.display = 'none';
        
        if (data.error) {
            showError(data.error);
            return;
        }
        
        displayBatchResults(data.results, algorithm);
    } catch (error) {
        loading.style.display = 'none';
        showError('Failed to run batch test: ' + error.message);
    }
}

function displayBatchResults(results, algorithm) {
    batchSection.style.display = 'block';
    
    let successCount = 0;
    let failedCount = 0;
    let totalTime = 0;
    
    let html = '<div class="batch-progress">';
    
    results.forEach(result => {
        const statusClass = result.success ? 'success' : 'failed';
        const statusIcon = result.success ? '<i class="fas fa-check-circle"></i>' : '<i class="fas fa-times-circle"></i>';
        const statusText = result.success ? 'SUCCESS' : 'FAILED';
        
        if (result.success) {
            successCount++;
            totalTime += result.time;
        } else {
            failedCount++;
        }
        
        html += `
            <div class="batch-item ${statusClass}">
                <div>
                    <strong>Input ${result.input_id}</strong>
                    ${statusIcon} ${statusText}
                </div>
                <div>
                    ${result.success ? `Time: ${result.time}s` : result.error}
                </div>
            </div>
        `;
    });
    
    html += '</div>';
    
    // Summary
    html += `
        <div class="batch-summary fade-in">
            <h3><i class="fas fa-trophy"></i> Batch Test Summary</h3>
            <div class="batch-stats">
                <div class="batch-stat-item">
                    <div class="batch-stat-value">${successCount}</div>
                    <div class="batch-stat-label">Successful</div>
                </div>
                <div class="batch-stat-item">
                    <div class="batch-stat-value">${failedCount}</div>
                    <div class="batch-stat-label">Failed</div>
                </div>
                <div class="batch-stat-item">
                    <div class="batch-stat-value">${totalTime.toFixed(3)}s</div>
                    <div class="batch-stat-label">Total Time</div>
                </div>
            </div>
            <p style="margin-top: 15px;">
                Algorithm: <strong>${algorithm.toUpperCase()}</strong> | 
                Success Rate: <strong>${((successCount / results.length) * 100).toFixed(1)}%</strong>
            </p>
        </div>
    `;
    
    batchResult.innerHTML = html;
}

// Show encoding steps animation
async function showEncodingSteps(algorithm) {
    try {
        const response = await fetch(`/api/get_encoding_steps/${algorithm}`);
        const steps = await response.json();
        
        if (!steps || steps.length === 0) return;
        
        // Create encoding steps in separate container (not in result)
        const container = document.getElementById('encodingStepsContainer');
        const stepsContainer = document.createElement('div');
        stepsContainer.id = 'encodingSteps';
        stepsContainer.className = 'encoding-steps';
        stepsContainer.innerHTML = '<h3><i class="fas fa-cogs"></i> Encoding Steps</h3>';
        container.innerHTML = ''; // Clear old steps
        container.appendChild(stepsContainer);
        
        // Show each step with delay
        for (let i = 0; i < steps.length; i++) {
            await new Promise(resolve => setTimeout(resolve, 800)); // Delay between steps
            
            const stepDiv = document.createElement('div');
            stepDiv.className = 'encoding-step';
            stepDiv.innerHTML = `
                <div class="step-number">
                    <i class="fas fa-check-circle"></i> Step ${steps[i].step}
                </div>
                <div class="step-content">
                    <div class="step-name">${steps[i].name}</div>
                    <div class="step-desc">${steps[i].desc}</div>
                </div>
            `;
            
            // Add animation
            stepDiv.style.opacity = '0';
            stepDiv.style.transform = 'translateX(-20px)';
            stepsContainer.appendChild(stepDiv);
            
            // Trigger animation
            requestAnimationFrame(() => {
                requestAnimationFrame(() => {
                    stepDiv.style.transition = 'all 0.3s ease';
                    stepDiv.style.opacity = '1';
                    stepDiv.style.transform = 'translateX(0)';
                });
            });
        }
        
    } catch (error) {
        console.error('Failed to load encoding steps:', error);
    }
}

// Initialize
updateGridInfo();

// Canvas zoom controls
document.getElementById('zoomIn')?.addEventListener('click', () => {
    canvasScale *= 1.2;
    puzzleCanvas.style.transform = `scale(${canvasScale})`;
});

document.getElementById('zoomOut')?.addEventListener('click', () => {
    canvasScale *= 0.8;
    puzzleCanvas.style.transform = `scale(${canvasScale})`;
});

document.getElementById('resetZoom')?.addEventListener('click', () => {
    canvasScale = 1;
    puzzleCanvas.style.transform = `scale(1)`;
});
