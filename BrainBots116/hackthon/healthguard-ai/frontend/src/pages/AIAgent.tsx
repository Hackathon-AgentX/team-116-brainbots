import React, { useState, useRef, useEffect } from 'react'
import { Bot, Send, User, BookOpen, RefreshCw, Sparkles, Zap } from 'lucide-react'
import { healthApi } from '../services/api'
import { ChatMessage, RAGResult } from '../types'

// Extended locally to carry ai_mode — not stored on the server, just for display
interface ChatMessageExt extends ChatMessage {
  ai_mode?: 'openai' | 'demo'
}

const QUICK_QUESTIONS = [
  'Why did my health score change?',
  'What changed today compared to yesterday?',
  'What trends do you see in my data?',
  'What should I pay attention to?',
  'Explain my recent sleep pattern.',
  'How is my heart rate looking?',
  'Am I drinking enough water?',
  'What are my top recommendations?',
]

export default function AIAgent() {
  const [messages, setMessages] = useState<ChatMessageExt[]>([
    {
      role: 'assistant',
      content: '👋 Hi! I\'m your **HealthGuard AI Agent**. I can analyze your health data, explain patterns, identify risks, and give personalized recommendations.\n\nWhat would you like to know about your health today?',
      timestamp: new Date().toISOString(),
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [aiMode, setAiMode] = useState<'openai' | 'demo' | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text?: string) => {
    const message = (text || input).trim()
    if (!message || loading) return

    const userMsg: ChatMessage = { role: 'user', content: message, timestamp: new Date().toISOString() }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)

    const history = messages.slice(-6).map(m => ({ role: m.role, content: m.content }))

    try {
      const response = await healthApi.agentChat(message, history)
      const mode = response.data.ai_mode as 'openai' | 'demo'
      setAiMode(mode)
      const assistantMsg: ChatMessageExt = {
        role: 'assistant',
        content: response.data.response,
        timestamp: response.data.timestamp,
        sources: response.data.sources,
        ai_mode: mode,
      }
      setMessages(prev => [...prev, assistantMsg])
    } catch (e: any) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `⚠️ I couldn't connect to the backend: ${e.message}. Make sure the backend is running at http://localhost:8000`,
        timestamp: new Date().toISOString(),
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  const clearChat = () => {
    setMessages([{
      role: 'assistant',
      content: '🔄 Chat cleared. Ask me anything about your health!',
      timestamp: new Date().toISOString(),
    }])
  }

  const renderContent = (content: string) => {
    const lines = content.split('\n')
    return lines.map((line, i) => {
      if (!line.trim()) return <br key={i} />
      const parts = line.split(/(\*\*[^*]+\*\*)/g)
      return (
        <div key={i}>
          {parts.map((part, j) =>
            part.startsWith('**') && part.endsWith('**')
              ? <strong key={j}>{part.slice(2, -2)}</strong>
              : part
          )}
        </div>
      )
    })
  }

  return (
    <div style={{ height: 'calc(100vh - 100px)', display: 'flex', flexDirection: 'column' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16 }}>
        <div>
          <h1 className="page-title">AI Health Agent</h1>
          <p className="page-subtitle" style={{ marginBottom: 0 }}>
            Ask anything about your health — powered by RAG + health data analysis
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          {/* AI mode badge — shows which engine answered last; never shows the key */}
          {aiMode && (
            <span style={{
              display: 'flex', alignItems: 'center', gap: 5,
              fontSize: 11, fontWeight: 700, padding: '4px 10px', borderRadius: 20,
              background: aiMode === 'openai' ? 'rgba(34,197,94,0.12)' : 'rgba(99,102,241,0.1)',
              color: aiMode === 'openai' ? 'var(--green)' : 'var(--accent-light)',
              border: `1px solid ${aiMode === 'openai' ? 'rgba(34,197,94,0.3)' : 'rgba(99,102,241,0.25)'}`,
            }}>
              <Zap size={10} />
              {aiMode === 'openai' ? 'OpenAI' : 'Demo AI'}
            </span>
          )}
          <button className="btn btn-ghost" onClick={clearChat} style={{ gap: 6 }}>
            <RefreshCw size={14} /> Clear
          </button>
        </div>
      </div>

      {/* Quick questions */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 16 }}>
        {QUICK_QUESTIONS.map(q => (
          <button
            key={q}
            onClick={() => sendMessage(q)}
            disabled={loading}
            style={{
              background: 'rgba(99,102,241,0.08)',
              border: '1px solid rgba(99,102,241,0.2)',
              color: 'var(--accent-light)',
              padding: '5px 12px',
              borderRadius: 20,
              fontSize: 11,
              cursor: 'pointer',
              transition: 'all 0.15s',
            }}
            onMouseEnter={e => (e.currentTarget.style.background = 'rgba(99,102,241,0.15)')}
            onMouseLeave={e => (e.currentTarget.style.background = 'rgba(99,102,241,0.08)')}
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages */}
      <div style={{
        flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column',
        gap: 12, padding: '16px', background: 'var(--bg-card)',
        border: '1px solid var(--border)', borderRadius: 12,
        marginBottom: 12,
      }}>
        {messages.map((msg, i) => (
          <div key={i} style={{
            display: 'flex',
            gap: 10,
            flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
            alignItems: 'flex-start',
          }}>
            <div style={{
              width: 32, height: 32, borderRadius: '50%', flexShrink: 0,
              background: msg.role === 'user' ? 'rgba(99,102,241,0.2)' : 'rgba(34,197,94,0.15)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              {msg.role === 'user'
                ? <User size={16} style={{ color: 'var(--accent-light)' }} />
                : <Bot size={16} style={{ color: 'var(--green)' }} />}
            </div>
            <div style={{ maxWidth: '75%' }}>
              <div style={{
                background: msg.role === 'user' ? 'rgba(99,102,241,0.12)' : 'var(--bg)',
                border: `1px solid ${msg.role === 'user' ? 'rgba(99,102,241,0.25)' : 'var(--border)'}`,
                borderRadius: msg.role === 'user' ? '12px 4px 12px 12px' : '4px 12px 12px 12px',
                padding: '10px 14px',
                fontSize: 13,
                lineHeight: 1.65,
                color: 'var(--text)',
              }}>
                {renderContent(msg.content)}
              </div>
              {msg.sources && msg.sources.length > 0 && (
                <div style={{ marginTop: 6, display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                  {msg.sources.map((s, j) => (
                    <span key={j} style={{
                      display: 'flex', alignItems: 'center', gap: 4,
                      fontSize: 10, color: 'var(--text-dim)',
                      background: 'var(--bg)', border: '1px solid var(--border)',
                      padding: '2px 8px', borderRadius: 20,
                    }}>
                      <BookOpen size={10} />
                      {s.source} ({s.relevance_score}%)
                    </span>
                  ))}
                </div>
              )}
              {/* Per-message mode badge — only on assistant messages */}
              {msg.role === 'assistant' && (msg as ChatMessageExt).ai_mode && (
                <span style={{
                  display: 'inline-flex', alignItems: 'center', gap: 4,
                  fontSize: 10, color: (msg as ChatMessageExt).ai_mode === 'openai' ? 'var(--green)' : 'var(--text-dim)',
                  marginTop: 4, paddingLeft: 4,
                }}>
                  <Zap size={9} />
                  {(msg as ChatMessageExt).ai_mode === 'openai' ? 'OpenAI' : 'Demo AI'}
                </span>
              )}
              <div style={{ fontSize: 10, color: 'var(--text-dim)', marginTop: 4, paddingLeft: 4 }}>
                {msg.timestamp ? new Date(msg.timestamp).toLocaleTimeString() : ''}
              </div>
            </div>
          </div>
        ))}
        {loading && (
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <div style={{
              width: 32, height: 32, borderRadius: '50%',
              background: 'rgba(34,197,94,0.15)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <Bot size={16} style={{ color: 'var(--green)' }} />
            </div>
            <div style={{ display: 'flex', gap: 6 }}>
              {[0, 1, 2].map(i => (
                <div key={i} style={{
                  width: 8, height: 8, borderRadius: '50%',
                  background: 'var(--accent)',
                  animation: `bounce 1.2s ${i * 0.2}s infinite`,
                }} />
              ))}
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div style={{
        display: 'flex', gap: 10, alignItems: 'flex-end',
        background: 'var(--bg-card)', border: '1px solid var(--border)',
        borderRadius: 12, padding: '10px 12px',
      }}>
        <textarea
          ref={inputRef}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Ask about your health... (Enter to send, Shift+Enter for new line)"
          disabled={loading}
          rows={1}
          style={{
            flex: 1, background: 'transparent', border: 'none', outline: 'none',
            color: 'var(--text)', fontSize: 13, resize: 'none', lineHeight: 1.5,
            padding: '2px 0', maxHeight: 120, overflowY: 'auto',
          }}
        />
        <button
          onClick={() => sendMessage()}
          disabled={!input.trim() || loading}
          className="btn btn-primary"
          style={{ padding: '8px 14px', flexShrink: 0 }}
        >
          <Send size={16} />
        </button>
      </div>

      <style>{`
        @keyframes bounce {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.4; }
          40% { transform: scale(1); opacity: 1; }
        }
      `}</style>
    </div>
  )
}
