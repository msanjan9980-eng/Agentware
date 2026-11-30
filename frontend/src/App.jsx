import { useState, useEffect } from 'react'

const API = 'http://localhost:8000'

function App() {
  const [message, setMessage] = useState('')
  const [fromPeer, setFromPeer] = useState('judge')
  const [chat, setChat] = useState([])
  const [logs, setLogs] = useState([])
  const [running, setRunning] = useState(true)

  useEffect(() => {
    const poll = async () => {
      try {
        const [s, c, l] = await Promise.all([
          fetch(`${API}/status`).then(r => r.json()),
          fetch(`${API}/chat`).then(r => r.json()),
          fetch(`${API}/logs`).then(r => r.json()),
        ])
        setRunning(s.running)
        setChat(c.messages)
        setLogs(l.lines)
      } catch (e) { /* backend offline */ }
    }
    poll()
    const id = setInterval(poll, 1500)
    return () => clearInterval(id)
  }, [])

  const handleSendMessage = async () => {
    if (!message.trim()) return
    await fetch(`${API}/send`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: message, from_peer: fromPeer }),
    })
    setMessage('')
  }

  const handleKill = () => fetch(`${API}/kill`, { method: 'POST' })
  const handleResume = () => fetch(`${API}/resume`, { method: 'POST' })

  return (
    <div className="h-screen flex flex-col p-4 gap-4">
      <header className="flex justify-between items-center bg-slate-800 p-4 rounded-lg shadow-lg">
        <h1 className="text-2xl font-bold text-blue-400">PigeonRelay Agent Dashboard</h1>
        <div className={`px-4 py-2 rounded-full font-bold ${running ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
          Status: {running ? 'RUNNING' : 'HALTED'}
        </div>
      </header>

      <main className="flex-1 flex gap-4 overflow-hidden">
        <section className="w-2/3 flex flex-col bg-slate-800 rounded-lg shadow-lg overflow-hidden">
          <div className="p-4 border-b border-slate-700 font-semibold text-lg">Agent Inbox / Outbox</div>
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {chat.map((m, i) => (
              <div key={`${m.id}-${m.role}-${i}`} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-md p-3 rounded-lg text-sm ${
                  m.role === 'user' ? 'bg-blue-600 text-white' : 'bg-slate-700 text-slate-100'
                }`}>
                  <span className="block text-xs opacity-60 mb-1">{m.from}</span>
                  {m.text}
                </div>
              </div>
            ))}
          </div>
          <div className="p-4 border-t border-slate-700 space-y-2">
            <div className="flex gap-2 items-center">
              <label className="text-sm text-slate-400">From:</label>
              <input
                type="text"
                value={fromPeer}
                onChange={(e) => setFromPeer(e.target.value)}
                placeholder="judge, alice_agent_02, ravi.sorensen@..."
                className="flex-1 bg-slate-900 text-white p-2 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="flex gap-2">
              <input
                type="text"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
                placeholder="Type a meeting request to the agent..."
                className="flex-1 bg-slate-900 text-white p-3 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button onClick={handleSendMessage} className="bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 px-6 rounded-lg">
                Send
              </button>
            </div>
          </div>
        </section>

        <section className="w-1/3 flex flex-col gap-4">
          <div className="bg-slate-800 p-6 rounded-lg shadow-lg flex flex-col items-center">
            <h2 className="text-xl font-bold mb-4 text-red-400">Emergency Controls</h2>
            {running ? (
              <button onClick={handleKill} className="w-full bg-red-600 hover:bg-red-700 text-white text-xl font-black py-6 rounded-lg shadow-lg transition transform hover:scale-105 active:scale-95">
                KILL SWITCH
              </button>
            ) : (
              <button onClick={handleResume} className="w-full bg-green-600 hover:bg-green-700 text-white text-xl font-black py-6 rounded-lg shadow-lg">
                RESUME AGENT
              </button>
            )}
            <p className="text-sm text-slate-400 mt-3 text-center">Instantly stops the agent's execution loop.</p>
          </div>

          <div className="flex-1 bg-slate-800 rounded-lg shadow-lg flex flex-col overflow-hidden">
            <div className="p-4 border-b border-slate-700 font-semibold text-lg">Live Agent Logs</div>
            <div className="flex-1 overflow-y-auto p-4 font-mono text-xs text-green-400 bg-slate-900 space-y-1">
              {logs.map((line, i) => <p key={i}>{line}</p>)}
            </div>
          </div>
        </section>
      </main>
    </div>
  )
}

export default App
