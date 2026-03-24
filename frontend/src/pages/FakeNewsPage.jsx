import { useState } from 'react'
import { analyzeFakeNews, batchFakeNews } from '../api'

export default function FakeNewsPage() {
  const [tab,          setTab]          = useState('single')
  const [singleText,   setSingleText]   = useState('')
  const [singleResult, setSingleResult] = useState(null)
  const [singleLoad,   setSingleLoad]   = useState(false)
  const [singleErr,    setSingleErr]    = useState('')
  const [batchText,    setBatchText]    = useState('')
  const [batchResults, setBatchResults] = useState([])
  const [batchFilter,  setBatchFilter]  = useState('All')
  const [batchLoad,    setBatchLoad]    = useState(false)
  const [batchErr,     setBatchErr]     = useState('')

  const handleSingle = async () => {
    if (!singleText.trim()) { setSingleErr('Please enter a tweet.'); return }
    setSingleErr(''); setSingleLoad(true); setSingleResult(null)
    try { setSingleResult(await analyzeFakeNews(singleText.trim())) }
    catch { setSingleErr('Analysis failed — is the backend running?') }
    finally { setSingleLoad(false) }
  }

  const handleBatch = async () => {
    const tweets = batchText.split('\n').map(t => t.trim()).filter(Boolean)
    if (!tweets.length) { setBatchErr('Enter at least one tweet per line.'); return }
    setBatchErr(''); setBatchLoad(true); setBatchResults([])
    try { const res = await batchFakeNews(tweets); setBatchResults(res.results || []) }
    catch { setBatchErr('Batch failed — is the backend running?') }
    finally { setBatchLoad(false) }
  }

  const downloadCSV = () => {
    const rows = [['Tweet','Label','Confidence'], ...filtered.map(r => [`"${r.tweet.replace(/"/g,'""')}"`, r.label, `${(r.confidence*100).toFixed(1)}%`])]
    const blob = new Blob([rows.map(r => r.join(',')).join('\n')], { type: 'text/csv' })
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: 'fakenews_results.csv' })
    a.click()
  }

  const filtered = batchFilter === 'All' ? batchResults : batchResults.filter(r => r.label === batchFilter)

  return (
    <div className="min-h-screen bg-base-100 p-6">
      <div className="max-w-3xl mx-auto">
        <h1 className="text-2xl font-bold mb-1">🛡 Fake News Detection</h1>
        <p className="text-sm text-base-content/50 mb-6">
          DistilBERT model trained on real vs fake disaster tweets
        </p>

        {/* Tabs */}
        <div className="tabs tabs-boxed bg-base-200 w-fit mb-6">
          <button className={`tab ${tab === 'single' ? 'tab-active' : ''}`} onClick={() => setTab('single')}>
            📝 Single tweet
          </button>
          <button className={`tab ${tab === 'batch' ? 'tab-active' : ''}`} onClick={() => setTab('batch')}>
            📊 Batch
          </button>
        </div>

        {/* ── Single ── */}
        {tab === 'single' && (
          <div className="card bg-base-200 border border-base-300 shadow-lg">
            <div className="card-body gap-4">
              <div className="form-control gap-1">
                <label className="label py-0">
                  <span className="label-text text-xs uppercase tracking-wider text-base-content/50">Tweet</span>
                </label>
                <textarea
                  className="textarea textarea-bordered bg-base-300 text-sm resize-none focus:textarea-primary"
                  rows={4}
                  placeholder="Paste a tweet to classify as Real or Fake…"
                  value={singleText}
                  onChange={e => setSingleText(e.target.value)}
                />
              </div>

              {singleErr && <div className="alert alert-error text-sm py-2">{singleErr}</div>}

              <div className="flex gap-3">
                <button onClick={handleSingle} disabled={singleLoad} className="btn btn-primary flex-1 gap-2">
                  {singleLoad ? <span className="loading loading-spinner loading-sm" /> : '🔍'}
                  {singleLoad ? 'Classifying…' : 'Classify tweet'}
                </button>
                <button onClick={() => { setSingleText(''); setSingleResult(null); setSingleErr('') }} className="btn btn-ghost border border-base-300">
                  Clear
                </button>
              </div>

              {singleResult && (
                <div className={`alert ${singleResult.is_fake ? 'alert-error' : 'alert-success'} flex-col items-start gap-2`}>
                  <p className="font-bold text-base">
                    {singleResult.is_fake ? '🚨 FAKE NEWS DETECTED' : '✅ REAL NEWS'}
                  </p>
                  <p className="text-sm opacity-80">
                    {singleResult.is_fake
                      ? 'This tweet appears to contain false or misleading information.'
                      : 'This tweet appears to contain factual information.'}
                  </p>
                  <div className="w-full">
                    <div className="flex justify-between text-xs mb-1 opacity-70">
                      <span>Confidence</span>
                      <span className="mono font-semibold">{Math.round(singleResult.confidence * 100)}%</span>
                    </div>
                    <div className="w-full bg-black/20 rounded-full h-1.5 overflow-hidden">
                      <div className="bar-fill h-full rounded-full bg-current opacity-70"
                        style={{ width: `${Math.round(singleResult.confidence * 100)}%` }} />
                    </div>
                  </div>
                  <p className="text-xs opacity-50 mono">
                    class {singleResult.is_fake ? 0 : 1} → {singleResult.label}
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* ── Batch ── */}
        {tab === 'batch' && (
          <div className="card bg-base-200 border border-base-300 shadow-lg">
            <div className="card-body gap-4">
              <div className="form-control gap-1">
                <label className="label py-0">
                  <span className="label-text text-xs uppercase tracking-wider text-base-content/50">
                    Tweets — one per line
                  </span>
                </label>
                <textarea
                  className="textarea textarea-bordered bg-base-300 text-sm resize-none focus:textarea-primary"
                  rows={7}
                  placeholder={'Tweet 1 here\nTweet 2 here\nTweet 3 here…'}
                  value={batchText}
                  onChange={e => setBatchText(e.target.value)}
                />
              </div>

              {batchErr && <div className="alert alert-error text-sm py-2">{batchErr}</div>}

              <button onClick={handleBatch} disabled={batchLoad} className="btn btn-primary gap-2 w-fit">
                {batchLoad ? <span className="loading loading-spinner loading-sm" /> : '🔄'}
                {batchLoad ? 'Analyzing…' : 'Analyze all'}
              </button>

              {batchResults.length > 0 && (
                <>
                  <div className="flex items-center justify-between flex-wrap gap-2">
                    <div className="flex gap-1">
                      {['All','Real','Fake'].map(f => (
                        <button key={f} onClick={() => setBatchFilter(f)}
                          className={`btn btn-xs ${batchFilter === f ? 'btn-primary' : 'btn-ghost border border-base-300'}`}>
                          {f}
                        </button>
                      ))}
                    </div>
                    <button onClick={downloadCSV} className="btn btn-ghost btn-xs border border-base-300 gap-1">
                      ⬇ CSV
                    </button>
                  </div>

                  <p className="text-xs text-base-content/40">
                    {filtered.length} of {batchResults.length} tweets
                  </p>

                  <div className="overflow-x-auto rounded-xl border border-base-300">
                    <table className="table table-sm">
                      <thead className="bg-base-300">
                        <tr>
                          <th className="text-xs">Tweet</th>
                          <th className="text-xs text-center">Label</th>
                          <th className="text-xs text-center">Confidence</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filtered.map((r, i) => (
                          <tr key={i} className="hover">
                            <td className="text-xs max-w-xs text-base-content/70">{r.tweet}</td>
                            <td className="text-center">
                              <span className={`badge badge-sm ${r.label === 'Fake' ? 'badge-error' : 'badge-success'}`}>
                                {r.label}
                              </span>
                            </td>
                            <td className="text-center mono text-xs text-base-content/50">
                              {(r.confidence * 100).toFixed(1)}%
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
