import { useState } from 'react'

const TYPE_EMOJI = { Flood:'🌊',Earthquake:'🏚',Fire:'🔥',Storm:'⛈',Landslide:'⛰',Drought:'☀',Volcanic:'🌋',Industrial:'🏭',Transport:'🚗',Other:'⚠' }

export default function HistoryPage({ history = [] }) {
  const [open, setOpen] = useState(null)

  if (!history.length) {
    return (
      <div className="min-h-screen bg-base-100 flex items-center justify-center">
        <div className="text-center text-base-content/30">
          <p className="text-5xl mb-4">📋</p>
          <p className="text-lg font-medium">No detections yet</p>
          <p className="text-sm mt-1">Analyze a tweet on the Detect page to see history here.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-base-100 p-6">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-2xl font-bold mb-1">📋 Detection History</h1>
        <p className="text-sm text-base-content/50 mb-6">
          {history.length} disaster{history.length !== 1 ? 's' : ''} detected this session
        </p>

        <div className="flex flex-col gap-3">
          {history.map((item, i) => (
            <div
              key={i}
              className="card bg-base-200 border border-base-300 shadow cursor-pointer hover:border-error/30 transition-all"
              onClick={() => setOpen(open === i ? null : i)}
            >
              <div className="card-body p-4 gap-2">
                {/* Row summary */}
                <div className="flex items-center justify-between gap-3 flex-wrap">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className={`badge shrink-0 ${item.severity === 'High' ? 'badge-error' : 'badge-warning'}`}>
                      {TYPE_EMOJI[item.type] || '⚠'} {item.type || 'Disaster'}
                    </span>
                    <span className="text-sm text-base-content/70 truncate">
                      {item.text?.slice(0, 90)}{item.text?.length > 90 ? '…' : ''}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="text-xs text-base-content/40">{item.timestamp}</span>
                    <span className="text-base-content/30">{open === i ? '▲' : '▼'}</span>
                  </div>
                </div>

                {/* Expanded */}
                {open === i && (
                  <div className="mt-2 pt-3 border-t border-base-300 grid grid-cols-2 md:grid-cols-3 gap-4">
                    {[
                      { label: 'Full tweet',   value: item.text },
                      { label: 'Type',         value: item.type },
                      { label: 'Severity',     value: item.severity },
                      { label: 'Confidence',   value: `${(item.confidence * 100).toFixed(1)}%`, mono: true },
                      item.place && { label: 'Location', value: `📍 ${item.place}` },
                      item.lat && item.lon && {
                        label: 'Coordinates',
                        value: `${item.lat.toFixed(4)}, ${item.lon.toFixed(4)}`,
                        mono: true,
                      },
                    ].filter(Boolean).map(({ label, value, mono }) => (
                      <div key={label}>
                        <p className="text-xs text-base-content/40 uppercase tracking-wider mb-0.5">{label}</p>
                        <p className={`text-sm ${mono ? 'mono' : ''}`}>{value}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
