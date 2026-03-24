import { MapContainer, TileLayer, CircleMarker, Popup, ZoomControl } from 'react-leaflet'
import L from 'leaflet'

delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl:       'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl:     'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const SEVERITY_COLOR = { High: '#f87171', Low: '#fb923c' }
const TYPE_EMOJI = {
  Flood:'🌊', Earthquake:'🏚', Fire:'🔥', Storm:'⛈',
  Landslide:'⛰', Drought:'☀', Volcanic:'🌋', Industrial:'🏭', Transport:'🚗', Other:'⚠',
}

export default function DisasterMap({ markers = [], height = '480px' }) {
  const valid = markers.filter(m => m.lat && m.lon)

  return (
    <div className="rounded-2xl overflow-hidden border border-base-300 shadow-2xl" style={{ height }}>
      <MapContainer
        center={[20, 78]}
        zoom={4}
        style={{ height: '100%', width: '100%' }}
        scrollWheelZoom={true}
        zoomControl={false}
      >
        <ZoomControl position="bottomright" />
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />

        {valid.map((m, i) => {
          const color = SEVERITY_COLOR[m.severity] || '#f87171'
          const emoji = TYPE_EMOJI[m.type] || '⚠'
          return (
            <CircleMarker
              key={i}
              center={[m.lat, m.lon]}
              radius={m.severity === 'High' ? 12 : 8}
              pathOptions={{
                color,
                fillColor: color,
                fillOpacity: 0.85,
                weight: 2,
              }}
            >
              <Popup maxWidth={280}>
                <div style={{ fontFamily: 'Inter, sans-serif', minWidth: '200px' }}>
                  <div style={{ fontSize: '13px', fontWeight: 700, marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span>{emoji}</span>
                    <span style={{ color: color }}>{m.type || 'Disaster'}</span>
                    <span style={{
                      marginLeft: 'auto', fontSize: '10px', padding: '2px 6px',
                      borderRadius: '99px', background: color + '22', color,
                      border: `1px solid ${color}44`,
                    }}>
                      {m.severity}
                    </span>
                  </div>
                  {m.place && (
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '5px' }}>
                      📍 {m.place}
                    </div>
                  )}
                  {m.text && (
                    <div style={{ fontSize: '11px', color: '#cbd5e1', lineHeight: 1.5 }}>
                      "{m.text.slice(0, 100)}{m.text.length > 100 ? '…' : ''}"
                    </div>
                  )}
                  {m.confidence && (
                    <div style={{ marginTop: '6px', fontSize: '10px', color: '#64748b' }}>
                      Confidence: <span style={{ fontFamily: 'monospace', color: '#94a3b8' }}>
                        {Math.round(m.confidence * 100)}%
                      </span>
                    </div>
                  )}
                </div>
              </Popup>
            </CircleMarker>
          )
        })}
      </MapContainer>
    </div>
  )
}
