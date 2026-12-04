import { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar.v2';
import Dashboard from './components/Dashboard.v2';
import Campaigns from './components/Campaigns.v2';
import Leads from './components/Leads.v2';
import Login from './components/Login.v2';
import Settings from './components/Settings.v2';
import QuickSend from './components/QuickSend.v2';

function App() {
  const [authToken, setAuthToken] = useState(localStorage.getItem('firereach_token'));

  useEffect(() => {
    const syncAppearance = () => {
      document.documentElement.dataset.theme = localStorage.getItem('firereach_theme') || 'light';
      document.documentElement.dataset.accent = localStorage.getItem('firereach_accent') || 'violet';
    };
    syncAppearance();
    window.addEventListener('firereach-appearance-change', syncAppearance);
    return () => window.removeEventListener('firereach-appearance-change', syncAppearance);
  }, []);

  if (!authToken) return <Login setAuthToken={setAuthToken} />;

  return (
    <BrowserRouter>
      <div className="app-shell">
        <Sidebar />
        <main className="app-main">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/campaigns" element={<Campaigns />} />
            <Route path="/quick-send" element={<QuickSend />} />
            <Route path="/leads" element={<Leads />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
