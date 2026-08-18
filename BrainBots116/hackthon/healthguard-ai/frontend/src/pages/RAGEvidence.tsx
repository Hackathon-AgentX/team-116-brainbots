import React, { useState } from 'react'
import { Search, BookOpen, Database, Lightbulb, RefreshCw } from 'lucide-react'
import { healthApi } from '../services/api'
import { RAGResult } from '../types'

const EXAMPLE_QUERIES = [
  'What are the effects of sleep deprivation?',
  'How does dehydration affect heart rate?',
  'What is the optimal daily step count?',
  'Why is medication adherence important?',
  'What causes elevated resting heart rate?',
  'How much water should I drink daily?',
]

export default function RAGEvidence() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<RAGResult[]>([])
  const [interpretation, setInterpretation] = useState('')
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [topK, setTopK] = useState(3)

  const search = async (q?: string) => {
    const searchQuery = (q || query).trim()
    if (!searchQuery) return
    setLoading(true)
    setSearched(false)
    try {
      const res = await healthApi.ragSearch(searchQuery, topK)
      setResults(res.data.results || [])
      setInterpretation(res.data.ai_interpretation || '')
      setSearched(true)
      if (q) setQuery(q)
    } catch (e: any) {
      setInterpretation(`Error: ${e.message}`)
    } finally {
      setLoading(false)
    }
  }

  const getCategoryColor = (category: string) => {
    const map: Record<string, string> = {
      'Sleep': '#818cf8',
      'Hydration': '#06b6d4',
      'Heart Rate': '#ef4444',
      'Physical Activity': '#22c55e',
      'Medication': '#a855f7',
    }
    return map[category] || '#6366f1'
  }

  const getRelevanceColor = (score: number) => {
    if (score >= 70) return 'var(--green)'
    if (score >= 40) return 'var(--yellow)'
    return 'var(--text-muted)'
  }

  return (
    <div>
      <h1 className="page-title">RAG Evidence</h1>
      <p className="page-subtitle">
        Search health knowledge base — Retrieval-Augmented Generation with TF-IDF semantic matching
      </p>

      {/* Search */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ display: 'flex', gap: 10, marginBottom: 12 }}>
          <div style={{
            flex: 1, display: 'flex', gap: 10, alignItems: 'center',
            background: 'var(--bg)', border: '1px solid var(--border)',
            borderRadius: 10, padding: '10px 14px',
          }}>
            <Search size={16} style={{ color: 'var(--text-muted)', flexShrink: 0 }} />
            <input
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && search()}
              placeholder="Search health knowledge base..."
              style={{
                flex: 1, background: 'transparent', border: 'none', outline: 'none',
                color: 'var(--text)', fontSize: 13,
              }}
            />
          </div>
          <select
            value={topK}
            onChange={e => setTopK(Number(e.target.value))}
            style={{
              background: 'var(--bg)', border: '1px solid var(--border)',
              borderRadius: 8, padding: '8px 10px', color: 'var(--text)',
              fontSize: 12, cursor: 'pointer',
            }}
          >
            <option value={2}>Top 2</option>
            <option value={3}>Top 3</option>
            <option value={5}>Top 5</option>
          </select>
          <button
            onClick={() => search()}
            disabled={!query.trim() || loading}
            className="btn btn-primary"
          >
            {loading ? <RefreshCw size={16} style={{ animation: 'spin 0.8s linear infinite' }} /> : <Search size={16} />}
            Search
          </button>
        </div>

        {/* Example queries */}
        <div>
          <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 8 }}>Try these:</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {EXAMPLE_QUERIES.map(q => (
              <button
                key={q}
                onClick={() => search(q)}
                disabled={loading}
                style={{
                  background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.15)',
                  color: 'var(--accent-light)', padding: '4px 10px', borderRadius: 20,
                  fontSize: 11, cursor: 'pointer',
                }}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Results */}
      {searched && (
        <>
          {/* AI Interpretation */}
          {interpretation && (
            <div className="card" style={{ marginBottom: 16, borderColor: 'rgba(99,102,241,0.3)' }}>
              <div className="card-title" style={{ marginBottom: 12 }}>
                <Lightbulb size={16} style={{ color: '#eab308' }} />
                AI Interpretation
              </div>
              <p style={{ fontSize: 13, lineHeight: 1.7, color: 'var(--text)' }}>{interpretation}</p>
            </div>
          )}

          {/* Sources */}
          <div style={{ marginBottom: 8, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div className="card-title">
              <Database size={16} style={{ color: 'var(--accent-light)' }} />
              Retrieved Sources ({results.length})
            </div>
          </div>

          {results.length === 0 ? (
            <div className="card" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: 40 }}>
              No matching documents found. Try different search terms.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {results.map((result, i) => {
                const catColor = getCategoryColor(result.category)
                return (
                  <div key={i} className="card">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
                      <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                        <div style={{
                          width: 36, height: 36, borderRadius: 8,
                          background: `${catColor}18`,
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                        }}>
                          <BookOpen size={16} style={{ color: catColor }} />
                        </div>
                        <div>
                          <div style={{ fontSize: 14, fontWeight: 600 }}>{result.source}</div>
                          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
                            <span style={{
                              background: `${catColor}18`, color: catColor,
                              padding: '1px 8px', borderRadius: 20, fontSize: 10,
                            }}>
                              {result.category}
                            </span>
                          </div>
                        </div>
                      </div>
                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: 10, color: 'var(--text-dim)', marginBottom: 2 }}>Relevance</div>
                        <div style={{ fontSize: 18, fontWeight: 700, color: getRelevanceColor(result.relevance_score) }}>
                          {result.relevance_score}%
                        </div>
                      </div>
                    </div>

                    {/* Relevance bar */}
                    <div style={{ height: 4, background: 'var(--border)', borderRadius: 2, marginBottom: 12 }}>
                      <div style={{
                        height: '100%', width: `${result.relevance_score}%`,
                        background: getRelevanceColor(result.relevance_score),
                        borderRadius: 2, transition: 'width 0.5s ease',
                      }} />
                    </div>

                    <div style={{ fontSize: 13, lineHeight: 1.7, color: 'var(--text)', whiteSpace: 'pre-line' }}>
                      {result.content}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </>
      )}

      {!searched && !loading && (
        <div className="card" style={{ textAlign: 'center', padding: '48px 20px' }}>
          <Database size={40} style={{ color: 'var(--text-dim)', margin: '0 auto 12px' }} />
          <div style={{ fontSize: 16, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 8 }}>
            Health Knowledge Base Ready
          </div>
          <div style={{ fontSize: 13, color: 'var(--text-dim)' }}>
            5 categories · Sleep, Hydration, Heart Rate, Physical Activity, Medication
          </div>
          <div style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 8 }}>
            TF-IDF semantic search · Evidence-based guidelines
          </div>
        </div>
      )}
    </div>
  )
}
