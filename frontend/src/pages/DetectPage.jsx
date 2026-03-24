import { useState, useRef } from 'react'
import { analyzeTweet, analyzeImage } from '../api'
import { useAuth } from '../AuthContext'
import RespondersPanel from '../components/RespondersPanel'
import DisasterMap from '../components/DisasterMap'

function ConfBar({ value, label }) {
  const pct   = Math.round((value || 0) * 100)
  const color = pct >= 80 ? '#34d399' : pct >= 50 ? '#fbbf24' : '#f87171'
  return (
    <div className="mt-2">
      <div className="flex justify-between text-xs text-base-content/50 mb-1">
        <span>{label}</span>
        <span className="mono font-semibold" style={{ color }}>{pct}%</span>
      </div>
      <div className="w-full bg-base-300 rounded-full h-1.5 overflow-hidden">
        <div className="bar-fill h-full rounded-full" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  )
}

export default function DetectPage({ history = [], onAddHistory = () => {} }) {
  const { user, tokens, addTokens } = useAuth()
  const [tweetText,    setTweetText]    = useState('')
  const [imageFile,    setImageFile]    = useState(null)
  const [multilingual, setMultilingual] = useState(true)
  const [loading,      setLoading]      = useState(false)
  const [result,       setResult]       = useState(null)
  const [imgResult,    setImgResult]    = useState(null)
  const [claimed,      setClaimed]      = useState(false)
  const [error,        setError]        = useState('')
  const fileRef = useRef()

  const handleAnalyze = async () => {
    if (!tweetText.trim() && !imageFile) { setError('Please enter a tweet or upload an image.'); return }
    setError(''); setLoading(true); setResult(null); setImgResult(null); setClaimed(false)
    try {
      const [tweetRes, imgRes] = await Promise.all([
        tweetText.trim() ? analyzeTweet(tweetText.trim(), multilingual) : Promise.resolve(null),
        imageFile         ? analyzeImage(imageFile)                      : Promise.resolve(null),
      ])
      setResult(tweetRes)
      setImgResult(imgRes)
      if (tweetRes?.is_disaster) {
        onAddHistory({
          text: tweetText, timestamp: new Date().toLocaleString(),
          type: tweetRes.disaster_type, severity: tweetRes.severity,
          confidence: tweetRes.confidence, lat: tweetRes.lat,
          lon: tweetRes.lon, place: tweetRes.place,
        })
      }
    } catch {
      setError('Analysis failed — is the backend running?')
    } finally {
      setLoading(false)
    }
  }

  const mapMarkers = history.filter(h => h.lat && h.lon)
  const giveAlert  = result?.is_disaster || imgResult?.is_disaster

  return (
    <div className="min-h-screen bg-base-100">
      <div className="max-w-7xl mx-auto p-6">
        <div className="grid grid-cols-1 lg:grid-cols-[340px_1fr] gap-6">

          {/* ── Sidebar ── */}
          <div className="flex flex-col gap-4">

            {/* Stats */}
            <div className="stats stats-vertical shadow bg-base-200 border border-base-300 w-full">
              <div className="stat">
                <div className="stat-title text-xs">Session detections</div>
                <div className="stat-value text-error">{history.length}</div>
              </div>
              <div className="stat">
                <div className="stat-title text-xs">Tokens earned</div>
                <div className="stat-value text-warning">{tokens}</div>
              </div>
            </div>

            {/* Language toggle */}
            <div className="card bg-base-200 border border-base-300 shadow">
              <div className="card-body p-4 gap-3">
                <h3 className="font-semibold text-sm">🌐 Language</h3>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    className="toggle toggle-primary toggle-sm"
                    checked={multilingual}
                    onChange={e => setMultilingual(e.target.checked)}
                  />
                  <span className="text-sm">Multilingual detection</span>
                </label>
                <p className="text-xs text-base-content/40">
                  Hindi · Bengali · Tamil · Telugu · Marathi · Gujarati · Kannada · Malayalam · Punjabi · Urdu
                </p>
              </div>
            </div>

            {/* Map — bigger: 500px */}
            <div className="card bg-base-200 border border-base-300 shadow">
              <div className="card-body p-4 gap-3">
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-sm">🗺 Detection Map</h3>
                  <span className="badge badge-ghost text-xs">{mapMarkers.length} pins</span>
                </div>
                <DisasterMap markers={mapMarkers} height="500px" />
                {mapMarkers.length === 0 && (
                  <p className="text-xs text-center text-base-content/30">
                    Detected locations with geocoords appear here
                  </p>
                )}
              </div>
            </div>
          </div>

          {/* ── Main ── */}
          <div className="flex flex-col gap-4">
            <div>
              <h1 className="text-2xl font-bold">🔍 AI Disaster Detection</h1>
              <p className="text-sm text-base-content/50 mt-1">
                DistilBERT NLP + CLIP zero-shot image analysis
              </p>
            </div>

            {/* Input card */}
            <div className="card bg-base-200 border border-base-300 shadow-lg">
              <div className="card-body gap-4">
                <div className="form-control gap-1">
                  <label className="label py-0">
                    <span className="label-text text-xs uppercase tracking-wider text-base-content/50">Tweet text</span>
                  </label>
                  <textarea
                    className="textarea textarea-bordered bg-base-300 text-sm leading-relaxed resize-none focus:textarea-primary"
                    rows={3}
                    placeholder="Paste or type a tweet… (Ctrl+Enter to analyze)"
                    value={tweetText}
                    onChange={e => setTweetText(e.target.value)}
                    onKeyDown={e => { if (e.key === 'Enter' && e.ctrlKey) handleAnalyze() }}
                  />
                </div>

                <div className="form-control gap-1">
                  <label className="label py-0">
                    <span className="label-text text-xs uppercase tracking-wider text-base-content/50">
                      Disaster photo — optional (CLIP zero-shot)
                    </span>
                  </label>
                  <div
                    onClick={() => fileRef.current.click()}
                    className={`border-2 border-dashed rounded-xl p-4 text-center cursor-pointer transition-all text-sm ${
                      imageFile
                        ? 'border-primary bg-primary/5 text-primary'
                        : 'border-base-300 hover:border-base-content/30 text-base-content/40'
                    }`}
                  >
                    {imageFile ? (
                      <span className="flex items-center justify-center gap-2">
                        📎 {imageFile.name}
                        <button onClick={e => { e.stopPropagation(); setImageFile(null) }}
                          className="btn btn-ghost btn-xs text-error">✕</button>
                      </span>
                    ) : '📤 Click to upload JPG / PNG'}
                  </div>
                  <input ref={fileRef} type="file" accept="image/*" className="hidden"
                    onChange={e => setImageFile(e.target.files[0] || null)} />
                </div>

                {error && <div className="alert alert-error text-sm py-2">{error}</div>}

                <div className="flex gap-3">
                  <button onClick={handleAnalyze} disabled={loading} className="btn btn-primary flex-1 gap-2">
                    {loading ? <span className="loading loading-spinner loading-sm" /> : '🔍'}
                    {loading ? 'Analyzing…' : 'Analyze with AI'}
                  </button>
                  <button
                    onClick={() => { setTweetText(''); setImageFile(null); setResult(null); setImgResult(null); setClaimed(false); setError('') }}
                    className="btn btn-ghost border border-base-300"
                  >
                    Clear
                  </button>
                </div>
              </div>
            </div>

            {/* Tweet result */}
            {result && (
              <div className={`card shadow-lg border transition-all ${
                result.is_disaster
                  ? result.severity === 'High' ? 'bg-error/10 border-error/40 danger-pulse' : 'bg-warning/10 border-warning/30'
                  : 'bg-success/5 border-success/20'
              }`}>
                <div className="card-body gap-3">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className={`badge badge-lg font-bold ${
                      result.is_disaster ? (result.severity === 'High' ? 'badge-error' : 'badge-warning') : 'badge-success'
                    }`}>
                      {result.is_disaster ? `🚨 ${result.severity} SEVERITY DISASTER` : '✅ SAFE'}
                    </span>
                    {result.disaster_type && <span className="badge badge-ghost">{result.disaster_type}</span>}
                    {result.place && <span className="badge badge-outline badge-info">📍 {result.place}</span>}
                    {result.lang_name && result.detected_lang !== 'en' && (
                      <span className="badge badge-outline">🌐 {result.lang_name}</span>
                    )}
                  </div>

                  <p className="text-sm text-base-content/70 italic">
                    "{tweetText.slice(0, 140)}{tweetText.length > 140 ? '…' : ''}"
                  </p>

                  {result.translated_text && (
                    <p className="text-xs text-base-content/50 border-l-2 border-base-300 pl-3">
                      Translated: {result.translated_text}
                    </p>
                  )}

                  <ConfBar value={result.confidence} label="Text model confidence (DistilBERT)" />

                  {result.is_disaster && (
                    <p className={`text-xs mt-1 ${result.sms_sent ? 'text-success' : 'text-base-content/40'}`}>
                      {result.sms_sent ? '📱 SMS alert sent' : result.sms_error ? `📵 SMS: ${result.sms_error}` : ''}
                    </p>
                  )}

                  {giveAlert && result.is_disaster && (
                    <RespondersPanel responders={result.responders} ngos={result.ngos} />
                  )}

                  {result.is_disaster && user && !claimed && (
                    <button onClick={() => { addTokens(10); setClaimed(true) }}
                      className="btn btn-warning btn-sm w-fit">
                      🪙 Claim 10 tokens
                    </button>
                  )}
                  {claimed && <p className="text-warning text-sm">✅ 10 tokens added!</p>}
                </div>
              </div>
            )}

            {/* Image result */}
            {imgResult && (
              <div className={`card shadow-lg border ${
                imgResult.is_disaster ? 'bg-error/10 border-error/40' : 'bg-success/5 border-success/20'
              }`}>
                <div className="card-body gap-3">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className={`badge badge-lg font-bold ${imgResult.is_disaster ? 'badge-error' : 'badge-success'}`}>
                      {imgResult.is_disaster ? '🚨 DISASTER IN IMAGE' : '✅ IMAGE SAFE'}
                    </span>
                    {imgResult.disaster_type && imgResult.is_disaster && (
                      <span className="badge badge-ghost">{imgResult.disaster_type}</span>
                    )}
                    <span className="badge badge-outline text-xs">CLIP zero-shot</span>
                  </div>

                  {imgResult.matched_label && (
                    <p className="text-xs text-base-content/50 italic">
                      Best match: "{imgResult.matched_label}"
                    </p>
                  )}

                  {imgResult.top3 && (
                    <div className="flex flex-col gap-1">
                      {imgResult.top3.map((t, i) => (
                        <div key={i} className="flex items-center gap-2 text-xs">
                          <span className="text-base-content/40 w-4">{i + 1}.</span>
                          <span className="flex-1 text-base-content/60 truncate">{t.label}</span>
                          <span className="mono text-base-content/50">{Math.round(t.confidence * 100)}%</span>
                        </div>
                      ))}
                    </div>
                  )}

                  <ConfBar value={imgResult.confidence} label="Image model confidence (CLIP)" />
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
