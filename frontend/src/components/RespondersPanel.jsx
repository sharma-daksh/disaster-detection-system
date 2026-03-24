const EMOJI = { hospitals: '🏥', police: '👮', fire: '🚒', ngos: '🤝' }
const LABEL = { hospitals: 'Hospitals', police: 'Police', fire: 'Fire stations', ngos: 'NGOs' }

function Row({ emoji, item }) {
  return (
    <div className="flex flex-col gap-0.5 p-2.5 rounded-lg bg-base-300/50 text-sm">
      <span className="font-medium">
        {emoji} {item.name}
      </span>
      <div className="flex flex-wrap gap-3 text-xs text-base-content/50">
        {item.phone   && <span className="text-primary">📞 {item.phone}</span>}
        {item.email   && <span>✉ {item.email}</span>}
        {item.website && <a href={item.website} target="_blank" rel="noreferrer" className="text-warning hover:underline">🌐 website</a>}
      </div>
    </div>
  )
}

export default function RespondersPanel({ responders, ngos }) {
  const has = responders && (responders.hospitals?.length || responders.police?.length || responders.fire?.length)
  if (!has && !ngos?.length) return null

  return (
    <div className="mt-2 pt-3 border-t border-base-300">
      <p className="text-xs text-base-content/40 uppercase tracking-wider mb-2">
        Nearby First Responders &amp; NGOs
      </p>
      <div className="flex flex-col gap-3">
        {['hospitals','police','fire'].map(key => (
          responders?.[key]?.length > 0 && (
            <div key={key}>
              <p className="text-xs text-base-content/40 mb-1">{LABEL[key]}</p>
              <div className="flex flex-col gap-1">
                {responders[key].map((item, i) => <Row key={i} emoji={EMOJI[key]} item={item} />)}
              </div>
            </div>
          )
        ))}
        {ngos?.length > 0 && (
          <div>
            <p className="text-xs text-base-content/40 mb-1">NGOs</p>
            <div className="flex flex-col gap-1">
              {ngos.map((item, i) => <Row key={i} emoji={EMOJI.ngos} item={item} />)}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
