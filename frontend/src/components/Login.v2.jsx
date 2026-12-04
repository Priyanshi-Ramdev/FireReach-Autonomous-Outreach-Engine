import { useState } from 'react';
import { Zap, ArrowRight, Loader2, LockKeyhole, ShieldCheck } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001';

export default function Login({ setAuthToken }) {
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true); setError('');
    try {
      const res = await fetch(`${API_URL}/api/auth/token`, { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({password}) });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Authentication failed');
      localStorage.setItem('firereach_token', data.access_token);
      setAuthToken(data.access_token);
    } catch (err) { setError(err.message); }
    setLoading(false);
  };

  return (
    <div className="login-page">
      <div className="login-visual">
        <div className="login-grid" />
        <div className="login-orbit login-orbit-one" /><div className="login-orbit login-orbit-two" />
        <div className="login-brand"><div className="brand-mark large"><Zap size={25} fill="currentColor" /></div><span>FireReach</span></div>
        <div className="login-hero">
          <div className="eyebrow dark"><span /> Autonomous outreach</div>
          <h1>Turn live signals into <em>conversations.</em></h1>
          <p>Discover decision-makers, understand market intent, and launch personal outreach from one intelligent workspace.</p>
          <div className="login-proof">
            <div><strong>Live</strong><span>Market signals</span></div>
            <div><strong>Verified</strong><span>Lead discovery</span></div>
            <div><strong>Personal</strong><span>AI outreach</span></div>
          </div>
        </div>
      </div>
      <div className="login-panel">
        <form className="login-card" onSubmit={submit}>
          <div className="login-icon"><LockKeyhole size={21} /></div>
          <h2>Welcome back</h2>
          <p>Enter your admin passcode to open your workspace.</p>
          <label className="field-label" htmlFor="password">Admin passcode</label>
          <div className="password-field">
            <input id="password" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="••••••••••••" autoFocus />
            <ShieldCheck size={17} />
          </div>
          {error && <div className="login-error">{error}</div>}
          <button className="primary-button login-button" disabled={loading || !password}>
            {loading ? <><Loader2 className="spin" size={18}/> Opening workspace</> : <>Continue to workspace <ArrowRight size={18}/></>}
          </button>
          <div className="login-security"><ShieldCheck size={14}/> Protected workspace</div>
        </form>
      </div>
    </div>
  );
}
