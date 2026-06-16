import { useState, useRef, useEffect, useCallback } from 'react'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

const API_BASE = '' // Vite proxy handles /v1 and /health

export default function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [model, setModel] = useState('telechat2')
  const [status, setStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const bottomRef = useRef<HTMLDivElement>(null)

  // 健康检查
  useEffect(() => {
    fetch('/health')
      .then(r => r.json())
      .then(d => {
        setStatus(d.status === 'ok' ? 'online' : 'offline')
        if (d.model) setModel(d.model)
      })
      .catch(() => setStatus('offline'))
  }, [])

  // 自动滚动
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = useCallback(async () => {
    const text = input.trim()
    if (!text || loading) return

    const newMessages: Message[] = [
      ...messages,
      { role: 'user', content: text },
    ]
    setMessages(newMessages)
    setInput('')
    setLoading(true)

    try {
      const res = await fetch(`${API_BASE}/v1/chat/completions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model,
          messages: newMessages.map(m => ({ role: m.role, content: m.content })),
          temperature: 0.7,
          max_tokens: 2048,
          stream: false,
        }),
      })

      if (!res.ok) throw new Error(`HTTP ${res.status}`)

      const data = await res.json()
      const reply = data.choices[0].message.content
      setMessages([...newMessages, { role: 'assistant', content: reply }])
    } catch (err) {
      setMessages([
        ...newMessages,
        { role: 'assistant', content: `❌ 请求失败: ${err instanceof Error ? err.message : '未知错误'}` },
      ])
    } finally {
      setLoading(false)
    }
  }, [input, loading, messages, model])

  return (
    <>
      {/* 头部 */}
      <div className="header">
        <span className="header-logo">🌌</span>
        <h1>TeleChat-Lab</h1>
        <span className="badge">{model}</span>
        <span style={{ marginLeft: 'auto', fontSize: 11, color: status === 'online' ? '#4ade80' : '#f87171' }}>
          {status === 'checking' ? '⏳ 检测中...' : status === 'online' ? '🟢 在线' : '🔴 离线'}
        </span>
      </div>

      {/* 消息区 */}
      <div className="messages">
        {messages.length === 0 && (
          <div style={{ textAlign: 'center', color: '#64748b', marginTop: 60 }}>
            <div style={{ fontSize: 48, marginBottom: 16 }}>🌌</div>
            <div style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>星辰大模型 Demo</div>
            <div style={{ fontSize: 13 }}>基于中国电信 TeleChat2 本地部署</div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`message ${m.role}`}>
            <div className="avatar">{m.role === 'user' ? '👤' : '🌌'}</div>
            <div className="bubble">{m.content}</div>
          </div>
        ))}
        {loading && (
          <div className="message assistant">
            <div className="avatar">🌌</div>
            <div className="bubble">
              <div className="typing-dots">
                <span /><span /><span />
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* 输入区 */}
      <div className="input-bar">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && !e.shiftKey && send()}
          placeholder="输入消息，按 Enter 发送..."
          disabled={loading}
        />
        <button onClick={send} disabled={loading || !input.trim()}>
          发送
        </button>
      </div>

      {/* 状态栏 */}
      <div className="status-bar">
        <span>TeleChat-Lab v1.0.0</span>
        <span>Powered by 星辰大模型 · TeleAI</span>
      </div>
    </>
  )
}
