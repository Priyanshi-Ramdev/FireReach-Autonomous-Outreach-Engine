import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Megaphone, Send, Users, Settings, Zap, LogOut, Menu, X, CircleHelp, Sun, Moon } from 'lucide-react';

const links = [
  { name: 'Overview', icon: LayoutDashboard, path: '/' },
  { name: 'Campaigns', icon: Megaphone, path: '/campaigns' },
  { name: 'Quick Send', icon: Send, path: '/quick-send' },
  { name: 'Lead CRM', icon: Users, path: '/leads' },
  { name: 'Settings', icon: Settings, path: '/settings' },
];

export default function Sidebar() {
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState(localStorage.getItem('firereach_theme') || 'light');

  const toggleTheme = () => {
    const presets = ['light', 'dark', 'midnight', 'warm'];
    const next = presets[(presets.indexOf(theme) + 1) % presets.length];
    setTheme(next);
    localStorage.setItem('firereach_theme', next);
    window.dispatchEvent(new Event('firereach-appearance-change'));
  };

  const logout = () => {
    localStorage.removeItem('firereach_token');
    window.location.reload();
  };

  return (
    <>
      <button className="mobile-menu-button" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu size={20} /></button>
      {open && <button className="sidebar-overlay" onClick={() => setOpen(false)} aria-label="Close navigation" />}
      <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-mark"><Zap size={20} fill="currentColor" /></div>
          <div><div className="brand-name">FireReach</div><div className="brand-caption">GROWTH OS</div></div>
          <button className="sidebar-close" onClick={() => setOpen(false)}><X size={19} /></button>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-label">Workspace</div>
          {links.map(({ name, icon: Icon, path }) => (
            <NavLink key={path} to={path} end={path === '/'} onClick={() => setOpen(false)} className={({ isActive }) => `nav-item ${isActive ? 'nav-item-active' : ''}`}>
              <Icon size={19} strokeWidth={1.8} /><span>{name}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button className="theme-toggle-row" onClick={toggleTheme}>
            {theme === 'light' || theme === 'warm' ? <Moon size={18} /> : <Sun size={18} />}
            <span>{theme === 'light' ? 'Dark mode' : theme === 'dark' ? 'Midnight mode' : theme === 'midnight' ? 'Warm mode' : 'Light mode'}</span>
          </button>
          <button className="support-row"><CircleHelp size={18} /><span>Help & documentation</span></button>
          <div className="system-card">
            <div className="system-status"><span className="status-dot" /> System operational</div>
            <div className="system-meta">All services connected</div>
          </div>
          <button className="logout-button" onClick={logout}><LogOut size={17} /><span>Sign out</span></button>
        </div>
      </aside>
    </>
  );
}
