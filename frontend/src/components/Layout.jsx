import React, { useState } from 'react';
import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Home,
  FileSearch,
  BarChart3,
  Map as MapIcon,
  ShieldCheck,
  LineChart,
  History,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  Search,
  Compass,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext';

const NAV_ITEMS = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/input', label: 'Analyze Address', icon: FileSearch },
  { to: '/results', label: 'Analysis Results', icon: BarChart3 },
  { to: '/map', label: 'Interactive Map', icon: MapIcon },
  { to: '/verify', label: 'Verify Address', icon: ShieldCheck },
  { to: '/analytics', label: 'Analytics', icon: LineChart },
  { to: '/history', label: 'History', icon: History },
];

const PAGE_TITLES = {
  '/': 'Overview',
  '/input': 'Address Input & Pipeline',
  '/results': 'Analysis Results',
  '/map': 'Interactive Map',
  '/verify': 'Address Verification',
  '/analytics': 'Analytics & Evaluation',
  '/history': 'Address History',
};

export default function Layout({ children }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [quickSearch, setQuickSearch] = useState('');
  const location = useLocation();
  const navigate = useNavigate();
  const { health } = useAnalysis();

  const pageTitle = PAGE_TITLES[location.pathname] || 'LandmarkLocate';

  const handleQuickSearch = (e) => {
    e.preventDefault();
    if (!quickSearch.trim()) return;
    navigate(`/history?q=${encodeURIComponent(quickSearch.trim())}`);
    setQuickSearch('');
  };

  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#334155] flex">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden md:flex flex-col border-r border-[#E5E7EB] bg-[#F8FAFC] transition-all duration-200 shrink-0 ${
          collapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-[#E5E7EB]">
          <NavLink to="/" className="flex items-center gap-2.5 overflow-hidden">
            <div className="h-9 w-9 rounded-lg bg-[#2563EB] text-white flex items-center justify-center shrink-0">
              <Compass className="h-5 w-5" />
            </div>
            {!collapsed && (
              <div className="leading-tight">
                <span className="font-heading font-bold text-slate-900 text-base block">
                  LandmarkLocate
                </span>
                <span className="text-[11px] text-slate-500">Last-Mile GeoNLP</span>
              </div>
            )}
          </NavLink>
          <button
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-200/60 hover:text-slate-800 focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-[#2563EB] ${
                  isActive
                    ? 'bg-[#EFF6FF] text-[#2563EB] border border-blue-100'
                    : 'text-slate-600 hover:bg-white hover:text-slate-900'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-[#E5E7EB]">
          <div className="flex items-center gap-2 px-2 py-1.5 rounded-lg bg-white border border-[#E5E7EB]">
            <span
              className={`h-2 w-2 rounded-full shrink-0 ${
                health?.status === 'ok' ? 'bg-[#16A34A]' : 'bg-amber-500'
              }`}
            />
            {!collapsed && (
              <div className="text-xs text-slate-600 truncate">
                {health?.status === 'ok' ? 'API & SQLite Ready' : 'Checking API...'}
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/30"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative w-64 bg-white h-full border-r border-slate-200 p-4 flex flex-col">
            <div className="flex items-center justify-between mb-6">
              <span className="font-heading font-bold text-slate-900 text-lg">LandmarkLocate</span>
              <button
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close menu"
                className="p-1.5 rounded-lg text-slate-600 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="space-y-1 flex-1">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium ${
                      isActive ? 'bg-[#EFF6FF] text-[#2563EB]' : 'text-slate-700 hover:bg-slate-50'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 pb-16 md:pb-0">
        <header className="h-16 border-b border-[#E5E7EB] bg-white px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open menu"
              className="md:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-lg font-semibold text-slate-900 font-heading truncate">
              {pageTitle}
            </h1>
          </div>

          <form onSubmit={handleQuickSearch} className="flex items-center gap-2 max-w-xs w-full">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="search"
                value={quickSearch}
                onChange={(e) => setQuickSearch(e.target.value)}
                placeholder="Search history by city, PIN..."
                aria-label="Search address history"
                className="w-full pl-9 pr-3 py-1.5 text-sm rounded-lg border border-[#E5E7EB] bg-[#F8FAFC] text-slate-800 placeholder:text-slate-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
              />
            </div>
          </form>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-[#E5E7EB] flex justify-around py-1.5">
        {NAV_ITEMS.slice(0, 5).map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium ${
                isActive ? 'text-[#2563EB]' : 'text-slate-500'
              }`
            }
          >
            <Icon className="h-4 w-4" />
            <span>{label.split(' ')[0]}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
