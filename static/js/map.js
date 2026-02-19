// EcoAtlas Praha — Leaflet Map (multi-layer with controls)

const AQI_COLORS = {
    1: '#379711', 2: '#60c606', 3: '#f9e814',
    4: '#f27e0f', 5: '#e8351e', 6: '#8b1414'
};

const AQI_LABELS = {
    1: 'Very good', 2: 'Good', 3: 'Satisfactory',
    4: 'Acceptable', 5: 'Poor', 6: 'Very poor'
};

let map;
let airLayer, noiseLayer, waterLayer, districtLayer, temperatureLayer;
let isLiveMode = true;
let autoRefreshInterval = null;
let _sliderDebounce = null;

// Track which layers have been loaded
const _layerLoaded = { air: false, noise: false, water: false, district: false, temperature: false };

// ── Map initialization ────────────────────────────────────────────────

function initMap() {
    map = L.map('map').setView([50.075, 14.437], 12);

    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 19
    }).addTo(map);

    airLayer = L.layerGroup().addTo(map);
    noiseLayer = L.layerGroup();
    waterLayer = L.layerGroup();
    districtLayer = L.layerGroup();
    temperatureLayer = L.layerGroup();

    loadAirQualityData();
    _startAutoRefresh();
}

// ── Air quality layer ─────────────────────────────────────────────────

function createAqiMarker(feature) {
    const props = feature.properties;
    const coords = feature.geometry.coordinates;
    const aqi = props.aqi_value;
    const color = aqi ? AQI_COLORS[aqi] || '#888' : '#888';
    const label = aqi ? AQI_LABELS[aqi] || 'N/A' : 'No data';

    const marker = L.circleMarker([coords[1], coords[0]], {
        radius: 10,
        fillColor: color,
        color: '#000',
        weight: 1,
        fillOpacity: 0.9
    });

    marker.bindPopup(`
        <div style="font-family: 'Inter', sans-serif; min-width: 180px;">
            <strong style="font-size: 1.05em;">${props.name}</strong><br>
            <span style="color: ${color}; font-weight: 700; font-size: 1.2em;">IKO ${aqi || '?'}</span>
            — ${label}<br>
            ${props.dominant_pollutant ? `<small>Dominant: ${props.dominant_pollutant}</small>` : ''}
            <div style="margin-top: 6px;">
                <a href="/station/${props.station_id}"
                   style="color: #60c606; text-decoration: none; font-size: 0.85em;">
                   View details &rarr;
                </a>
            </div>
        </div>
    `);

    return marker;
}

async function loadAirQualityData() {
    try {
        const resp = await fetch('/api/v1/map/air');
        const geojson = await resp.json();
        airLayer.clearLayers();
        geojson.features.forEach(f => airLayer.addLayer(createAqiMarker(f)));
        _layerLoaded.air = true;
    } catch (err) {
        console.error('Failed to load air quality data:', err);
    }
}

async function loadHistoricalAir(timestamp) {
    try {
        const resp = await fetch(`/api/v1/map/air/history?timestamp=${timestamp}`);
        const geojson = await resp.json();
        airLayer.clearLayers();
        geojson.features.forEach(f => airLayer.addLayer(createAqiMarker(f)));
    } catch (err) {
        console.error('Failed to load historical air data:', err);
    }
}

// ── Noise layer ───────────────────────────────────────────────────────

function dbToColor(db) {
    if (db <= 50) return '#379711';
    if (db <= 55) return '#60c606';
    if (db <= 60) return '#f9e814';
    if (db <= 65) return '#f27e0f';
    if (db <= 70) return '#e8351e';
    return '#8b1414';
}

