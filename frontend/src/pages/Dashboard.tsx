import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

export default function Dashboard() {
  const navigate = useNavigate();
  const [url, setUrl] = useState('');
  const [urls, setUrls] = useState<any[]>([]);
  const [stats] = useState({
    total_urls: 0,
    total_clicks: 0,
    active_urls: 0,
    today_clicks: 0
  });

  useEffect(() => {
    // Basic auth check
    const token = localStorage.getItem('token');
    if (!token) {
      navigate('/login');
    } else {
      // In a real app we would fetch the stats and URLs from backend here
      // fetchStats();
      // fetchUrls();
    }
  }, [navigate]);

  const handleShorten = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url) return;
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post('/api/v1/urls/', { original_url: url }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      // Add new url to the top of the list
      setUrls([response.data, ...urls]);
      setUrl('');
    } catch (err) {
      console.error(err);
      alert('Failed to shorten URL');
    }
  };

  const copyToClipboard = (shortCode: string) => {
    // Construct the full URL using window.location.origin in a real scenario
    navigator.clipboard.writeText(`http://localhost:8000/${shortCode}`);
    alert('Copied to clipboard');
  };

  return (
    <div className="bg-surface custom-scrollbar font-body-md text-on-surface min-h-screen flex">
      {/* Fixed SideNavBar */}
      <nav className="h-screen w-64 fixed left-0 top-0 bg-surface border-r border-outline-variant flex flex-col p-6 z-50">
        <div className="mb-12">
          <span className="font-headline-md text-xl font-black text-primary">Kinetic</span>
          <p className="font-label-md text-xs text-on-surface-variant opacity-60">Pro Workspace</p>
        </div>
        <div className="space-y-2 flex-grow">
          {/* Active: Dashboard */}
          <a className="flex items-center gap-3 px-4 py-3 bg-secondary-container text-on-secondary-container rounded-xl font-bold transition-all duration-200" href="#">
            <span className="font-body-md text-sm">Dashboard</span>
          </a>
          <a className="flex items-center gap-3 px-4 py-3 text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high rounded-xl transition-all duration-200" href="#">
            <span className="font-body-md text-sm">URLs</span>
          </a>
          <a className="flex items-center gap-3 px-4 py-3 text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high rounded-xl transition-all duration-200" href="#">
            <span className="font-body-md text-sm">Analytics</span>
          </a>
          <a className="flex items-center gap-3 px-4 py-3 text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high rounded-xl transition-all duration-200" href="#">
            <span className="font-body-md text-sm">Settings</span>
          </a>
        </div>
        <button className="mt-auto bg-primary-container text-on-primary-container py-3 px-4 rounded-xl font-bold flex items-center justify-center gap-2 hover:opacity-90 active:scale-95 transition-all">
          <span>+ Create New Link</span>
        </button>
      </nav>

      <div className="flex-1 ml-64 flex flex-col min-h-screen">
        {/* TopAppBar */}
        <header className="flex justify-between items-center h-16 px-6 sticky top-0 bg-surface/80 backdrop-blur-xl border-b border-outline-variant z-40">
          <div className="flex items-center flex-1">
            <div className="relative w-full max-w-md">
              <input className="w-full bg-surface-container-lowest border border-outline-variant rounded-lg px-4 py-2 font-body-md text-sm focus:outline-none focus:border-primary transition-colors" placeholder="Search resources..." type="text" />
            </div>
          </div>
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-3 pl-4 border-l border-outline-variant">
              <div className="text-right">
                <p className="font-label-md text-xs font-bold text-on-surface">Alex Rivera</p>
                <p className="font-label-md text-xs text-on-surface-variant">Admin</p>
              </div>
              <div className="w-8 h-8 rounded-full border border-primary/50 bg-surface-container-highest" />
            </div>
            <button 
              onClick={() => {
                localStorage.removeItem('token');
                navigate('/login');
              }}
              className="text-on-surface-variant hover:text-error text-sm font-bold ml-4"
            >
              Logout
            </button>
          </div>
        </header>

        {/* Main Content Canvas */}
        <main className="p-6 space-y-6 flex-1">
          {/* Summary Stats Bento Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="bg-surface/80 border border-outline-variant/30 p-6 rounded-xl flex flex-col justify-between">
              <div>
                <p className="font-label-md text-xs text-on-surface-variant uppercase tracking-wider mb-2">Total URLs</p>
                <h3 className="font-headline-lg text-3xl font-bold text-on-surface">{stats.total_urls}</h3>
              </div>
            </div>
            <div className="bg-surface/80 border border-outline-variant/30 p-6 rounded-xl flex flex-col justify-between">
              <div>
                <p className="font-label-md text-xs text-on-surface-variant uppercase tracking-wider mb-2">Total Clicks</p>
                <h3 className="font-headline-lg text-3xl font-bold text-on-surface">{stats.total_clicks}</h3>
              </div>
            </div>
            <div className="bg-surface/80 border border-outline-variant/30 p-6 rounded-xl flex flex-col justify-between">
              <div>
                <p className="font-label-md text-xs text-on-surface-variant uppercase tracking-wider mb-2">Active URLs</p>
                <h3 className="font-headline-lg text-3xl font-bold text-on-surface">{stats.active_urls}</h3>
              </div>
            </div>
            <div className="bg-surface/80 border border-outline-variant/30 p-6 rounded-xl flex flex-col justify-between">
              <div>
                <p className="font-label-md text-xs text-on-surface-variant uppercase tracking-wider mb-2">Today's Clicks</p>
                <h3 className="font-headline-lg text-3xl font-bold text-on-surface">{stats.today_clicks}</h3>
              </div>
            </div>
          </div>

          {/* Quick Shorten Section */}
          <div className="bg-surface-container-lowest border border-outline-variant/30 p-8 rounded-xl relative overflow-hidden group">
            <div className="absolute -top-24 -right-24 w-64 h-64 bg-primary/10 blur-[100px] rounded-full group-hover:bg-primary/20 transition-all duration-700"></div>
            <div className="relative z-10 max-w-2xl">
              <h2 className="font-headline-lg text-2xl font-bold mb-2">Instant Shorten</h2>
              <p className="font-body-md text-sm text-on-surface-variant mb-6">Generate high-performance, trackable short links for your developer tools and marketing campaigns.</p>
              
              <form onSubmit={handleShorten} className="flex flex-col sm:flex-row gap-2 p-1 bg-surface-container-low border border-outline-variant rounded-xl focus-within:border-primary transition-colors">
                <input 
                  type="url"
                  required
                  value={url}
                  onChange={e => setUrl(e.target.value)}
                  className="flex-grow bg-transparent border-none text-on-surface font-body-md focus:ring-0 px-4 py-3 placeholder:text-on-surface-variant/40 outline-none" 
                  placeholder="Paste a long URL to shorten..." 
                />
                <button type="submit" className="bg-primary-container text-on-primary-container px-8 py-3 rounded-lg font-bold hover:opacity-90 active:scale-95 transition-all shadow-[0_0_15px_rgba(124,58,237,0.2)]">
                  Shorten
                </button>
              </form>
            </div>
          </div>

          {/* Recent Activity Section */}
          <div className="bg-surface/80 border border-outline-variant/30 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-outline-variant flex justify-between items-center bg-surface-container-low">
              <h3 className="font-headline-md text-lg font-bold">Recent Activity</h3>
              <button className="text-primary font-label-md text-xs hover:underline">View All History</button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-surface-container text-on-surface-variant border-b border-outline-variant">
                    <th className="px-6 py-4 font-label-md text-xs uppercase tracking-widest font-bold">Short Code</th>
                    <th className="px-6 py-4 font-label-md text-xs uppercase tracking-widest font-bold">Original URL</th>
                    <th className="px-6 py-4 font-label-md text-xs uppercase tracking-widest font-bold text-center">Clicks</th>
                    <th className="px-6 py-4 font-label-md text-xs uppercase tracking-widest font-bold text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="font-body-md text-sm divide-y divide-outline-variant/30">
                  {urls.map((u, i) => (
                    <tr key={i} className="hover:bg-white/5 transition-colors group">
                      <td className="px-6 py-4">
                        <span className="font-mono text-primary font-medium">{u.short_code}</span>
                      </td>
                      <td className="px-6 py-4">
                        <p className="truncate max-w-xs text-on-surface-variant">{u.original_url}</p>
                      </td>
                      <td className="px-6 py-4 text-center">
                        <span className="bg-surface-container-highest px-3 py-1 rounded-full font-label-md text-xs">0</span>
                      </td>
                      <td className="px-6 py-4 text-right">
                        <div className="flex justify-end gap-3 opacity-0 group-hover:opacity-100 transition-opacity">
                          <button onClick={() => copyToClipboard(u.short_code)} className="p-2 hover:bg-surface-container-high rounded-lg text-on-surface-variant hover:text-on-surface" title="Copy">
                            Copy
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                  {urls.length === 0 && (
                    <tr>
                      <td colSpan={4} className="px-6 py-8 text-center text-on-surface-variant">
                        No links generated yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
