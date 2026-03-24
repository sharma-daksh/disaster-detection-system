import { useState, useEffect, useCallback } from 'react'
import { getLiveTweets } from '../api'
import DisasterMap from '../components/DisasterMap'

const DISASTER_TYPES = ['Flood','Earthquake','Fire','Storm','Landslide','Drought','Volcanic','Industrial','Transport']
const TYPE_EMOJI     = { Flood:'🌊',Earthquake:'🏚',Fire:'🔥',Storm:'⛈',Landslide:'⛰',Drought:'☀',Volcanic:'🌋',Industrial:'🏭',Transport:'🚗',Other:'⚠',Safe:'✅' }
const LANG_NAMES     = { en:'EN',hi:'HI',bn:'BN',ta:'TA',te:'TE',mr:'MR',gu:'GU',kn:'KN',ml:'ML',pa:'PA',ur:'UR' }

const SKIP_WORDS = new Set([
  'The','And','Or','But','For','With','From','This','That','Will','Have','Been',
  'Need','Help','Just','After','More','Fire','High','Low','People','Area','New',
  'All','Our','Their','Has','Had','Are','Was','Were','Also','Very','When','Then',
])

async function geocodeTweet(text) {
  const matches = text.match(/\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})*)\b/g) || []
  for (const place of matches) {
    if (SKIP_WORDS.has(place) || place.length < 3) continue
    try {
      const r = await fetch(
        `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(place)}&format=json&limit=1`,
        { headers: { 'User-Agent': 'disaster-alert-app' } }
      )
      const data = await r.json()
      if (data[0]) return { lat: parseFloat(data[0].lat), lon: parseFloat(data[0].lon), place }
    } catch { /* skip */ }
  }
  return null
}

// ── Tweet card ────────────────────────────────────────────────────────────────
function TweetCard({ tweet, index, showTranslation }) {
  const isDisaster = tweet.is_disaster
  const isHigh     = tweet.severity === 'High'
  const pct        = Math.round(tweet.confidence * 100)
  const emoji      = TYPE_EMOJI[tweet.type] || '⚠'
  const langCode   = LANG_NAMES[tweet.lang] || tweet.lang?.toUpperCase() || 'EN'
  const isNonEn    = tweet.lang && tweet.lang !== 'en' && tweet.lang !== 'unknown'

  return (
    <div
      className={`tweet-enter card shadow-lg border transition-all duration-300 ${
        isDisaster
          ? isHigh ? 'bg-error/10 border-error/40 danger-pulse' : 'bg-warning/10 border-warning/30'
          : 'bg-success/5 border-success/20'
      }`}
      style={{ animationDelay: `${index * 55}ms` }}
    >
      <div className="card-body p-4 gap-2">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2 flex-wrap">
            <span className={`badge font-semibold text-xs ${
              isDisaster ? (isHigh ? 'badge-error' : 'badge-warning') : 'badge-success'
            }`}>
              {isDisaster ? (isHigh ? '🚨 HIGH' : '⚠ LOW') : '✅ SAFE'}
            </span>
            {isDisaster && <span className="badge badge-ghost text-xs">{emoji} {tweet.type}</span>}
            {isNonEn && <span className="badge badge-outline badge-info text-xs">🌐 {langCode}</span>}
          </div>
          <span className={`mono text-xs font-semibold px-2 py-0.5 rounded-full ${
            pct >= 80 ? 'bg-primary/20 text-primary' :
            pct >= 60 ? 'bg-warning/20 text-warning' : 'bg-base-300 text-base-content/50'
          }`}>{pct}%</span>
        </div>

        <p className="text-sm text-base-content/80 leading-relaxed">
          {tweet.text.length > 180 ? tweet.text.slice(0, 180) + '…' : tweet.text}
        </p>

        {showTranslation && isNonEn && tweet.translated && (
          <p className="text-xs text-base-content/50 italic border-l-2 border-base-300 pl-2">
            {tweet.translated.slice(0, 140)}{tweet.translated.length > 140 ? '…' : ''}
          </p>
        )}

        <div className="w-full bg-base-300 rounded-full h-1 overflow-hidden">
          <div className="bar-fill h-full rounded-full" style={{
            width: `${pct}%`,
            background: isDisaster ? (isHigh ? '#f87171' : '#fb923c') : '#4ade80',
          }} />
        </div>
      </div>
    </div>
  )
}