async function loadNoiseLayer() {
    const sourceEl = document.getElementById('noise-source-filter');
    const source = sourceEl ? sourceEl.value : '';
    const url = source ? `/api/v1/noise/map?noise_source=${source}` : '/api/v1/noise/map';

    try {
        const resp = await fetch(url);
        const geojson = await resp.json();
        noiseLayer.clearLayers();

        L.geoJSON(geojson, {
            style: function(feature) {
                const db = feature.properties.db_high || 50;
                return {
                    fillColor: dbToColor(db),
                    fillOpacity: 0.35,
                    color: dbToColor(db),
                    weight: 1,
                    opacity: 0.6
                };
            },
            onEachFeature: function(feature, layer) {
                const p = feature.properties;
                layer.bindPopup(`
                    <div style="font-family: 'Inter', sans-serif;">
                        <strong>Noise Zone</strong><br>
                        Source: ${p.noise_source || 'N/A'}<br>
                        Level: ${p.db_low}–${p.db_high} dB<br>
                        Indicator: ${p.indicator || 'N/A'}<br>
                        District: ${p.district || 'N/A'}
                    </div>
                `);
            }
        }).addTo(noiseLayer);

        _layerLoaded.noise = true;
    } catch (err) {
        console.error('Failed to load noise data:', err);
    }
}

// ── Water layer ───────────────────────────────────────────────────────

async function loadWaterLayer() {
    try {
        const resp = await fetch('/api/v1/map/water');
        const geojson = await resp.json();
        waterLayer.clearLayers();

        geojson.features.forEach(feature => {
            const props = feature.properties;
            const coords = feature.geometry.coordinates;

            const marker = L.circleMarker([coords[1], coords[0]], {
                radius: 8,
                fillColor: '#4488ff',
                color: '#2255cc',
                weight: 2,
                fillOpacity: 0.8
            });

            marker.bindPopup(`
                <div style="font-family: 'Inter', sans-serif;">
                    <strong>${props.name}</strong><br>
                    River: ${props.river}<br>
                    District: ${props.district || 'N/A'}
                </div>
            `);

            waterLayer.addLayer(marker);
        });

        _layerLoaded.water = true;
    } catch (err) {
        console.error('Failed to load water data:', err);
    }
}

// ── District choropleth layer ─────────────────────────────────────────

function scoreToColor(score) {
    if (score == null) return '#555570';
    if (score >= 80) return '#379711';
    if (score >= 60) return '#60c606';
    if (score >= 40) return '#f9e814';
    if (score >= 20) return '#f27e0f';
    return '#e8351e';
}

async function loadDistrictLayer() {
    try {
        const [geoResp, scoreResp] = await Promise.all([
            fetch('/static/data/prague-districts.geojson'),
            fetch('/api/v1/map/districts')
        ]);
        const geoData = await geoResp.json();
        const scores = await scoreResp.json();

        const scoreMap = {};
        scores.forEach(d => { scoreMap[d.district] = d; });

        districtLayer.clearLayers();

        L.geoJSON(geoData, {
            style: function(feature) {
                const name = feature.properties.district;
                const data = scoreMap[name];
                const score = data ? data.score : null;
                const isNull = score == null;
                return {
                    fillColor: scoreToColor(score),
                    fillOpacity: isNull ? 0.1 : 0.25,
                    color: scoreToColor(score),
                    weight: 2,
                    opacity: isNull ? 0.4 : 0.7,
                    dashArray: isNull ? '5,5' : null
                };
            },
            onEachFeature: function(feature, layer) {
                const name = feature.properties.district;
                const data = scoreMap[name];
                const score = data && data.score != null ? data.score : 'N/A';
                const aqi = data && data.avg_aqi ? data.avg_aqi : 'N/A';
                const dayDb = data && data.noise_day_db != null ? data.noise_day_db + ' dB' : '–';
                const nightDb = data && data.noise_night_db != null ? data.noise_night_db + ' dB' : '–';
                layer.bindPopup(`
                    <div style="font-family: 'Inter', sans-serif;">
                        <strong>${name}</strong><br>
                        Score: <b>${score}</b>${score !== 'N/A' ? '/100' : ''}<br>
                        Avg AQI: ${aqi}<br>
                        Noise D: ${dayDb} / N: ${nightDb}
                    </div>
                `);
            }
        }).addTo(districtLayer);

        _layerLoaded.district = true;
    } catch (err) {
        console.error('Failed to load district data:', err);
    }
}

// ── Temperature layer ─────────────────────────────────────────────────

function deviationToColor(status) {
    if (status === 'too_cold') return '#3b82f6';
    if (status === 'too_hot') return '#ef4444';
    return '#22c55e';
}

