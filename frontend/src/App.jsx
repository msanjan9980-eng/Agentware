import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Activity, ShieldCheck, Mail, Calendar, Clock, Server, ArrowRight } from 'lucide-react';
import { format } from 'date-fns';

export default function App() {
  const [negotiations, setNegotiations] = useState([]);
  const [audits, setAudits] = useState([]);
  const [outbox, setOutbox] = useState([]);
  const [isLive, setIsLive] = useState(false);

  const fetchData = async () => {
    try {
      const [n, a, o] = await Promise.all([
        fetch('http://127.0.0.1:8000/api/negotiations').then(r => r.json()),
        fetch('http://127.0.0.1:8000/api/audit?limit=15').then(r => r.json()),
        fetch('http://127.0.0.1:8000/api/outbox?limit=10').then(r => r.json())
      ]);
      setNegotiations(n);
      setAudits(a);
      setOutbox(o);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchData();
    const es = new EventSource('http://127.0.0.1:8000/api/stream');
    es.onopen = () => setIsLive(true);
    es.onerror = () => setIsLive(false);
    es.onmessage = () => fetchData();
    return () => es.close();
  }, []);

  const getStateBadge = (state) => {
    switch(state) {
      case 'accepted': return 'bg-success/10 text-success border-success/20';
      case 'escalated': return 'bg-warning/10 text-warning border-warning/20';
      case 'awaiting_reply': return 'bg-blue-500/10 text-blue-400 border-blue-500/20';
      default: return 'bg-zinc-800 text-zinc-300 border-zinc-700';
    }
  };

  return (
    <div className="min-h-screen p-8 max-w-7xl mx-auto">
      <header className="flex items-center justify-between mb-12">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-primary/20 rounded-xl flex items-center justify-center border border-primary/30">
            <Server className="text-primary w-6 h-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Agentware Control</h1>
            <p className="text-textMuted text-sm">Inbox & Calendar Autonomous Negotiation</p>
          </div>
        </div>
        <div className={`flex items-center gap-2 px-4 py-2 rounded-full border ${isLive ? 'border-success/30 bg-success/10 text-success' : 'border-warning/30 bg-warning/10 text-warning'}`}>
          <div className={`w-2 h-2 rounded-full ${isLive ? 'bg-success animate-pulse' : 'bg-warning'}`} />
          <span className="text-sm font-medium">{isLive ? 'System Live' : 'Connecting...'}</span>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-8">
          <section className="bg-surface border border-border rounded-2xl overflow-hidden shadow-2xl">
            <div className="p-6 border-b border-border flex items-center gap-2">
              <Calendar className="w-5 h-5 text-textMuted" />
              <h2 className="text-lg font-semibold">Active Negotiations</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-zinc-900/50 text-textMuted border-b border-border">
                  <tr>
                    <th className="px-6 py-4 font-medium">Thread</th>
                    <th className="px-6 py-4 font-medium">Counterpart</th>
                    <th className="px-6 py-4 font-medium">State</th>
                    <th className="px-6 py-4 font-medium">Rounds</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {negotiations.map((neg) => (
                    <motion.tr initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} key={neg.id} className="hover:bg-zinc-800/50 transition-colors">
                      <td className="px-6 py-4 font-mono text-xs text-textMuted">{neg.id}</td>
                      <td className="px-6 py-4">{neg.counterpart}</td>
                      <td className="px-6 py-4">
                        <span className={`px-2.5 py-1 rounded-full text-xs font-medium border ${getStateBadge(neg.state)}`}>{neg.state}</span>
                      </td>
                      <td className="px-6 py-4 text-textMuted">{neg.rounds}</td>
                    </motion.tr>
                  ))}
                  {negotiations.length === 0 && <tr><td colSpan="4" className="px-6 py-8 text-center text-textMuted">No active negotiations.</td></tr>}
                </tbody>
              </table>
            </div>
          </section>

          <section className="bg-surface border border-border rounded-2xl overflow-hidden shadow-2xl">
            <div className="p-6 border-b border-border flex items-center gap-2">
              <Mail className="w-5 h-5 text-textMuted" />
              <h2 className="text-lg font-semibold">Outbox (Action History)</h2>
            </div>
            <div className="p-6 space-y-4">
              {outbox.map((msg) => {
                const payload = JSON.parse(msg.payload);
                return (
                  <div key={msg.id} className="p-4 bg-zinc-900/50 border border-border rounded-xl">
                    <div className="flex justify-between items-start mb-2">
                      <span className="text-xs text-textMuted flex items-center gap-1">
                        <ArrowRight className="w-3 h-3" /> To: {payload.to || 'Unknown'}
                      </span>
                      <span className="text-xs text-textMuted">{msg.sent_at ? format(new Date(msg.sent_at), 'HH:mm:ss') : 'Pending'}</span>
                    </div>
                    <p className="text-sm mb-3">{payload.body}</p>
                    {payload.chosen_slot && (
                      <div className="inline-flex items-center gap-1.5 px-3 py-1 bg-primary/10 text-primary rounded-lg text-xs font-medium">
                        <Clock className="w-3 h-3" /> {payload.chosen_slot}
                      </div>
                    )}
                  </div>
                );
              })}
              {outbox.length === 0 && <div className="text-center text-textMuted">Outbox is empty.</div>}
            </div>
          </section>
        </div>

        <div className="lg:col-span-1">
          <section className="bg-surface border border-border rounded-2xl overflow-hidden shadow-2xl h-[calc(100vh-8rem)] flex flex-col sticky top-8">
            <div className="p-6 border-b border-border flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Activity className="w-5 h-5 text-primary" />
                <h2 className="text-lg font-semibold">Live Audit Stream</h2>
              </div>
              <ShieldCheck className="w-5 h-5 text-success" />
            </div>
            <div className="p-6 overflow-y-auto flex-1 space-y-4">
              <AnimatePresence>
                {audits.map((audit) => (
                  <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} key={audit.seq} className="relative pl-4 border-l-2 border-primary/30">
                    <div className="absolute w-2 h-2 bg-primary rounded-full -left-[5px] top-1.5" />
                    <p className="text-xs text-textMuted mb-1">{format(new Date(audit.at), 'HH:mm:ss.SSS')}</p>
                    <p className="text-sm font-medium text-textMain mb-2">{audit.event}</p>
                    <pre className="code-font text-xs p-3 bg-zinc-900 rounded-lg text-textMuted overflow-x-auto">{JSON.stringify(JSON.parse(audit.payload), null, 2)}</pre>
                  </motion.div>
                ))}
              </AnimatePresence>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}