// EcoAtlas Praha — Leaflet Map Initialization

const AQI_COLORS = {
    1: '#379711', 2: '#60c606', 3: '#f9e814',
    4: '#f27e0f', 5: '#e8351e', 6: '#8b1414'
};

const AQI_LABELS = {
    1: 'Very good', 2: 'Good', 3: 'Satisfactory',
    4: 'Acceptable', 5: 'Poor', 6: 'Very poor'
};

let map;
let airLayer;
let noiseLayer;

function initMap() {
    // Prague center
    map = L.map('map').setView([50.075, 14.437], 12);

    // Dark CARTO tiles
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 19
    }).addTo(map);

    airLayer = L.layerGroup().addTo(map);
    noiseLayer = L.layerGroup();

    loadAirQualityData();
}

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

    const popup = `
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
    `;

    marker.bindPopup(popup);
    return marker;
}

async function loadAirQualityData() {
    try {
        const resp = await fetch('/api/v1/map/air');
        const geojson = await resp.json();

        airLayer.clearLayers();
        geojson.features.forEach(feature => {
            const marker = createAqiMarker(feature);
            airLayer.addLayer(marker);
        });
    } catch (err) {
        console.error('Failed to load air quality data:', err);
    }
}

// Auto-refresh every 5 minutes
setInterval(loadAirQualityData, 5 * 60 * 1000);

// Init on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('map')) {
        initMap();
    }
});