async function loadTemperatureLayer() {
    try {
        const [geoResp, tempResp] = await Promise.all([
            fetch('/static/data/prague-districts.geojson'),
            fetch('/api/v1/temperature/current')
        ]);
        const geoData = await geoResp.json();
        const temps = await tempResp.json();

        const tempMap = {};
        temps.forEach(t => { tempMap[t.district] = t; });

        temperatureLayer.clearLayers();

        L.geoJSON(geoData, {
            style: function(feature) {
                const name = feature.properties.district;
                const data = tempMap[name];
                const color = data ? deviationToColor(data.status) : '#888';
                return {
                    fillColor: color,
                    fillOpacity: 0.3,
                    color: color,
                    weight: 2,
                    opacity: 0.7
                };
            },
            onEachFeature: function(feature, layer) {
                const name = feature.properties.district;
                const data = tempMap[name];
                const temp = data ? data.temperature_c + '°C' : 'N/A';
                const feels = data && data.feels_like_c ? data.feels_like_c + '°C' : 'N/A';
                const dev = data ? data.deviation + '°C' : 'N/A';
                layer.bindPopup(`
                    <div style="font-family: 'Inter', sans-serif;">
                        <strong>${name}</strong><br>
                        Temperature: <b>${temp}</b><br>
                        Feels like: ${feels}<br>
                        Deviation: ${dev}
                    </div>
                `);
            }
        }).addTo(temperatureLayer);

        _layerLoaded.temperature = true;
    } catch (err) {
        console.error('Failed to load temperature data:', err);
    }
}

// ── Layer toggle ──────────────────────────────────────────────────────

function toggleLayer(name, enabled) {
    const layers = { air: airLayer, noise: noiseLayer, water: waterLayer, district: districtLayer, temperature: temperatureLayer };
    const loaders = { air: loadAirQualityData, noise: loadNoiseLayer, water: loadWaterLayer, district: loadDistrictLayer, temperature: loadTemperatureLayer };
    const layer = layers[name];
    if (!layer) return;

    if (enabled) {
        map.addLayer(layer);
        if (!_layerLoaded[name]) {
            loaders[name]();
        }
    } else {
        map.removeLayer(layer);
    }

    // Show/hide noise filters
    if (name === 'noise') {
        const filtersEl = document.getElementById('noise-filters');
        if (filtersEl) filtersEl.style.display = enabled ? 'block' : 'none';
    }
}

// ── Time slider ───────────────────────────────────────────────────────

function onTimeSliderInput(value) {
    clearTimeout(_sliderDebounce);
    _sliderDebounce = setTimeout(() => _applyTimeSlider(parseInt(value)), 250);
}

function _applyTimeSlider(hoursFromNow) {
    const labelEl = document.getElementById('time-slider-label');
    const liveBtn = document.getElementById('live-btn');

    if (hoursFromNow >= 168) {
        if (!isLiveMode) resetToLive();
        return;
    }

    isLiveMode = false;
    _stopAutoRefresh();
    if (liveBtn) liveBtn.style.display = 'inline-flex';

    const target = new Date(Date.now() - (168 - hoursFromNow) * 3600000);
    const isoStr = target.toISOString();
    if (labelEl) {
        labelEl.textContent = target.toLocaleString('cs-CZ', {
            day: 'numeric', month: 'numeric',
            hour: '2-digit', minute: '2-digit'
        });
    }

    loadHistoricalAir(isoStr);
}

function resetToLive() {
    isLiveMode = true;
    const slider = document.getElementById('time-slider');
    const labelEl = document.getElementById('time-slider-label');
    const liveBtn = document.getElementById('live-btn');

    if (slider) slider.value = 168;
    if (labelEl) labelEl.textContent = 'Now (live)';
    if (liveBtn) liveBtn.style.display = 'none';

    loadAirQualityData();
    _startAutoRefresh();
}

// ── Auto-refresh ──────────────────────────────────────────────────────

function _startAutoRefresh() {
    _stopAutoRefresh();
    autoRefreshInterval = setInterval(() => {
        if (isLiveMode) loadAirQualityData();
    }, 5 * 60 * 1000);
}

function _stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// ── Init ──────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('map')) {
        initMap();
    }
});