// ── Filter sidebar ────────────────────────────────────────────────────────────
function FilterSidebar({ filterTypes, setFilterTypes, filterSev, setFilterSev, multilingualOn, setMultilingualOn, showMap, setShowMap, stats }) {
  const toggleType = (t) => setFilterTypes(f => f.includes(t) ? f.filter(x => x !== t) : [...f, t])
  const toggleSev  = (s) => setFilterSev(f => f.includes(s) ? f.filter(x => x !== s) : [...f, s])
  const anyActive  = filterTypes.length > 0 || filterSev.length > 0

  return (
    <aside className="w-52 shrink-0 flex flex-col gap-4">

      {/* Stats */}
      <div className="card bg-base-200 border border-base-300 shadow">
        <div className="card-body p-4 gap-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-base-content/40">Stats</p>
          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between">
              <span className="text-xs text-base-content/60">Disasters</span>
              <span className="mono font-bold text-error">{stats.disasters}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-base-content/60">High severity</span>
              <span className="mono font-bold text-warning">{stats.high}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-base-content/60">Safe</span>
              <span className="mono font-bold text-success">{stats.safe}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Disaster type filter */}
      <div className="card bg-base-200 border border-base-300 shadow">
        <div className="card-body p-4 gap-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-base-content/40">Disaster Type</p>
          <div className="flex flex-col gap-1.5">
            {DISASTER_TYPES.map(t => (
              <button
                key={t}
                onClick={() => toggleType(t)}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs text-left transition-all w-full ${
                  filterTypes.includes(t)
                    ? 'bg-primary/20 text-primary border border-primary/30 font-semibold'
                    : 'text-base-content/60 hover:bg-base-300 border border-transparent'
                }`}
              >
                <span>{TYPE_EMOJI[t]}</span>
                <span>{t}</span>
                {filterTypes.includes(t) && <span className="ml-auto text-primary/70">✓</span>}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Severity filter */}
      <div className="card bg-base-200 border border-base-300 shadow">
        <div className="card-body p-4 gap-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-base-content/40">Severity</p>
          <div className="flex flex-col gap-1.5">
            {[
              { key: 'High', emoji: '🚨', color: 'error'   },
              { key: 'Low',  emoji: '⚠',  color: 'warning' },
              { key: 'Safe', emoji: '✅',  color: 'success' },
            ].map(({ key, emoji, color }) => (
              <button
                key={key}
                onClick={() => toggleSev(key)}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs text-left transition-all w-full ${
                  filterSev.includes(key)
                    ? `bg-${color}/20 text-${color} border border-${color}/30 font-semibold`
                    : 'text-base-content/60 hover:bg-base-300 border border-transparent'
                }`}
              >
                <span>{emoji}</span>
                <span>{key}</span>
                {filterSev.includes(key) && <span className="ml-auto">✓</span>}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Multilingual */}
      <div className="card bg-base-200 border border-base-300 shadow">
        <div className="card-body p-4 gap-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-base-content/40">Language</p>
          <button
            onClick={() => setMultilingualOn(m => !m)}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs text-left transition-all w-full border ${
              multilingualOn
                ? 'bg-info/20 text-info border-info/30 font-semibold'
                : 'text-base-content/60 hover:bg-base-300 border-transparent'
            }`}
          >
            <span>🌐</span>
            <span>Multilingual</span>
            {multilingualOn && <span className="ml-auto">✓</span>}
          </button>
          <p className="text-xs text-base-content/30 leading-relaxed">
            Shows non-English tweets when enabled
          </p>
        </div>
      </div>

      {/* Map toggle */}
      <div className="card bg-base-200 border border-base-300 shadow">
        <div className="card-body p-4 gap-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-base-content/40">View</p>
          <button
            onClick={() => setShowMap(m => !m)}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs text-left transition-all w-full border ${
              showMap
                ? 'bg-secondary/20 text-secondary border-secondary/30 font-semibold'
                : 'text-base-content/60 hover:bg-base-300 border-transparent'
            }`}
          >
            <span>🗺</span>
            <span>{showMap ? 'Map visible' : 'Map hidden'}</span>
          </button>
        </div>
      </div>

      {/* Clear all */}
      {anyActive && (
        <button
          onClick={() => { setFilterTypes([]); setFilterSev([]) }}
          className="btn btn-ghost btn-sm border border-base-300 text-error hover:bg-error/10 w-full"
        >
          ✕ Clear all filters
        </button>
      )}
    </aside>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function LiveFeedPage() {
  const [tweets,         setTweets]         = useState([])
  const [mapMarkers,     setMapMarkers]      = useState([])
  const [loading,        setLoading]         = useState(false)
  const [geocoding,      setGeocoding]       = useState(false)
  const [filterTypes,    setFilterTypes]     = useState([])
  const [filterSev,      setFilterSev]       = useState([])
  const [multilingualOn, setMultilingualOn]  = useState(false)
  const [showMap,        setShowMap]         = useState(true)

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const buildMapMarkers = useCallback(async (tweets) => {
    const disasters = tweets.filter(t => t.is_disaster)
    if (!disasters.length) return
    setGeocoding(true)
    const markers = []
    for (const t of disasters) {
      const geo = await geocodeTweet(t.text)
      if (geo) markers.push({ ...t, lat: geo.lat, lon: geo.lon, place: geo.place })
    }
    setMapMarkers(markers)
    setGeocoding(false)
  }, [])

  const fetchTweets = useCallback(async () => {
    setLoading(true)
    setMapMarkers([])
    try {
      const data    = await getLiveTweets(18)
      const fetched = data.tweets || []
      setTweets(fetched)
      buildMapMarkers(fetched)
    } catch (e) {
      console.error('Live feed error:', e)
    } finally {
      setLoading(false)
    }
  }, [buildMapMarkers])

  // Load once on mount only
  useEffect(() => { fetchTweets() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // ── Fixed filter logic ────────────────────────────────────────────────────
  const filtered = tweets.filter(t => {
    // Multilingual: hide non-English when OFF
    if (!multilingualOn && t.lang && t.lang !== 'en' && t.lang !== 'unknown') return false

    // Type filter: only applies to disaster tweets
    if (filterTypes.length > 0) {
      if (!t.is_disaster) return false          // hide safe tweets when type filter is active
      if (!filterTypes.includes(t.type)) return false
    }

    // Severity filter: High/Low apply to disasters, Safe applies to non-disasters
    if (filterSev.length > 0) {
      if (t.is_disaster) {
        // For disaster tweets: match by severity (High or Low)
        const disasterSevFilters = filterSev.filter(s => s === 'High' || s === 'Low')
        if (disasterSevFilters.length > 0 && !disasterSevFilters.includes(t.severity)) return false
        // If ONLY "Safe" is selected, hide disaster tweets
        if (!filterSev.includes('High') && !filterSev.includes('Low') && filterSev.includes('Safe')) return false
      } else {
        // For safe tweets: only show if "Safe" is in the filter
        if (!filterSev.includes('Safe')) return false
      }
    }

    return true
  })

  const stats = {
    disasters: filtered.filter(t => t.is_disaster).length,
    high:      filtered.filter(t => t.is_disaster && t.severity === 'High').length,
    safe:      filtered.filter(t => !t.is_disaster).length,
  }

  return (
    <div className="min-h-screen bg-base-100">

      {/* ── Top bar ── */}
      <div className="bg-base-200 border-b border-base-300 px-6 py-4">
        <div className="max-w-screen-2xl mx-auto flex items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold tracking-tight">📡 Live Disaster Feed</h1>
            <p className="text-base-content/40 text-xs mt-0.5">
              Tweets classified by DistilBERT · Locations geocoded on map
            </p>
          </div>
          <button
            onClick={fetchTweets}
            disabled={loading}
            className="btn btn-primary btn-sm gap-2"
          >
            {loading ? <span className="loading loading-spinner loading-xs" /> : '↻'}
            Refresh
          </button>
        </div>
      </div>

      {/* ── 3-column layout: filters | tweets | map ── */}
      <div className="max-w-screen-2xl mx-auto p-6">
        <div className="flex gap-6 items-start">

          {/* LEFT: Filter sidebar */}
          <FilterSidebar
            filterTypes={filterTypes}
            setFilterTypes={setFilterTypes}
            filterSev={filterSev}
            setFilterSev={setFilterSev}
            multilingualOn={multilingualOn}
            setMultilingualOn={setMultilingualOn}
            showMap={showMap}
            setShowMap={setShowMap}
            stats={stats}
          />

          {/* MIDDLE: Tweet grid */}
          <div className="flex-1 min-w-0">
            {loading && tweets.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-24 gap-4">
                <span className="loading loading-dots loading-lg text-primary" />
                <p className="text-base-content/40 text-sm">Fetching tweets…</p>
              </div>
            ) : filtered.length === 0 ? (
              <div className="text-center py-20 text-base-content/30">
                <p className="text-4xl mb-3">🔍</p>
                <p className="text-sm">No tweets match your filters.</p>
                {!multilingualOn && (
                  <p className="text-xs mt-2 text-base-content/20">
                    Try enabling Multilingual to see non-English tweets.
                  </p>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
                {filtered.map((tweet, i) => (
                  <TweetCard
                    key={`${tweet.text.slice(0, 20)}-${i}`}
                    tweet={tweet}
                    index={i}
                    showTranslation={multilingualOn}
                  />
                ))}
              </div>
            )}
          </div>

          {/* RIGHT: Map panel */}
          {showMap && (
            <div className="w-96 shrink-0 sticky top-20 self-start">
              <div className="card bg-base-200 shadow-xl border border-base-300">
                <div className="card-body p-4 gap-3">
                  <div className="flex items-center justify-between">
                    <h2 className="font-semibold text-sm">🗺 Disaster Map</h2>
                    <div className="flex items-center gap-2">
                      {geocoding && (
                        <span className="text-xs text-base-content/40 flex items-center gap-1">
                          <span className="loading loading-spinner loading-xs" /> Geocoding…
                        </span>
                      )}
                      <span className="badge badge-ghost text-xs">{mapMarkers.length} pins</span>
                    </div>
                  </div>

                  <DisasterMap markers={mapMarkers} height="460px" />

                  <div className="flex items-center gap-3 text-xs text-base-content/40">
                    <span className="flex items-center gap-1.5">
                      <span className="w-2.5 h-2.5 rounded-full bg-red-400 inline-block" /> High
                    </span>
                    <span className="flex items-center gap-1.5">
                      <span className="w-2.5 h-2.5 rounded-full bg-orange-400 inline-block" /> Low
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
