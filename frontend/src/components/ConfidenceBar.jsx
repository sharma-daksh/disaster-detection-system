export default function ConfidenceBar({ value, label = 'Confidence' }) {
  const pct   = Math.round((value || 0) * 100)
  const color = pct >= 80 ? 'var(--teal)' : pct >= 50 ? 'var(--amber)' : 'var(--red)'

  return (
    <div style={{ marginTop: '.7rem' }}>
      <div style={{
        display: 'flex', justifyContent: 'space-between',
        marginBottom: '.28rem', fontSize: '11.5px', color: 'var(--muted)',
      }}>
        <span>{label}</span>
        <span className="mono" style={{ color, fontWeight: 600 }}>{pct}%</span>
      </div>
      <div style={{
        background: 'rgba(255,255,255,0.06)',
        borderRadius: '99px',
        height: '5px',
        overflow: 'hidden',
      }}>
        <div
          className="bar-fill"
          style={{ height: '100%', width: `${pct}%`, background: color, borderRadius: '99px' }}
        />
      </div>
    </div>
  )
}
