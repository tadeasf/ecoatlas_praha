// EcoAtlas Praha — Chart.js helpers (dark theme)

const IKO_COLORS = {
    1: '#379711', 2: '#60c606', 3: '#f9e814',
    4: '#f27e0f', 5: '#e8351e', 6: '#8b1414'
};

const IKO_LABELS = {
    1: 'Very good', 2: 'Good', 3: 'Satisfactory',
    4: 'Acceptable', 5: 'Poor', 6: 'Very poor'
};

// IKO breakpoints per pollutant (ug/m3) matching aqi_calculator.py
const IKO_BREAKPOINTS = {
    'PM10':  [20, 40, 70, 90, 180],
    'PM2.5': [10, 20, 25, 50, 75],
    'NO2':   [25, 50, 100, 200, 400],
    'O3':    [33, 65, 120, 180, 240],
    'SO2':   [25, 50, 120, 350, 500]
};

const CHART_THEME = {
    bg: '#1a1a25',
    text: '#8888a0',
    grid: '#2a2a3a',
    accent: '#60c606',
    font: "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"
};

// Track active charts for cleanup
const _activeCharts = {};

function destroyChart(canvasId) {
    if (_activeCharts[canvasId]) {
        _activeCharts[canvasId].destroy();
        delete _activeCharts[canvasId];
    }
}

function _getIkoBand(value) {
    if (value <= 1) return 1;
    if (value <= 2) return 2;
    if (value <= 3) return 3;
    if (value <= 4) return 4;
    if (value <= 5) return 5;
    return 6;
}

function _buildThresholdAnnotations(pollutant) {
    const breakpoints = IKO_BREAKPOINTS[pollutant];
    if (!breakpoints) return {};

    const annotations = {};
    breakpoints.forEach((val, i) => {
        annotations[`iko_${i + 1}`] = {
            type: 'line',
            yMin: val,
            yMax: val,
            borderColor: IKO_COLORS[i + 2] || '#8b1414',
            borderWidth: 1,
            borderDash: [4, 4],
            label: {
                display: false,
                content: `IKO ${i + 2}`,
                position: 'end'
            }
        };
    });
    return annotations;
}

/**
 * Create a pollutant trend line chart.
 * @param {string} canvasId - Canvas element ID
 * @param {string[]} labels - Time labels
 * @param {number[]} values - Pollutant values
 * @param {string} pollutant - Pollutant code for threshold lines
 * @param {string} [label] - Dataset label
 */
function createTrendChart(canvasId, labels, values, pollutant, label) {
    destroyChart(canvasId);
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    const chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: label || pollutant,
                data: values,
                borderColor: CHART_THEME.accent,
                backgroundColor: 'rgba(96, 198, 6, 0.1)',
                borderWidth: 2,
                pointRadius: 2,
                pointHoverRadius: 5,
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: CHART_THEME.text, font: { family: CHART_THEME.font } }
                },
                annotation: {
                    annotations: _buildThresholdAnnotations(pollutant)
                }
            },
            scales: {
                x: {
                    ticks: { color: CHART_THEME.text, maxTicksLimit: 12 },
                    grid: { color: CHART_THEME.grid }
                },
                y: {
                    ticks: { color: CHART_THEME.text },
                    grid: { color: CHART_THEME.grid },
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'ug/m3',
                        color: CHART_THEME.text
                    }
                }
            }
        }
    });

    _activeCharts[canvasId] = chart;
    return chart;
}

/**
 * Create an AQI history bar chart with IKO-colored bars.
 * @param {string} canvasId - Canvas element ID
 * @param {string[]} labels - Time labels
 * @param {number[]} aqiValues - AQI values (1-6)
 */
function createAqiHistoryChart(canvasId, labels, aqiValues) {
    destroyChart(canvasId);
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    const colors = aqiValues.map(v => IKO_COLORS[v] || '#888');

    const chart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'AQI (IKO)',
                data: aqiValues,
                backgroundColor: colors,
                borderColor: colors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: CHART_THEME.text, font: { family: CHART_THEME.font } }
                }
            },
            scales: {
                x: {
                    ticks: { color: CHART_THEME.text, maxTicksLimit: 24 },
                    grid: { color: CHART_THEME.grid }
                },
                y: {
                    ticks: {
                        color: CHART_THEME.text,
                        stepSize: 1,
                        callback: v => IKO_LABELS[v] ? `${v} (${IKO_LABELS[v]})` : v
                    },
                    grid: { color: CHART_THEME.grid },
                    min: 0,
                    max: 6,
                    title: {
                        display: true,
                        text: 'IKO Index',
                        color: CHART_THEME.text
                    }
                }
            }
        }
    });

    _activeCharts[canvasId] = chart;
    return chart;
}

/**
 * Create a city-wide AQI trend line chart (for dashboard).
 * @param {string} canvasId - Canvas element ID
 * @param {string[]} labels - Hour labels
 * @param {number[]} avgValues - Average AQI values
 */
function createCityTrendChart(canvasId, labels, avgValues) {
    destroyChart(canvasId);
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    const colors = avgValues.map(v => IKO_COLORS[_getIkoBand(v)] || '#888');

    const chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'City Avg AQI',
                data: avgValues,
                borderColor: CHART_THEME.accent,
                backgroundColor: 'rgba(96, 198, 6, 0.1)',
                borderWidth: 2,
                pointRadius: 1,
                pointBackgroundColor: colors,
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: CHART_THEME.text, font: { family: CHART_THEME.font } }
                }
            },
            scales: {
                x: {
                    ticks: { color: CHART_THEME.text, maxTicksLimit: 12 },
                    grid: { color: CHART_THEME.grid }
                },
                y: {
                    ticks: { color: CHART_THEME.text, stepSize: 1 },
                    grid: { color: CHART_THEME.grid },
                    min: 0,
                    max: 6,
                    title: { display: true, text: 'IKO Index', color: CHART_THEME.text }
                }
            }
        }
    });

    _activeCharts[canvasId] = chart;
    return chart;
}

/**
 * Create a doughnut chart for noise sources.
 * @param {string} canvasId - Canvas element ID
 * @param {string[]} labels - Source names
 * @param {number[]} values - Zone counts
 */
function createNoiseDoughnutChart(canvasId, labels, values) {
    destroyChart(canvasId);
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    const palette = ['#60c606', '#f9e814', '#f27e0f', '#e8351e', '#379711', '#8b1414'];

    const chart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: values,
                backgroundColor: palette.slice(0, labels.length),
                borderColor: '#1a1a25',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: { color: CHART_THEME.text, font: { family: CHART_THEME.font } }
                }
            }
        }
    });

    _activeCharts[canvasId] = chart;
    return chart;
}
